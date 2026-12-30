namespace Shardbound.Core.Story;

/// <summary>
/// An optional trail: three markers touched in order, open to a solo hero. Progress and the claim are story
/// flags, so they are saved with the story. Text and reward are placeholders.
/// </summary>
public static class SecretTrail
{
    public const int Stones = 3;
    public const string Claimed = "trail.claimed";

    private static string Step(int n) => $"trail.step.{n}";

    public static int Progress(StoryState story) => Enumerable.Range(1, Stones).TakeWhile(n => story.Flags.Contains(Step(n))).Count();

    public static bool Complete(StoryState story) => Progress(story) == Stones;

    /// <summary>Touching the wrong stone starts again. A finished trail stays finished.</summary>
    public static int Touch(StoryState story, int stone)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(stone);
        ArgumentOutOfRangeException.ThrowIfGreaterThanOrEqual(stone, Stones);
        var progress = Progress(story);
        if (progress == Stones || stone < progress)
            return progress;

        if (stone != progress)
        {
            for (var n = 1; n <= Stones; n++)
                story.Flags.Remove(Step(n));
            return 0;
        }

        story.Flags.Add(Step(stone + 1));
        return stone + 1;
    }
}
