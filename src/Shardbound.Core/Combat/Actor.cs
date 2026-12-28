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

    internal void TakeDamage(float amount) => Health = MathF.Max(0f, Health - amount);

    internal void Restore(float amount) => Health = MathF.Min(MaxHealth, Health + amount);

    internal void Advance(float seconds)
    {
        if (IsDead)
            return;

        Resource?.Regenerate(seconds);
        _resonanceLockout = MathF.Max(0f, _resonanceLockout - seconds);
        if (Mark is not null && (_markRemaining -= seconds) <= 0f)
            Mark = null;
        foreach (var ability in _cooldowns.Keys.ToArray())
            _cooldowns[ability] = MathF.Max(0f, _cooldowns[ability] - seconds);
    }
}
