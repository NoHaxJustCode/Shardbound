using Shardbound.Core.Content;

namespace Shardbound.Core.Items;

public enum InscribeResult
{
    Success,
    Failed,
    Protected,
    UnknownItem,
    NoRune,
    NoWard,
    NoCapacity,
    AlreadyInscribed,
}

/// <summary>Consumable inscription runes and protective wards.</summary>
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

/// <summary>
/// TEMPORARY rules while decision D025 is open. An attempt uses up the rune. On failure a ward, if one was
/// committed, is used up instead and the rune survives. A ward is kept on success. Gear is never lost.
/// </summary>
public static class Inscribing
{
    public static int FreeCapacity(ContentRegistry content, ItemInstance item) =>
        item.Def.Capacity - item.Inscriptions.Sum(id => content.Enchant(id).Cost);

    /// <summary>Checks everything that can reject an attempt, without spending anything.</summary>
    public static InscribeResult? Refusal(
        ContentRegistry content, Inventory inventory, Materials materials, int itemId, StableId enchant, bool useWard)
    {
        if (inventory.Find(itemId) is not { } item)
            return InscribeResult.UnknownItem;
        if (materials.Runes(enchant) <= 0)
            return InscribeResult.NoRune;
        if (useWard && materials.Wards <= 0)
            return InscribeResult.NoWard;
        if (item.Inscriptions.Contains(enchant))
            return InscribeResult.AlreadyInscribed;
        if (content.Enchant(enchant).Cost > FreeCapacity(content, item))
            return InscribeResult.NoCapacity;

        return null;
    }

    /// <param name="roll">A number from 0 up to but not including 1.</param>
    public static InscribeResult Apply(
        ContentRegistry content, Inventory inventory, Materials materials,
        int itemId, StableId enchant, bool useWard, double roll)
    {
        if (Refusal(content, inventory, materials, itemId, enchant, useWard) is { } refusal)
            return refusal;

        if (roll < content.Enchant(enchant).Chance)
        {
            materials.TakeRune(enchant);
            inventory.Find(itemId)!.Inscribed.Add(enchant);
            return InscribeResult.Success;
        }

        if (useWard)
        {
            materials.TakeWard();
            return InscribeResult.Protected;
        }

        materials.TakeRune(enchant);
        return InscribeResult.Failed;
    }
}
