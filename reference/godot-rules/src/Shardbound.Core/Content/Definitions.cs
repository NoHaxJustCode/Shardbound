namespace Shardbound.Core.Content;

public enum Rarity { Common, Uncommon, Rare, Epic, Legendary, Mythic }

public enum ItemKind { Weapon, Armor, Accessory, Artifact }

/// <summary>What makes an inscription fire.</summary>
public enum Trigger { BasicHit, SkillHit, Dodge }

/// <summary>What a fired inscription does.</summary>
public enum EffectKind { BonusDamage, Resource, Heal, CooldownRefund, AlternatingDamage }

/// <summary>A piece of gear as designed. Instances that a player owns live in the inventory.</summary>
public sealed record ItemDef(
    StableId Id, string Name, ItemKind Kind, Rarity Rarity, int Capacity, float Health = 0f, float Damage = 0f);

/// <summary>
/// An inscription as designed. <paramref name="Every"/> is how many triggers it takes to fire once.
/// <paramref name="Chance"/> is the basic chance to take. <paramref name="Risk"/> is the chance that a failed
/// attempt also destroys the gear.
/// </summary>
public sealed record EnchantDef(
    StableId Id, string Name, Rarity Rarity, int Cost, double Chance,
    Trigger Trigger, EffectKind Effect, float Value, int Every = 1, double Risk = 0)
{
    /// <summary>What the player is told. Built from the same data the rules use, so it cannot drift.</summary>
    public string Describe()
    {
        var number = Value.ToString("0.#", System.Globalization.CultureInfo.InvariantCulture);
        var (one, many) = Trigger switch
        {
            Trigger.BasicHit => ("basic hit", "basic hits"),
            Trigger.SkillHit => ("skill hit", "skill hits"),
            _ => ("dodge", "dodges"),
        };
        var when = Every == 1 ? $"Each {one}" : $"Every {Every} {many}";
        return Effect switch
        {
            EffectKind.BonusDamage => $"{when}: {number} extra damage.",
            EffectKind.AlternatingDamage => $"{when} that follows a basic hit: {number} extra damage.",
            EffectKind.Resource => $"{when}: {number} mana or echo back.",
            EffectKind.Heal => $"{when}: heal {number}.",
            _ => $"{when}: skill cooldown {number} s shorter.",
        };
    }
}

public sealed record LootEntry(StableId Id, int Weight);

public sealed record LootTable(StableId Id, IReadOnlyList<LootEntry> Entries);
