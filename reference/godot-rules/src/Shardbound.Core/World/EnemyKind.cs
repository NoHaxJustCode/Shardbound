namespace Shardbound.Core.World;

/// <summary>
/// One of the small enemies that stand with a stronger one. A new kind is a new entry here; only a new way of
/// fighting needs code. Numbers are provisional.
/// </summary>
/// <param name="Reach">How near it comes before it acts.</param>
/// <param name="Radius">The size of the mark it leaves on the ground.</param>
public sealed record EnemyKind(
    string Id, string Name, float Health, float Damage, float Speed, float Reach, float Radius, float Windup, float Recovery)
{
    /// <summary>Backs away from anyone nearer than this.</summary>
    public float KeepsAway { get; init; }

    /// <summary>Marks the ground around itself, and is gone once it goes off.</summary>
    public bool Bursts { get; init; }

    /// <summary>Instead of striking, gives this share of their health back to everyone hurt inside its mark.</summary>
    public float Mends { get; init; }

    /// <summary>Runs up and swipes.</summary>
    public static readonly EnemyKind Shardling = new("shardling", "Shardling", 60, 8, 180, 60, 50, 0.7f, 1.1f);

    /// <summary>Marks the ground under someone from far off, and will not be cornered.</summary>
    public static readonly EnemyKind Spitter = new("spitter", "Spitter", 45, 10, 150, 380, 60, 1.1f, 1.6f) { KeepsAway = 240 };

    /// <summary>Slow to go off, but best put down, or left behind, before it does.</summary>
    public static readonly EnemyKind Burster = new("burster", "Burster", 40, 22, 200, 60, 110, 1.1f, 1f) { Bursts = true };

    /// <summary>Harmless itself, and the first one to go for.</summary>
    public static readonly EnemyKind Mender = new("mender", "Mender", 70, 0, 150, 420, 300, 2f, 3f) { KeepsAway = 200, Mends = 0.08f };

    public static readonly IReadOnlyList<EnemyKind> All = new[] { Shardling, Spitter, Burster, Mender };
}
