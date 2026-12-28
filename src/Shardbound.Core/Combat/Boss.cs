namespace Shardbound.Core.Combat;

public enum BossAttack
{
    /// <summary>Hurts inside the marked circle.</summary>
    Circle,

    /// <summary>Hurts everywhere except inside the marked circle.</summary>
    Ring,
}

public sealed record BossStrike(BossAttack Attack, float Radius, float Damage, float Windup);

/// <summary>
/// The placeholder boss: three phases by health, each entered once and never left backwards. Numbers are
/// provisional.
/// </summary>
public sealed class BossRules
{
    public const float Health = 900f;

    private int _strikes;

    public int Phase { get; private set; } = 1;

    /// <summary>Returns true on the one call that moves to a later phase.</summary>
    public bool Update(float healthFraction)
    {
        var due = healthFraction > 2f / 3f ? 1 : healthFraction > 1f / 3f ? 2 : 3;
        if (due <= Phase)
            return false;

        Phase = due;
        _strikes = 0;
        return true;
    }

    /// <summary>The next attack of the current phase's pattern.</summary>
    public BossStrike Next()
    {
        var turn = _strikes++;
        return Phase switch
        {
            1 => new(BossAttack.Circle, 100f, 25f, 1.0f),
            // Phase 2 teaches the ring, every other attack.
            2 => turn % 2 == 0 ? new(BossAttack.Ring, 140f, 35f, 1.8f) : new(BossAttack.Circle, 130f, 25f, 0.9f),
            _ => turn % 3 == 2 ? new(BossAttack.Ring, 120f, 40f, 1.6f) : new(BossAttack.Circle, 140f, 30f, 0.8f),
        };
    }

    public static bool Hurts(BossAttack attack, float distanceFromCenter, float radius) =>
        attack == BossAttack.Circle ? distanceFromCenter <= radius : distanceFromCenter > radius;
}
