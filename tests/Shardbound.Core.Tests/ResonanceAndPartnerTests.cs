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

        CombatRules.Use(lancer, Kit.Lancer.Skill);
        Assert.Equal(PartnerOrder.BasicAttack, PartnerBrain.Choose(lancer, Kit.Lancer, View()));

        CombatRules.Use(lancer, Kit.Lancer.Basic);
        Assert.Equal(PartnerOrder.Stay, PartnerBrain.Choose(lancer, Kit.Lancer, View()));
        Assert.Equal(PartnerOrder.Approach, PartnerBrain.Choose(lancer, Kit.Lancer, View(toEnemy: 300f)));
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
