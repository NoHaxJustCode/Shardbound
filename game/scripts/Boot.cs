using System.Collections.Generic;
using System.Linq;
using Godot;
using Shardbound.Core;
using Shardbound.Core.Content;
using Shardbound.Core.Items;
using Shardbound.Core.Party;
using Shardbound.Core.Progression;
using Shardbound.Core.Story;
using Shardbound.Core.World;

namespace Shardbound.Game;

/// <summary>
/// The arena session: who is in the party, who is controlled, and winning, losing and restarting.
/// F1 picks which prototype you are, F2 adds or removes the other one as partner, F3 brings in the miniboss,
/// Tab swaps control and I opens the gear screen.
/// These keys are placeholders for a proper selection screen.
/// </summary>
public partial class Boot : Node2D
{
    private static readonly HashSet<StableId> Roster = new() { Kit.Lancer.Id, Kit.Blade.Id };

    private Player _player = null!;
    private Player _partner = null!;
    private Brute _brute = null!;
    private Camera2D _camera = null!;
    private Node2D _marker = null!;
    private Label _outcome = null!;
    private Vector2 _playerStart;
    private Vector2 _bruteStart;
    private Kit _hero = Kit.Lancer;
    private PartyState _party = new(Kit.Lancer.Id, Roster);
    private Rewards _rewards = new(Time.GetTicksUsec());
    private SeededRandom _rolls = new(Time.GetTicksUsec() + 1);
    private GearPanel _gear = null!;
    private int _encounter;
    private bool _miniboss;
    private string _spoils = "";
    private bool _bossPaid;

    public Loadout Loadout { get; private set; } = new();

    /// <summary>The prototypes, protagonist first.</summary>
    public IReadOnlyList<Kit> Members => Story.With(Companion.Id).Former is null
        ? new[] { _hero, Companion }
        : new[] { _hero };

    public bool FightOver => _outcome.Visible;

    /// <summary>Only between fights: after one ends, or before anyone has been hurt.</summary>
    public bool CanChangeBuild => _zone != Zone.Wilderness && !StoryFightOn && (Quiet || FightOver
        || (Untouched(_player.Vitals) && (!HasPartner || Untouched(_partner.Vitals)) && Untouched(BruteVitals)));

    public double Roll() => _rolls.NextDouble();

    private Vitals BruteVitals => _brute.GetNode<Vitals>("Vitals");

    private static bool Untouched(Vitals vitals) => vitals.Actor.Health >= vitals.Actor.MaxHealth;

    // Read by the engine smoke tests.
    public int Level => Loadout.Journey.Level;
    public int Xp => Loadout.Journey.Xp;
    public int ItemCount => Loadout.Inventory.Items.Count;
    public string GearText => _gear.Text;

    /// <summary>Fixes the dice and starts over with nothing earned. For tests and reproducing a report.</summary>
    public void SetSeed(int seed)
    {
        _rewards = new Rewards((ulong)seed);
        _rolls = new SeededRandom((ulong)seed + 1);
        Loadout = new Loadout();
        _pouch = new Pouch();
        Story = new Shardbound.Core.Story.StoryState();
        _worldSeed = (ulong)seed;
        _realm = new Realm(_worldSeed);
        _encounter = 0;
    }

    /// <summary>Hands the party one reward with a rune and a ward. For tests.</summary>
    public void GrantTestReward() => Loadout.Take(new Reward(
        Journey.XpPerLevel, StableId.Parse("item.armor.patched_coat"), StableId.Parse("enchant.deep_well"), true));

    // Read by the engine smoke tests.
    public bool HasPartner => _party.Partner is not null;
    public bool ControllingPartner => _party.Controlled != _party.Protagonist;

    public override void _Ready()
    {
        _player = GetNode<Player>("Player");
        _partner = GetNode<Player>("Partner");
        _brute = GetNode<Brute>("Brute");
        _camera = GetNode<Camera2D>("Player/Camera");
        _marker = GetNode<Node2D>("MoveMarker");
        _outcome = GetNode<Label>("Hud/Outcome");
        _playerStart = _player.Position;
        _bruteStart = _brute.Position;
        _gear = new GearPanel(this);
        AddChild(_gear);
        SetUpHud();
        SetUpWorld();
        HideHudBehindScreens();
        NewRun(Kit.Lancer, withPartner: false);
        AddChild(new AudioDirector(this));
        // Only the real game saves; test scripts add this scene by hand and turn saving on if they mean to.
        if (OS.GetCmdlineUserArgs().Contains("--benchmark"))
            StartBenchmark();
        else if (GetTree().CurrentScene == this)
        {
            // Some graphics drivers ignore vsync, and then the game would draw as fast as it can and keep a core busy.
            Engine.MaxFps = 240;
            EnableSettings(ProjectSettings.GlobalizePath("user://settings.json"));
            EnableSaves(ProjectSettings.GlobalizePath("user://save.json"));
            BeginStory();
            ShowTitle();
        }
        GD.Print($"Shardbound booted with {_party.Protagonist}");
    }

    /// <summary>Picks the other protagonist and restarts. What was earned is kept, as this is only a test key.</summary>
    public void ChooseHero(bool blade)
    {
        if (_zone == Zone.Wilderness)
            return;

        NewRun(blade ? Kit.Blade : Kit.Lancer, HasPartner);
    }

    private void NewRun(Kit hero, bool withPartner)
    {
        _hero = hero;
        _party = new PartyState(hero.Id, Roster);
        // Picking a hero never brings back someone who left.
        if (withPartner && Story.With(Companion.Id).Former is null)
            _party.Recruit(Companion.Id);
        Restart();
        BuildPads();
    }

    private Kit Companion => _hero == Kit.Lancer ? Kit.Blade : Kit.Lancer;

    /// <summary>Changing the party starts the fight over, so it cannot be used to heal or to undo a defeat.</summary>
    public void TogglePartner()
    {
        // Re-forming the party restarts and heals, which would undo the risk of an expedition.
        if (_outcome.Visible || _zone == Zone.Wilderness || StoryFightOn)
            return;

        // Someone who left over the story only comes back through the story.
        if (!HasPartner && Story.With(Companion.Id).Former is not null)
        {
            _notice = "They left. Find them in town.";
            return;
        }

        if (HasPartner)
            _party.Depart();
        else
            _party.Recruit(Companion.Id);

        Restart();
        BuildPads();
        Save();
    }

    /// <summary>Switches between the ordinary enemy and the miniboss, starting the fight over.</summary>
    public void ToggleMiniboss()
    {
        if (_outcome.Visible || _zone != Zone.Story)
            return;

        _miniboss = !_miniboss;
        Restart();
    }

    public void SwapControl()
    {
        // Nobody swaps onto a fallen fighter.
        var next = ControllingPartner ? _player : _partner;
        if (!HasPartner || next.Vitals.IsDead)
            return;

        if (_party.Swap() == PartyResult.Ok)
            ApplyControl();
    }

    private void ShowPartner()
    {
        _partner.Visible = HasPartner;
        _partner.ProcessMode = HasPartner ? ProcessModeEnum.Inherit : ProcessModeEnum.Disabled;
        if (HasPartner && !_partner.IsInGroup("heroes"))
            _partner.AddToGroup("heroes");
        else if (!HasPartner && _partner.IsInGroup("heroes"))
            _partner.RemoveFromGroup("heroes");
    }

    private void ApplyControl()
    {
        var active = ControllingPartner ? _partner : _player;
        var idle = ControllingPartner ? _player : _partner;
        if (active.Controlled && !idle.Controlled)
            return;

        // Orders given by hand or by the AI do not carry across a change of control.
        idle.DropOrders();
        active.DropOrders();
        idle.Controlled = false;
        active.Controlled = true;
        _marker.Visible = false;

        if (_camera.GetParent() != active)
        {
            _camera.Reparent(active, keepGlobalTransform: false);
            _camera.ResetPhysicsInterpolation();
        }
    }

    public override void _PhysicsProcess(double delta)
    {
        _party.Advance((float)delta);
        TickRealm((float)delta);
        TickSlice((float)delta);
        TickPack();
        TickStory((float)delta);
        TickWalk((float)delta);

        // If the controlled fighter falls, control passes to the survivor without waiting.
        var active = ControllingPartner ? _partner : _player;
        var other = ControllingPartner ? _player : _partner;
        if (HasPartner && active.Vitals.IsDead && !other.Vitals.IsDead && _party.Swap(forced: true) == PartyResult.Ok)
            ApplyControl();
    }

    public override void _Process(double delta)
    {
        if (_benchmarking)
            TickBenchmark();

        var lost = _player.Vitals.IsDead && (!HasPartner || _partner.Vitals.IsDead);
        var won = AllDown;
        // A lance still in flight must not turn a defeat into a double knockout.
        if (lost)
        {
            ClearProjectiles();
            Die();
        }

        if (won && !lost)
        {
            if (_zone != Zone.Boss)
                Reward();
            else if (!_bossPaid)
            {
                _bossPaid = true;
                BossReward();
            }
        }

        _outcome.Visible = lost || won;
        _outcome.Text = (lost, _zone) switch
        {
            (true, Zone.Wilderness) => $"Defeated. {_notice}\nPress Enter to return to your checkpoint.",
            (true, _) => "Defeated. Press Enter to try again.",
            (false, Zone.Boss) => $"Victory. {_spoils}\nPress Enter to return to town.",
            // The next camp may cut off the way to the outpost, so say so while it is still quiet.
            (false, Zone.Wilderness) when !_pouch.IsEmpty && _cleared.Count <= Wilderness.CampCount =>
                $"Victory. {_spoils}\nBank at the outpost now, or press Enter to rouse the next camp.",
            (false, Zone.Wilderness) => $"Victory. {_spoils}\nPress Enter to carry on.",
            (false, Zone.Place) => $"Victory. {_spoils}\nPress Enter to go on.",
            _ when MeetingDue => $"Victory. {_spoils}\nPress Enter to go on.",
            _ => $"Victory. {_spoils}\nPress I for gear, Enter to fight again.",
        };
        UpdateHud();
        TickTitle();
    }

    /// <summary>Pays out this fight, once however many frames see the victory.</summary>
    private void Reward()
    {
        if (_rewards.Claim(_encounter, _brute.Miniboss || (_zone == Zone.Place && _fight is null)) is not { } reward)
            return;

        var content = PrototypeContent.Registry;
        var kept = true;
        var news = new List<string>();
        if (_zone == Zone.Wilderness)
        {
            // Experience is safe at once; everything else waits in the pouch.
            Loadout.Journey.Earn(reward.Xp);
            _pouch.Add(reward);
            _cleared.Add(_camp);
            Reached(_camp == Wilderness.CampCount ? MainRoad.LairCleared : MainRoad.CampCleared);
            news.AddRange(_realm.FightWon());
        }
        else
        {
            kept = Loadout.Take(reward);
            Reached(_zone == Zone.Place ? _fight?.Won ?? _place.Won : MainRoad.TrialWon);
            // A place pays only once, so what does not fit waits with the unbanked finds.
            if (!kept && _zone == Zone.Place)
                _pouch.Add(new Reward(0, reward.Item, null, false));
        }

        var parts = new List<string> { $"+{reward.Xp} XP" };
        if (reward.Item is { } item)
            parts.Add(kept ? content.Item(item).Name : $"{content.Item(item).Name} ({(_zone == Zone.Place ? "bag full, bank it at the outpost" : "bag full, left behind")})");
        if (reward.Rune is { } rune)
            parts.Add($"{content.Enchant(rune).Name} rune");
        if (reward.Ward)
            parts.Add("a protection rune");

        _spoils = string.Join(", ", parts);
        if (_zone == Zone.Wilderness)
            _spoils += _cleared.Count > Wilderness.CampCount ? " (unbanked). All camps cleared." : " (unbanked)";
        // Standing and shards are kept at once, so they go after the note about unbanked loot.
        if (news.Count > 0)
            _spoils += $"\n{string.Join(". ", news)}. +{Realm.ShardsPerWin} shards.";
        GD.Print($"reward: {_spoils}");
        Save();
    }

    public override void _UnhandledInput(InputEvent @event)
    {
        if (@event is not InputEventKey { Pressed: true, Echo: false } key)
            return;

        switch (key.Keycode)
        {
            case Key.F1:
                ChooseHero(_hero == Kit.Lancer);
                break;
            case Key.F2:
                TogglePartner();
                break;
            case Key.F3:
                ToggleMiniboss();
                break;
            case Key.Tab:
                SwapControl();
                break;
            case Key.F:
                Interact();
                break;
            case Key.Escape:
                _settingsPanel.Open();
                GetViewport().SetInputAsHandled();
                break;
            case Key.T:
                TalkToPartner();
                break;
            case Key.Enter or Key.KpEnter when _outcome.Visible:
                Continue(_player.Vitals.IsDead && (!HasPartner || _partner.Vitals.IsDead));
                break;
        }
    }

    private void ClearProjectiles()
    {
        foreach (var projectile in GetTree().GetNodesInGroup("projectiles"))
            projectile.QueueFree();
    }

    /// <summary>Same party, everyone back at the start with full health and no leftover orders.</summary>
    public void Restart()
    {
        ClearProjectiles();

        // A fresh fight: same members, control on the protagonist, no swap cooldown.
        var hadPartner = HasPartner;
        _party = new PartyState(_hero.Id, Roster);
        if (hadPartner)
            _party.Recruit(Companion.Id);

        _player.Position = _spawn;
        _partner.Position = _spawn + new Vector2(-70, 0);
        _fight = null;
        _encounter++;
        _deathHandled = false;
        _bossPaid = false;
        Outfit(_player, _hero);
        Outfit(_partner, Companion);
        PlaceEnemy();
        ShowPartner();
        ApplyControl();
        _player.ResetPhysicsInterpolation();
        _partner.ResetPhysicsInterpolation();
        _outcome.Visible = false;
    }
}
