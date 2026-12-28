namespace Shardbound.Core.Story;

/// <summary>What has been reached on the main road, and what to do next. Only the player's own doing moves it.</summary>
public static class MainRoad
{
    public const string TrialWon = "road.trial";
    public const string CampCleared = "road.camp";
    public const string Banked = "road.banked";
    public const string LairCleared = "road.lair";

    /// <summary>The first victory, whether or not there was room for the reward.</summary>
    public const string WardenBeaten = "boss.defeated.xp";
    public const string EndingSeen = "road.ending";

    /// <summary>The next step. Nothing is locked: someone who goes ahead simply skips steps.</summary>
    public static string Objective(StoryState story, bool atRisk)
    {
        if (story.Flags.Contains(WardenBeaten))
            return "The Warden has fallen. Explore, gather gear, or face it again.";
        if (atRisk)
            return "Bank your finds at the outpost before you fall.";
        if (story.Flags.Contains(LairCleared))
            return "Face the Warden behind the sealed door in town.";
        if (Lead(story) is { } lead)
            return lead;
        if (story.Flags.Contains(Banked))
            return "Clear every camp in the wilderness and defeat the elder guardian.";
        if (story.Flags.Contains(CampCleared) || story.Flags.Contains(TrialWon))
            return "Set out into the wilderness, clear a camp and bank what you find.";
        return "Defeat the guardian in the trial arena.";
    }

    /// <summary>True while the mystery sets the next step, once any finds are safe.</summary>
    public static bool FollowsLead(StoryState story) =>
        !story.Flags.Contains(WardenBeaten) && !story.Flags.Contains(LairCleared) && Lead(story) is not null;

    /// <summary>The next step of the mystery, for someone who has heard the bell and won the trial. Null when none waits.</summary>
    private static string? Lead(StoryState story)
    {
        bool Knows(string fact) => story.Knowledge.Knows(StoryState.Player, fact);
        if (!story.Flags.Contains(PrototypeStory.Begun) || !story.Flags.Contains(TrialWon)
            || story.Flags.Contains(PrototypeStory.ChapterTwoDone))
            return null;
        if (!Knows(PrototypeStory.Testimony))
            return "Take the gateway to town and find Tamsin, the records keeper.";
        if (!Knows(PrototypeStory.TornPage))
            return "Search the old ledger in town for the warning.";
        if (!story.Flags.Contains(PrototypeStory.ChapterOneDone))
            return "Ask Tamsin about the missing page.";
        if (!Knows(PrototypeStory.Recording))
            return "Follow the visitor through the wild gate, into the wilderness.";
        return "Go back to town. Somebody has seen the gate light up.";
    }

    /// <summary>True from the first victory over the Warden until the ending has been shown.</summary>
    public static bool EndingDue(StoryState story) =>
        story.Flags.Contains(WardenBeaten) && !story.Flags.Contains(EndingSeen);
}
