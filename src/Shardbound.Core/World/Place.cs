using Shardbound.Core.Combat;
using Shardbound.Core.Story;

namespace Shardbound.Core.World;

/// <summary>Something solid in a place. <paramref name="Look"/> names its picture.</summary>
public sealed record Block(float X, float Y, float Width, float Height, string Look)
{
    /// <summary>True when a body of this radius fits at a point.</summary>
    public bool Clear(float x, float y, float radius) =>
        MathF.Abs(x - X) > Width / 2 + radius || MathF.Abs(y - Y) > Height / 2 + radius;
}

/// <summary>
/// The fighter that holds a place. It repeats its strikes in order, so its rhythm can be learned.
/// </summary>
/// <param name="Reach">How near it comes before it strikes.</param>
/// <param name="Pack">Who stands with it.</param>
/// <param name="Phases">The strikes of each phase. Only a boss has more than one phase.</param>
public sealed record Foe(string Name, float Health, float Reach, float Recovery, IReadOnlyList<EnemyKind> Pack, params BossStrike[][] Phases)
{
    public bool IsBoss => Phases.Length > 1;
}

/// <summary>
/// A story place: one fight, once, and then somewhere quiet where people can be talked to. Nothing carried is
/// at risk there. Looks and numbers are provisional.
/// </summary>
public sealed record Place(string Id, string Name, Foe Foe, IReadOnlyList<Block> Blocks)
{
    // The same in every place, and kept clear in all of them.
    public static readonly (float X, float Y) Arrival = (960, 1000);
    public static readonly (float X, float Y) Guard = (960, 360);
    public static readonly (float X, float Y) WayOut = (120, 1080);
    public static readonly IReadOnlyList<(float X, float Y)> Spots = new[] { (420f, 680f), (1500f, 680f) };

    /// <summary>
    /// Free points with names, such as "dominion.bakery", for whoever and whatever the stories put there. Some
    /// are in sight of the fighter, so they are for a place that is already quiet.
    /// </summary>
    public IReadOnlyDictionary<string, (float X, float Y)> Named { get; init; } = new Dictionary<string, (float X, float Y)>();

    public static (float X, float Y) Spot(string name) =>
        All.SelectMany(place => place.Named).Where(spot => spot.Key == name).Select(spot => ((float X, float Y)?)spot.Value).FirstOrDefault()
        ?? throw new ArgumentException($"Unknown spot: {name}", nameof(name));

    /// <summary>How far a place's fighter sees. Someone at a spot, there only to talk, is left alone.</summary>
    public const float Sight = 500f;

    /// <summary>The story flag that says the fight here is won.</summary>
    public string Won => $"place.{Id}.won";

    public bool IsQuiet(StoryState story) => story.Flags.Contains(Won);

    public static Place Find(string id) =>
        All.FirstOrDefault(place => place.Id == id) ?? throw new ArgumentException($"Unknown place: {id}", nameof(id));

    private static readonly EnemyKind[] Alone = Array.Empty<EnemyKind>();

    private static BossStrike Circle(float radius, float damage, float windup) => new(BossAttack.Circle, radius, damage, windup);

    private static BossStrike Ring(float radius, float damage, float windup) => new(BossAttack.Ring, radius, damage, windup);

    /// <summary>Barely hurts, but holds whoever it catches almost still while the next strike comes.</summary>
    private static BossStrike Hold(float radius, float windup) =>
        new(BossAttack.Circle, radius, 8, windup) { Slow = 0.6f, SlowSeconds = 2.5f };

    public static readonly IReadOnlyList<Place> All = new Place[]
    {
        // Two quick taps, then a wide one.
        new("dominion", "Dominion street",
            new Foe("Lamplit Sentry", 550f, 140f, 0.8f, Alone, new[] { Circle(70, 18, 0.6f), Circle(70, 18, 0.6f), Circle(160, 32, 1.3f) }),
            new Block[]
            {
                new(400, 300, 240, 160, "house"), new(1520, 300, 240, 160, "house"), new(960, 120, 360, 120, "hall"),
                new(620, 880, 120, 120, "pillar"), new(260, 880, 120, 120, "pillar"), new(1720, 900, 240, 160, "house"),
            })
        {
            Named = new Dictionary<string, (float X, float Y)>
            {
                ["dominion.bakery"] = (320, 450), ["dominion.lamp"] = (520, 490), ["dominion.nine"] = (1520, 450),
                ["dominion.claims"] = (1720, 1060), ["dominion.bench_right"] = (1520, 1060), ["dominion.bench_left"] = (1260, 1060),
                // The street clock is the pillar at 260, 880.
                ["dominion.clock"] = (260, 1010), ["dominion.clockwork"] = (260, 750),
            },
        },
        // Slow and very wide, with others to keep you busy.
        new("covenant", "Covenant forest",
            new Foe("Forgetful Heartwood", 500f, 180f, 1.3f, new[] { EnemyKind.Spitter, EnemyKind.Mender }, new[] { Circle(180, 30, 1.5f), Circle(120, 24, 1.1f) }),
            new Block[]
            {
                new(280, 300, 120, 120, "rock"), new(580, 400, 120, 120, "rock"), new(1380, 360, 120, 120, "rock"),
                new(1660, 480, 120, 120, "rock"), new(600, 920, 120, 120, "rock"), new(1340, 940, 120, 120, "rock"),
                new(1700, 900, 120, 120, "rock"),
            }),
        // A plain fighter who is never alone.
        new("legion", "Legion camp",
            new Foe("Banner Sergeant", 400f, 100f, 0.9f, new[] { EnemyKind.Shardling, EnemyKind.Shardling, EnemyKind.Spitter, EnemyKind.Burster }, new[] { Circle(90, 22, 0.9f) }),
            new Block[]
            {
                new(480, 440, 320, 40, "ledge"), new(1440, 440, 320, 40, "ledge"),
                new(260, 220, 120, 120, "rock"), new(1660, 220, 120, 120, "rock"), new(1500, 960, 320, 40, "ledge"),
            }),
        // Mostly rings: stand where it is allowed.
        new("court", "Sealed library",
            new Foe("Silent Archivist", 550f, 240f, 1.1f, Alone, new[] { Ring(150, 28, 1.8f), Circle(110, 24, 1f), Ring(130, 28, 1.7f) }),
            new Block[]
            {
                new(420, 340, 360, 120, "hall"), new(1500, 340, 360, 120, "hall"),
                new(620, 860, 120, 120, "pillar"), new(1300, 860, 120, 120, "pillar"),
            }),
        // Out of the circle, into the ring, and out again.
        new("freebound", "Bridge town",
            new Foe("Toll Breaker", 550f, 160f, 0.9f, new[] { EnemyKind.Burster }, new[] { Circle(120, 24, 1f), Ring(150, 26, 1.8f) }),
            new Block[]
            {
                new(300, 240, 240, 160, "house"), new(660, 200, 240, 160, "house"), new(1260, 200, 240, 160, "house"),
                new(1620, 240, 240, 160, "house"), new(560, 940, 320, 40, "ledge"), new(1400, 940, 320, 40, "ledge"),
            }),
        // Holds the evening still. Someone caught needs the dodge to get out of what follows.
        new("unwritten", "Evening street",
            new Foe("Doorkeeper", 1300f, 250f, 1.1f, Alone,
                new[] { Hold(120, 1.1f), Circle(130, 30, 1f) },
                new[] { Hold(140, 1f), Ring(140, 35, 1.7f), Circle(140, 30, 0.9f) },
                new[] { Hold(150, 0.95f), Circle(150, 34, 0.85f), Circle(150, 34, 0.85f), Ring(130, 40, 1.6f) }),
            new Block[]
            {
                new(960, 100, 360, 120, "hall"), new(340, 240, 240, 160, "house"), new(1580, 240, 240, 160, "house"),
                new(520, 900, 320, 40, "ledge"), new(1400, 900, 320, 40, "ledge"),
            }),
    };
}
