using Shardbound.Core.Combat;
using Shardbound.Core.Story;
using Shardbound.Core.World;

namespace Shardbound.Core.Tests;

public class PlaceTests
{
    [Fact]
    public void Every_place_the_story_names_exists_once()
    {
        Assert.Equal(new[] { "dominion", "covenant", "legion", "court", "freebound", "unwritten" }, Place.All.Select(place => place.Id));
        Assert.All(Place.All, place => Assert.Same(place, Place.Find(place.Id)));
        Assert.Throws<ArgumentException>(() => Place.Find("nowhere"));
    }

    [Fact]
    public void Nothing_solid_stands_where_people_arrive_fight_leave_or_talk()
    {
        foreach (var place in Place.All)
        {
            foreach (var (x, y) in Place.Spots.Append(Place.Arrival).Append(Place.Guard).Append(Place.WayOut).Append((960f, 600f)).Concat(place.Named.Values))
                Assert.All(place.Blocks, block => Assert.True(block.Clear(x, y, 60f), $"{place.Id}: {block.Look} covers {x},{y}"));
        }
    }

    [Fact]
    public void Every_fight_is_its_own_and_every_strike_can_be_walked_away_from()
    {
        Assert.Equal(Place.All.Count, Place.All.Select(place => string.Join(",", place.Foe.Phases.SelectMany(phase => phase)) + string.Join(",", place.Foe.Pack)).Distinct().Count());
        // Fighters walk about 220 a second; the mark lands on them, or 200 away from them for a ring.
        foreach (var strike in Place.All.SelectMany(place => place.Foe.Phases.SelectMany(phase => phase)))
        {
            var walk = strike.Attack == BossAttack.Circle ? strike.Radius : 200f - strike.Radius;
            Assert.True(walk / 220f < strike.Windup, strike.ToString());
        }
    }

    [Fact]
    public void Someone_held_by_the_doorkeeper_needs_the_dodge_but_always_has_a_way_out()
    {
        var foe = Place.Find("unwritten").Foe;
        Assert.True(foe.IsBoss);
        Assert.True(foe.Health > BossRules.Health);
        foreach (var phase in foe.Phases)
        {
            Assert.True(phase[0].Slow > 0f);
            var held = 220f * (1f - phase[0].Slow);
            var next = phase[1];
            if (next.Attack == BossAttack.Circle)
                Assert.True(held * next.Windup < next.Radius);
            else
                Assert.True(held * next.Windup > 200f - next.Radius);
        }
    }

    [Fact]
    public void Named_spots_belong_to_their_place_and_stand_apart()
    {
        foreach (var place in Place.All)
        {
            Assert.All(place.Named.Keys, name => Assert.StartsWith(place.Id + ".", name));
            var all = place.Named.Values.Concat(Place.Spots).Append(Place.WayOut).ToList();
            foreach (var (one, two) in all.SelectMany((one, i) => all.Skip(i + 1).Select(two => (one, two))))
                Assert.True(MathF.Sqrt(MathF.Pow(one.X - two.X, 2) + MathF.Pow(one.Y - two.Y, 2)) > 150f, $"{place.Id}: {one} {two}");
        }

        Assert.Equal((320f, 450f), Place.Spot("dominion.bakery"));
        Assert.Throws<ArgumentException>(() => Place.Spot("dominion.nowhere"));
    }

    [Fact]
    public void Nobody_is_noticed_while_arriving_or_talking()
    {
        // A pad can be used from 80 away.
        Assert.All(Place.Spots.Append(Place.Arrival), at =>
            Assert.True(MathF.Sqrt(MathF.Pow(at.X - Place.Guard.X, 2) + MathF.Pow(at.Y - Place.Guard.Y, 2)) > Place.Sight + 80f));
    }

    [Fact]
    public void A_slow_wears_off_and_does_not_touch_the_dead()
    {
        var hero = new Actor(StableId.Parse("character.test"), Team.Player, 100f);
        CombatRules.Slow(hero, 0.6f, 2f);
        Assert.Equal(0.4f, hero.SpeedFactor, 3);
        CombatRules.Advance(hero, 2.1f);
        Assert.Equal(1f, hero.SpeedFactor);
        CombatRules.ApplyHit(hero, 1000f);
        CombatRules.Slow(hero, 0.6f, 2f);
        Assert.Equal(1f, hero.SpeedFactor);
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

    [Fact]
    public void Errands_happen_in_places_that_exist()
    {
        Assert.All(StoryFight.All, fight => Assert.NotNull(Place.Find(fight.Place)));
        Assert.Equal(StoryFight.All.Count, StoryFight.All.Select(fight => fight.Id).Distinct().Count());
        Assert.Equal(Walk.All.Count, Walk.All.Select(walk => walk.Id).Distinct().Count());
        foreach (var walk in Walk.All)
        {
            Place.Spot(walk.From);
            Place.Spot(walk.To);
            Assert.StartsWith(walk.Place + ".", walk.To);
            var story = new StoryState();
            Assert.False(walk.IsOn(story));
            story.Flags.Add(walk.Asked);
            Assert.True(walk.IsOn(story));
            story.Flags.Add(walk.Done);
            Assert.False(walk.IsOn(story));
        }
    }

    [Fact]
    public void Every_lesser_enemy_can_be_walked_away_from()
    {
        Assert.Equal(EnemyKind.All.Count, EnemyKind.All.Select(kind => kind.Id).Distinct().Count());
        Assert.All(EnemyKind.All.Where(kind => kind.Damage > 0f), kind => Assert.True(kind.Radius / 220f < kind.Windup, kind.Name));
        // A lone healer would never let a fight end.
        Assert.All(Place.All, place => Assert.True(place.Foe.Pack.Count(kind => kind.Mends > 0f) <= 1));
    }

    [Fact]
    public void Each_camp_of_the_wild_shows_something_new()
    {
        Assert.Empty(Wilderness.Pack(0));
        var seen = new HashSet<string>();
        for (var camp = 1; camp <= Wilderness.CampCount; camp++)
            Assert.True(Wilderness.Pack(camp).Count(kind => seen.Add(kind.Id)) > 0);
    }
}
