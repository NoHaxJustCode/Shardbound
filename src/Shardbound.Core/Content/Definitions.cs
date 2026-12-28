namespace Shardbound.Core.Content;

public enum Rarity { Common, Uncommon, Rare, Epic, Legendary, Mythic }

public enum ItemKind { Weapon, Armor, Accessory, Artifact }

/// <summary>What makes an inscription fire.</summary>
public enum Trigger { BasicHit, SkillHit, Kill, Dodge }

/// <summary>What a fired inscription does.</summary>
public enum EffectKind { BonusDamage, Resource, Heal, CooldownRefund, AlternatingDamage }

/// <summary>A piece of gear as designed. Instances that a player owns live in the inventory.</summary>
public sealed record ItemDef(
    StableId Id, string Name, ItemKind Kind, Rarity Rarity, int Capacity, float Health = 0f, float Damage = 0f);

/// <summary>An inscription as designed. <paramref name="Every"/> is how many triggers it takes to fire once.</summary>
public sealed record EnchantDef(
    StableId Id, string Name, Rarity Rarity, int Cost, double Chance,
    Trigger Trigger, EffectKind Effect, float Value, int Every = 1);

public sealed record LootEntry(StableId Id, int Weight);

public sealed record LootTable(StableId Id, IReadOnlyList<LootEntry> Entries);
