using Shardbound.Core.Combat;

namespace Shardbound.Core.Party;

public enum SkillShape
{
    /// <summary>A projectile toward a point.</summary>
    Line,

    /// <summary>A circle around the user.</summary>
    Around,

    /// <summary>A marked circle at the cursor that goes off after a short delay.</summary>
    Ground,

    /// <summary>A rush toward the cursor that hits everything on the way.</summary>
    Dash,

    /// <summary>Affects only the user.</summary>
    Self,
}

/// <summary>One of the keyed abilities. For a ground ability, the action's range is how far it can be placed.</summary>
public sealed record Ability(string Name, string Description, SkillShape Shape, ActionDef Action)
{
    /// <summary>Size of a ground ability's circle.</summary>
    public float Radius { get; init; }

    /// <summary>Seconds between the cast and the hit.</summary>
    public float Delay { get; init; }
}

/// <summary>A prototype fighter. Its look, numbers and abilities are placeholders; the name is the story's, and the ID stays for old saves.</summary>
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
    /// <summary>What W, E and R do, in that order.</summary>
    public IReadOnlyList<Ability> Extras { get; init; } = Array.Empty<Ability>();

    /// <summary>What Q, W, E and R do, in that order.</summary>
    public IReadOnlyList<Ability> Abilities => Extras.Prepend(new Ability(
        Shape == SkillShape.Line ? "Lance" : "Cleave",
        Shape == SkillShape.Line ? "A piercing bolt that leaves targets brittle." : "Hits everything around you and shatters brittle targets.",
        Shape, Skill)).ToList();

    public static readonly Kit Lancer = new(
        StableId.Parse("character.prototype.lancer"), "Mira",
        MaxHealth: 100f, MaxResource: 100f, ResourcePerSecond: 8f, ResourcePerBasicHit: 0f, StartsEmpty: false,
        Basic: new ActionDef(StableId.Parse("ability.lancer.basic"), Damage: 10f, Range: 150f, Cooldown: 0.7f),
        Skill: new ActionDef(StableId.Parse("ability.lancer.lance"), Damage: 20f, Range: 450f, Cooldown: 3f, Cost: 30f)
        {
            Applies = Resonance.Brittle,
        },
        Shape: SkillShape.Line)
    {
        Extras = new Ability[]
        {
            new("Shatterfield", "Marks a circle that bursts, slows and leaves targets brittle.", SkillShape.Ground,
                new ActionDef(StableId.Parse("ability.lancer.shatterfield"), Damage: 12f, Range: 400f, Cooldown: 8f, Cost: 25f)
                {
                    Applies = Resonance.Brittle, Slow = 0.4f, SlowSeconds = 2.5f,
                }) { Radius = 110f, Delay = 0.35f },
            new("Vault", "Rush toward the cursor. Hits what you pass and shatters brittle targets.", SkillShape.Dash,
                new ActionDef(StableId.Parse("ability.lancer.vault"), Damage: 12f, Range: 220f, Cooldown: 9f, Cost: 20f)
                {
                    Tag = Resonance.Impact,
                }),
            new("Starfall", "A heavy blow on a wide circle after a delay. Shatters brittle targets.", SkillShape.Ground,
                new ActionDef(StableId.Parse("ability.lancer.starfall"), Damage: 60f, Range: 450f, Cooldown: 25f, Cost: 50f)
                {
                    Tag = Resonance.Impact,
                }) { Radius = 150f, Delay = 0.8f },
        },
    };

    public static readonly Kit Blade = new(
        StableId.Parse("character.prototype.blade"), "Cael",
        MaxHealth: 130f, MaxResource: 100f, ResourcePerSecond: 0f, ResourcePerBasicHit: 20f, StartsEmpty: true,
        Basic: new ActionDef(StableId.Parse("ability.blade.basic"), Damage: 14f, Range: 60f, Cooldown: 0.8f),
        Skill: new ActionDef(StableId.Parse("ability.blade.cleave"), Damage: 30f, Range: 110f, Cooldown: 4f, Cost: 40f)
        {
            Tag = Resonance.Impact,
        },
        Shape: SkillShape.Around)
    {
        Extras = new Ability[]
        {
            new("Guard", "A shield that absorbs damage for a few seconds.", SkillShape.Self,
                new ActionDef(StableId.Parse("ability.blade.guard"), Damage: 0f, Range: 0f, Cooldown: 10f, Cost: 20f)
                {
                    Shield = 40f, ShieldSeconds = 4f,
                }),
            new("Lunge", "Rush toward the cursor. Hits what you pass and leaves it brittle.", SkillShape.Dash,
                new ActionDef(StableId.Parse("ability.blade.lunge"), Damage: 15f, Range: 240f, Cooldown: 7f)
                {
                    Applies = Resonance.Brittle,
                }),
            new("Faultline", "The ground breaks around you after a moment. Slows, and shatters brittle targets.", SkillShape.Ground,
                new ActionDef(StableId.Parse("ability.blade.faultline"), Damage: 65f, Range: 0f, Cooldown: 25f, Cost: 40f)
                {
                    Tag = Resonance.Impact, Slow = 0.5f, SlowSeconds = 2f,
                }) { Radius = 190f, Delay = 0.5f },
        },
    };
}
