namespace Shardbound.Core.Combat;

public enum Team
{
    Player,
    Enemy,
}

/// <summary>A spendable resource such as mana. It refills over time up to its maximum.</summary>
public sealed class ResourcePool
{
    public ResourcePool(float max, float regenPerSecond, bool startEmpty = false)
    {
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(max);
        ArgumentOutOfRangeException.ThrowIfNegative(regenPerSecond);
        Max = max;
        Current = startEmpty ? 0f : max;
        RegenPerSecond = regenPerSecond;
    }

    public float Max { get; }
    public float RegenPerSecond { get; }
    public float Current { get; private set; }

    internal void Spend(float amount) => Current -= amount;

    internal void Gain(float amount) => Current = MathF.Min(Max, Current + amount);

    internal void Regenerate(float seconds) => Current = MathF.Min(Max, Current + RegenPerSecond * seconds);
}

/// <summary>Health, resource and cooldowns of one fighter. Only <see cref="CombatRules"/> changes them.</summary>
public sealed class Actor
{
    private readonly Dictionary<StableId, float> _cooldowns = new();

    /// <summary>The Resonance mark this actor carries, if any, and how long it has left.</summary>
    public string? Mark { get; private set; }

    private float _markRemaining;
    private float _resonanceLockout;

    public bool CanResonate => _resonanceLockout <= 0f;

    /// <summary>Damage that will be absorbed before health is touched.</summary>
    public float Shield { get; private set; }

    private float _shieldRemaining;
    private float _slow;
    private float _slowRemaining;

    /// <summary>1 at full speed, less while slowed.</summary>
    public float SpeedFactor => 1f - _slow;

    /// <summary>A new shield replaces a smaller one; shields never add up.</summary>
    internal void SetShield(float amount, float seconds)
    {
        if (amount < Shield)
            return;

        Shield = amount;
        _shieldRemaining = seconds;
    }

    /// <summary>The stronger slow wins; slows never add up.</summary>
    internal void SetSlow(float fraction, float seconds)
    {
        if (fraction < _slow)
            return;

        _slow = Math.Clamp(fraction, 0f, 1f);
        _slowRemaining = seconds;
    }

    internal void SetMark(string mark, float seconds)
    {
        Mark = mark;
        _markRemaining = seconds;
    }

    internal void ConsumeMark(float lockout)
    {
        Mark = null;
        _markRemaining = 0f;
        _resonanceLockout = lockout;
    }

    public Actor(StableId id, Team team, float maxHealth, ResourcePool? resource = null)
    {
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(maxHealth);
        Id = id;
        Team = team;
        MaxHealth = Health = maxHealth;
        Resource = resource;
    }

    public StableId Id { get; }
    public Team Team { get; }
    public float MaxHealth { get; }
    public float Health { get; private set; }
    public ResourcePool? Resource { get; }
    public bool IsDead => Health <= 0f;

    public float CooldownRemaining(StableId ability) => _cooldowns.GetValueOrDefault(ability);

    internal void StartCooldown(StableId ability, float seconds) => _cooldowns[ability] = seconds;

    internal void TakeDamage(float amount)
    {
        var absorbed = MathF.Min(Shield, amount);
        Shield -= absorbed;
        Health = MathF.Max(0f, Health - (amount - absorbed));
    }

    internal void Restore(float amount) => Health = MathF.Min(MaxHealth, Health + amount);

    internal void Advance(float seconds)
    {
        if (IsDead)
            return;

        Resource?.Regenerate(seconds);
        _resonanceLockout = MathF.Max(0f, _resonanceLockout - seconds);
        if (Shield > 0f && (_shieldRemaining -= seconds) <= 0f)
            Shield = 0f;
        if (_slow > 0f && (_slowRemaining -= seconds) <= 0f)
            _slow = 0f;
        if (Mark is not null && (_markRemaining -= seconds) <= 0f)
            Mark = null;
        foreach (var ability in _cooldowns.Keys.ToArray())
            _cooldowns[ability] = MathF.Max(0f, _cooldowns[ability] - seconds);
    }
}
