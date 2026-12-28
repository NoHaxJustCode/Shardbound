namespace Shardbound.Core.Content;

/// <summary>Placeholder gear, inscriptions and drop weights. Every name and number is provisional.</summary>
public static class PrototypeContent
{
    public static readonly StableId Gear = StableId.Parse("loot.prototype.gear");
    public static readonly StableId Runes = StableId.Parse("loot.prototype.runes");

    public static readonly ContentRegistry Registry = Build();

    private static ContentRegistry Build()
    {
        static StableId Id(string value) => StableId.Parse(value);

        ItemDef[] items =
        {
            new(Id("item.weapon.worn_edge"), "Worn Edge", ItemKind.Weapon, Rarity.Common, 2, Damage: 2f),
            new(Id("item.armor.patched_coat"), "Patched Coat", ItemKind.Armor, Rarity.Common, 2, Health: 15f),
            new(Id("item.accessory.copper_loop"), "Copper Loop", ItemKind.Accessory, Rarity.Uncommon, 2, Health: 10f),
            new(Id("item.accessory.sight_bead"), "Sight Bead", ItemKind.Accessory, Rarity.Rare, 2, Damage: 3f),
            new(Id("item.weapon.glass_edge"), "Glass Edge", ItemKind.Weapon, Rarity.Epic, 3, Damage: 6f),
            new(Id("item.artifact.quiet_prism"), "Quiet Prism", ItemKind.Artifact, Rarity.Legendary, 4, Health: 20f, Damage: 3f),
        };
        EnchantDef[] enchants =
        {
            new(Id("enchant.fractured_second"), "Fractured Second", Rarity.Rare, 2, 0.6, Trigger.BasicHit, EffectKind.BonusDamage, 10f, Every: 3),
            new(Id("enchant.spellweaver"), "Spellweaver", Rarity.Epic, 2, 0.5, Trigger.SkillHit, EffectKind.AlternatingDamage, 12f),
            new(Id("enchant.deep_well"), "Deep Well", Rarity.Common, 1, 0.8, Trigger.SkillHit, EffectKind.Resource, 15f),
            new(Id("enchant.second_wind"), "Second Wind", Rarity.Uncommon, 1, 0.7, Trigger.SkillHit, EffectKind.Heal, 12f, Every: 2),
            new(Id("enchant.borrowed_time"), "Borrowed Time", Rarity.Rare, 2, 0.6, Trigger.Dodge, EffectKind.CooldownRefund, 1f),
        };
        LootTable[] tables =
        {
            new(Gear, new LootEntry[]
            {
                new(items[0].Id, 30), new(items[1].Id, 30), new(items[2].Id, 25),
                new(items[3].Id, 10), new(items[4].Id, 4), new(items[5].Id, 1),
            }),
            new(Runes, new LootEntry[]
            {
                new(enchants[2].Id, 35), new(enchants[3].Id, 25), new(enchants[0].Id, 16),
                new(enchants[4].Id, 16), new(enchants[1].Id, 8),
            }),
        };
        return ContentRegistry.Build(items, enchants, tables);
    }
}
