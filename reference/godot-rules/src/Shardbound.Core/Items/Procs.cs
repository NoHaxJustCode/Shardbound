using Shardbound.Core.Combat;
using Shardbound.Core.Content;

namespace Shardbound.Core.Items;

/// <summary>
/// One fighter's active inscriptions. Effects change health, resource and cooldowns directly and never raise a
/// trigger themselves, so nothing can chain. The same inscription on two items counts once.
/// </summary>
public sealed class Procs
{
    private readonly IReadOnlyList<EnchantDef> _active;
    private readonly Dictionary<StableId, int> _counts = new();
    private bool _basicSinceSkill;

    public Procs(IEnumerable<EnchantDef> active) => _active = active.DistinctBy(enchant => enchant.Id).ToList();

    /// <summary>Call once for each thing that happened. Returns the names of the inscriptions that fired.</summary>
    /// <param name="refundable">The ability whose cooldown a refund shortens.</param>
    public IReadOnlyList<string> Fire(Trigger trigger, Actor self, Actor? target, StableId refundable)
    {
        var fired = new List<string>();
        if (self.IsDead)
            return fired;

        foreach (var enchant in _active)
        {
            if (enchant.Trigger != trigger)
                continue;
            if (enchant.Effect == EffectKind.AlternatingDamage && !_basicSinceSkill)
                continue;

            var count = _counts.GetValueOrDefault(enchant.Id) + 1;
            _counts[enchant.Id] = count % enchant.Every;
            if (count < enchant.Every)
                continue;

            switch (enchant.Effect)
            {
                case EffectKind.BonusDamage or EffectKind.AlternatingDamage:
                    if (target is null || target.IsDead)
                        continue;
                    CombatRules.ApplyHit(target, enchant.Value);
                    break;
                case EffectKind.Resource:
                    CombatRules.Gain(self, enchant.Value);
                    break;
                case EffectKind.Heal:
                    CombatRules.Heal(self, enchant.Value);
                    break;
                case EffectKind.CooldownRefund:
                    CombatRules.Refund(self, refundable, enchant.Value);
                    break;
            }

            fired.Add(enchant.Name);
        }

        if (trigger == Trigger.BasicHit)
            _basicSinceSkill = true;
        else if (trigger == Trigger.SkillHit)
            _basicSinceSkill = false;

        return fired;
    }
}
