using Shardbound.Core.Content;
using Shardbound.Core.Party;
using Shardbound.Core.Progression;

namespace Shardbound.Core.Items;

/// <summary>Everything the party has earned, and what it makes of a character's kit. Lives for one session.</summary>
public sealed class Loadout
{
    public Journey Journey { get; } = new();
    public Inventory Inventory { get; } = new(PrototypeContent.Registry);
    public Materials Materials { get; } = new();

    /// <summary>The kit with gear and skill bonuses. Always built from the base kit, so nothing adds up twice.</summary>
    public Kit Build(Kit kit)
    {
        var gear = Inventory.EquippedBy(kit.Id).ToList();
        var health = gear.Sum(item => item.Health)
            + Journey.Rank(kit.Id, SkillNode.Vigor) * Journey.VigorHealth;
        var damage = gear.Sum(item => item.Damage)
            + Journey.Rank(kit.Id, SkillNode.Edge) * Journey.EdgeDamage;

        return kit with
        {
            MaxHealth = kit.MaxHealth + health,
            Basic = kit.Basic with { Damage = kit.Basic.Damage + damage },
            Skill = kit.Skill with { Damage = kit.Skill.Damage + damage },
            // An ability that does no damage does not start to.
            Extras = damage == 0f ? kit.Extras : kit.Extras.Select(extra => extra.Action.Damage <= 0f ? extra
                : extra with { Action = extra.Action with { Damage = extra.Action.Damage + damage } }).ToList(),
        };
    }

    public Procs Inscriptions(Kit kit) => new(Inventory.EquippedBy(kit.Id)
        .SelectMany(item => item.Inscriptions)
        .Select(PrototypeContent.Registry.Enchant));

    /// <summary>Banks a reward. A full bag loses the item, and the caller is told.</summary>
    public bool Take(Reward reward)
    {
        Journey.Earn(reward.Xp);
        if (reward.Rune is { } rune)
            Materials.AddRune(rune);
        if (reward.Ward)
            Materials.AddWard();

        return reward.Item is not { } item || Inventory.Add(item) is not null;
    }
}
