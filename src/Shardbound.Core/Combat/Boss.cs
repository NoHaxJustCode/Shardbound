namespace Shardbound.Core.Combat;

public enum BossAttack
{
    /// <summary>Hurts inside the marked circle.</summary>
    Circle,

    /// <summary>Hurts everywhere except inside the marked circle.</summary>
    Ring,
}

public sealed record BossStrike(BossAttack Attack, float Radius, float Damage, float Windup)
{
    /// <summary>How much of a fighter's walking speed the strike takes, and for how long. Dodging is not slowed.</summary>
    public float Slow { get; init; }

    public float SlowSeconds { get; init; }
}

/// <summary>
/// A boss with one list of strikes for each phase, repeated in order. Phases split its health evenly; each is
/// entered once and never left backwards. Numbers are provisional.
/// </summary>
public sealed class BossRules(IReadOnlyList<IReadOnlyList<BossStrike>> phases)
{
    /// <summary>The Warden's health.</summary>
    public const float Health = 900f;

    private static readonly BossStrike[][] Warden =
    {
        new BossStrike[] { new(BossAttack.Circle, 100f, 25f, 1.0f) },
        // Phase 2 teaches the ring, every other attack.
        new BossStrike[] { new(BossAttack.Ring, 140f, 35f, 1.8f), new(BossAttack.Circle, 130f, 25f, 0.9f) },
        new BossStrike[]
        {
            new(BossAttack.Circle, 140f, 30f, 0.8f), new(BossAttack.Circle, 140f, 30f, 0.8f), new(BossAttack.Ring, 120f, 40f, 1.6f),
        },
    };

    private int _strikes;

    /// <summary>The Warden.</summary>
    public BossRules() : this(Warden)
    {
    }

    public int Phase { get; private set; } = 1;

    /// <summary>Returns true on the one call that moves to a later phase.</summary>
    public bool Update(float healthFraction)
    {
        var due = 1;
        while (due < phases.Count && healthFraction <= (float)(phases.Count - due) / phases.Count)
            due++;
        if (due <= Phase)
            return false;

        Phase = due;
        _strikes = 0;
        return true;
    }

    /// <summary>The next attack of the current phase's pattern.</summary>
    public BossStrike Next() => phases[Phase - 1][_strikes++ % phases[Phase - 1].Count];

    public static bool Hurts(BossAttack attack, float distanceFromCenter, float radius) =>
        attack == BossAttack.Circle ? distanceFromCenter <= radius : distanceFromCenter > radius;
}
