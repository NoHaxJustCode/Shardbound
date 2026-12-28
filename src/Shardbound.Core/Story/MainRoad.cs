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
        if (story.Flags.Contains(Banked))
            return "Clear every camp in the wilderness and defeat the elder guardian.";
        if (story.Flags.Contains(CampCleared) || story.Flags.Contains(TrialWon))
            return "Set out into the wilderness, clear a camp and bank what you find.";
        return "Defeat the guardian in the trial arena.";
    }

    /// <summary>True from the first victory over the Warden until the ending has been shown.</summary>
    public static bool EndingDue(StoryState story) =>
        story.Flags.Contains(WardenBeaten) && !story.Flags.Contains(EndingSeen);
}
