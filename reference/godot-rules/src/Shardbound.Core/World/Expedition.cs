using Shardbound.Core.Items;

namespace Shardbound.Core.World;

public enum Zone { Story, Town, Wilderness, Boss, Place }

public enum Checkpoint { Town, Outpost }

/// <summary>
/// Loot found in the wilderness and not yet banked. It has no instance identity until banking creates it in
/// the inventory, so it cannot be equipped, and there is never a second copy to duplicate.
/// </summary>
public sealed class Pouch
{
    private readonly List<StableId> _items = new();
    private readonly List<StableId> _runes = new();

    public IReadOnlyList<StableId> Items => _items;
    public IReadOnlyList<StableId> Runes => _runes;
    public int Wards { get; private set; }
    public bool IsEmpty => _items.Count == 0 && _runes.Count == 0 && Wards == 0;
    public int Count => _items.Count + _runes.Count + Wards;

    public void Add(Reward reward)
    {
        if (reward.Item is { } item)
            _items.Add(item);
        if (reward.Rune is { } rune)
            _runes.Add(rune);
        if (reward.Ward)
            Wards++;
    }

    /// <summary>
    /// Secures everything that fits, at an outpost only. Items that do not fit in the bag stay here. Returns how
    /// many things moved.
    /// </summary>
    public int Bank(Loadout loadout, bool atOutpost)
    {
        if (!atOutpost)
            return 0;

        var moved = 0;
        while (_items.Count > 0 && loadout.Inventory.Add(_items[0]) is not null)
        {
            _items.RemoveAt(0);
            moved++;
        }

        foreach (var rune in _runes)
            loadout.Materials.AddRune(rune);
        for (var i = 0; i < Wards; i++)
            loadout.Materials.AddWard();

        moved += _runes.Count + Wards;
        _runes.Clear();
        Wards = 0;
        return moved;
    }

    /// <summary>
    /// TEMPORARY policy while D024 is open: death loses everything unbanked. Banked and equipped things and
    /// experience are never touched. Returns how many things were lost.
    /// </summary>
    public int Lose()
    {
        var lost = Count;
        _items.Clear();
        _runes.Clear();
        Wards = 0;
        return lost;
    }
}

/// <summary>Story fights never change with level. The wilderness steps up in provisional bands.</summary>
public static class Difficulty
{
    public static float Scale(Zone zone, int level)
    {
        ArgumentOutOfRangeException.ThrowIfLessThan(level, 1);
        if (zone != Zone.Wilderness)
            return 1f;

        return level switch
        {
            <= 3 => 1f,
            <= 6 => 1.25f,
            _ => 1.5f,
        };
    }
}
