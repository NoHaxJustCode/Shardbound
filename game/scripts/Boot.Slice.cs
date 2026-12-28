using System.Collections.Generic;
using Godot;
using Shardbound.Core;
using Shardbound.Core.Content;
using Shardbound.Core.Items;
using Shardbound.Core.Story;
using Shardbound.Core.World;

namespace Shardbound.Game;

/// <summary>The boss, the hidden trail, the pet, reforging and settings.</summary>
public partial class Boot
{
    private const string BossDefeated = "boss.defeated";
    private const int BossXp = 300;

    private static readonly Vector2 BossStart = new(960, 300);
    private static readonly Vector2 BossSpawn = new(960, 950);

    private readonly Pet _pet = new();
    private Polygon2D _petBody = null!;
    private Line2D _petPointer = null!;
    private SettingsPanel _settingsPanel = null!;
    private string? _settingsPath;

    public Settings Settings { get; private set; } = new();

    // Read by the engine smoke tests.
    public string SettingsText => _settingsPanel.Text;
    public int PetHeals => _pet.Used;
    public int Shards => _realm.Shards;
    public int TrailProgress => SecretTrail.Progress(Story);

    private void SetUpSlice()
    {
        _settingsPanel = new SettingsPanel(this);
        AddChild(_settingsPanel);
        _petBody = new Polygon2D
        {
            Color = new Color(0.95f, 0.9f, 0.6f),
            Polygon = new Vector2[] { new(-9, -4), new(0, 0), new(9, -4), new(3, 6), new(-3, 6) },
            Visible = false,
        };
        _petBody.ZIndex = 4000;
        AddChild(_petBody);
        _petPointer = new Line2D { Width = 3f, DefaultColor = new Color(0.95f, 0.9f, 0.6f, 0.7f) };
        _petBody.AddChild(_petPointer);
        // Only the plain shape is hidden; the picture and the trail pointer are children and stay.
        if (Art.Add(_petBody, "moth", new Vector2(24, 20)) is not null)
            _petBody.SelfModulate = Colors.Transparent;
        ApplySettings();
    }

    /// <summary>Preferences live beside the save, not in it.</summary>
    public void EnableSettings(string path)
    {
        _settingsPath = path;
        if (System.IO.File.Exists(path))
        {
            try
            {
                Settings = Settings.Read(System.IO.File.ReadAllText(path));
            }
            catch (System.Exception error) when (error is System.IO.IOException or System.UnauthorizedAccessException)
            {
                GD.PushWarning("Could not read settings: " + error.Message);
                _settingsPath = null;
            }
        }

        ApplySettings();
    }

    public void ApplySettings()
    {
        foreach (var (action, name) in Settings.Keys)
        {
            if (!InputMap.HasAction(action))
                InputMap.AddAction(action);
            InputMap.ActionEraseEvents(action);
            InputMap.ActionAddEvent(action, new InputEventKey { PhysicalKeycode = OS.FindKeycodeFromString(name) });
        }

        foreach (var label in new[] { _status, _outcome, GetNode<Label>("Hud/Help") })
            label.AddThemeFontSizeOverride("font_size", Settings.LargeText ? 22 : 16);
        _brute.StrongWarnings = Settings.StrongTelegraphs;
        GetNode<Label>("Hud/Help").Text = $"Right-click move or attack, {Settings.Keys["stop"]} stop, " +
            $"{Settings.Keys["ability_q"]} skill, {Settings.Keys["dodge"]} dodge, F use, T talk, J journal, I gear, Esc settings\n" +
            "Test keys: F1 hero, F2 partner, F3 miniboss, Tab swap";

        if (_settingsPath is null)
            return;

        try
        {
            System.IO.File.WriteAllText(_settingsPath, Settings.Write());
        }
        catch (System.Exception error) when (error is System.IO.IOException or System.UnauthorizedAccessException)
        {
            GD.PushWarning("Could not save settings: " + error.Message);
        }
    }

    private Vector2? StonePosition(int stone) => (stone, _zone) switch
    {
        (0, Zone.Town) => new Vector2(1600, 200),
        (1, Zone.Story) => new Vector2(1750, 150),
        (2, Zone.Wilderness) => Center(Wilderness.Gate) + new Vector2(0, -120),
        _ => null,
    };

    private void AddSlicePads()
    {
        for (var stone = 0; stone < SecretTrail.Stones; stone++)
        {
            if (StonePosition(stone) is { } at)
                AddPad($"stone{stone}", at, "Weathered stone (F)");
        }

        if (_zone == Zone.Town)
            AddPad("door", new Vector2(320, 200), "Sealed door: the Warden (F)");
        else if (_zone == Zone.Boss)
            AddPad("leave", new Vector2(120, 1080), "To town (F)");
    }

    private void TouchStone(int stone)
    {
        if (!Story.Flags.Contains(SecretTrail.Claimed))
        {
            var before = SecretTrail.Progress(Story);
            var progress = SecretTrail.Touch(Story, stone);
            _notice = progress == 0 && before > 0 ? "The marks fade. Start again from the first stone."
                : progress > before ? $"The stone warms under your hand. ({progress}/{SecretTrail.Stones})"
                : "The stone is cold.";
        }

        if (SecretTrail.Complete(Story) && !Story.Flags.Contains(SecretTrail.Claimed))
        {
            // A full bag leaves the reward waiting; nothing is marked as claimed until it is owned.
            if (Loadout.Inventory.Add(StableId.Parse("item.artifact.hollow_bell")) is null)
            {
                _notice = "Something waits here, but your bag is full.";
            }
            else
            {
                Story.Flags.Add(SecretTrail.Claimed);
                Loadout.Materials.AddRune(StableId.Parse("enchant.spellweaver"));
                _notice = "You found the Hollow Bell and a Spellweaver rune." +
                    (Story.Knowledge.Knows(StoryState.Player, PrototypeStory.Record)
                        ? " Its inscription matches the dated record. (placeholder lore)"
                        : "");
            }
        }

        Save();
    }

    /// <summary>The boss pays once per game, straight into the bag.</summary>
    private void BossReward()
    {
        if (Story.Flags.Contains(BossDefeated))
        {
            _spoils = "The Warden has nothing more to give.";
            return;
        }

        var parts = new List<string>();
        if (!Story.Flags.Contains(MainRoad.WardenBeaten))
        {
            Loadout.Journey.Earn(BossXp);
            Loadout.Materials.AddWard();
            Story.Flags.Add(MainRoad.WardenBeaten);
            parts.AddRange(new[] { $"+{BossXp} XP", "a protection rune" });
        }
        if (Loadout.Inventory.Add(StableId.Parse("item.weapon.wardens_key")) is null)
        {
            // Left unmarked so that it can be claimed with room to spare; experience is not paid twice.
            _spoils = "Your bag is full. The Warden's Key stays behind; make room and return.";
        }
        else
        {
            parts.Add("the Warden's Key");
            Story.Flags.Add(BossDefeated);
            _spoils = string.Join(", ", parts);
        }

        GD.Print($"boss reward: {_spoils}");
        Save();
    }

    public string Reforge(int itemId)
    {
        var name = Loadout.Inventory.Find(itemId)?.Def.Name;
        var result = Crafting.Reforge(Loadout.Inventory, _realm, itemId);
        if (result == CraftResult.Ok)
            Save();
        return result switch
        {
            CraftResult.Ok => $"The smith reforged {name}.",
            CraftResult.NoSmith => "Hire a smith at the guild hall first.",
            CraftResult.AlreadyUpgraded => "It has already been reforged.",
            CraftResult.NotEnoughShards => $"Reforging costs {Crafting.Cost} shards.",
            _ => "Nothing happened.",
        };
    }

    private void TickSlice(float delta)
    {
        var hero = ControllingPartner ? _partner : _player;
        _petBody.Visible = _realm.HasPet;
        if (!_realm.HasPet)
            return;

        var wanted = hero.GlobalPosition + new Vector2(30, -34);
        _petBody.Position = _petBody.Position.Lerp(wanted, Mathf.Min(1f, delta * 6f));
        if (_brute.ProcessMode != ProcessModeEnum.Disabled && _brute.Phase != 0 && !BruteVitals.IsDead)
            _pet.Advance(delta, hero.Vitals.Actor);

        // While a trail is under way, the moth leans towards the next stone in this place.
        var progress = SecretTrail.Progress(Story);
        var next = progress is > 0 and < SecretTrail.Stones ? StonePosition(progress) : null;
        _petPointer.Points = next is { } target
            ? new[] { Vector2.Zero, (target - _petBody.Position).LimitLength(60f) }
            : System.Array.Empty<Vector2>();
    }
}
