using System;
using System.Linq;
using System.Text;
using Godot;
using Shardbound.Core.Content;
using Shardbound.Core.Items;
using Shardbound.Core.Party;
using Shardbound.Core.Progression;

namespace Shardbound.Game;

/// <summary>
/// A plain keyboard-driven gear screen. The fight is paused while it is open. Gear, skills and inscriptions
/// can only change between fights, so it can never be used to heal.
/// </summary>
public partial class GearPanel : CanvasLayer
{
    private readonly Boot _boot;
    private Label _label = null!;
    private int _item;
    private int _rune;
    private int _character;
    private bool _ward;
    private bool _changed;
    private string _message = "";

    public GearPanel(Boot boot)
    {
        _boot = boot;
        ProcessMode = ProcessModeEnum.Always;
        Layer = 10;
    }

    // Read by the engine smoke tests.
    public string Text => _label.Text;

    public override void _Ready()
    {
        var back = new ColorRect { Color = new Color(0.05f, 0.06f, 0.09f, 0.95f) };
        back.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        AddChild(back);
        _label = new Label { Position = new Vector2(40, 30) };
        _label.AddThemeFontSizeOverride("font_size", 18);
        AddChild(_label);
        Visible = false;
    }

    private static ContentRegistry Content => PrototypeContent.Registry;

    private Loadout Loadout => _boot.Loadout;

    private Kit Character => _boot.Members[_character % _boot.Members.Count];

    private ItemInstance? Selected =>
        Loadout.Inventory.Items.Count == 0 ? null : Loadout.Inventory.Items[_item % Loadout.Inventory.Items.Count];

    private EnchantDef? Rune
    {
        get
        {
            var held = Loadout.Materials.Held.ToList();
            return held.Count == 0 ? null : Content.Enchant(held[_rune % held.Count]);
        }
    }

    public override void _Input(InputEvent @event)
    {
        if (@event is not InputEventKey { Pressed: true, Echo: false } key)
            return;

        if (!Visible)
        {
            if (key.Keycode != Key.I)
                return;

            _message = "";
            _changed = false;
            Visible = true;
            GetTree().Paused = true;
        }
        else
        {
            Handle(key.Keycode);
        }

        if (Visible)
            Redraw();
        GetViewport().SetInputAsHandled();
    }

    private void Handle(Key key)
    {
        var count = Math.Max(1, Loadout.Inventory.Items.Count);
        switch (key)
        {
            case Key.I or Key.Escape:
                Close();
                break;
            case Key.Up:
                _item = (_item % count + count - 1) % count;
                break;
            case Key.Down:
                _item = (_item + 1) % count;
                break;
            case Key.C:
                _character++;
                break;
            case Key.R:
                _rune++;
                break;
            case Key.P:
                _ward = !_ward;
                break;
            case Key.E or Key.F or Key.Key1 or Key.Key2 or Key.Key0:
                if (!_boot.CanChangeBuild)
                    _message = "Finish or restart the fight before changing your build.";
                else
                    Change(key);
                break;
        }
    }

    private void Change(Key key)
    {
        switch (key)
        {
            case Key.E when Selected is { } item:
                ToggleEquip(item);
                break;
            case Key.F when Selected is { } item && Rune is { } rune:
                var result = Inscribing.Apply(
                    Content, Loadout.Inventory, Loadout.Materials, item.Id, rune.Id, _ward, _boot.Roll());
                _message = result switch
                {
                    InscribeResult.Success => $"{rune.Name} is now on {item.Def.Name}.",
                    InscribeResult.Failed => $"Failed. The {rune.Name} rune is gone; {item.Def.Name} is unharmed.",
                    InscribeResult.Protected => "Failed, but the ward saved the rune. The ward is gone.",
                    InscribeResult.NoCapacity => $"{item.Def.Name} has no room for it.",
                    InscribeResult.AlreadyInscribed => $"{item.Def.Name} already has it.",
                    InscribeResult.NoWard => "You have no ward. Press P to go without.",
                    _ => "Nothing happened.",
                };
                _changed |= result == InscribeResult.Success;
                break;
            case Key.F:
                _message = "You need an item and a rune.";
                break;
            case Key.Key1 or Key.Key2:
                var node = key == Key.Key1 ? SkillNode.Vigor : SkillNode.Edge;
                var spent = Loadout.Journey.Spend(Character.Id, node);
                _message = spent ? $"{Character.Name} improved {node}." : "No point to spend, or that skill is full.";
                _changed |= spent;
                break;
            case Key.Key0:
                Loadout.Journey.Refund(Character.Id);
                _message = $"{Character.Name}'s points are back.";
                _changed = true;
                break;
        }
    }

    private void ToggleEquip(ItemInstance item)
    {
        var inventory = Loadout.Inventory;
        GearResult result;
        if (inventory.Owner(item.Id)?.Character == Character.Id)
        {
            result = inventory.Unequip(item.Id);
        }
        else
        {
            var slot = Enum.GetValues<GearSlot>().Where(s => Inventory.Fits(item.Def.Kind, s))
                .OrderBy(s => inventory.At(Character.Id, s) is null ? 0 : 1).First();
            result = inventory.Equip(item.Id, Character.Id, slot);
        }

        _message = result == GearResult.Ok ? "" : result == GearResult.BagFull ? "The bag is full." : "Not possible.";
        _changed |= result == GearResult.Ok;
    }

    private void Close()
    {
        Visible = false;
        GetTree().Paused = false;
        // A new build takes effect with a fresh fight. After a fight, Enter does that.
        if (_changed && !_boot.FightOver)
            _boot.Restart();
    }

    private void Redraw()
    {
        var journey = Loadout.Journey;
        var inventory = Loadout.Inventory;
        var built = Loadout.Build(Character);
        var text = new StringBuilder();
        text.AppendLine("GEAR   (I or Esc closes)");
        text.AppendLine($"Level {journey.Level}   XP {journey.Xp}   Bag {inventory.BagCount}/{inventory.Capacity}");
        text.AppendLine();
        text.AppendLine($"{Character.Name}   (C switches)   health {built.MaxHealth:0}   " +
            $"attack {built.Basic.Damage:0}   {(built.Shape == SkillShape.Line ? "lance" : "cleave")} {built.Skill.Damage:0}");
        text.AppendLine($"Skill points {journey.PointsLeft(Character.Id)}:  " +
            $"1 Vigor {journey.Rank(Character.Id, SkillNode.Vigor)}/{Journey.MaxRank}   " +
            $"2 Edge {journey.Rank(Character.Id, SkillNode.Edge)}/{Journey.MaxRank}   0 refund");
        foreach (var slot in Enum.GetValues<GearSlot>())
            text.AppendLine($"  {slot}: {inventory.At(Character.Id, slot)?.Def.Name ?? "-"}");

        text.AppendLine();
        text.AppendLine("Items   (Up/Down picks, E equips or removes)");
        if (inventory.Items.Count == 0)
            text.AppendLine("  Nothing yet. Win a fight.");
        foreach (var item in inventory.Items)
        {
            var owner = inventory.Owner(item.Id) is { } place
                ? $"  [{_boot.Members.First(k => k.Id == place.Character).Name}]"
                : "";
            var bonus = (item.Def.Health > 0 ? $" +{item.Def.Health:0} health" : "")
                + (item.Def.Damage > 0 ? $" +{item.Def.Damage:0} damage" : "");
            var marks = string.Join(", ", item.Inscriptions.Select(id => Content.Enchant(id).Name));
            text.AppendLine($"{(item == Selected ? "> " : "  ")}{item.Def.Name} ({item.Def.Rarity}){bonus}" +
                $"  room {Inscribing.FreeCapacity(Content, item)}/{item.Def.Capacity} {marks}{owner}");
        }

        text.AppendLine();
        if (Rune is { } rune)
        {
            text.AppendLine($"Rune   (R switches): {rune.Name} ({rune.Rarity}) x{Loadout.Materials.Runes(rune.Id)}" +
                $"   room needed {rune.Cost}");
            text.AppendLine($"  {Describe(rune)}");
            text.AppendLine($"  Chance {rune.Chance:P0}.  Ward (P): {(_ward ? "ON" : "off")}, you have {Loadout.Materials.Wards}.");
            text.AppendLine(_ward
                ? "  If it fails you lose the ward and keep the rune."
                : "  If it fails you lose the rune. Your gear is never lost.");
            text.AppendLine("  F inscribes the picked item.");
        }
        else
        {
            text.AppendLine("No runes yet.");
        }

        text.AppendLine();
        text.Append(_message);
        _label.Text = text.ToString();
    }

    private static string Describe(EnchantDef enchant) => enchant.Effect switch
    {
        EffectKind.BonusDamage => $"Every {enchant.Every} basic hits, {enchant.Value:0} extra damage.",
        EffectKind.AlternatingDamage => $"A skill after a basic hit deals {enchant.Value:0} extra damage.",
        EffectKind.Resource => $"A skill hit returns {enchant.Value:0} mana or echo.",
        EffectKind.Heal => $"A kill heals {enchant.Value:0}.",
        EffectKind.CooldownRefund => $"Dodging shortens your skill cooldown by {enchant.Value:0} s.",
        _ => "",
    };
}
