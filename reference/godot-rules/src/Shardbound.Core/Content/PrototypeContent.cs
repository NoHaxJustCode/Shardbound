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
            // Unique rewards: in no drop table.
            new(Id("item.artifact.hollow_bell"), "Hollow Bell", ItemKind.Artifact, Rarity.Legendary, 5, Health: 25f),
            new(Id("item.weapon.wardens_key"), "Warden's Key", ItemKind.Weapon, Rarity.Legendary, 4, Damage: 7f),
        };
        EnchantDef[] enchants =
        {
            new(Id("enchant.fractured_second"), "Fractured Second", Rarity.Rare, 2, 0.6, Trigger.BasicHit, EffectKind.BonusDamage, 10f, Every: 3),
            new(Id("enchant.spellweaver"), "Spellweaver", Rarity.Epic, 2, 0.5, Trigger.SkillHit, EffectKind.AlternatingDamage, 12f),
            new(Id("enchant.deep_well"), "Deep Well", Rarity.Common, 1, 0.8, Trigger.SkillHit, EffectKind.Resource, 15f),
            new(Id("enchant.second_wind"), "Second Wind", Rarity.Uncommon, 1, 0.7, Trigger.SkillHit, EffectKind.Heal, 12f, Every: 2),
            new(Id("enchant.borrowed_time"), "Borrowed Time", Rarity.Rare, 2, 0.6, Trigger.Dodge, EffectKind.CooldownRefund, 1f),
            new(Id("enchant.quick_step"), "Quick Step", Rarity.Common, 1, 0.8, Trigger.Dodge, EffectKind.Heal, 4f, Every: 1),
            new(Id("enchant.first_cut"), "First Cut", Rarity.Common, 1, 0.8, Trigger.BasicHit, EffectKind.BonusDamage, 4f, Every: 2),
            new(Id("enchant.steady_hand"), "Steady Hand", Rarity.Common, 1, 0.8, Trigger.BasicHit, EffectKind.Resource, 4f, Every: 1),
            new(Id("enchant.ember_tithe"), "Ember Tithe", Rarity.Common, 1, 0.8, Trigger.SkillHit, EffectKind.BonusDamage, 6f, Every: 1),
            new(Id("enchant.still_water"), "Still Water", Rarity.Common, 1, 0.8, Trigger.Dodge, EffectKind.Resource, 10f, Every: 1),
            new(Id("enchant.long_breath"), "Long Breath", Rarity.Uncommon, 1, 0.7, Trigger.BasicHit, EffectKind.Heal, 6f, Every: 4),
            new(Id("enchant.sharp_return"), "Sharp Return", Rarity.Uncommon, 1, 0.7, Trigger.SkillHit, EffectKind.CooldownRefund, 0.5f, Every: 1),
            new(Id("enchant.counterweight"), "Counterweight", Rarity.Uncommon, 2, 0.7, Trigger.BasicHit, EffectKind.BonusDamage, 18f, Every: 4),
            new(Id("enchant.kindling"), "Kindling", Rarity.Uncommon, 1, 0.7, Trigger.SkillHit, EffectKind.Resource, 25f, Every: 2),
            new(Id("enchant.hourglass"), "Hourglass", Rarity.Rare, 2, 0.6, Trigger.BasicHit, EffectKind.CooldownRefund, 0.4f, Every: 1),
            new(Id("enchant.mending_song"), "Mending Song", Rarity.Rare, 2, 0.6, Trigger.SkillHit, EffectKind.Heal, 10f, Every: 1),
            new(Id("enchant.twin_echo"), "Twin Echo", Rarity.Rare, 2, 0.6, Trigger.SkillHit, EffectKind.BonusDamage, 25f, Every: 2),
            new(Id("enchant.slip_stream"), "Slip Stream", Rarity.Epic, 2, 0.5, Trigger.Dodge, EffectKind.CooldownRefund, 2f, Every: 1),
            new(Id("enchant.patient_star"), "Patient Star", Rarity.Epic, 3, 0.5, Trigger.BasicHit, EffectKind.BonusDamage, 40f, Every: 5),
            new(Id("enchant.world_thread"), "World Thread", Rarity.Legendary, 3, 0.4, Trigger.SkillHit, EffectKind.AlternatingDamage, 24f, Every: 1),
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
                new(enchants[5].Id, 20),
                new(enchants[6].Id, 20),
                new(enchants[7].Id, 20),
                new(enchants[8].Id, 20),
                new(enchants[9].Id, 20),
                new(enchants[10].Id, 12),
                new(enchants[11].Id, 12),
                new(enchants[12].Id, 12),
                new(enchants[13].Id, 12),
                new(enchants[14].Id, 7),
                new(enchants[15].Id, 7),
                new(enchants[16].Id, 7),
                new(enchants[17].Id, 3),
                new(enchants[18].Id, 3),
                new(enchants[19].Id, 1),
            }),
        };
        return ContentRegistry.Build(items, enchants.Select(e => e with { Risk = Risk(e.Rarity) }).ToArray(), tables);
    }

    /// <summary>How often a failure destroys the gear. Provisional, like every number here.</summary>
    private static double Risk(Rarity rarity) => rarity switch
    {
        Rarity.Common => 0.1,
        Rarity.Uncommon => 0.2,
        Rarity.Rare => 0.3,
        Rarity.Epic => 0.4,
        _ => 0.5,
    };
}
