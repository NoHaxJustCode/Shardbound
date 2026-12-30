namespace Shardbound.Core.Combat;

/// <summary>What an attack or ability costs and does. All numbers are provisional tuning.</summary>
public sealed record ActionDef(StableId Id, float Damage, float Range, float Cooldown, float Cost = 0f)
{
    /// <summary>Resonance mark this action leaves on what it hits.</summary>
    public string? Applies { get; init; }

    /// <summary>Resonance tag that can set off a mark already on the target.</summary>
    public string? Tag { get; init; }

    /// <summary>How much of its speed a target loses when hit, from 0 to 1, and for how long.</summary>
    public float Slow { get; init; }
    public float SlowSeconds { get; init; }

    /// <summary>Damage the user can absorb after using this, and for how long.</summary>
    public float Shield { get; init; }
    public float ShieldSeconds { get; init; }
}

public enum ActionResult
{
    Ok,
    ActorDead,
    TargetDead,
    InvalidTarget,
    OutOfRange,
    OnCooldown,
    NotEnoughResource,
}

public readonly record struct HitResult(float Damage, bool Killed);

/// <summary>The single path by which players and AI act. A rejected action changes nothing.</summary>
public static class CombatRules
{
    // Absorbs float error so that a cooldown counted down in fixed steps ends on time.
    private const float Tolerance = 0.0001f;

    /// <summary>Checks whether the action could be used now, without using it.</summary>
    public static ActionResult CanUse(Actor actor, ActionDef action)
    {
        if (actor.IsDead)
            return ActionResult.ActorDead;
        if (actor.CooldownRemaining(action.Id) > Tolerance)
            return ActionResult.OnCooldown;
        if (action.Cost > 0f && (actor.Resource is null || actor.Resource.Current < action.Cost))
            return ActionResult.NotEnoughResource;

        return ActionResult.Ok;
    }

    /// <summary>Pays the cost and starts the cooldown. Hits are applied separately, when something connects.</summary>
    public static ActionResult Use(Actor actor, ActionDef action)
    {
        var result = CanUse(actor, action);
        if (result != ActionResult.Ok)
            return result;

        if (action.Cost > 0f)
            actor.Resource!.Spend(action.Cost);
        actor.StartCooldown(action.Id, action.Cooldown);
        if (action.Shield > 0f)
            actor.SetShield(action.Shield, action.ShieldSeconds);
        return ActionResult.Ok;
    }

    /// <summary>A targeted attack: validates the target and range, then uses the action and applies damage.</summary>
    public static ActionResult Attack(Actor attacker, Actor target, ActionDef action, float distance, out HitResult hit)
    {
        hit = default;
        ArgumentOutOfRangeException.ThrowIfNegative(action.Damage);
        if (attacker.IsDead)
            return ActionResult.ActorDead;
        if (ReferenceEquals(attacker, target) || attacker.Team == target.Team)
            return ActionResult.InvalidTarget;
        if (target.IsDead)
            return ActionResult.TargetDead;
        if (distance > action.Range)
            return ActionResult.OutOfRange;

        var result = Use(attacker, action);
        if (result == ActionResult.Ok)
            hit = ApplyHit(target, action.Damage);
        return result;
    }

    /// <summary>Damage from something that has connected. Killed is true only for the blow that kills.</summary>
    public static HitResult ApplyHit(Actor target, float damage)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(damage);
        if (target.IsDead)
            return default;

        var before = target.Health;
        target.TakeDamage(damage);
        return new HitResult(before - target.Health, target.IsDead);
    }

    /// <summary>Slows a fighter's walk. The dead are left alone.</summary>
    public static void Slow(Actor target, float fraction, float seconds)
    {
        if (fraction > 0f && !target.IsDead)
            target.SetSlow(fraction, seconds);
    }

    /// <summary>
    /// A connecting hit from an action: its damage, then at most one Resonance reaction. The bonus is plain
    /// damage that carries no tag and leaves no mark, so a chain can never feed itself.
    /// </summary>
    public static StrikeResult Strike(ActionDef action, Actor target)
    {
        if (target.IsDead)
            return default;

        var hit = ApplyHit(target, action.Damage);
        var bonus = default(HitResult);
        if (target.Mark is { } mark && action.Tag is { } tag && target.CanResonate
            && Resonance.TryGetBonus(mark, tag, out var amount))
        {
            target.ConsumeMark(Resonance.Lockout);
            bonus = ApplyHit(target, amount);
        }
        else if (action.Applies is { } applies && !target.IsDead)
        {
            target.SetMark(applies, Resonance.MarkSeconds);
        }

        Slow(target, action.Slow, action.SlowSeconds);

        return new StrikeResult(hit, bonus);
    }

    /// <summary>Resource earned by fighting, such as on a landed basic attack.</summary>
    public static void Gain(Actor actor, float amount)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(amount);
        if (!actor.IsDead)
            actor.Resource?.Gain(amount);
    }

    /// <summary>Restores health, never above the maximum and never to the dead.</summary>
    public static void Heal(Actor actor, float amount)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(amount);
        if (!actor.IsDead)
            actor.Restore(amount);
    }

    /// <summary>Shortens one running cooldown.</summary>
    public static void Refund(Actor actor, StableId ability, float seconds)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(seconds);
        if (!actor.IsDead && actor.CooldownRemaining(ability) > 0f)
            actor.StartCooldown(ability, MathF.Max(0f, actor.CooldownRemaining(ability) - seconds));
    }

    public static void Advance(Actor actor, float seconds)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(seconds);
        actor.Advance(seconds);
    }
}
