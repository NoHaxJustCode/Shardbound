using Shardbound.Core.Combat;

namespace Shardbound.Core.Party;

public enum SkillShape
{
    /// <summary>A projectile toward a point.</summary>
    Line,

    /// <summary>A circle around the user.</summary>
    Around,
}

/// <summary>A prototype fighter. Not a roster character: names, numbers and abilities are placeholders.</summary>
public sealed record Kit(
    StableId Id,
    string Name,
    float MaxHealth,
    float MaxResource,
    float ResourcePerSecond,
    float ResourcePerBasicHit,
    bool StartsEmpty,
    ActionDef Basic,
    ActionDef Skill,
    SkillShape Shape)
{
    public static readonly Kit Lancer = new(
        StableId.Parse("character.prototype.lancer"), "Lancer",
        MaxHealth: 100f, MaxResource: 100f, ResourcePerSecond: 8f, ResourcePerBasicHit: 0f, StartsEmpty: false,
        Basic: new ActionDef(StableId.Parse("ability.lancer.basic"), Damage: 10f, Range: 150f, Cooldown: 0.7f),
        Skill: new ActionDef(StableId.Parse("ability.lancer.lance"), Damage: 20f, Range: 450f, Cooldown: 3f, Cost: 30f)
        {
            Applies = Resonance.Brittle,
        },
        Shape: SkillShape.Line);

    public static readonly Kit Blade = new(
        StableId.Parse("character.prototype.blade"), "Blade",
        MaxHealth: 130f, MaxResource: 100f, ResourcePerSecond: 0f, ResourcePerBasicHit: 20f, StartsEmpty: true,
        Basic: new ActionDef(StableId.Parse("ability.blade.basic"), Damage: 14f, Range: 60f, Cooldown: 0.8f),
        Skill: new ActionDef(StableId.Parse("ability.blade.cleave"), Damage: 30f, Range: 110f, Cooldown: 4f, Cost: 40f)
        {
            Tag = Resonance.Impact,
        },
        Shape: SkillShape.Around);
}
