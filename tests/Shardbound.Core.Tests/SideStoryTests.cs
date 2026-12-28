using Shardbound.Core.Party;
using Shardbound.Core.Story;

namespace Shardbound.Core.Tests;

public class SideStoryTests
{
    private static readonly StoryState.Context Solo = new("a", Kit.Blade.Id, false);

    public static TheoryData<string> Ids
    {
        get
        {
            var ids = new TheoryData<string>();
            foreach (var side in SideStories.All)
                ids.Add(side.Id);
            return ids;
        }
    }

    [Theory]
    [MemberData(nameof(Ids))]
    public void Every_side_story_can_be_left_at_each_step_and_finished_every_way(string id)
    {
        var side = SideStories.All.Single(s => s.Id == id);
        var facts = PrototypeStory.Facts.Keys.ToHashSet();
        var endings = new HashSet<string>();
        for (var pick = 0; pick < 3; pick++)
        {
            var story = new StoryState();
            story.Flags.Add(PrototypeStory.ChapterTwoDone);
            for (var i = 0; i < side.Steps.Count; i++)
            {
                var step = side.Steps[i];
                Assert.Same(step, side.Now(story));
                Assert.Empty(step.Talk.Validate(facts, PrototypeStory.Speakers));
                Assert.All(step.Talk.Lines, l => Assert.True(l.Text.Split(' ').Length <= 62, l.Text));
                Assert.Equal(i > 0, step.Goal.Length > 0);
                Assert.StartsWith(side.Region + ".", step.Spot);
                Assert.Contains(SideStories.At(story, side.Region), p => p.Talk == step.Talk);
                Assert.Equal(i > 0, SideStories.Journal(story).Count > 0);
                Finish(story, step.Talk, SideStory.StepFlag(id, i), i == side.Steps.Count - 1 ? pick : 0);
            }

            Assert.True(side.Over(story));
            Assert.Contains("finished", Assert.Single(SideStories.Journal(story)));
            Assert.Empty(side.After(story).Validate(facts, PrototypeStory.Speakers));
            Assert.Single(story.Flags, f => f.StartsWith($"side.{id}.", StringComparison.Ordinal) && !char.IsDigit(f[^1]));
            endings.Add(side.After(story).Id);
        }

        Assert.Equal(3, endings.Count);
    }

    [Fact]
    public void Side_stories_wait_for_their_region_and_never_share_a_spot()
    {
        var story = new StoryState();
        Assert.Empty(SideStories.At(story, "dominion"));
        story.Flags.Add(PrototypeStory.ChapterTwoDone);
        var here = SideStories.At(story, "dominion");
        Assert.Equal(SideStories.All.Count, here.Count);
        Assert.Equal(here.Count, here.Select(p => p.Spot).Distinct().Count());
        Assert.Equal(SideStories.All.Count, SideStories.All.Select(s => s.Id).Distinct().Count());
    }

    /// <summary>Plays one step. Among the replies that end it, the one at <paramref name="pick"/> is given.</summary>
    private static void Finish(StoryState story, Conversation talk, string flag, int pick)
    {
        for (var line = talk.Start; ;)
        {
            var legal = story.Legal(line, Solo);
            var ending = legal.Where(c => (c.Then ?? Array.Empty<Effect>()).Any(e => e.Arg == flag)).ToList();
            var choice = ending.Count > 0 ? ending[pick] : legal[0];
            story.Choose(line, choice, Solo);
            if (choice.Next is not { } next)
                break;
            line = talk.Find(next);
        }

        Assert.Contains(flag, story.Flags);
    }
}
