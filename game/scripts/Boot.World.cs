using System.Collections.Generic;
using System.Linq;
using Godot;
using Shardbound.Core;
using Shardbound.Core.Items;
using Shardbound.Core.Party;
using Shardbound.Core.Saves;
using Shardbound.Core.Story;
using Shardbound.Core.World;

namespace Shardbound.Game;

/// <summary>Zones, gateways, the expedition and saving.</summary>
public partial class Boot
{
    private const float PadReach = 80f;
    private const float CellSize = 120f;

    private static readonly Vector2 TownSpawn = new(960, 600);

    private readonly Dictionary<string, Vector2> _pads = new();
    private readonly List<Node> _storyRocks = new();
    private readonly List<Node> _zoneRocks = new();
    private readonly HashSet<int> _cleared = new();
    private NavigationRegion2D _arena = null!;
    private Node2D _padLayer = null!;
    private Zone _zone = Zone.Story;
    private Checkpoint _checkpoint = Checkpoint.Town;
    private Pouch _pouch = new();
    private Wilderness _wild = null!;
    private ulong _worldSeed = Time.GetTicksUsec() + 2;
    private int _camp;
    private bool _deathHandled;
    private string _notice = "";
    private string _savingOff = "";
    private SaveStore? _store;
    private Vector2 _spawn;
    private DialoguePanel _dialogue = null!;

    public StoryState Story { get; private set; } = new();

    /// <summary>The first prototype stands for origin "a", the other for "b". Both are placeholders.</summary>
    public StoryState.Context StoryContext => new(_hero == Kit.Lancer ? "a" : "b", Companion.Id, HasPartner);

    public string DialogueText => _dialogue.Text;

    // Read by the engine smoke tests.
    public int CurrentZone => (int)_zone;
    public int PouchCount => _pouch.Count;
    public string Notice => _notice;
    public string SavingOff => _savingOff;
    public Vector2 Pad(string name) => _pads[name];

    private static Vector2 Center(Cell cell) => new((cell.Column + 0.5f) * CellSize, (cell.Row + 0.5f) * CellSize);

    private void SetUpWorld()
    {
        _arena = GetNode<NavigationRegion2D>("Arena");
        foreach (var name in new[] { "PillarA", "PillarB", "Ledge" })
            _storyRocks.Add(_arena.GetNode(name));
        _padLayer = new Node2D { Name = "Pads" };
        AddChild(_padLayer);
        // Above the floor, below the fighters.
        MoveChild(_padLayer, _arena.GetIndex() + 1);
        _spawn = _playerStart;
        _dialogue = new DialoguePanel(this);
        AddChild(_dialogue);
        AddPad("town", new Vector2(120, 1080), "To town (F)");
    }

    private void AddPad(string name, Vector2 at, string text)
    {
        _pads[name] = at;
        var pad = new Node2D { Position = at };
        pad.Draw += () => pad.DrawArc(Vector2.Zero, 40f, 0, Mathf.Tau, 32, new Color(0.5f, 0.8f, 1f), 5f);
        pad.AddChild(new Label { Text = text, Position = new Vector2(-55, 40) });
        _padLayer.AddChild(pad);
    }

    private void AddRock(Vector2 at, Vector2 size, Color color)
    {
        var body = new StaticBody2D { Position = at };
        body.AddChild(new CollisionShape2D { Shape = new RectangleShape2D { Size = size } });
        var half = size / 2;
        body.AddChild(new Polygon2D
        {
            Color = color,
            Polygon = new[] { -half, new Vector2(half.X, -half.Y), half, new Vector2(-half.X, half.Y) },
        });
        _arena.AddChild(body);
        _zoneRocks.Add(body);
    }

    private void BuildZone()
    {
        foreach (var rock in _zoneRocks)
        {
            _arena.RemoveChild(rock);
            rock.QueueFree();
        }

        _zoneRocks.Clear();
        foreach (var rock in _storyRocks)
        {
            if (rock.GetParent() is null && _zone == Zone.Story)
                _arena.AddChild(rock);
            else if (rock.GetParent() is not null && _zone != Zone.Story)
                _arena.RemoveChild(rock);
        }

        BuildPads();
        if (_zone == Zone.Town)
        {
            var wood = new Color(0.5f, 0.38f, 0.28f);
            AddRock(new Vector2(560, 300), new Vector2(240, 160), wood);
            AddRock(new Vector2(1360, 300), new Vector2(240, 160), wood);
            AddRock(new Vector2(960, 960), new Vector2(360, 120), wood);
        }
        else if (_zone == Zone.Wilderness)
        {
            _wild = Wilderness.Generate(_worldSeed);
            foreach (var cell in _wild.Rocks)
                AddRock(Center(cell), new Vector2(CellSize, CellSize), new Color(0.32f, 0.42f, 0.32f));
        }

        _arena.BakeNavigationPolygon(onThread: false);
    }

    private void BuildPads()
    {
        foreach (var pad in _padLayer.GetChildren())
        {
            _padLayer.RemoveChild(pad);
            pad.QueueFree();
        }

        _pads.Clear();
        switch (_zone)
        {
            case Zone.Story:
                AddPad("town", new Vector2(120, 1080), "To town (F)");
                break;
            case Zone.Town:
                AddPad("story", new Vector2(1600, 600), "Trial arena (F)");
                AddPad("wilderness", new Vector2(320, 600), "Wilderness (F)");
                AddPad("witness", new Vector2(700, 760), "Witness (F)");
                AddPad("record", new Vector2(1220, 760), "Old record (F)");
                if (Story.With(Companion.Id).Former is not null)
                    AddPad("former", new Vector2(1600, 1000), "Former partner (F)");
                break;
            case Zone.Wilderness:
                AddPad("gate", Center(Wilderness.Gate), "To town (F)");
                AddPad("outpost", Center(Wilderness.Outpost), "Outpost: bank and rest (F)");
                break;
        }
    }

    private void EnterZone(Zone zone, Vector2? at = null)
    {
        _zone = zone;
        _miniboss &= zone == Zone.Story;
        if (zone == Zone.Town)
        {
            _checkpoint = Checkpoint.Town;
            _cleared.Clear();
        }

        BuildZone();
        _spawn = at ?? zone switch
        {
            Zone.Story => _playerStart,
            Zone.Town => TownSpawn,
            _ => Center(Wilderness.Gate),
        };
        Restart();
        Save();
    }

    /// <summary>Puts the zone's enemy in place, or takes it out of the game where there is none.</summary>
    private void PlaceEnemy()
    {
        var lair = Wilderness.CampCount;
        _camp = Enumerable.Range(0, lair + 1).FirstOrDefault(i => !_cleared.Contains(i), -1);
        var present = _zone == Zone.Story || (_zone == Zone.Wilderness && _camp >= 0);

        _brute.Visible = present;
        _brute.ProcessMode = present ? ProcessModeEnum.Inherit : ProcessModeEnum.Disabled;
        if (present && !_brute.IsInGroup("enemies"))
            _brute.AddToGroup("enemies");
        else if (!present && _brute.IsInGroup("enemies"))
            _brute.RemoveFromGroup("enemies");

        _brute.Position = _zone == Zone.Wilderness && present
            ? Center(_camp == lair ? _wild.Lair : _wild.Camps[_camp])
            : _bruteStart;
        var miniboss = _zone == Zone.Wilderness ? _camp == lair : _miniboss;
        _brute.Become(miniboss, Difficulty.Scale(_zone, Loadout.Journey.Level));
        _brute.ResetPhysicsInterpolation();
    }

    /// <summary>The next camp of an expedition. Nobody is healed and nothing is rebuilt.</summary>
    private void NextCamp()
    {
        ClearProjectiles();
        _encounter++;
        _outcome.Visible = false;
        PlaceEnemy();
    }

    /// <summary>What Enter does once a fight is over.</summary>
    private void Continue(bool lost)
    {
        if (_zone != Zone.Wilderness)
            Restart();
        else if (!lost)
            NextCamp();
        else if (_checkpoint == Checkpoint.Outpost)
            EnterZone(Zone.Wilderness, Center(Wilderness.Outpost));
        else
            EnterZone(Zone.Town);
    }

    /// <summary>Uses the gateway or outpost the controlled hero is standing at.</summary>
    private void Interact()
    {
        var hero = ControllingPartner ? _partner : _player;
        if (hero.Vitals.IsDead)
            return;

        var pad = _pads.FirstOrDefault(p => p.Value.DistanceTo(hero.GlobalPosition) <= PadReach).Key;
        switch (pad)
        {
            case "town" or "gate":
                _notice = "";
                // Counted on arrival by gateway only, so that reloading does not move anyone on.
                Story.TimePasses();
                EnterZone(Zone.Town);
                break;
            case "story":
                EnterZone(Zone.Story);
                break;
            case "wilderness":
                _notice = "Loot found out here is lost if you fall, until you bank it at the outpost.";
                EnterZone(Zone.Wilderness);
                break;
            case "outpost":
                Rest();
                break;
            case "witness":
                _dialogue.Open(PrototypeStory.Witness);
                break;
            case "record":
                _dialogue.Open(PrototypeStory.Archive);
                break;
            case "former" when !HasPartner:
                _dialogue.Open(PrototypeStory.Former);
                break;
            case "former":
                _notice = "Not while someone else travels with you.";
                break;
        }
    }

    /// <summary>T: a word with the partner, which only happens in town.</summary>
    private void TalkToPartner()
    {
        if (_zone == Zone.Town && HasPartner)
            _dialogue.Open(PrototypeStory.Partner);
        else if (HasPartner)
            _notice = "Talk when you are back in town.";
    }

    /// <summary>Carries out what a reply did to the party. Nobody is moved or healed by it.</summary>
    public void Apply(PartyChange change)
    {
        var companion = Companion.Id;
        if (change == PartyChange.Depart && HasPartner)
        {
            if (!Loadout.Inventory.ReturnAll(companion))
            {
                _notice = "Your bag cannot take their gear. Make room, then ask again.";
                return;
            }

            Story.Departed(companion);
            _party.Depart();
            _notice = "Your partner has left. Their gear is in your bag.";
        }
        else if (change == PartyChange.Reunite && !HasPartner)
        {
            Story.Reunited(companion);
            _party.Recruit(companion);
            _partner.Configure(Loadout.Build(Companion), Loadout.Inscriptions(Companion));
            _partner.Position = _player.Position + new Vector2(-70, 0);
            _partner.ResetPhysicsInterpolation();
            _notice = "You travel together again.";
        }
        else
        {
            return;
        }

        ShowPartner();
        ApplyControl();
        BuildPads();
        Save();
    }

    private void Rest()
    {
        if (_brute.ProcessMode != ProcessModeEnum.Disabled && !BruteVitals.IsDead && _brute.Phase != 0)
        {
            _notice = "Not while something is after you.";
            return;
        }

        var moved = _pouch.Bank(Loadout, atOutpost: true);
        _checkpoint = Checkpoint.Outpost;
        _player.Configure(Loadout.Build(_hero), Loadout.Inscriptions(_hero));
        _partner.Configure(Loadout.Build(Companion), Loadout.Inscriptions(Companion));
        _notice = $"Rested. Banked {moved}." + (_pouch.IsEmpty ? "" : $" Bag full: {_pouch.Count} still unbanked.");
        Save();
    }

    /// <summary>Death is applied and written at once, so that reloading cannot bring the loot back.</summary>
    private void Die()
    {
        if (_zone != Zone.Wilderness || _deathHandled)
            return;

        _deathHandled = true;
        var lost = _pouch.Lose();
        _notice = lost == 0 ? "You had nothing unbanked." : $"You lost {lost} unbanked finds. Gear and XP are safe.";
        Save();
    }

    public void Save()
    {
        if (_store is null)
            return;

        var save = SaveData.Capture(Loadout, _pouch);
        save.WorldSeed = _worldSeed;
        save.LootState = _rewards.State;
        save.RollState = _rolls.State;
        save.Encounter = _encounter;
        save.Hero = _hero.Id.Value;
        save.HasPartner = HasPartner;
        save.Checkpoint = _checkpoint;
        save.ClearedCamps = _cleared.ToList();
        save.CaptureStory(Story);
        try
        {
            _store.Save(save);
        }
        catch (System.Exception error) when (error is System.IO.IOException or System.UnauthorizedAccessException
            or System.IO.InvalidDataException)
        {
            _notice = "Could not save: " + error.Message;
            GD.PushWarning(_notice);
        }
    }

    /// <summary>
    /// Turns saving on and loads what is there. Play resumes at the last checkpoint. A save that cannot be used
    /// is left untouched and saving stays off, so nothing is ever reset without the player knowing.
    /// </summary>
    public void EnableSaves(string path)
    {
        var store = new SaveStore(path);
        var result = store.Load();
        GD.Print($"save file {path}: {result.Status}");
        if (result.Status is LoadStatus.Unreadable or LoadStatus.TooNew or LoadStatus.Busy)
        {
            _store = null;
            // Stays on screen for the whole session, unlike ordinary notices.
            _savingOff = $"Saving is off. {result.Problem} Move the file away to start over: {path}";
            return;
        }

        _store = store;
        if (result.Save is not { } save)
            return;

        (Loadout, _pouch) = save.Restore();
        Story = save.RestoreStory();
        _worldSeed = save.WorldSeed;
        _rewards = new Rewards(save.LootState);
        _rolls = new SeededRandom(save.RollState);
        _encounter = save.Encounter;
        _checkpoint = save.Checkpoint;
        _cleared.Clear();
        _cleared.UnionWith(save.ClearedCamps);
        _hero = save.Hero == Kit.Blade.Id.Value ? Kit.Blade : Kit.Lancer;
        _party = new PartyState(_hero.Id, Roster);
        if (save.HasPartner)
            _party.Recruit(Companion.Id);
        _notice = result.Status == LoadStatus.RecoveredBackup ? "The save was damaged; loaded the backup." : "";
        if (_checkpoint == Checkpoint.Outpost)
            EnterZone(Zone.Wilderness, Center(Wilderness.Outpost));
        else
            EnterZone(Zone.Town);
    }

    public override void _ExitTree()
    {
        // Walls taken out of the tree for another zone would otherwise never be freed.
        foreach (var rock in _storyRocks)
        {
            if (rock.GetParent() is null)
                rock.QueueFree();
        }
    }

    public override void _Notification(int what)
    {
        if (what == NotificationWMCloseRequest)
            Save();
    }
}
