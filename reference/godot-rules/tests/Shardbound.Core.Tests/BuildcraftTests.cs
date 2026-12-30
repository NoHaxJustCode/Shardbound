using Shardbound.Core.Combat;
using Shardbound.Core.Content;
using Shardbound.Core.Items;
using Shardbound.Core.Party;
using Shardbound.Core.Progression;
using Shardbound.Core.Saves;
using Shardbound.Core.World;

namespace Shardbound.Core.Tests;

public class BuildcraftTests
{
    private static readonly ContentRegistry Content = PrototypeContent.Registry;
    private static readonly StableId A = StableId.Parse("character.a");
    private static readonly StableId B = StableId.Parse("character.b");

    private static StableId Id(string value) => StableId.Parse(value);

    private static Actor Fighter(Team team = Team.Player, float health = 100f) =>
        new(Id("character.f"), team, health, new ResourcePool(100f, 0f, startEmpty: true));

    [Fact]
    public void Bad_content_is_reported_by_name()
    {
        var item = new ItemDef(Id("item.a"), "A", ItemKind.Weapon, Rarity.Common, 1);
        var table = new LootTable(Id("loot.a"), new[] { new LootEntry(Id("item.missing"), 0) });
        var bad = new EnchantDef(Id("enchant.a"), "E", Rarity.Common, 0, 1.5, Trigger.Dodge, EffectKind.Heal, 1f);

        var errors = string.Join('\n', ContentRegistry.Validate(new[] { item, item }, new[] { bad }, new[] { table }));

        Assert.Contains("Duplicate ID: item.a", errors);
        Assert.Contains("weight for item.missing", errors);
        Assert.Contains("unknown reference item.missing", errors);
        Assert.Contains("chance must be", errors);
        Assert.Contains("must be positive", errors);
        Assert.Throws<ArgumentException>(() =>
            ContentRegistry.Build(new[] { item, item }, Array.Empty<EnchantDef>(), Array.Empty<LootTable>()));
    }

    [Fact]
    public void Level_is_shared_and_points_are_each_characters_own()
    {
        var journey = new Journey();
        Assert.False(journey.Spend(A, SkillNode.Vigor));
        journey.Earn(99);
        Assert.Equal(1, journey.Level);
        journey.Earn(1);
        Assert.Equal(2, journey.Level);

        Assert.True(journey.Spend(A, SkillNode.Vigor));
        Assert.False(journey.Spend(A, SkillNode.Edge));
        Assert.Equal(1, journey.PointsLeft(B));
        journey.Refund(A);
        Assert.Equal(1, journey.PointsLeft(A));

        journey.Earn(int.MaxValue);
        Assert.Equal(Journey.MaxLevel, journey.Level);
        for (var i = 0; i < Journey.MaxRank; i++)
            Assert.True(journey.Spend(A, SkillNode.Edge));
        Assert.False(journey.Spend(A, SkillNode.Edge));
    }

    [Fact]
    public void Gear_has_exactly_one_place()
    {
        var bag = new Inventory(Content, capacity: 2);
        var first = bag.Add(Id("item.weapon.worn_edge"))!;
        var second = bag.Add(Id("item.weapon.glass_edge"))!;
        Assert.Null(bag.Add(Id("item.weapon.worn_edge")));
        Assert.NotEqual(first.Id, second.Id);

        Assert.Equal(GearResult.WrongSlot, bag.Equip(first.Id, A, GearSlot.Armor));
        Assert.Equal(GearResult.UnknownItem, bag.Equip(99, A, GearSlot.Weapon));
        Assert.Equal(GearResult.Ok, bag.Equip(first.Id, A, GearSlot.Weapon));
        Assert.Equal(first.Def.Id, bag.WornBy(A)[GearSlot.Weapon]);
        Assert.Equal(GearResult.Ok, bag.Equip(second.Id, A, GearSlot.Weapon));
        Assert.Equal(second.Def.Id, Assert.Single(bag.WornBy(A)).Value);
        Assert.Null(bag.Owner(first.Id));
        Assert.Equal(1, bag.BagCount);

        // Moving it to the other character leaves no copy behind.
        Assert.Equal(GearResult.Ok, bag.Equip(second.Id, B, GearSlot.Weapon));
        Assert.Empty(bag.EquippedBy(A));
        Assert.Equal(2, bag.Items.Count);

        Assert.NotNull(bag.Add(Id("item.weapon.worn_edge")));
        Assert.Equal(GearResult.BagFull, bag.Unequip(second.Id));
        Assert.Equal((B, GearSlot.Weapon), bag.Owner(second.Id));
    }

    [Fact]
    public void Only_bagged_items_can_be_discarded()
    {
        var bag = new Inventory(Content, capacity: 1);
        var item = bag.Add(Id("item.weapon.worn_edge"))!;
        bag.Equip(item.Id, A, GearSlot.Weapon);

        Assert.Equal(GearResult.Equipped, bag.Discard(item.Id));
        bag.Unequip(item.Id);
        Assert.Equal(GearResult.Ok, bag.Discard(item.Id));
        Assert.Equal(GearResult.UnknownItem, bag.Discard(item.Id));
        Assert.NotNull(bag.Add(Id("item.weapon.worn_edge")));
    }

    [Theory]
    [InlineData(false, 0.79, InscribeResult.Success, 0, 1)]
    [InlineData(false, 0.8, InscribeResult.Failed, 0, 1)]
    [InlineData(true, 0.79, InscribeResult.Success, 0, 1)]
    [InlineData(false, 0.97, InscribeResult.Failed, 0, 1)]
    [InlineData(false, 0.99, InscribeResult.Destroyed, 0, 1)]
    [InlineData(true, 0.8, InscribeResult.Protected, 0, 0)]
    [InlineData(true, 0.99, InscribeResult.Protected, 0, 0)]
    public void Inscribing_spends_exactly_what_it_should(
        bool ward, double roll, InscribeResult expected, int runesLeft, int wardsLeft)
    {
        var bag = new Inventory(Content);
        var materials = new Materials();
        var item = bag.Add(Id("item.weapon.worn_edge"))!;
        var well = Id("enchant.deep_well");
        materials.AddRune(well);
        materials.AddWard();

        Assert.Equal(expected, Inscribing.Apply(Content, bag, materials, item.Id, well, ward, roll));

        Assert.Equal(runesLeft, materials.Runes(well));
        Assert.Equal(wardsLeft, materials.Wards);
        Assert.Equal(expected == InscribeResult.Success ? 1 : 0, item.Inscriptions.Count);
        Assert.Equal(expected == InscribeResult.Destroyed ? 0 : 1, bag.Items.Count);
    }

    [Fact]
    public void Destroying_worn_gear_empties_the_slot_for_good()
    {
        var loadout = new Loadout();
        var bag = loadout.Inventory;
        var item = bag.Add(Id("item.weapon.worn_edge"))!;
        bag.Equip(item.Id, Kit.Lancer.Id, GearSlot.Weapon);
        loadout.Materials.AddRune(Id("enchant.deep_well"));

        Assert.Equal(InscribeResult.Destroyed, Inscribing.Apply(
            Content, bag, loadout.Materials, item.Id, Id("enchant.deep_well"), false, 0.99));

        Assert.Null(bag.Find(item.Id));
        Assert.Null(bag.Owner(item.Id));
        Assert.Null(bag.At(Kit.Lancer.Id, GearSlot.Weapon));
        Assert.Equal(0, bag.BagCount);
        Assert.Equal(Kit.Lancer.Basic.Damage, loadout.Build(Kit.Lancer).Basic.Damage);
        var save = SaveData.Capture(loadout, new Pouch());
        save.Hero = Kit.Lancer.Id.Value;
        Assert.Empty(save.Restore().Loadout.Inventory.Items);
    }

    [Fact]
    public void A_spare_rune_and_reforging_raise_the_odds_up_to_a_limit()
    {
        var bag = new Inventory(Content);
        var materials = new Materials();
        var item = bag.Add(Id("item.weapon.glass_edge"))!;
        var weaver = Id("enchant.spellweaver");

        InscribeOdds Odds(bool protect, bool spare) => Inscribing.Odds(Content, item, weaver, protect, spare);
        Assert.Equal(0.5, Odds(false, false).Success, 6);
        Assert.Equal(0.2, Odds(false, false).GearLoss, 6);
        Assert.Equal(0, Odds(true, false).GearLoss);
        Assert.Equal(0.65, Odds(false, true).Success, 6);

        var realm = new Realm(1);
        realm.Join("faction.placeholder.a");
        realm.Accept("faction.placeholder.a");
        for (var i = 0; i < 9; i++)
            realm.FightWon();
        realm.HireSmith();
        Assert.Equal(CraftResult.Ok, Crafting.Reforge(bag, realm, item.Id));
        Assert.Equal(0.75, Odds(false, true).Success, 6);
        Assert.Equal(Inscribing.BonusLimit, Inscribing.Odds(Content, item, Id("enchant.deep_well"), false, true).Success);

        materials.AddRune(weaver);
        Assert.Equal(InscribeResult.NoSpare, Inscribing.Apply(Content, bag, materials, item.Id, weaver, false, 0, true));
        Assert.Equal(1, materials.Runes(weaver));
        materials.AddRune(weaver);
        materials.AddRune(weaver);
        materials.AddRune(weaver);
        Assert.Equal(InscribeResult.Failed, Inscribing.Apply(Content, bag, materials, item.Id, weaver, false, 0.76, true));
        Assert.Equal(2, materials.Runes(weaver));
        Assert.Equal(InscribeResult.Success, Inscribing.Apply(Content, bag, materials, item.Id, weaver, false, 0.74, true));
        Assert.Equal(0, materials.Runes(weaver));
    }

    [Fact]
    public void Real_outcomes_match_the_odds_shown()
    {
        var random = new SeededRandom(7);
        foreach (var enchant in Content.Enchants)
        {
            var counts = new Dictionary<InscribeResult, int>();
            InscribeOdds odds = default;
            const int Tries = 20_000;
            for (var i = 0; i < Tries; i++)
            {
                var bag = new Inventory(Content);
                var materials = new Materials();
                var item = bag.Add(Id("item.artifact.hollow_bell"))!;
                materials.AddRune(enchant.Id);
                odds = Inscribing.Odds(Content, item, enchant.Id, false);
                var result = Inscribing.Apply(Content, bag, materials, item.Id, enchant.Id, false, random.NextDouble());
                counts[result] = counts.GetValueOrDefault(result) + 1;
            }

            Assert.InRange(counts[InscribeResult.Success] / (double)Tries, odds.Success - 0.015, odds.Success + 0.015);
            Assert.InRange(counts[InscribeResult.Destroyed] / (double)Tries, odds.GearLoss - 0.015, odds.GearLoss + 0.015);
        }
    }

    [Fact]
    public void A_refused_inscription_costs_nothing()
    {
        var bag = new Inventory(Content);
        var materials = new Materials();
        var item = bag.Add(Id("item.weapon.worn_edge"))!;
        var well = Id("enchant.deep_well");
        var second = Id("enchant.fractured_second");

        Assert.Equal(InscribeResult.NoRune, Inscribing.Apply(Content, bag, materials, item.Id, well, false, 0));
        materials.AddRune(well);
        materials.AddRune(well);
        materials.AddRune(second);
        Assert.Equal(InscribeResult.NoWard, Inscribing.Apply(Content, bag, materials, item.Id, well, true, 0));
        Assert.Equal(InscribeResult.Success, Inscribing.Apply(Content, bag, materials, item.Id, well, false, 0));
        Assert.Equal(InscribeResult.AlreadyInscribed, Inscribing.Apply(Content, bag, materials, item.Id, well, false, 0));
        Assert.Equal(InscribeResult.NoCapacity, Inscribing.Apply(Content, bag, materials, item.Id, second, false, 0));
        Assert.Equal(1, materials.Runes(well));
        Assert.Equal(1, materials.Runes(second));
    }

    [Fact]
    public void Same_seed_same_drops_and_each_fight_pays_once()
    {
        var one = new Rewards(7);
        var two = new Rewards(7);
        for (var fight = 0; fight < 20; fight++)
            Assert.Equal(one.Claim(fight, false), two.Claim(fight, false));
        Assert.Null(one.Claim(3, false));

        var boss = one.Claim(100, true)!;
        Assert.NotNull(boss.Rune);
        Assert.True(boss.Ward);
    }

    [Fact]
    public void Drop_rates_follow_the_weights()
    {
        var table = Content.Table(PrototypeContent.Gear);
        var random = new SeededRandom(12345);
        const int samples = 100_000;
        var counts = table.Entries.ToDictionary(entry => entry.Id, _ => 0);
        for (var i = 0; i < samples; i++)
            counts[random.Pick(table)]++;

        double total = table.Entries.Sum(entry => entry.Weight);
        foreach (var entry in table.Entries)
            Assert.InRange(counts[entry.Id] / (double)samples, entry.Weight / total - 0.01, entry.Weight / total + 0.01);
    }

    private static Procs With(params string[] ids) => new(ids.Select(id => Content.Enchant(Id(id))));

    [Fact]
    public void Every_third_basic_hit_adds_damage_and_copies_do_not_stack()
    {
        var procs = With("enchant.fractured_second", "enchant.fractured_second");
        var self = Fighter();
        var target = Fighter(Team.Enemy);

        for (var i = 0; i < 6; i++)
            procs.Fire(Trigger.BasicHit, self, target, Id("ability.x"));

        Assert.Equal(80f, target.Health);
    }

    [Fact]
    public void Spellweaver_needs_a_basic_hit_between_skills()
    {
        var procs = With("enchant.spellweaver");
        var self = Fighter();
        var target = Fighter(Team.Enemy);
        var id = Id("ability.x");

        Assert.Empty(procs.Fire(Trigger.SkillHit, self, target, id));
        procs.Fire(Trigger.BasicHit, self, target, id);
        Assert.Single(procs.Fire(Trigger.SkillHit, self, target, id));
        Assert.Empty(procs.Fire(Trigger.SkillHit, self, target, id));
        Assert.Equal(88f, target.Health);
    }

    [Fact]
    public void Resource_heal_and_refund_stay_within_limits()
    {
        var procs = With("enchant.deep_well", "enchant.second_wind", "enchant.borrowed_time");
        var self = Fighter();
        var skill = new ActionDef(Id("ability.x"), 0f, 0f, 3f);

        CombatRules.ApplyHit(self, 10f);
        procs.Fire(Trigger.SkillHit, self, null, skill.Id);
        Assert.Equal(15f, self.Resource!.Current);
        Assert.Equal(90f, self.Health);
        procs.Fire(Trigger.SkillHit, self, null, skill.Id);
        Assert.Equal(100f, self.Health);

        CombatRules.Use(self, skill);
        procs.Fire(Trigger.Dodge, self, null, skill.Id);
        Assert.Equal(2f, self.CooldownRemaining(skill.Id), 3);

        CombatRules.ApplyHit(self, 500f);
        Assert.Empty(procs.Fire(Trigger.SkillHit, self, null, skill.Id));
        Assert.True(self.IsDead);
    }
}

public class LoadoutTests
{
    [Fact]
    public void Bonuses_apply_and_come_off_without_adding_up()
    {
        var loadout = new Items.Loadout();
        var lancer = Party.Kit.Lancer;
        loadout.Take(new Items.Reward(100, StableId.Parse("item.armor.patched_coat"), null, false));
        var coat = loadout.Inventory.Items[0];

        loadout.Inventory.Equip(coat.Id, lancer.Id, Items.GearSlot.Armor);
        Assert.True(loadout.Journey.Spend(lancer.Id, Progression.SkillNode.Edge));

        Assert.Equal(115f, loadout.Build(lancer).MaxHealth);
        Assert.Equal(115f, loadout.Build(lancer).MaxHealth);
        Assert.Equal(22f, loadout.Build(lancer).Skill.Damage);
        loadout.Inventory.Unequip(coat.Id);
        loadout.Journey.Refund(lancer.Id);
        Assert.Equal(lancer, loadout.Build(lancer));
    }
}
