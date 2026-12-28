using System;
using System.Linq;
using Godot;
using Shardbound.Core;
using Shardbound.Core.Content;
using Shardbound.Core.Items;
using Shardbound.Core.Party;
using Shardbound.Core.Progression;

namespace Shardbound.Game;

/// <summary>
/// The gear screen: character, items and inscribing, by keyboard or mouse. The fight is paused while it is open. Gear, skills and inscriptions
/// can only change between fights, so it can never be used to heal.
/// </summary>
public partial class GearPanel : CanvasLayer
{
    private readonly Boot _boot;
    private readonly UiPage _page = new();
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
    public string Text => _page.Words;
    public string Clipped => _page.Clipped;

    public override void _Ready()
    {
        var back = new ColorRect { Color = new Color(Ui.Deep, 0.97f) };
        back.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        AddChild(back);
        AddChild(_page);
        _page.Resized += () =>
        {
            if (Visible)
                Redraw();
        };
        Visible = false;
    }

    private static ContentRegistry Content => PrototypeContent.Registry;

    private Loadout Loadout => _boot.Loadout;

    private Kit Character => _boot.Members[_character % _boot.Members.Count];

    private ItemInstance? Selected =>
        Loadout.Inventory.Items.Count == 0 ? null : Loadout.Inventory.Items[_item % Loadout.Inventory.Items.Count];

    private const int ItemsShown = 9;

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
        if (Visible && @event is InputEventMouseButton { Pressed: true, ButtonIndex: MouseButton.Left } click)
        {
            _page.Press(click.Position);
            GetViewport().SetInputAsHandled();
            return;
        }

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
            result = inventory.Equip(item.Id, Character.Id, TargetSlot(item));
        }

        _message = result == GearResult.Ok ? "" : result == GearResult.BagFull ? "The bag is full." : "Not possible.";
        _changed |= result == GearResult.Ok;
    }

    /// <summary>The slot an item would go in: an empty one if there is a choice.</summary>
    private GearSlot TargetSlot(ItemInstance item) =>
        Enum.GetValues<GearSlot>().Where(s => Inventory.Fits(item.Def.Kind, s))
            .OrderBy(s => Loadout.Inventory.At(Character.Id, s) is null ? 0 : 1).First();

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

    private void Press(Key key)
    {
        Handle(key);
        if (Visible)
            Redraw();
    }

    private void Select(int index)
    {
        _item = index;
        _discarding = null;
        _risking = false;
        _message = "";
        Redraw();
    }

    // Laid out for a 1280 by 720 window; the engine scales it to the real one.
    private void Redraw()
    {
        _page.Begin();
        _page.Place((_page.GetViewportRect().Size - new Vector2(1280, 720)) / 2);
        var extra = _boot.Settings.LargeText ? 2 : 0;
        var journey = Loadout.Journey;

        _page.Diamond(new Vector2(46, 42), 8, Ui.Jade);
        _page.Text(Ui.Title, "Gear", new Vector2(64, 20), 32, Ui.Ivory);
        _page.Text(Ui.Body, $"Level {journey.Level}   XP {journey.Xp}   Bag {Loadout.Inventory.BagCount}/{Loadout.Inventory.Capacity}",
            new Vector2(150, 32), 17 + extra, Ui.Muted);
        _page.Button(new Rect2(1126, 26, 114, 34), "I", () => Press(Key.I), "Close", 17);
        _page.Rule(new Vector2(40, 70), new Vector2(1240, 70), new Color(Ui.Brass, 0.6f));

        DrawCharacter(extra);
        DrawItems(extra);
        DrawSelected(extra);
        DrawInscribing(extra);

        if (_message.Length > 0)
        {
            _page.Frame(new Rect2(40, 662, 1200, 40), Ui.Slate, Ui.Jade, 8, 1);
            _page.Text(Ui.Bold, _message, new Vector2(56, 670), 17 + extra, _risking || _discarding is not null ? Ui.Amber : Ui.Ivory, 1168);
        }
    }

    private void DrawCharacter(int extra)
    {
        var journey = Loadout.Journey;
        var built = Loadout.Build(Character);
        var lance = built.Shape == SkillShape.Line;
        _page.Frame(new Rect2(40, 84, 344, 566), Ui.Slate, new Color(Ui.Brass, 0.7f), 14);
        _page.Frame(new Rect2(56, 100, 60, 60), Ui.Deep, Ui.Brass, 18);
        _page.Symbol(lance ? Icon.Lance : Icon.Blade, new Vector2(86, 130), 36, lance ? Ui.Jade : Ui.Amber);
        _page.Text(Ui.Title, Character.Name, new Vector2(130, 100), 26, Ui.Ivory, 140);
        if (_boot.Members.Count > 1)
            _page.Button(new Rect2(268, 100, 102, 32), "C", () => Press(Key.C), "Other", 15 + extra);
        _page.Text(Ui.Body, _boot.CanChangeBuild ? "Ready to change" : "Locked during a fight", new Vector2(130, 136), 15 + extra,
            _boot.CanChangeBuild ? Ui.Jade : Ui.Amber, 240);

        var stats = new[] { $"Health {built.MaxHealth:0}", $"Attack {built.Basic.Damage:0}", $"{(lance ? "Lance" : "Cleave")} {built.Skill.Damage:0}" };
        for (var i = 0; i < stats.Length; i++)
        {
            _page.Frame(new Rect2(56 + i * 106, 176, 100, 34), Ui.Raised, new Color(Ui.Brass, 0.35f), 6, 1);
            _page.Text(Ui.Bold, stats[i], new Vector2(56 + i * 106, 182), 15 + extra, Ui.Ivory, 100, HorizontalAlignment.Center);
        }

        var points = journey.PointsLeft(Character.Id);
        _page.Text(Ui.Title, "Skills", new Vector2(56, 224), 21, Ui.Brass);
        _page.Text(Ui.Bold, $"Points to spend: {points}", new Vector2(170, 229), 15 + extra, points > 0 ? Ui.Jade : Ui.Muted, 198, HorizontalAlignment.Right);
        DrawSkill(256, "1", Key.Key1, SkillNode.Vigor, $"Vigor  +{Journey.VigorHealth:0} health", points, extra);
        DrawSkill(296, "2", Key.Key2, SkillNode.Edge, $"Edge  +{Journey.EdgeDamage:0} damage", points, extra);
        _page.Button(new Rect2(56, 336, 312, 32), "0", () => Press(Key.Key0), "Take all points back", 15 + extra, _boot.CanChangeBuild);

        _page.Text(Ui.Title, "Equipped", new Vector2(56, 384), 21, Ui.Brass);
        var y = 416f;
        foreach (var slot in Enum.GetValues<GearSlot>())
        {
            var item = Loadout.Inventory.At(Character.Id, slot);
            _page.Rule(new Vector2(56, y + 40), new Vector2(368, y + 40), new Color(Ui.Brass, 0.18f));
            _page.Text(Ui.Body, SlotName(slot), new Vector2(56, y + 9), 15 + extra, Ui.Muted, 100);
            _page.Text(item is null ? Ui.Body : Ui.Bold, item?.Def.Name ?? "Empty", new Vector2(160, y + 8), 16 + extra,
                item is null ? new Color(Ui.Muted, 0.7f) : Ui.Of(item.Def.Rarity), 208);
            y += 44;
        }
    }

    private void DrawSkill(float y, string cap, Key key, SkillNode node, string label, int points, int extra)
    {
        var rank = Loadout.Journey.Rank(Character.Id, node);
        _page.Button(new Rect2(56, y, 312, 34), cap, () => Press(key), label, 15 + extra,
            _boot.CanChangeBuild && points > 0 && rank < Journey.MaxRank);
        for (var i = 0; i < Journey.MaxRank; i++)
            _page.Diamond(new Vector2(316 + i * 18, y + 17), 6, i < rank ? Ui.Jade : new Color(Ui.Muted, 0.6f), i < rank);
    }

    private static string SlotName(GearSlot slot) => slot switch
    {
        GearSlot.AccessoryA => "Accessory 1",
        GearSlot.AccessoryB => "Accessory 2",
        _ => slot.ToString(),
    };

    private void DrawItems(int extra)
    {
        var items = Loadout.Inventory.Items;
        var selected = items.Count == 0 ? 0 : _item % items.Count;
        _page.Frame(new Rect2(398, 84, 404, 566), Ui.Slate, new Color(Ui.Brass, 0.7f), 14);
        _page.Text(Ui.Title, items.Count == 0 ? "Items" : $"Items {selected + 1}/{items.Count}", new Vector2(416, 96), 21, Ui.Brass);
        _page.Text(Ui.Body, "Up and Down to pick", new Vector2(600, 101), 15 + extra, Ui.Muted, 186, HorizontalAlignment.Right);
        if (items.Count == 0)
        {
            _page.Text(Ui.Body, "Nothing yet. Win a fight.", new Vector2(416, 140), 17 + extra, Ui.Muted);
            return;
        }

        var first = Math.Clamp(selected - ItemsShown / 2, 0, Math.Max(0, items.Count - ItemsShown));
        for (var i = first; i < Math.Min(items.Count, first + ItemsShown); i++)
        {
            var item = items[i];
            var index = i;
            var row = new Rect2(412, 132 + (i - first) * 56, 376, 50);
            _page.Frame(row, i == selected ? new Color(0.1f, 0.24f, 0.22f) : Ui.Raised,
                i == selected ? Ui.Jade : new Color(Ui.Brass, 0.25f), 8, i == selected ? 2 : 1);
            _page.Clickable(row, () => Select(index));
            var color = Ui.Of(item.Def.Rarity);
            // One notch per rarity step, so that rarity can be read without the colour.
            for (var notch = 0; notch <= (int)item.Def.Rarity; notch++)
                _page.Diamond(row.Position + new Vector2(14, 43 - notch * 7), 3.2f, color);
            _page.Text(Ui.Bold, item.Def.Name, row.Position + new Vector2(28, 3), 16 + extra, Ui.Ivory, 200);
            _page.Text(Ui.Body, $"{item.Def.Rarity} {item.Def.Kind}", row.Position + new Vector2(28, 25), 14 + extra, color, 200);
            if (Loadout.Inventory.Owner(item.Id) is { } place)
                _page.Text(Ui.Bold, OwnerName(place.Character), row.Position + new Vector2(232, 3), 14 + extra, Ui.Jade, 134, HorizontalAlignment.Right);
            _page.Text(Ui.Body, Bonus(item), row.Position + new Vector2(232, 25), 14 + extra, Ui.Muted, 134, HorizontalAlignment.Right);
        }
    }

    private string OwnerName(StableId character) =>
        _boot.Members.FirstOrDefault(k => k.Id == character)?.Name ?? "Former partner";

    private static string Bonus(ItemInstance item) => string.Join("  ", new[]
    {
        item.Health > 0 ? $"+{item.Health:0} health" : "",
        item.Damage > 0 ? $"+{item.Damage:0} damage" : "",
    }.Where(part => part.Length > 0));

    private void DrawSelected(int extra)
    {
        _page.Frame(new Rect2(816, 84, 424, 262), Ui.Slate, new Color(Ui.Brass, 0.7f), 14);
        if (Selected is not { } item)
        {
            _page.Text(Ui.Body, "Pick an item to see it here.", new Vector2(834, 100), 17 + extra, Ui.Muted);
            return;
        }

        var inventory = Loadout.Inventory;
        var owner = inventory.Owner(item.Id);
        var mine = owner?.Character == Character.Id;
        _page.Text(Ui.Title, item.Def.Name, new Vector2(834, 94), 24, Ui.Ivory, 390);
        _page.Text(Ui.Bold, $"{item.Def.Rarity} {item.Def.Kind}" + (item.Upgraded ? ", reforged" : ""), new Vector2(834, 126), 16 + extra,
            Ui.Of(item.Def.Rarity), 230);
        _page.Text(Ui.Bold, Bonus(item), new Vector2(1040, 126), 16 + extra, Ui.Ivory, 184, HorizontalAlignment.Right);

        // What putting it on would change, against the slot that E would use.
        var target = TargetSlot(item);
        var worn = inventory.At(Character.Id, target);
        var health = item.Health - (worn?.Health ?? 0);
        var damage = item.Damage - (worn?.Damage ?? 0);
        var change = string.Join(", ", new[]
        {
            health != 0 ? $"{health:+0;-0} health" : "", damage != 0 ? $"{damage:+0;-0} damage" : "",
        }.Where(part => part.Length > 0));
        _page.Text(Ui.Body, mine ? $"Worn by {Character.Name}"
            : worn is null ? $"{Character.Name}'s {SlotName(target).ToLowerInvariant()} slot is empty"
            : $"Instead of {worn.Def.Name}: {(change.Length > 0 ? change : "no change")}", new Vector2(834, 154), 15 + extra, Ui.Muted, 390);

        _page.Text(Ui.Bold, $"Inscription room {Inscribing.FreeCapacity(Content, item)}/{item.Def.Capacity}", new Vector2(834, 184), 15 + extra, Ui.Brass);
        var y = 206f;
        foreach (var id in item.Inscriptions.Take(2))
        {
            var mark = Content.Enchant(id);
            _page.Text(Ui.Body, $"{mark.Name}: {mark.Describe()}", new Vector2(834, y), 14 + extra, Ui.Ivory, 390);
            y += 21;
        }

        if (item.Inscriptions.Count > 2)
            _page.Text(Ui.Body, $"and {item.Inscriptions.Count - 2} more", new Vector2(834, y), 14 + extra, Ui.Muted);

        var free = _boot.CanChangeBuild;
        _page.Button(new Rect2(832, 298, 122, 36), "E", () => Press(Key.E), mine ? "Remove" : "Equip", 16 + extra, free);
        _page.Button(new Rect2(962, 298, 130, 36), "V", () => Press(Key.V), "Reforge", 16 + extra, free && !item.Upgraded);
        _page.Button(new Rect2(1100, 298, 124, 36), "X", () => Press(Key.X), _discarding == item.Id ? "Sure?" : "Discard", 16 + extra, free,
            _discarding == item.Id);
    }

    private void DrawInscribing(int extra)
    {
        _page.Frame(new Rect2(816, 358, 424, 292), Ui.Slate, new Color(Ui.Brass, 0.7f), 14);
        _page.Text(Ui.Title, "Inscribe", new Vector2(834, 368), 21, Ui.Brass);
        if (Rune is not { } rune)
        {
            _page.Wrapped(Ui.Body, "No runes yet. Enemies sometimes drop them.", new Vector2(834, 404), 17 + extra, Ui.Muted, 390);
            return;
        }

        if (Loadout.Materials.Held.Skip(1).Any())
            _page.Button(new Rect2(1090, 370, 134, 32), "R", () => Press(Key.R), "Next rune", 15 + extra);
        _page.Text(Ui.Bold, $"{rune.Name} x{Loadout.Materials.Runes(rune.Id)}", new Vector2(834, 404), 18 + extra, Ui.Of(rune.Rarity), 240);
        _page.Text(Ui.Body, $"Needs room {rune.Cost}", new Vector2(1090, 406), 15 + extra, Ui.Muted, 134, HorizontalAlignment.Right);
        _page.Wrapped(Ui.Body, rune.Describe(), new Vector2(834, 430), 15 + extra, Ui.Ivory, 390, 2);
        DrawOdds(rune, extra);
    }

    private void DrawOdds(EnchantDef rune, int extra)
    {
        var odds = Selected is { } item
            ? Inscribing.Odds(Content, item, rune.Id, _ward, _spare)
            : new InscribeOdds(rune.Chance, 0);
        var free = _boot.CanChangeBuild;
        _page.Text(Ui.Bold, $"Chance {odds.Success * 100:0.#}%", new Vector2(834, 472), 19 + extra, Ui.Jade, 170);
        _page.Text(Ui.Bold, odds.GearLoss > 0 ? $"Gear destroyed {odds.GearLoss * 100:0.#}%" : "Your gear is safe",
            new Vector2(1010, 474), 17 + extra, odds.GearLoss > 0 ? Ui.Amber : Ui.Muted, 214, HorizontalAlignment.Right);

        // One strip for all that can happen: success, a harmless failure, and losing the gear.
        const float width = 390f;
        _page.Fill(new Rect2(834, 501, width, 8), new Color(Ui.Muted, 0.35f));
        _page.Fill(new Rect2(834, 501, width * (float)odds.Success, 8), Ui.Jade);
        var lost = width * (float)odds.GearLoss;
        _page.Fill(new Rect2(834 + width - lost, 501, lost, 8), Ui.Crimson);

        _page.Button(new Rect2(832, 516, 392, 30), "P", () => Press(Key.P),
            $"Protection rune: {(_ward ? "on" : "off")}, you have {Loadout.Materials.Wards}", 15 + extra, Loadout.Materials.Wards > 0, _ward);
        _page.Button(new Rect2(832, 550, 392, 30), "B", () => Press(Key.B),
            $"Feed a spare copy: {(_spare ? "on" : "off")}, +{Inscribing.SpareBonus * 100:0}%", 15 + extra,
            Loadout.Materials.Runes(rune.Id) > 1, _spare);
        var used = _spare ? "both copies" : "the rune";
        _page.Text(Ui.Body, _ward ? $"Failure uses up {used} and the protection rune."
            : $"Failure uses up {used} and may destroy the gear.", new Vector2(834, 582), 14 + extra, Ui.Muted, 390);
        _page.Button(new Rect2(832, 606, 392, 36), "F", () => Press(Key.F),
            _risking ? "Risk it?" : "Inscribe the picked item", 17 + extra, free && Selected is not null, true);
    }
}
