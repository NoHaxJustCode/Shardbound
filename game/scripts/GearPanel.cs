using System;
using System.Linq;
using System.Text;
using Godot;
using Shardbound.Core;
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
    private StableId? _runeId;
    private int? _discarding;
    private int _character;
    private bool _ward;
    private bool _spare;
    private bool _risking;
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
        _label = new Label { Position = new Vector2(40, 16) };
        _label.AddThemeFontSizeOverride("font_size", 16);
        AddChild(_label);
        Visible = false;
    }

    private static ContentRegistry Content => PrototypeContent.Registry;

    private Loadout Loadout => _boot.Loadout;

    private Kit Character => _boot.Members[_character % _boot.Members.Count];

    private ItemInstance? Selected =>
        Loadout.Inventory.Items.Count == 0 ? null : Loadout.Inventory.Items[_item % Loadout.Inventory.Items.Count];

    private const int ItemsShown = 5;

    private EnchantDef? Rune
    {
        get
        {
            var held = Loadout.Materials.Held.ToList();
            if (held.Count == 0)
                return null;

            // Stays on the rune the player picked, and moves on only when that one is used up.
            if (_runeId is not { } chosen || !held.Contains(chosen))
                _runeId = held[0];
            return Content.Enchant(_runeId.Value);
        }
    }

    private void NextRune()
    {
        var held = Loadout.Materials.Held.ToList();
        if (held.Count > 0)
            _runeId = held[(held.IndexOf(Rune!.Id) + 1) % held.Count];
    }

    public override void _Input(InputEvent @event)
    {
        if (@event is not InputEventKey { Pressed: true, Echo: false } key)
            return;

        if (!Visible)
        {
            if (key.Keycode != Key.I || GetTree().Paused)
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
        // A discard is confirmed only by pressing X twice in a row.
        if (key != Key.X)
            _discarding = null;
        // Risking gear is confirmed the same way with F.
        if (key != Key.F)
            _risking = false;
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
                NextRune();
                _spare = false;
                break;
            case Key.P:
                _ward = !_ward && Loadout.Materials.Wards > 0;
                _message = _ward || Loadout.Materials.Wards > 0 ? "" : "You have no protection rune.";
                break;
            case Key.B:
                _spare = !_spare && Rune is { } picked && Loadout.Materials.Runes(picked.Id) > 1;
                _message = _spare || Rune is { } r && Loadout.Materials.Runes(r.Id) > 1 ? "" : "You need a second copy of this rune.";
                break;
            case Key.E or Key.V or Key.X or Key.F or Key.Key1 or Key.Key2 or Key.Key0:
                if (!_boot.CanChangeBuild)
                    _message = "Change your build in town, or at the trial arena between fights.";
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
            case Key.V when Selected is { } item:
                _message = _boot.Reforge(item.Id);
                _changed |= item.Upgraded;
                break;
            case Key.X when Selected is { } item:
                Discard(item);
                break;
            case Key.F when Selected is { } item && Rune is { } rune:
                var odds = Inscribing.Odds(Content, item, rune.Id, _ward, _spare);
                if (!_risking && odds.GearLoss > 0 && Inscribing.Refusal(
                    Content, Loadout.Inventory, Loadout.Materials, item.Id, rune.Id, _ward, _spare) is null)
                {
                    _risking = true;
                    _message = $"{odds.GearLoss * 100:0.#}% chance to destroy {item.Def.Name}. Press F again to risk it.";
                    break;
                }

                _risking = false;
                var result = Inscribing.Apply(
                    Content, Loadout.Inventory, Loadout.Materials, item.Id, rune.Id, _ward, _boot.Roll(), _spare);
                _message = result switch
                {
                    InscribeResult.Success => $"{rune.Name} is now on {item.Def.Name}.",
                    InscribeResult.Failed => $"Failed. {(_spare ? "Both runes are" : "The rune is")} gone; {item.Def.Name} is unharmed.",
                    InscribeResult.Protected => $"Failed. The protection rune saved {item.Def.Name} and is used up.",
                    InscribeResult.Destroyed => $"Failed. {item.Def.Name} is destroyed.",
                    InscribeResult.NoSpare => "You need a second copy of this rune.",
                    InscribeResult.NoCapacity => $"{item.Def.Name} has no room for it.",
                    InscribeResult.AlreadyInscribed => $"{item.Def.Name} already has it.",
                    InscribeResult.NoWard => "You have no protection rune. Press P to go without.",
                    _ => "Nothing happened.",
                };
                _changed |= result is InscribeResult.Success or InscribeResult.Destroyed;
                _ward &= Loadout.Materials.Wards > 0;
                _spare &= Loadout.Materials.Runes(rune.Id) > 1;
                _item = Math.Max(0, Math.Min(_item, Loadout.Inventory.Items.Count - 1));
                _boot.Save();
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
                var before = Loadout.Journey.PointsLeft(Character.Id);
                Loadout.Journey.Refund(Character.Id);
                _message = $"{Character.Name}'s points are back.";
                _changed |= Loadout.Journey.PointsLeft(Character.Id) != before;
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

    private void Discard(ItemInstance item)
    {
        if (Loadout.Inventory.Owner(item.Id) is not null)
        {
            _message = "Remove it first, then discard.";
        }
        else if (_discarding != item.Id)
        {
            _discarding = item.Id;
            _message = $"Press X again to throw away {item.Def.Name} for good.";
        }
        else
        {
            Loadout.Inventory.Discard(item.Id);
            _boot.Save();
            _discarding = null;
            _item = Math.Max(0, Math.Min(_item, Loadout.Inventory.Items.Count - 1));
            _message = $"{item.Def.Name} is gone.";
        }
    }

    private void Close()
    {
        Visible = false;
        GetTree().Paused = false;
        // A new build takes effect with a fresh fight. After a fight, Enter does that.
        if (_changed && !_boot.FightOver)
            _boot.ApplyBuild();
        if (_changed)
            _boot.Save();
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
        if (Rune is { } rune)
        {
            text.AppendLine($"Rune   (R switches): {rune.Name} ({rune.Rarity}) x{Loadout.Materials.Runes(rune.Id)}" +
                $"   room needed {rune.Cost}");
            text.AppendLine($"  {rune.Describe()}");
            var odds = Selected is { } target
                ? Inscribing.Odds(Content, target, rune.Id, _ward, _spare)
                : new InscribeOdds(rune.Chance, 0);
            var runes = _spare ? "both copies of the rune" : "the rune";
            text.AppendLine($"  Chance {odds.Success * 100:0.#}%.  Gear destroyed {odds.GearLoss * 100:0.#}%.  " +
                $"Protection rune (P): {(_ward ? "ON" : "off")}, you have {Loadout.Materials.Wards}.  " +
                $"Feed a spare copy (B): {(_spare ? "ON" : "off")}.");
            text.AppendLine(_ward
                ? $"  If it fails you lose {runes} and the protection rune, and your gear is safe."
                : $"  If it fails you lose {runes} and may lose the gear.");
            text.AppendLine("  F inscribes the picked item.");
        }
        else
        {
            text.AppendLine("No runes yet.");
        }

        text.AppendLine(_message);
        var selected = inventory.Items.Count == 0 ? 0 : _item % inventory.Items.Count;
        text.AppendLine();
        text.AppendLine($"Items {(inventory.Items.Count == 0 ? 0 : selected + 1)}/{inventory.Items.Count}   (Up/Down picks, E equips or removes, V reforges, X discards)");
        if (inventory.Items.Count == 0)
            text.AppendLine("  Nothing yet. Win a fight.");
        var first = Math.Clamp(selected - ItemsShown / 2, 0, Math.Max(0, inventory.Items.Count - ItemsShown));
        foreach (var item in inventory.Items.Skip(first).Take(ItemsShown))
        {
            var owner = inventory.Owner(item.Id) is { } place
                ? $"  [{_boot.Members.FirstOrDefault(k => k.Id == place.Character)?.Name ?? "former partner"}]"
                : "";
            var bonus = (item.Health > 0 ? $" +{item.Health:0} health" : "")
                + (item.Damage > 0 ? $" +{item.Damage:0} damage" : "")
                + (item.Upgraded ? " reforged" : "");
            var marks = string.Join(", ", item.Inscriptions.Select(id => Content.Enchant(id).Name));
            text.AppendLine($"{(item == Selected ? "> " : "  ")}{item.Def.Name} ({item.Def.Rarity}){bonus}" +
                $"  room {Inscribing.FreeCapacity(Content, item)}/{item.Def.Capacity} {marks}{owner}");
        }

        // Windows line endings would draw every line double-spaced.
        _label.Text = text.ToString().Replace("\r\n", "\n");
    }
}
