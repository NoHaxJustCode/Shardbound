namespace Shardbound.Core.Combat;

public enum EnemyPhase
{
    Idle,
    Chase,
    Windup,
    Recover,
}

public enum EnemyOrder
{
    None,
    StartWindup,
    Strike,
}

/// <summary>A melee enemy: notice, chase, wind up in plain sight, strike, recover. Numbers are provisional.</summary>
public sealed class EnemyBrain
{
    private const float Tolerance = 0.0001f;

    private readonly float _aggroRange;
    private readonly float _attackRange;
    private float _windup;
    private readonly float _recovery;
    private float _remaining;

    public EnemyBrain(float aggroRange, float attackRange, float windup, float recovery)
    {
        _aggroRange = aggroRange;
        _attackRange = attackRange;
        _windup = windup;
        _recovery = recovery;
    }

    public EnemyPhase Phase { get; private set; }

    /// <summary>How far through the wind-up, from 0 to 1.</summary>
    public float WindupProgress => Phase == EnemyPhase.Windup ? Math.Clamp(1f - _remaining / _windup, 0f, 1f) : 0f;

    /// <summary>Sets how long this and later wind-ups take, for enemies whose attacks differ.</summary>
    public void SetWindup(float seconds)
    {
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(seconds);
        _windup = seconds;
        if (Phase == EnemyPhase.Windup)
            _remaining = seconds;
    }

    public void Reset() => Phase = EnemyPhase.Idle;

    /// <summary>Being hurt gives the attacker away, even from beyond sight range.</summary>
    public void Alert()
    {
        if (Phase == EnemyPhase.Idle)
            Phase = EnemyPhase.Chase;
    }

    public EnemyOrder Tick(float delta, float distanceToTarget, bool alive, bool targetAlive)
    {
        if (!alive || !targetAlive)
        {
            Phase = EnemyPhase.Idle;
            return EnemyOrder.None;
        }

        switch (Phase)
        {
            case EnemyPhase.Idle:
                if (distanceToTarget <= _aggroRange)
                    Phase = EnemyPhase.Chase;
                break;

            case EnemyPhase.Chase:
                if (distanceToTarget <= _attackRange)
                {
                    Phase = EnemyPhase.Windup;
                    _remaining = _windup;
                    return EnemyOrder.StartWindup;
                }

                break;

            case EnemyPhase.Windup:
                _remaining -= delta;
                if (_remaining <= Tolerance)
                {
                    Phase = EnemyPhase.Recover;
                    _remaining = _recovery;
                    return EnemyOrder.Strike;
                }

                break;

            case EnemyPhase.Recover:
                _remaining -= delta;
                if (_remaining <= Tolerance)
                    Phase = EnemyPhase.Chase;
                break;
        }

        return EnemyOrder.None;
    }
}
