using Shardbound.Core.Combat;
using Shardbound.Core.Content;
using Shardbound.Core.Items;
using Shardbound.Core.Saves;
using Shardbound.Core.Story;
using Shardbound.Core.World;
using EffectKind = Shardbound.Core.Content.EffectKind;

namespace Shardbound.Core.Tests;

public class SliceTests
{
    private static StableId Id(string value) => StableId.Parse(value);

    [Fact]
    public void Boss_phases_are_entered_once_and_never_go_back()
    {
        var boss = new BossRules();
        Assert.False(boss.Update(1f));
        Assert.False(boss.Update(0.67f));
        Assert.True(boss.Update(0.66f));
        Assert.False(boss.Update(0.5f));
        Assert.False(boss.Update(1f));
        Assert.Equal(2, boss.Phase);
        Assert.True(boss.Update(0.1f));
        Assert.Equal(3, boss.Phase);
        Assert.False(boss.Update(0f));
    }

    [Fact]
    public void Each_phase_has_its_pattern()
    {
        var boss = new BossRules();
        Assert.All(Enumerable.Range(0, 6).Select(_ => boss.Next()), s => Assert.Equal(BossAttack.Circle, s.Attack));
        boss.Update(0.5f);
        Assert.Equal(BossAttack.Ring, boss.Next().Attack);
        Assert.Equal(BossAttack.Circle, boss.Next().Attack);
        boss.Update(0.2f);
        Assert.Equal(new[] { BossAttack.Circle, BossAttack.Circle, BossAttack.Ring },
            Enumerable.Range(0, 3).Select(_ => boss.Next().Attack));
        Assert.True(BossRules.Hurts(BossAttack.Circle, 50f, 100f));
        Assert.False(BossRules.Hurts(BossAttack.Ring, 50f, 100f));
        Assert.True(BossRules.Hurts(BossAttack.Ring, 150f, 100f));
    }

    [Fact]
    public void The_trail_needs_order_and_finishes_once()
    {
        var story = new StoryState();
        Assert.Equal(1, SecretTrail.Touch(story, 0));
        Assert.Equal(1, SecretTrail.Touch(story, 0));
        Assert.Equal(0, SecretTrail.Touch(story, 2));
        for (var stone = 0; stone < SecretTrail.Stones; stone++)
            SecretTrail.Touch(story, stone);
        Assert.True(SecretTrail.Complete(story));
        Assert.Equal(SecretTrail.Stones, SecretTrail.Touch(story, 0));
    }

    [Fact]
    public void The_pet_heals_a_little_a_limited_number_of_times()
    {
        var pet = new Pet();
        var hero = new Actor(Id("character.h"), Team.Player, 100f);
        Assert.False(pet.Advance(100f, hero));
        CombatRules.ApplyHit(hero, 90f);
        Assert.False(pet.Advance(7.9f, hero));
        Assert.True(pet.Advance(0.2f, hero));
        Assert.Equal(15f, hero.Health);
        for (var i = 0; i < 10; i++)
            pet.Advance(Pet.Every, hero);
        Assert.Equal(Pet.PerFight, pet.Used);
        Assert.Equal(10f + Pet.PerFight * Pet.Heal, hero.Health);
        pet.NewFight();
        Assert.True(pet.Advance(Pet.Every, hero));
    }

    [Fact]
    public void Reforging_and_adopting_pay_once_or_not_at_all()
    {
        var bag = new Inventory(PrototypeContent.Registry);
        var item = bag.Add(Id("item.weapon.worn_edge"))!;
        var realm = new Realm(1);
        Assert.Equal(CraftResult.NoSmith, Crafting.Reforge(bag, realm, item.Id));
        Assert.Equal(RealmResult.RankTooLow, realm.Adopt());

        realm.Join("faction.placeholder.a");
        realm.Accept("faction.placeholder.a");
        realm.FightWon();
        realm.HireSmith();
        Assert.Equal(CraftResult.NotEnoughShards, Crafting.Reforge(bag, realm, item.Id));
        for (var i = 0; i < 9; i++)
            realm.FightWon();
        Assert.Equal(RealmResult.Ok, realm.BuildStorage(bag));
        Assert.Equal(RealmResult.Ok, realm.Adopt());
        Assert.Equal(RealmResult.AlreadyDone, realm.Adopt());
        var before = realm.Shards;
        Assert.Equal(CraftResult.UnknownItem, Crafting.Reforge(bag, realm, 99));
        Assert.Equal(CraftResult.Ok, Crafting.Reforge(bag, realm, item.Id));
        Assert.Equal(CraftResult.AlreadyUpgraded, Crafting.Reforge(bag, realm, item.Id));
        Assert.Equal(before - Crafting.Cost, realm.Shards);
        Assert.Equal(4f, item.Damage);
        Assert.Equal(0f, item.Health);

        var loadout = new Loadout();
        var mine = loadout.Inventory.Add(Id("item.weapon.worn_edge"))!;
        Crafting.Reforge(loadout.Inventory, realm, mine.Id);
        var save = SaveData.Capture(loadout, new Pouch());
        save.Hero = Party.Kit.Lancer.Id.Value;
        save.CaptureRealm(realm);
        Assert.Equal(mine.Upgraded, save.Restore().Loadout.Inventory.Items[0].Upgraded);
        Assert.True(save.RestoreRealm().HasPet);
    }

    [Fact]
    public void There_are_twenty_distinct_inscriptions_and_all_can_drop()
    {
        var enchants = PrototypeContent.Registry.Enchants.ToList();
        Assert.Equal(20, enchants.Count);
        Assert.Equal(20, enchants.Select(e => e.Name).Distinct().Count());
        // No two do the same thing at the same rate.
        Assert.Equal(20, enchants.Select(e => (e.Trigger, e.Effect, e.Value, e.Every)).Distinct().Count());
        var table = PrototypeContent.Registry.Table(PrototypeContent.Runes).Entries.Select(e => e.Id).ToHashSet();
        Assert.All(enchants, e => Assert.Contains(e.Id, table));
        // Nothing needs a target that its trigger never has.
        Assert.DoesNotContain(enchants, e => e.Trigger == Trigger.Dodge
            && e.Effect is EffectKind.BonusDamage or EffectKind.AlternatingDamage);
    }

    [Fact]
    public void Every_inscription_says_what_actually_sets_it_off()
    {
        foreach (var enchant in PrototypeContent.Registry.Enchants)
        {
            var text = enchant.Describe();
            var trigger = enchant.Trigger switch { Trigger.BasicHit => "basic hit", Trigger.SkillHit => "skill hit", _ => "dodge" };
            Assert.StartsWith(enchant.Every == 1 ? $"Each {trigger}" : $"Every {enchant.Every} {trigger}", text);
        }

        Assert.Equal("Every 4 basic hits: heal 6.",
            PrototypeContent.Registry.Enchant(StableId.Parse("enchant.long_breath")).Describe());
    }

    [Fact]
    public void Every_inscription_fires_on_its_trigger_only_and_cannot_chain()
    {
        foreach (var enchant in PrototypeContent.Registry.Enchants)
        {
            var procs = new Procs(new[] { enchant });
            var self = new Actor(Id("character.s"), Team.Player, 1000f, new ResourcePool(1000f, 0f, startEmpty: true));
            var target = new Actor(Id("enemy.t"), Team.Enemy, 1000f);
            CombatRules.ApplyHit(self, 500f);
            var skill = new ActionDef(Id("ability.x"), 0f, 0f, 30f);
            CombatRules.Use(self, skill);
            if (enchant.Effect == EffectKind.AlternatingDamage)
                procs.Fire(Trigger.BasicHit, self, target, skill.Id);

            foreach (var other in Enum.GetValues<Trigger>().Where(t => t != enchant.Trigger && t != Trigger.BasicHit))
                Assert.Empty(procs.Fire(other, self, target, skill.Id));

            var fired = Enumerable.Range(0, enchant.Every).Sum(_ => procs.Fire(enchant.Trigger, self, target, skill.Id).Count);
            Assert.Equal(1, fired);
        }
    }

    [Fact]
    public void Volumes_survive_saving_and_stay_in_range()
    {
        var settings = new Settings { MusicVolume = 0.25f, SfxVolume = 0f };
        var back = Settings.Read(settings.Write());
        Assert.Equal(0.25f, back.MusicVolume);
        Assert.Equal(0f, back.SfxVolume);

        back.MusicVolume = 7f;
        back.SfxVolume = -1f;
        Assert.Equal(1f, back.MusicVolume);
        Assert.Equal(0f, back.SfxVolume);
        back.MusicVolume = float.NaN;
        Assert.Equal(Settings.DefaultMusicVolume, back.MusicVolume);

        back.Restore();
        Assert.Equal(Settings.DefaultSfxVolume, back.SfxVolume);

        // A settings file from before there was sound.
        var old = Settings.Read("{\"Keys\":{\"ability_q\":\"E\"},\"LargeText\":true}");
        Assert.True(old.LargeText);
        Assert.Equal(Settings.DefaultMusicVolume, old.MusicVolume);
    }

    [Fact]
    public void Settings_refuse_clashes_and_survive_damage()
    {
        var settings = new Settings();
        Assert.False(settings.Bind("ability_q", "Space"));
        Assert.False(settings.Bind("ability_q", "Escape"));
        Assert.False(settings.Bind("nothing", "K"));
        Assert.True(settings.Bind("ability_q", "G"));
        settings.LargeText = true;
        var back = Settings.Read(settings.Write());
        Assert.Equal("G", back.Keys["ability_q"]);
        Assert.True(back.LargeText);
        Assert.Equal("Q", Settings.Read("{ broken").Keys["ability_q"]);
        Assert.Equal("Q", Settings.Read("{\"Keys\":{\"ability_q\":\"S\",\"stop\":\"S\"}}").Keys["ability_q"]);
        // From before W, E and R existed: the player's own keys stay, and W's ability moves to a free one.
        var old = Settings.Read("{\"Keys\":{\"ability_q\":\"W\",\"dodge\":\"G\",\"stop\":\"S\"}}").Keys;
        Assert.Equal(("W", "G", "S"), (old["ability_q"], old["dodge"], old["stop"]));
        Assert.Equal(("Q", "E", "R"), (old["ability_w"], old["ability_e"], old["ability_r"]));
        back.Restore();
        Assert.Equal("Q", back.Keys["ability_q"]);
        Assert.False(back.LargeText);
    }
}
