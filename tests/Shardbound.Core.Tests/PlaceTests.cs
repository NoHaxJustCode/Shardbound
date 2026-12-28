using Shardbound.Core.Combat;
using Shardbound.Core.Story;
using Shardbound.Core.World;

namespace Shardbound.Core.Tests;

public class PlaceTests
{
    [Fact]
    public void Every_place_the_story_names_exists_once()
    {
        Assert.Equal(new[] { "dominion", "covenant", "legion", "court", "freebound" }, Place.All.Select(place => place.Id));
        Assert.All(Place.All, place => Assert.Same(place, Place.Find(place.Id)));
        Assert.Throws<ArgumentException>(() => Place.Find("nowhere"));
    }

    [Fact]
    public void Nothing_solid_stands_where_people_arrive_fight_leave_or_talk()
    {
        foreach (var place in Place.All)
        {
            foreach (var (x, y) in Place.Spots.Append(Place.Arrival).Append(Place.Guard).Append(Place.WayOut).Append((960f, 600f)))
                Assert.All(place.Blocks, block => Assert.True(block.Clear(x, y, 60f), $"{place.Id}: {block.Look} covers {x},{y}"));
        }
    }

    [Fact]
    public void Every_fight_is_its_own_and_every_strike_can_be_walked_away_from()
    {
        Assert.Equal(Place.All.Count, Place.All.Select(place => string.Join(",", place.Foe.Strikes) + place.Foe.Shardlings).Distinct().Count());
        // Fighters walk about 220 a second; the mark lands on them, or 200 away from them for a ring.
        foreach (var strike in Place.All.SelectMany(place => place.Foe.Strikes))
        {
            var walk = strike.Attack == BossAttack.Circle ? strike.Radius : 200f - strike.Radius;
            Assert.True(walk / 220f < strike.Windup, strike.ToString());
        }
    }

    [Fact]
    public void A_place_is_quiet_once_its_fight_is_won()
    {
        var story = new StoryState();
        var place = Place.Find("court");
        Assert.False(place.IsQuiet(story));
        story.Flags.Add("place.court.won");
        Assert.True(place.IsQuiet(story));
        Assert.False(Place.Find("legion").IsQuiet(story));
    }
}
