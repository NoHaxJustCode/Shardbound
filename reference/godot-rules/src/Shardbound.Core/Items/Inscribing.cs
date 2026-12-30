using Shardbound.Core.Content;

namespace Shardbound.Core.Items;

public enum InscribeResult
{
    Success,
    Failed,
    Protected,
    Destroyed,
    UnknownItem,
    NoRune,
    NoWard,
    NoSpare,
    NoCapacity,
    AlreadyInscribed,
}

/// <summary>Consumable inscription runes and protection runes (called wards in code and saves).</summary>
public sealed class Materials
{
    private readonly Dictionary<StableId, int> _runes = new();

    public int Wards { get; private set; }

    public int Runes(StableId enchant) => _runes.GetValueOrDefault(enchant);

    public IEnumerable<StableId> Held => _runes.Where(pair => pair.Value > 0).Select(pair => pair.Key);

    public void AddRune(StableId enchant) => _runes[enchant] = Runes(enchant) + 1;

    public void AddWard() => Wards++;

    internal void TakeRune(StableId enchant) => _runes[enchant]--;

    internal void TakeWard() => Wards--;
}

/// <summary>What an attempt can do, from 0 to 1. The rest is a failure that leaves the gear whole.</summary>
public readonly record struct InscribeOdds(double Success, double GearLoss);

/// <summary>
/// Inscribing is a gamble (D031): each inscription has its own odds, and a failure can destroy the gear. The rune
/// is always used up. A protection rune keeps the gear safe and is used up only if the attempt fails. Reforged
/// gear and feeding in a spare copy of the rune both raise the chance. The figures are provisional.
/// </summary>
public static class Inscribing
{
    public const double ReforgedBonus = 0.1;
    public const double SpareBonus = 0.15;

    /// <summary>Bonuses alone never make an attempt certain.</summary>
    public const double BonusLimit = 0.95;

    public static int FreeCapacity(ContentRegistry content, ItemInstance item) =>
        item.Def.Capacity - item.Inscriptions.Sum(id => content.Enchant(id).Cost);

    /// <summary>The odds to show before committing. <see cref="Apply"/> uses exactly these.</summary>
    public static InscribeOdds Odds(
        ContentRegistry content, ItemInstance item, StableId enchant, bool protect, bool feedSpare = false)
    {
        var def = content.Enchant(enchant);
        var chance = def.Chance + (item.Upgraded ? ReforgedBonus : 0) + (feedSpare ? SpareBonus : 0);
        var success = Math.Max(def.Chance, Math.Min(chance, BonusLimit));
        return new InscribeOdds(success, protect ? 0 : (1 - success) * def.Risk);
    }

    /// <summary>Checks everything that can reject an attempt, without spending anything.</summary>
    public static InscribeResult? Refusal(
        ContentRegistry content, Inventory inventory, Materials materials, int itemId, StableId enchant,
        bool protect, bool feedSpare = false)
    {
        if (inventory.Find(itemId) is not { } item)
            return InscribeResult.UnknownItem;
        if (materials.Runes(enchant) <= 0)
            return InscribeResult.NoRune;
        if (feedSpare && materials.Runes(enchant) < 2)
            return InscribeResult.NoSpare;
        if (protect && materials.Wards <= 0)
            return InscribeResult.NoWard;
        if (item.Inscriptions.Contains(enchant))
            return InscribeResult.AlreadyInscribed;
        if (content.Enchant(enchant).Cost > FreeCapacity(content, item))
            return InscribeResult.NoCapacity;

        return null;
    }

    /// <param name="roll">A number from 0 up to but not including 1. Low succeeds, the highest destroys.</param>
    public static InscribeResult Apply(
        ContentRegistry content, Inventory inventory, Materials materials,
        int itemId, StableId enchant, bool protect, double roll, bool feedSpare = false)
    {
        if (Refusal(content, inventory, materials, itemId, enchant, protect, feedSpare) is { } refusal)
            return refusal;

        var item = inventory.Find(itemId)!;
        var odds = Odds(content, item, enchant, protect, feedSpare);
        materials.TakeRune(enchant);
        if (feedSpare)
            materials.TakeRune(enchant);

        if (roll < odds.Success)
        {
            item.Inscribed.Add(enchant);
            return InscribeResult.Success;
        }

        if (protect)
        {
            materials.TakeWard();
            return InscribeResult.Protected;
        }

        if (roll < 1 - odds.GearLoss)
            return InscribeResult.Failed;

        inventory.Destroy(itemId);
        return InscribeResult.Destroyed;
    }
}
