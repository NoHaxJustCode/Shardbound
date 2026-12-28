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
    bool DodgeReady);

/// <summary>Chooses only actions the rules would accept, so the partner never spams refused commands.</summary>
public static class PartnerBrain
{
    public const float EngageRange = 450f;
    public const float FollowDistance = 110f;

    public static PartnerOrder Choose(Actor self, Kit kit, in PartnerView view)
    {
        if (self.IsDead)
            return PartnerOrder.Stay;
        if (view.InDanger)
            return view.DodgeReady ? PartnerOrder.Dodge : PartnerOrder.Retreat;

        if (!view.EnemyAlive || view.LeaderToEnemy > EngageRange)
            return view.ToLeader > FollowDistance ? PartnerOrder.Follow : PartnerOrder.Stay;

        // Used a little inside full range so that it connects.
        var skillReach = kit.Skill.Range * 0.8f;
        if (view.ToEnemy <= skillReach && CombatRules.CanUse(self, kit.Skill) == ActionResult.Ok)
            return PartnerOrder.Skill;

        if (view.ToEnemy > kit.Basic.Range)
            return PartnerOrder.Approach;

        return CombatRules.CanUse(self, kit.Basic) == ActionResult.Ok ? PartnerOrder.BasicAttack : PartnerOrder.Stay;
    }
}
