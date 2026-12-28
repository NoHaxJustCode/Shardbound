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
    }

    private void UpdateHud()
    {
        var active = ControllingPartner ? _partner : _player;
        var party = new List<HudFighter> { Card(_player, _hero) };
        if (HasPartner)
            party.Add(Card(_partner, Companion));

        var skill = Action(active, active.Kit.Skill, "ability_q", active.Kit.Shape == SkillShape.Line ? "Lance" : "Cleave");
        var (goal, done) = Goal();
        _hud.Show(new HudState(
            party,
            Enemy(),
            _zone switch
            {
                Zone.Story => "Trial arena",
                Zone.Town => "Town",
                Zone.Wilderness => "Wilderness",
                _ => "Warden's hall",
            },
            _zone == Zone.Wilderness ? $"{Clock}, camps {_cleared.Count}/{Wilderness.CampCount + 1}" : Clock,
            goal,
            done,
            Pointer(active),
            _pouch.Count,
            skill,
            Action(active, Player.Dodge, "dodge", "Dodge"),
            !HasPartner ? null : new HudAction("Tab", "Switch",
                _party.SwapRemaining > 0f ? HudReady.Cooling
                : (ControllingPartner ? _player : _partner).Vitals.IsDead ? HudReady.Unavailable : HudReady.Ready,
                _party.SwapRemaining, PartyState.SwapCooldown),
            new[] { "Q", "W", "E", "R" }.Where(k => !Settings.Keys.ContainsValue(k)).Take(3).ToList(),
            active.Vitals.IsDead ? "" : Prompt(NearestPad(active)),
            _notice,
            _savingOff,
            Settings.LargeText,
            FightOver));
    }

    private HudFighter Card(Player hero, Kit kit) => new(
        kit.Name, kit.Shape == SkillShape.Line, hero.Controlled,
        hero.Vitals.Health, hero.Vitals.MaxHealthNow, hero.Vitals.Resource, hero.Vitals.MaxResource, kit.StartsEmpty);

    private HudAction Action(Player hero, ActionDef action, string input, string name)
    {
        var state = CombatRules.CanUse(hero.Vitals.Actor, action) switch
        {
            ActionResult.Ok => HudReady.Ready,
            ActionResult.OnCooldown => HudReady.Cooling,
            ActionResult.NotEnoughResource => HudReady.NoResource,
            _ => HudReady.Unavailable,
        };
        return new HudAction(Settings.Keys[input], name, state, hero.Vitals.Actor.CooldownRemaining(action.Id), action.Cooldown);
    }

    /// <summary>Out in the wild an enemy is only named once it has noticed someone.</summary>
    private HudEnemy? Enemy()
    {
        if (_brute.ProcessMode == ProcessModeEnum.Disabled || BruteVitals.IsDead
            || (_zone == Zone.Wilderness && _brute.Phase == 0))
            return null;

        var name = _brute.IsBoss ? "The Warden" : _brute.Miniboss ? "Elder Guardian" : "Stone Guardian";
        return new HudEnemy(name, BruteVitals.Health, BruteVitals.MaxHealthNow, _brute.BossPhase);
    }

    private (string, bool) Goal() => _zone switch
    {
        Zone.Story when !BruteVitals.IsDead => ("Defeat the guardian", false),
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
        "witness" => "Talk to the witness",
        "record" => "Read the old record",
        "board" => "Read the faction board",
        "guild" => "Visit the guild hall",
        "fire" => "Sit by the campfire",
        "courier" => "Talk to the courier",
        "former" => "Talk to your former partner",
        _ => "Touch the weathered stone",
    };
}
