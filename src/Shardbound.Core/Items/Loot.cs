using Shardbound.Core.Content;

namespace Shardbound.Core.Items;

/// <summary>A small seeded generator of our own, so that a seed gives the same drops on every runtime.</summary>
public sealed class SeededRandom
{
    private ulong _state;

    public SeededRandom(ulong seed) => _state = seed;

    /// <summary>Saved, so that reloading does not reroll what comes next.</summary>
    public ulong State => _state;

    /// <summary>A number from 0 up to but not including 1.</summary>
    public double NextDouble()
    {
        var z = _state += 0x9E3779B97F4A7C15UL;
        z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9UL;
        z = (z ^ (z >> 27)) * 0x94D049BB133111EBUL;
        return ((z ^ (z >> 31)) >> 11) * (1.0 / (1UL << 53));
    }

    public StableId Pick(LootTable table)
    {
        var roll = (long)(NextDouble() * table.Entries.Sum(entry => (long)entry.Weight));
        foreach (var entry in table.Entries)
        {
            if ((roll -= entry.Weight) < 0)
                return entry.Id;
        }

        return table.Entries[^1].Id;
    }
}

public sealed record Reward(int Xp, StableId? Item, StableId? Rune, bool Ward);

/// <summary>
/// Pays out each won encounter once. Gear and runes are drawn separately, so one rarity says nothing about the
/// other.
/// </summary>
public sealed class Rewards
{
    private readonly HashSet<int> _claimed = new();
    private readonly SeededRandom _random;

    public Rewards(ulong seed) => _random = new SeededRandom(seed);

    public ulong State => _random.State;

    public Reward? Claim(int encounter, bool miniboss)
    {
        if (!_claimed.Add(encounter))
            return null;

        var content = PrototypeContent.Registry;
        var item = _random.Pick(content.Table(PrototypeContent.Gear));
        var rune = _random.Pick(content.Table(PrototypeContent.Runes));
        // Ordinary fights sometimes drop a rune; the miniboss always drops a rune and a ward.
        var drop = _random.NextDouble() < 0.5;
        return new Reward(miniboss ? 150 : 60, item, miniboss || drop ? rune : null, miniboss);
    }
}
