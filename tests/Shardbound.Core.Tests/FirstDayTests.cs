using Shardbound.Core.Story;

namespace Shardbound.Core.Tests;

public class FirstDayTests
{
    [Fact]
    public void Every_scene_is_sound_and_short_enough_to_act()
    {
        var facts = PrototypeStory.Facts.Keys.ToHashSet();
        foreach (var told in FirstDay.Tellings)
        {
            Assert.All(told.All, scene => Assert.Empty(scene.Validate(facts, PrototypeStory.Speakers)));
            Assert.All(told.All.SelectMany(s => s.Lines), l => Assert.True(l.Text.Split(' ').Length <= 30, l.Text));
        }
    }
}
