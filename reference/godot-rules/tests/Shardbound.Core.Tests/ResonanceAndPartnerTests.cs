using Shardbound.Core.Combat;
using Shardbound.Core.Party;

namespace Shardbound.Core.Tests;

public class ResonanceAndPartnerTests
{
    private static Actor Foe(float health = 500f) => new(StableId.Parse("enemy.foe"), Team.Enemy, health);

    private static Actor Fighter(Kit kit) => new(
        kit.Id, Team.Player, kit.MaxHealth,
        new ResourcePool(kit.MaxResource, kit.ResourcePerSecond, kit.StartsEmpty));

    [Fact]
    public void Lance_mark_and_cleave_react_exactly_once()
    {
        var foe = Foe();
        CombatRules.Strike(Kit.Lancer.Skill, foe);
        Assert.Equal(Resonance.Brittle, foe.Mark);

        var first = CombatRules.Strike(Kit.Blade.Skill, foe);
        var second = CombatRules.Strike(Kit.Blade.Skill, foe);

        Assert.True(first.Resonated);
        Assert.Equal(45f, first.Damage);
        Assert.False(second.Resonated);
        Assert.Null(foe.Mark);
    }

    [Fact]
    public void Incompatible_actions_do_not_react()
    {
        var foe = Foe();
        CombatRules.Strike(Kit.Lancer.Skill, foe);

        Assert.False(CombatRules.Strike(Kit.Lancer.Skill, foe).Resonated);
        Assert.False(CombatRules.Strike(Kit.Blade.Basic, foe).Resonated);
        Assert.Equal(Resonance.Brittle, foe.Mark);
    }

    [Fact]
    public void Marks_expire_and_reactions_are_rate_limited()
    {
        var foe = Foe();
        CombatRules.Strike(Kit.Lancer.Skill, foe);
        CombatRules.Advance(foe, Resonance.MarkSeconds);
        Assert.False(CombatRules.Strike(Kit.Blade.Skill, foe).Resonated);

        CombatRules.Strike(Kit.Lancer.Skill, foe);
        Assert.True(CombatRules.Strike(Kit.Blade.Skill, foe).Resonated);
        CombatRules.Strike(Kit.Lancer.Skill, foe);
        Assert.False(CombatRules.Strike(Kit.Blade.Skill, foe).Resonated);
    }

    [Fact]
    public void Resources_are_independent_and_the_blade_earns_its_own()
    {
        var (lancer, blade) = (Fighter(Kit.Lancer), Fighter(Kit.Blade));
        Assert.Equal(ActionResult.NotEnoughResource, CombatRules.CanUse(blade, Kit.Blade.Skill));

        CombatRules.Gain(blade, 40f);
        Assert.Equal(ActionResult.Ok, CombatRules.Use(blade, Kit.Blade.Skill));
        Assert.Equal(0f, blade.Resource!.Current);
        Assert.Equal(100f, lancer.Resource!.Current);
    }

    private static PartnerView View(
        float toLeader = 50f, float toEnemy = 100f, float leaderToEnemy = 100f,
        bool alive = true, bool danger = false, bool dodge = true) =>
        new(toLeader, toEnemy, leaderToEnemy, alive, danger, dodge);

    [Fact]
    public void Partner_picks_only_legal_actions()
    {
        var lancer = Fighter(Kit.Lancer);
        Assert.Equal(PartnerOrder.Skill, PartnerBrain.Choose(lancer, Kit.Lancer, View()));

        while (PartnerBrain.BestAbility(lancer, Kit.Lancer, View()) is { } ability)
            Assert.Equal(ActionResult.Ok, CombatRules.Use(lancer, ability.Action));
        Assert.Equal(PartnerOrder.BasicAttack, PartnerBrain.Choose(lancer, Kit.Lancer, View()));

        CombatRules.Use(lancer, Kit.Lancer.Basic);
        Assert.Equal(PartnerOrder.Stay, PartnerBrain.Choose(lancer, Kit.Lancer, View()));
        Assert.Equal(PartnerOrder.Approach, PartnerBrain.Choose(lancer, Kit.Lancer, View(toEnemy: 300f)));
    }

    [Fact]
    public void Partner_picks_abilities_that_fit_the_moment()
    {
        var lancer = Fighter(Kit.Lancer);
        Assert.Equal("Starfall", PartnerBrain.BestAbility(lancer, Kit.Lancer, View())!.Name);
        CombatRules.Use(lancer, Kit.Lancer.Extras[2].Action);
        // Never Vault, which would carry a ranged fighter into the enemy.
        Assert.Equal("Shatterfield", PartnerBrain.BestAbility(lancer, Kit.Lancer, View())!.Name);
        Assert.Null(PartnerBrain.BestAbility(lancer, Kit.Lancer, View(toEnemy: 440f)));

        var blade = Fighter(Kit.Blade);
        Assert.Null(PartnerBrain.BestAbility(blade, Kit.Blade, View(toEnemy: 40f)));
        Assert.Equal("Lunge", PartnerBrain.BestAbility(blade, Kit.Blade, View(toEnemy: 150f))!.Name);
        Assert.Null(PartnerBrain.BestAbility(blade, Kit.Blade, View(toEnemy: 150f) with { RushSafe = false }));
        CombatRules.Gain(blade, 20f);
        Assert.Null(PartnerBrain.BestAbility(blade, Kit.Blade, View(toEnemy: 40f)));
        CombatRules.ApplyHit(blade, 60f);
        Assert.Equal("Guard", PartnerBrain.BestAbility(blade, Kit.Blade, View(toEnemy: 40f))!.Name);
    }

    [Fact]
    public void A_shield_absorbs_first_never_adds_up_and_runs_out()
    {
        var guard = Kit.Blade.Extras[0].Action;
        var blade = Fighter(Kit.Blade);
        CombatRules.Gain(blade, 100f);
        Assert.Equal(ActionResult.Ok, CombatRules.Use(blade, guard));

        Assert.Equal(0f, CombatRules.ApplyHit(blade, 25f).Damage);
        Assert.Equal(15f, blade.Shield);
        Assert.Equal(10f, CombatRules.ApplyHit(blade, 25f).Damage);
        Assert.Equal(blade.MaxHealth - 10f, blade.Health);

        CombatRules.Advance(blade, guard.Cooldown);
        CombatRules.Use(blade, guard);
        Assert.Equal(guard.Shield, blade.Shield);
        CombatRules.Advance(blade, guard.ShieldSeconds);
        Assert.Equal(0f, blade.Shield);
    }

    [Fact]
    public void A_slow_wears_off_and_the_stronger_one_wins()
    {
        var target = Fighter(Kit.Lancer);
        CombatRules.Strike(new ActionDef(StableId.Parse("ability.test.a"), 1f, 1f, 1f) { Slow = 0.5f, SlowSeconds = 1f }, target);
        CombatRules.Strike(new ActionDef(StableId.Parse("ability.test.b"), 1f, 1f, 1f) { Slow = 0.2f, SlowSeconds = 9f }, target);
        Assert.Equal(0.5f, target.SpeedFactor);
        CombatRules.Advance(target, 1f);
        Assert.Equal(1f, target.SpeedFactor);
    }

    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public void Each_kit_can_mark_and_shatter_alone(bool lancer)
    {
        var kit = lancer ? Kit.Lancer : Kit.Blade;
        Assert.Equal(4, kit.Abilities.Count);
        Assert.Equal(4, kit.Abilities.Select(a => a.Action.Id).Distinct().Count());
        Assert.Contains(kit.Abilities, a => a.Action.Applies == Resonance.Brittle);
        Assert.Contains(kit.Abilities, a => a.Action.Tag == Resonance.Impact);
        // No single ability may set up and shatter by itself, or it would feed itself.
        Assert.DoesNotContain(kit.Abilities, a => a.Action.Applies is not null && a.Action.Tag is not null);
        Assert.All(kit.Abilities, a => Assert.True(a.Action.Cost <= kit.MaxResource));
    }

    [Fact]
    public void Partner_follows_without_a_target_and_dodges_danger()
    {
        var blade = Fighter(Kit.Blade);
        Assert.Equal(PartnerOrder.Follow, PartnerBrain.Choose(blade, Kit.Blade, View(toLeader: 300f, alive: false)));
        Assert.Equal(PartnerOrder.Stay, PartnerBrain.Choose(blade, Kit.Blade, View(alive: false)));
        Assert.Equal(PartnerOrder.Follow, PartnerBrain.Choose(blade, Kit.Blade, View(toLeader: 300f, leaderToEnemy: 900f)));
        Assert.Equal(PartnerOrder.Dodge, PartnerBrain.Choose(blade, Kit.Blade, View(danger: true)));
        Assert.Equal(PartnerOrder.Retreat, PartnerBrain.Choose(blade, Kit.Blade, View(danger: true, dodge: false)));
    }
}
