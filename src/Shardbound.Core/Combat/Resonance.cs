namespace Shardbound.Core.Combat;

public readonly record struct StrikeResult(HitResult Hit, HitResult Bonus)
{
    public float Damage => Hit.Damage + Bonus.Damage;
    public bool Killed => Hit.Killed || Bonus.Killed;
    public bool Resonated => Bonus.Damage > 0f;
}

/// <summary>The interaction table: which mark reacts to which tag. Numbers are provisional.</summary>
public static class Resonance
{
    public const string Brittle = "brittle";
    public const string Impact = "impact";
    public const float MarkSeconds = 3f;

    /// <summary>Time before the same target can react again.</summary>
    public const float Lockout = 1f;

    public static bool TryGetBonus(string mark, string tag, out float damage)
    {
        damage = (mark, tag) switch
        {
            (Brittle, Impact) => 15f,
            _ => 0f,
        };
        return damage > 0f;
    }
}
