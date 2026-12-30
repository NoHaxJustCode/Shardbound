using Shardbound.Core.Combat;
using Shardbound.Core.Story;

namespace Shardbound.Core.World;

/// <summary>A fight that a story starts in a place that is already quiet. It can be won once.</summary>
public sealed record StoryFight(string Id, string Place, Foe Foe)
{
    public string Won => $"fight.{Id}.won";

    public static StoryFight Find(string id) =>
        All.FirstOrDefault(fight => fight.Id == id) ?? throw new ArgumentException($"Unknown fight: {id}", nameof(id));

    // The stories' own list. This first one is an example for them to keep, change or replace.
    public static readonly IReadOnlyList<StoryFight> All = new StoryFight[]
    {
        new("clockwork", "dominion", new Foe("Runaway Clockwork", 300f, 100f, 0.6f, new[] { EnemyKind.Shardling },
            new BossStrike[] { new(BossAttack.Circle, 80, 14, 0.7f), new(BossAttack.Circle, 80, 14, 0.7f) })),
    };
}

/// <summary>
/// Someone who waits at one named spot and, once the party comes by, walks with them to another in the same
/// place. A story turns it on with <see cref="Asked"/> and hears of it through <see cref="Done"/>.
/// </summary>
public sealed record Walk(string Id, string Who, string From, string To)
{
    public string Asked => $"walk.{Id}.asked";
    public string Done => $"walk.{Id}.done";

    /// <summary>The place both spots are in.</summary>
    public string Place => From[..From.IndexOf('.')];

    public bool IsOn(StoryState story) => story.Flags.Contains(Asked) && !story.Flags.Contains(Done);

    // An example, like the fight above.
    public static readonly IReadOnlyList<Walk> All = new Walk[]
    {
        new("lost_child", "Lost child", "dominion.clock", "dominion.nine"),
    };
}
