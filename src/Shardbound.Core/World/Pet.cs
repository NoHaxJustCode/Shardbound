using Shardbound.Core.Combat;

namespace Shardbound.Core.World;

/// <summary>
/// A helper, not a party member: it never moves, fights or takes input. In a fight it restores a little health
/// now and then, a limited number of times. Numbers are provisional.
/// </summary>
public sealed class Pet
{
    public const float Every = 8f;
    public const float Heal = 5f;
    public const int PerFight = 5;

    private float _wait = Every;

    public int Used { get; private set; }

    public void NewFight()
    {
        _wait = Every;
        Used = 0;
    }

    /// <summary>Call while the fight is on. Returns true when it helped.</summary>
    public bool Advance(float seconds, Actor hero)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(seconds);
        // The clock only runs while there is something to mend, so nothing is wasted.
        if (Used >= PerFight || hero.IsDead || hero.Health >= hero.MaxHealth)
            return false;

        if ((_wait -= seconds) > 0f)
            return false;

        _wait = Every;
        Used++;
        CombatRules.Heal(hero, Heal);
        return true;
    }
}
