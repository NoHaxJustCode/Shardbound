using Shardbound.Core.Combat;

namespace Shardbound.Core.Tests;

public class CombatRulesTests
{
    private static readonly ActionDef Swing = new(StableId.Parse("ability.test.swing"), 10f, 100f, 0.5f);
    private static readonly ActionDef Bolt = new(StableId.Parse("ability.test.bolt"), 25f, 300f, 2f, Cost: 40f);

    private static Actor Hero(float mana = 100f) =>
        new(StableId.Parse("character.hero"), Team.Player, 100f, new ResourcePool(mana, 10f));

    private static Actor Foe(float health = 30f) => new(StableId.Parse("enemy.foe"), Team.Enemy, health);

    [Fact]
    public void Valid_attack_damages_once_and_starts_the_cooldown()
    {
        var (hero, foe) = (Hero(), Foe());

        Assert.Equal(ActionResult.Ok, CombatRules.Attack(hero, foe, Swing, 100f, out var hit));
        Assert.Equal(new HitResult(10f, false), hit);
        Assert.Equal(ActionResult.OnCooldown, CombatRules.Attack(hero, foe, Swing, 100f, out _));
        Assert.Equal(20f, foe.Health);
    }

    [Fact]
    public void Rejected_attacks_change_nothing()
    {
        var (hero, foe) = (Hero(), Foe());

        Assert.Equal(ActionResult.OutOfRange, CombatRules.Attack(hero, foe, Swing, 101f, out _));
        Assert.Equal(ActionResult.InvalidTarget, CombatRules.Attack(hero, hero, Swing, 0f, out _));
        Assert.Equal(ActionResult.InvalidTarget, CombatRules.Attack(hero, Hero(), Swing, 0f, out _));
        Assert.Equal(30f, foe.Health);
        Assert.Equal(100f, hero.Health);
        Assert.Equal(0f, hero.CooldownRemaining(Swing.Id));
    }

    [Fact]
    public void Death_is_reported_once_and_health_stops_at_zero()
    {
        var foe = Foe(15f);

        Assert.Equal(new HitResult(10f, false), CombatRules.ApplyHit(foe, 10f));
        Assert.Equal(new HitResult(5f, true), CombatRules.ApplyHit(foe, 10f));
        Assert.Equal(default, CombatRules.ApplyHit(foe, 10f));
        Assert.Equal(0f, foe.Health);
        Assert.Equal(ActionResult.TargetDead, CombatRules.Attack(Hero(), foe, Swing, 0f, out _));
    }

    [Fact]
    public void Dead_attackers_and_bad_definitions_change_nothing()
    {
        var (hero, foe) = (Hero(), Foe());

        Assert.Throws<ArgumentOutOfRangeException>(
            () => CombatRules.Attack(hero, foe, Bolt with { Damage = -1f }, 0f, out _));
        Assert.Equal(100f, hero.Resource!.Current);
        Assert.Equal(0f, hero.CooldownRemaining(Bolt.Id));

        CombatRules.ApplyHit(hero, 1000f);
        Assert.Equal(ActionResult.ActorDead, CombatRules.Attack(hero, foe, Swing, 0f, out _));
        Assert.Equal(30f, foe.Health);
    }

    [Fact]
    public void The_dead_cannot_act_or_regenerate()
    {
        var hero = Hero();
        CombatRules.Use(hero, Bolt);
        CombatRules.ApplyHit(hero, 1000f);
        CombatRules.Advance(hero, 10f);

        Assert.Equal(ActionResult.ActorDead, CombatRules.Use(hero, Swing));
        Assert.Equal(60f, hero.Resource!.Current);
    }

    [Fact]
    public void Cost_is_paid_once_and_shortage_is_rejected()
    {
        var hero = Hero(50f);

        Assert.Equal(ActionResult.Ok, CombatRules.Use(hero, Bolt));
        Assert.Equal(10f, hero.Resource!.Current);
        CombatRules.Advance(hero, 2f);
        Assert.Equal(ActionResult.NotEnoughResource, CombatRules.Use(hero, Bolt));
        Assert.Equal(0f, hero.CooldownRemaining(Bolt.Id));
        Assert.Equal(30f, hero.Resource.Current, 3);
    }

    [Theory]
    [InlineData(30)]
    [InlineData(60)]
    [InlineData(120)]
    public void Cooldown_ends_on_time_at_any_step_rate(int rate)
    {
        var hero = Hero();
        CombatRules.Use(hero, Bolt);

        for (var i = 0; i < rate * 2 - 1; i++)
            CombatRules.Advance(hero, 1f / rate);
        Assert.Equal(ActionResult.OnCooldown, CombatRules.CanUse(hero, Bolt));

        CombatRules.Advance(hero, 1f / rate);
        Assert.Equal(ActionResult.Ok, CombatRules.CanUse(hero, Bolt));
    }
}
