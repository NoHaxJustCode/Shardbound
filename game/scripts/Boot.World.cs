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

    /// <summary>The Lancer is Mira (origin "a") and the Blade is Cael ("b").</summary>
    public StoryState.Context StoryContext => new(_hero == Kit.Lancer ? "a" : "b", Companion.Id, HasPartner);

    public string DialogueText => _dialogue.Text;

    private Realm _realm = null!;
    private CanvasModulate _sky = null!;
    private bool _courierShownInSquare;
    private string _boardNews = "";

    // Read by the engine smoke tests.
    public int Minutes => _realm.Minutes;
    public Color SkyColor => _sky.Color;
    public void PassTime(int minutes) => _realm.Pass(minutes);

    // Read by the engine smoke tests.
    public int CurrentZone => (int)_zone;
    public int PouchCount => _pouch.Count;
    public string Notice => _notice;
    public string SavingOff => _savingOff;
    public Vector2 Pad(string name) => _pads[name];
    public bool HasPad(string name) => _pads.ContainsKey(name);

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
        _realm = new Realm(_worldSeed);
        _sky = new CanvasModulate();
        AddChild(_sky);
        _dialogue = new DialoguePanel(this);
        AddChild(_dialogue);
        SetUpSlice();
        SetUpArt();
        SetUpGlow();
        AddPad("town", new Vector2(120, 1080), "To town (F)");
    }

    private void AddPad(string name, Vector2 at, string text)
    {
        _pads[name] = at;
        var pad = new Node2D { Position = at };
        pad.Draw += () => pad.DrawArc(Vector2.Zero, 40f, 0, Mathf.Tau, 32, new Color(0.5f, 0.8f, 1f), 5f);
        pad.AddChild(new Label { Text = text, Position = new Vector2(-55, 40), ZIndex = 3000 });
        _padLayer.AddChild(pad);
    }

    private void AddRock(Vector2 at, Vector2 size, Color color, string picture)
    {
        var body = new StaticBody2D { Position = at };
        // Let go of the shape here: the engine complains on exit about shapes still waiting for C# to clean up.
        using var shape = new RectangleShape2D { Size = size };
        body.AddChild(new CollisionShape2D { Shape = shape });
        var half = size / 2;
        var plain = new Polygon2D
        {
            Color = color,
            Polygon = new[] { -half, new Vector2(half.X, -half.Y), half, new Vector2(-half.X, half.Y) },
        };
        body.AddChild(plain);
        Cover(body, plain, picture);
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

        // Before the pads, as some of them stand on places the seed chooses.
        if (_zone == Zone.Wilderness)
            _wild = Wilderness.Generate(_worldSeed);
        BuildPads();
        TintFloor();
        if (_zone == Zone.Town)
        {
            var wood = new Color(0.5f, 0.38f, 0.28f);
            AddRock(new Vector2(560, 300), new Vector2(240, 160), wood, "house");
            AddRock(new Vector2(1360, 300), new Vector2(240, 160), wood, "house");
            AddRock(new Vector2(960, 960), new Vector2(360, 120), wood, "hall");
        }
        else if (_zone == Zone.Wilderness)
        {
            foreach (var cell in _wild.Rocks)
                AddRock(Center(cell), new Vector2(CellSize, CellSize), new Color(0.32f, 0.42f, 0.32f), "rock");
        }

        else if (_zone == Zone.Place)
        {
            BuildPlace();
        }

        _arena.BakeNavigationPolygon(onThread: false);
    }

    private void BuildPads()
    {
        _padsShownFor = PadsWanted;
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
                AddPad("witness", new Vector2(700, 760), "Tamsin, records (F)");
                AddPad("record", new Vector2(1220, 760), "Old ledger (F)");
                AddPad("board", new Vector2(700, 500), "Faction board (F)");
                AddPad("guild", new Vector2(1220, 500), "Guild hall (F)");
                AddPad("fire", new Vector2(960, 760), "Campfire (F)");
                _courierShownInSquare = _realm.CourierInSquare;
                AddPad("courier", _courierShownInSquare ? new Vector2(960, 420) : new Vector2(320, 860), "Courier (F)");
                if (EnvoyDue)
                    AddPad("envoy", new Vector2(1600, 800), "The envoy (F)");
                else if (BrokenStories.Open(Story))
                    AddPad("travel", new Vector2(1600, 800), "Travel gate (F)");
                if (LastChapters.DoorOpen(Story))
                    AddPad("unwritten", new Vector2(320, 340), "Past the Warden (F)");
                if (Story.With(Companion.Id).Former is not null)
                    AddPad("former", new Vector2(1600, 1000), $"{CompanionName} (F)");
                else if (!HasPartner && Story.Flags.Contains(PrototypeStory.Begun))
                    AddPad("stranger", new Vector2(1600, 1000), $"{CompanionName} (F)");
                break;
            case Zone.Wilderness:
                AddPad("gate", Center(Wilderness.Gate), "To town (F)");
                if (SatchelDue)
                    AddPad("satchel", Center(_wild.Satchel()), "Grey satchel (F)");
                AddPad("outpost", Center(Wilderness.Outpost), "Outpost: bank and rest (F)");
                break;
        }

        foreach (var (name, at, label, _) in StoryPads())
            AddPad(name, at, $"{label} (F)");
        AddSlicePads();
    }

    /// <param name="notice">What to say on arrival. Whatever was said before is out of date.</param>
    private void EnterZone(Zone zone, Vector2? at = null, string notice = "")
    {
        _notice = notice;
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
            Zone.Boss => BossSpawn,
            Zone.Place => At(Place.Arrival),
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
        var present = _zone is Zone.Story or Zone.Boss || (_zone == Zone.Place && !Quiet) || (_zone == Zone.Wilderness && _camp >= 0);

        _brute.Visible = present;
        _brute.ProcessMode = present ? ProcessModeEnum.Inherit : ProcessModeEnum.Disabled;
        if (present && !_brute.IsInGroup("enemies"))
            _brute.AddToGroup("enemies");
        else if (!present && _brute.IsInGroup("enemies"))
            _brute.RemoveFromGroup("enemies");

        _brute.Position = _zone == Zone.Wilderness && present
            ? Center(_camp == lair ? _wild.Lair : _wild.Camps[_camp])
            : _zone == Zone.Boss ? BossStart : _zone == Zone.Place ? (_fight is null ? At(Place.Guard) : FightStart()) : _bruteStart;
        var miniboss = _zone == Zone.Wilderness ? _camp == lair : _miniboss;
        if (_zone == Zone.Boss)
            _brute.BecomeBoss();
        else if (_zone == Zone.Place)
            _brute.BecomeFoe(PlaceFoe);
        else
            _brute.Become(miniboss, Difficulty.Scale(_zone, Loadout.Journey.Level));
        PlacePack(Difficulty.Scale(_zone, Loadout.Journey.Level));
        _pet.NewFight();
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
        // Enter must not skip past the traveller who is about to speak.
        if (!lost && MeetingDue)
            OpenMeeting();
        else if (_zone == Zone.Boss && !lost)
            EnterZone(Zone.Town);
        else if (_zone == Zone.Place && !lost)
            SettlePlace();
        else if (_zone != Zone.Wilderness)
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

        var pad = NearestPad(hero);
        switch (pad)
        {
            case not null when pad.StartsWith(FindPad):
                PickUp(pad);
                break;
            case "door":
                EnterZone(Zone.Boss, notice: "The Warden waits. Read the ground: move out of circles, and into rings.");
                break;
            case "stone0" or "stone1" or "stone2":
                TouchStone(pad[^1] - '0');
                break;
            case "town" or "gate" or "leave":
                // Counted on arrival by gateway only, so that reloading does not move anyone on.
                Story.TimePasses();
                EnterZone(Zone.Town);
                break;
            case "story":
                EnterZone(Zone.Story);
                break;
            case "wilderness":
                EnterZone(Zone.Wilderness, notice: "Loot found out here is lost if you fall, until you bank it at the outpost.");
                break;
            case "outpost":
                Rest();
                break;
            case "board":
                _boardNews = "";
                _dialogue.OpenMenu(BoardPage);
                break;
            case "guild":
                _boardNews = "";
                _dialogue.OpenMenu(GuildPage);
                break;
            case "fire":
                _boardNews = "";
                _dialogue.OpenMenu(FirePage);
                break;
            case "courier":
                _boardNews = _realm.ClaimRainSupplies() == RealmResult.Ok
                    ? $"Supplies washed loose in the rain. Take these: +{Realm.ShardsPerWin} shards."
                    : _realm.Weather == Weather.Rain ? "No more supplies yet. Win a fight in the wild, then ask again on a rainy day." : "";
                _dialogue.OpenMenu(CourierPage);
                break;
            case "witness":
                _dialogue.Open(LastChapters.TamsinNow(Story, StoryContext.Origin) ?? Telling.Witness);
                break;
            case "record":
                _dialogue.Open(Telling.Archive);
                break;
            case "former" when !HasPartner:
                _dialogue.Open(Telling.Former);
                break;
            case "satchel":
                _dialogue.Open(Telling.Satchel);
                break;
            case "travel":
                _dialogue.OpenMenu(TravelPage);
                break;
            case "unwritten":
                EnterPlace(LastChapters.Place);
                break;
            case not null when pad.StartsWith(SidePad):
            case "contact" or "find" or "council":
                _dialogue.Open(StoryPads().First(p => p.Name == pad).Talk);
                break;
            case "envoy":
                _dialogue.Open(Story.Flags.Contains(PrototypeStory.EnvoyAnswered) ? Telling.EnvoyWaits : Telling.Envoy);
                break;
            case "stranger":
                _dialogue.Open(Story.Flags.Contains(PrototypeStory.Met) ? Telling.Stranger : Telling.MeetingInTown);
                break;
            case "former":
                _notice = "Not while someone else travels with you.";
                break;
        }
    }

    /// <summary>Game time runs only while the game does, and tints the world.</summary>
    private void TickRealm(float delta)
    {
        _realm.Advance(delta);
        var light = _realm.IsNight ? new Color(0.55f, 0.58f, 0.8f) : Colors.White;
        light *= _realm.Weather switch
        {
            Weather.Rain => new Color(0.82f, 0.88f, 1f),
            Weather.Fog => new Color(0.92f, 0.92f, 0.9f),
            _ => Colors.White,
        };
        _sky.Color = light;
        if (_zone == Zone.Town && _courierShownInSquare != _realm.CourierInSquare)
            BuildPads();
    }

    private string Clock =>
        $"Day {_realm.Day + 1} {_realm.Hour:00}:{_realm.Minutes % 60:00} {_realm.Weather}";

    private (string, IReadOnlyList<(string, System.Action)>) BoardPage()
    {
        var holder = _realm.Holder is { } h ? $"the {Realm.Name(h)}" : "nobody yet";
        var lines = new List<string> { "FACTION BOARD", $"{Clock}", $"The crossing is held by {holder}." };
        var actions = new List<(string, System.Action)>();
        foreach (var faction in Realm.Factions)
        {
            var rank = _realm.Rank(faction.Id);
            lines.Add($"{faction.Name}: your standing {_realm.Reputation[faction.Id]}" +
                (rank > 0 ? $", member, rank {rank}" : "") + $". Their strength {_realm.Strength[faction.Id]}.");
            var id = faction.Id;
            if (_realm.Member is null)
                actions.Add(($"Join the {faction.Name} (for good)", () => _realm.Join(id)));
            if (_realm.Contract is null && !_realm.Awarded.Contains(Realm.ContractId(id)))
                actions.Add(($"Take the {faction.Name}'s contract: +{Realm.ContractReputation} with them, -{Realm.RivalPenalty} with the other",
                    () => _realm.Accept(id)));
            if (_realm.SkirmishOpen && _realm.Pledge is null)
                actions.Add(($"Fight for the {faction.Name} in today's skirmish", () => _realm.Back(id)));
        }

        if (_realm.Contract is { } client)
            lines.Add($"Open contract: win one fight in the wilderness for the {Realm.Name(client)}.");
        if (_realm.Pledge is { } side)
            lines.Add($"You are pledged to the {Realm.Name(side)}. Win a wilderness fight before midnight.");
        if (!_realm.SkirmishOpen)
            lines.Add("Today's skirmish is over.");
        return (string.Join('\n', lines), actions);
    }

    private (string, IReadOnlyList<(string, System.Action)>) GuildPage()
    {
        var text = $"GUILD HALL\nShards: {_realm.Shards}   (earned by wilderness wins and contracts)\n" +
            $"Smith: {(_realm.Smith ? "hired" : "none")}   Storeroom: {(_realm.Storage ? "built" : "not built")}   " +
            $"Bag space: {Loadout.Inventory.Capacity}\n{_boardNews}";
        var actions = new List<(string, System.Action)>();
        if (!_realm.Smith)
            actions.Add(($"Hire a smith ({Realm.SmithCost} shards, rank 2)", () => _boardNews = _realm.HireSmith() switch
            {
                RealmResult.Ok => "The smith moves in. They do not travel with you.",
                RealmResult.RankTooLow => "You need rank 2 in your faction.",
                _ => "Not enough shards.",
            }));
        else if (!_realm.Storage)
            actions.Add(($"Build a storeroom ({Realm.StorageCost} shards, +{Realm.StorageBonus} bag space)",
                () => _boardNews = _realm.BuildStorage(Loadout.Inventory) == RealmResult.Ok
                    ? "The storeroom is ready."
                    : "Not enough shards."));
        if (_realm.Storage && !_realm.HasPet)
            actions.Add(($"Adopt a lantern moth ({Realm.PetCost} shards): it mends you a little in fights",
                () => _boardNews = _realm.Adopt() == RealmResult.Ok ? "The moth settles by your shoulder." : "Not enough shards."));
        return (text, actions);
    }

    private (string, IReadOnlyList<(string, System.Action)>) FirePage() =>
        ($"CAMPFIRE\n{Clock}\nNothing ever needs waiting for, but you can.",
            new List<(string, System.Action)> { ("Rest for six hours", () => _realm.Pass(360)) });

    private (string, IReadOnlyList<(string, System.Action)>) CourierPage()
    {
        var hint = _realm.SkirmishOpen
            ? "Both sides meet at the crossing today. The board takes pledges."
            : "The crossing is quiet until tomorrow.";
        const string trail = "Three weathered stones, in order: the town corner, the trial floor, then by the wild gate.";
        return ($"COURIER\n{hint}\nWhen it rains, find me: things wash loose.\n{trail}\n{_boardNews}",
            new List<(string, System.Action)>());
    }

    /// <summary>T: a word with the partner, which only happens in town.</summary>
    private void TalkToPartner()
    {
        if (_zone == Zone.Town && HasPartner)
            _dialogue.Open(Telling.Partner);
        else if (HasPartner)
            _notice = "Talk when you are back in town.";
    }

    /// <summary>Carries out what a reply did to the party. Nobody is moved or healed by it.</summary>
    public void Apply(PartyChange change)
    {
        if (change is PartyChange.PlayMira or PartyChange.PlayCael)
        {
            ChooseHero(change == PartyChange.PlayCael);
            return;
        }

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
            _notice = $"{CompanionName} has left. Their gear is in your bag.";
        }
        else if (change is PartyChange.Reunite or PartyChange.Recruit && !HasPartner)
        {
            if (change == PartyChange.Reunite)
                Story.Reunited(companion);
            _party.Recruit(companion);
            Outfit(_partner, Companion);
            _partner.Position = _player.Position + new Vector2(-70, 0);
            _partner.ResetPhysicsInterpolation();
            _notice = change == PartyChange.Reunite ? "You travel together again." : $"{CompanionName} travels with you." + (_zone == Zone.Story ? " " + FindTamsin : "");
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
        if (FightOn)
        {
            _notice = "Not while something is after you.";
            return;
        }

        var moved = _pouch.Bank(Loadout, atOutpost: true);
        if (moved > 0)
            Reached(MainRoad.Banked);
        if (_pouch.IsEmpty)
            _spoils = _spoils.Replace("(unbanked)", "(banked)");
        _checkpoint = Checkpoint.Outpost;
        Outfit(_player, _hero);
        Outfit(_partner, Companion);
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
        save.CaptureRealm(_realm);
        try
        {
            _store.Save(save);
            HasSave = true;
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

        HasSave = true;
        (Loadout, _pouch) = save.Restore();
        Story = save.RestoreStory();
        _realm = save.RestoreRealm();
        _worldSeed = save.WorldSeed;
        _rewards = new Rewards(save.LootState);
        _rolls = new SeededRandom(save.RollState);
        _encounter = save.Encounter;
        _checkpoint = save.Checkpoint;
        _cleared.Clear();
        _cleared.UnionWith(save.ClearedCamps);
        FindRoad();
        _hero = save.Hero == Kit.Blade.Id.Value ? Kit.Blade : Kit.Lancer;
        _party = new PartyState(_hero.Id, Roster);
        if (save.HasPartner)
            _party.Recruit(Companion.Id);
        var notice = result.Status == LoadStatus.RecoveredBackup ? "The save was damaged; loaded the backup." : "";
        if (_checkpoint == Checkpoint.Outpost)
            EnterZone(Zone.Wilderness, Center(Wilderness.Outpost), notice);
        else
            EnterZone(Zone.Town, notice: notice);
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
        // A game that has not begun is not worth continuing.
        if (what == NotificationWMCloseRequest && HasSave)
            Save();
    }
}
