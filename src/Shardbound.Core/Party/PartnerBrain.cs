using Shardbound.Core.Combat;

namespace Shardbound.Core.Party;

public enum PartnerOrder
{
    Stay,
    Follow,
    Approach,
    BasicAttack,
    Skill,
    Dodge,

    /// <summary>Walk out of a marked area when the dodge is not ready.</summary>
    Retreat,
}

/// <summary>What the uncontrolled partner can see this step. Distances are in pixels.</summary>
public readonly record struct PartnerView(
    float ToLeader,
    float ToEnemy,
    float LeaderToEnemy,
    bool EnemyAlive,
    bool InDanger,
    bool DodgeReady,
    bool RushSafe = true);

/// <summary>Chooses only actions the rules would accept, so the partner never spams refused commands.</summary>
public static class PartnerBrain
{
    public const float EngageRange = 450f;
    public const float FollowDistance = 110f;

    /// <summary>The ability to use now, strongest key first, or null if none would connect or is affordable.</summary>
    public static Ability? BestAbility(Actor self, Kit kit, in PartnerView view)
    {
        foreach (var ability in kit.Abilities.Reverse())
        {
            // A rush carries past the enemy, so not while the enemy is about to strike.
            if (ability.Shape == SkillShape.Dash && !view.RushSafe)
                continue;
            if (Useful(self, kit, ability, view.ToEnemy) && CombatRules.CanUse(self, ability.Action) == ActionResult.Ok)
                return ability;
        }

        return null;
    }

    private static bool Useful(Actor self, Kit kit, Ability ability, float toEnemy) => ability.Shape switch
    {
        // Used a little inside full reach so that it connects.
        SkillShape.Ground => toEnemy <= (ability.Action.Range > 0f ? ability.Action.Range : ability.Radius) * 0.8f,
        // A rush closes a gap. A ranged fighter is better off where it stands.
        SkillShape.Dash => kit.Basic.Range < 100f && toEnemy > kit.Basic.Range && toEnemy <= ability.Action.Range * 0.8f,
        // Only worth it once hurt, with the enemy close.
        SkillShape.Self => self.Health < self.MaxHealth * 0.7f && toEnemy <= 200f,
        _ => toEnemy <= ability.Action.Range * 0.8f,
    };

    public static PartnerOrder Choose(Actor self, Kit kit, in PartnerView view)
    {
        if (self.IsDead)
            return PartnerOrder.Stay;
        if (view.InDanger)
            return view.DodgeReady ? PartnerOrder.Dodge : PartnerOrder.Retreat;

        if (!view.EnemyAlive || view.LeaderToEnemy > EngageRange)
            return view.ToLeader > FollowDistance ? PartnerOrder.Follow : PartnerOrder.Stay;

        if (BestAbility(self, kit, view) is not null)
            return PartnerOrder.Skill;

        if (view.ToEnemy > kit.Basic.Range)
            return PartnerOrder.Approach;

        return CombatRules.CanUse(self, kit.Basic) == ActionResult.Ok ? PartnerOrder.BasicAttack : PartnerOrder.Stay;
    }
}
