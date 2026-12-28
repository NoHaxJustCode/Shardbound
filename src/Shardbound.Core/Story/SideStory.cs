using static Shardbound.Core.Story.Script;

namespace Shardbound.Core.Story;

/// <summary>
/// One step of a side story: somebody or something at a named spot. The step is over once a reply in
/// <paramref name="Talk"/> sets its flag, so it can always be left and come back to.
/// </summary>
/// <param name="Goal">What the journal says while this step waits.</param>
/// <param name="Spot">Where, as "region.spot". The world decides where that is on the ground.</param>
/// <param name="Label">What is written there.</param>
public sealed record SideStep(string Goal, string Spot, string Label, Conversation Talk);

/// <summary>
/// A side story: steps in order, one at a time. The first is the offer, and is not in the journal until it is taken.
/// The ID is written to saves.
/// </summary>
/// <param name="After">What the person it began with says once it is over.</param>
public sealed record SideStory(string Id, string Title, string Region, IReadOnlyList<SideStep> Steps, Func<StoryState, Conversation> After)
{
    public static string StepFlag(string id, int step) => $"side.{id}.{step}";

    /// <summary>The step that waits now, or null once the story is over.</summary>
    public SideStep? Now(StoryState story)
    {
        for (var i = 0; i < Steps.Count; i++)
        {
            if (!story.Flags.Contains(StepFlag(Id, i)))
                return Steps[i];
        }

        return null;
    }

    public bool Taken(StoryState story) => story.Flags.Contains(StepFlag(Id, 0));
    public bool Over(StoryState story) => Now(story) is null;
}

/// <summary>Every side story, and what of them can be met now.</summary>
public static class SideStories
{
    public static readonly IReadOnlyList<SideStory> All = Veyr.Stories;

    public static readonly IReadOnlyList<string> Speakers = Veyr.Speakers;

    /// <summary>A region's stories begin once its road is open.</summary>
    private static bool Open(SideStory side, StoryState story) => side.Region switch
    {
        "dominion" => BrokenStories.Open(story),
        _ => false,
    };

    /// <summary>What stands at the spots of a region now. A spot holds one thing: a waiting step comes before small talk.</summary>
    public static IReadOnlyList<(string Spot, string Label, Conversation Talk)> At(StoryState story, string region) =>
        All.Where(s => s.Region == region && Open(s, story))
            .Select(s => s.Now(story) is { } step
                ? (step.Spot, step.Label, step.Talk, Waiting: true)
                : (s.Steps[0].Spot, s.Steps[0].Label, s.After(story), Waiting: false))
            .OrderByDescending(p => p.Waiting)
            .DistinctBy(p => p.Spot)
            .Select(p => (p.Spot, p.Label, p.Item3)).ToList();

    /// <summary>The journal's page of side stories: those taken and not yet over come first.</summary>
    public static IReadOnlyList<string> Journal(StoryState story) =>
        All.Where(s => s.Taken(story)).OrderBy(s => s.Over(story))
            .Select(s => s.Now(story) is { } step ? $"{s.Title}: {step.Goal}" : $"{s.Title}: finished.").ToList();

    /// <summary>Ends a step.</summary>
    internal static Effect Ends(string id, int step) => Set(SideStory.StepFlag(id, step));
}
