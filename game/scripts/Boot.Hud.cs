using System.Collections.Generic;
using System.Linq;
using Godot;
using Shardbound.Core.Combat;
using Shardbound.Core.Party;
using Shardbound.Core.World;

namespace Shardbound.Game;

/// <summary>Tells the HUD what is going on. It only reads the game.</summary>
public partial class Boot
{
    private readonly Hud _hud = new();

    // Read by the engine smoke tests.
    public string HudText => _hud.Words;
    public string HudClipped => _hud.Clipped;
    public string GearClipped => _gear.Clipped;
    public string SettingsClipped => _settingsPanel.Clipped;

    private void SetUpHud()
    {
        var layer = GetNode<CanvasLayer>("Hud");
        layer.AddChild(_hud);
        layer.MoveChild(_hud, 0);
        _outcome.AddThemeStyleboxOverride("normal", new StyleBoxEmpty());
        var glass = new GlassPane();
        _outcome.AddChild(glass);
        void Fit() => glass.Set(new Rect2(Vector2.Zero, _outcome.Size), 34f, Ui.Clear);
        _outcome.Resized += Fit;
        Fit();
        _outcome.AddThemeFontOverride("font", Ui.Title);
        _outcome.AddThemeColorOverride("font_color", Ui.Ivory);
        _outcome.AutowrapMode = TextServer.AutowrapMode.WordSmart;
        _outcome.VerticalAlignment = VerticalAlignment.Center;
    }

    /// <summary>The screens are see-through, so the interface steps aside rather than showing through them.</summary>
    private void HideHudBehindScreens()
    {
        var layer = GetNode<CanvasLayer>("Hud");
        var screens = GetChildren().OfType<CanvasLayer>().Where(l => l is GearPanel or SettingsPanel or DialoguePanel or TitlePanel).ToList();
        foreach (var screen in screens)
            screen.VisibilityChanged += () => layer.Visible = !screens.Any(s => s.Visible);
        _settingsPanel.VisibilityChanged += () => _title.WordsVisible = !_settingsPanel.Visible;
    }

    private void UpdateHud()
    {
        var active = ControllingPartner ? _partner : _player;
        var party = new List<HudFighter> { Card(_player, _hero) };
        if (HasPartner)
            party.Add(Card(_partner, Companion));

        var actions = active.Slots.Select(Action).ToList();
        var (goal, done) = Goal();
        _hud.Show(new HudState(
            party,
            Enemy(),
            _zone switch
            {
                Zone.Story => "Trial arena",
                Zone.Town => "Town",
                Zone.Wilderness => "Wilderness",
                Zone.Place => _place.Name,
                _ => "Warden's hall",
            },
            _zone == Zone.Wilderness ? $"{Clock}, camps {_cleared.Count}/{Wilderness.CampCount + 1}" : Clock,
            goal,
            done,
            Pointer(active),
            _pouch.Count,
            actions.Take(actions.Count - 1).ToList(),
            actions[^1],
            !HasPartner ? null : new HudAction("Tab", "Switch",
                _party.SwapRemaining > 0f ? HudReady.Cooling
                : (ControllingPartner ? _player : _partner).Vitals.IsDead ? HudReady.Unavailable : HudReady.Ready,
                _party.SwapRemaining, PartyState.SwapCooldown),
            active.Vitals.IsDead ? "" : Prompt(NearestPad(active)),
            _notice,
            _savingOff,
            Settings.LargeText,
            FightOver));
    }

    private HudFighter Card(Player hero, Kit kit) => new(
        kit.Name, kit.Shape == SkillShape.Line, hero.Controlled,
        hero.Vitals.Health, hero.Vitals.MaxHealthNow, hero.Vitals.Resource, hero.Vitals.MaxResource, kit.StartsEmpty,
        hero.Vitals.Shield);

    private static HudAction Action(AbilitySlot slot) => new(slot.Key, slot.Name, slot.State switch
    {
        ActionResult.Ok => HudReady.Ready,
        ActionResult.OnCooldown => HudReady.Cooling,
        ActionResult.NotEnoughResource => HudReady.NoResource,
        _ => HudReady.Unavailable,
    }, slot.CooldownLeft, slot.Cooldown);

    /// <summary>Out in the wild an enemy is only named once it has noticed someone.</summary>
    private HudEnemy? Enemy()
    {
        if (_brute.ProcessMode == ProcessModeEnum.Disabled || AllDown || (_zone == Zone.Wilderness && !FightOn))
            return null;

        var pack = _pack.Select(add => add.GetNode<Vitals>("Vitals")).Where(vitals => !vitals.IsDead).ToList();
        if (BruteVitals.IsDead)
            return new HudEnemy($"Shardlings left: {pack.Count}", pack.Sum(v => v.Health), pack.Sum(v => v.MaxHealthNow), 0);

        var name = _zone == Zone.Place ? PlaceFoe.Name : _brute.IsBoss ? "The Warden" : _brute.Miniboss ? "Elder Guardian" : "Stone Guardian";
        if (pack.Count > 0)
            name += $" + {pack.Count}";
        return new HudEnemy(name, BruteVitals.Health, BruteVitals.MaxHealthNow, _brute.BossPhase);
    }

    private (string, bool) Goal() => _zone switch
    {
        Zone.Story when !BruteVitals.IsDead => ("Defeat the guardian", false),
        Zone.Place when !Quiet => ($"Defeat the {PlaceFoe.Name}", false),
        Zone.Boss => ("Defeat the Warden", BruteVitals.IsDead),
        _ => (Objective, false),
    };

    private string? NearestPad(Player hero) => _pads
        .Where(p => p.Value.DistanceTo(hero.GlobalPosition) <= PadReach)
        .OrderBy(p => p.Value.DistanceTo(hero.GlobalPosition)).FirstOrDefault().Key;

    private static string Prompt(string? pad) => pad switch
    {
        null => "",
        "town" or "gate" or "leave" => "Go to town",
        "story" => "Enter the trial arena",
        "wilderness" => "Set out into the wilderness",
        "outpost" => "Bank finds and rest",
        "door" => "Face the Warden",
        "witness" => "Talk to Tamsin",
        "record" => "Read the old ledger",
        "board" => "Read the faction board",
        "guild" => "Visit the guild hall",
        "fire" => "Sit by the campfire",
        "courier" => "Talk to the courier",
        "stranger" => "Talk to the stranger",
        "former" => "Talk to your former partner",
        "satchel" => "Look at the satchel",
        "envoy" => "Talk to the envoy",
        _ when pad.StartsWith(FindPad) => "Take it",
        _ when pad.StartsWith(SidePad) => "Look closer",
        "travel" => "Use the travel gate",
        "unwritten" => "Go past the Warden's hall",
        "council" => "Talk to the five factions",
        "contact" => "Talk",
        "find" => "Look closer",
        _ => "Touch the weathered stone",
    };
}
