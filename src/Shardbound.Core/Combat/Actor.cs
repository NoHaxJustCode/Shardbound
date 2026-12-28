namespace Shardbound.Core.Combat;

public enum Team
{
    Player,
    Enemy,
}

/// <summary>A spendable resource such as mana. It refills over time up to its maximum.</summary>
public sealed class ResourcePool
{
    public ResourcePool(float max, float regenPerSecond)
    {
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(max);
        ArgumentOutOfRangeException.ThrowIfNegative(regenPerSecond);
        Max = Current = max;
        RegenPerSecond = regenPerSecond;
    }

    public float Max { get; }
    public float RegenPerSecond { get; }
    public float Current { get; private set; }

    internal void Spend(float amount) => Current -= amount;

    internal void Regenerate(float seconds) => Current = MathF.Min(Max, Current + RegenPerSecond * seconds);
}

/// <summary>Health, resource and cooldowns of one fighter. Only <see cref="CombatRules"/> changes them.</summary>
public sealed class Actor
{
    private readonly Dictionary<StableId, float> _cooldowns = new();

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

    internal void Advance(float seconds)
    {
        if (IsDead)
            return;

        Resource?.Regenerate(seconds);
        foreach (var ability in _cooldowns.Keys.ToArray())
            _cooldowns[ability] = MathF.Max(0f, _cooldowns[ability] - seconds);
    }
}
