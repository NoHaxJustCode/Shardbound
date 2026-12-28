using Shardbound.Core.Items;
using Shardbound.Core.Party;
using Shardbound.Core.Saves;
using Shardbound.Core.Story;

namespace Shardbound.Core.Tests;

public class StoryTests
{
    private static readonly StableId Mate = Kit.Blade.Id;

    /// <summary>Mira's telling, in which the companion is Cael.</summary>
    private static readonly PrototypeStory.Telling Told = PrototypeStory.For("a");

    private static StoryState.Context Ctx(bool partner = true, string origin = "a") => new(origin, Mate, partner);

    private static PartyChange? Say(StoryState story, Conversation talk, string line, string reply, StoryState.Context context)
    {
        var at = talk.Find(line);
        var choice = story.Legal(at, context).FirstOrDefault(c => c.Text.StartsWith(reply, StringComparison.Ordinal));
        return choice is null ? null : story.Choose(at, choice, context);
    }

    private static void Investigate(StoryState story, StoryState.Context context)
    {
        var told = PrototypeStory.For(context.Origin);
        Say(story, told.Witness, "start", "Tell her", context);
        Say(story, told.Witness, "bell", "Why", context);
        Say(story, told.Archive, "start", "Search", context);
    }

    [Fact]
    public void Every_conversation_is_sound()
    {
        var facts = PrototypeStory.Facts.Keys.ToHashSet();
        Assert.Empty(PrototypeStory.Choose.Validate(facts, PrototypeStory.Speakers));
        foreach (var told in PrototypeStory.Tellings)
        {
            Assert.All(told.All, talk => Assert.Empty(talk.Validate(facts, PrototypeStory.Speakers)));
            Assert.All(told.All.SelectMany(t => t.Lines), line => Assert.False(string.IsNullOrWhiteSpace(line.Text)));
        }
    }

    [Fact]
    public void Broken_conversations_are_reported()
    {
        var bad = new Conversation("talk.bad", new Line[]
        {
            new("start", "Nobody", "", new Choice[]
            {
                new("", "missing", new[] { new Condition(ConditionKind.Knows, "fact.none") }),
            }),
        });
        var trapped = new Conversation("talk.loop", new Line[]
        {
            new("start", "Tamsin", "", new Choice[] { new("", "start") }),
            new("lost", "Tamsin", "", new Choice[] { new("", null) }),
        });

        var text = string.Join('\n', bad.Validate(new HashSet<string>(), PrototypeStory.Speakers));
        Assert.Contains("unknown speaker", text);
        Assert.Contains("missing line", text);
        Assert.Contains("unknown fact", text);
        var loop = string.Join('\n', trapped.Validate(new HashSet<string>(), PrototypeStory.Speakers));
        Assert.Contains("lost: unreachable", loop);
        Assert.Contains("start: no sure way out", loop);
    }

    [Theory]
    [InlineData("a", PrototypeStory.BeliefA, false)]
    [InlineData("b", PrototypeStory.BeliefB, true)]
    public void Origins_differ_in_belief_but_reach_the_same_evidence_even_alone(string origin, string belief, bool partner)
    {
        var story = new StoryState();
        Investigate(story, Ctx(partner, origin));

        Assert.True(story.Knowledge.Knows(StoryState.Player, belief));
        Assert.True(story.Knowledge.Knows(StoryState.Player, PrototypeStory.Testimony));
        Assert.True(story.Knowledge.Knows(StoryState.Player, PrototypeStory.Record));
        Assert.Empty(story.Knowledge.Of(Mate.Value));
    }

    [Fact]
    public void Only_disclosure_shares_and_an_illegal_reply_changes_nothing()
    {
        var story = new StoryState();
        var show = Told.Partner.Start.Choices[0];

        Assert.Null(story.Choose(Told.Partner.Start, show, Ctx()));
        Assert.Empty(story.Flags);
        Assert.False(story.Knowledge.Disclose(StoryState.Player, Mate.Value, PrototypeStory.Record));

        Investigate(story, Ctx());
        Say(story, Told.Partner, "start", "Show", Ctx());
        Assert.True(story.Knowledge.Knows(Mate.Value, PrototypeStory.Record));
        Assert.False(story.Knowledge.Knows(Mate.Value, PrototypeStory.BeliefA));
        Assert.Equal(20, story.With(Mate).Trust);
        Assert.Null(Say(story, Told.Partner, "start", "Keep", Ctx()));
    }

    [Fact]
    public void A_vow_can_be_made_and_then_called_on_after_withholding()
    {
        var story = new StoryState();
        Investigate(story, Ctx());
        Say(story, Told.Partner, "start", "Ask what", Ctx());
        Say(story, Told.Partner, "start", "Keep", Ctx());
        Say(story, Told.Partner, "start", "Ask them to stand", Ctx());
        Say(story, Told.Partner, "vow", "I mean", Ctx());

        Assert.NotNull(Say(story, Told.Partner, "confront", "I promised", Ctx()));
        // What happened with one companion is not held against, or for, another.
        var other = new StoryState.Context("b", Kit.Lancer.Id, true);
        var replies = story.Legal(PrototypeStory.For("b").Partner.Start, other).Select(c => c.Text).ToList();
        Assert.Contains("Show them the record.", replies);
        Assert.DoesNotContain("About what I kept from you.", replies);
    }

    [Fact]
    public void Affection_alone_never_makes_an_enemy()
    {
        var bond = new Relationship();
        bond.Adjust(affection: -100);
        Assert.Equal(Stance.Rival, bond.PartingStance);
        bond.Adjust(trust: 10);
        Assert.Equal(Stance.Ally, bond.PartingStance);
        bond.Adjust(resentment: 30);
        Assert.Equal(Stance.Hostile, bond.PartingStance);
    }

    [Theory]
    [InlineData(true, Stance.Ally)]
    [InlineData(false, Stance.Hostile)]
    public void History_decides_the_parting_and_the_reunion(bool honest, Stance expected)
    {
        var story = new StoryState();
        Investigate(story, Ctx());
        if (honest)
        {
            Say(story, Told.Partner, "start", "Show", Ctx());
            Assert.Equal(PartyChange.Depart, Say(story, Told.Partner, "leave", "It is", Ctx()));
        }
        else
        {
            Say(story, Told.Partner, "start", "Keep", Ctx());
            Say(story, Told.Partner, "confront", "I would", Ctx());
            Assert.Equal(PartyChange.Depart, Say(story, Told.Partner, "angry", "Let", Ctx()));
        }

        story.Departed(Mate);
        story.TimePasses();
        Assert.Equal(expected, story.With(Mate).Former);
        Assert.Equal(1, story.With(Mate).OwnProgress);

        Say(story, Told.Former, "start", "Travel", Ctx(partner: false));
        var reply = story.Choose(Told.Former.Find("back"), Told.Former.Find("back").Choices[0], Ctx(partner: false));
        Assert.Equal(honest ? PartyChange.Reunite : PartyChange.None, reply);
    }

    [Fact]
    public void A_departing_companion_returns_gear_or_stays()
    {
        var bag = new Inventory(Content.PrototypeContent.Registry, capacity: 1);
        var coat = bag.Add(StableId.Parse("item.armor.patched_coat"))!;
        bag.Equip(coat.Id, Mate, GearSlot.Armor);
        var other = bag.Add(StableId.Parse("item.weapon.worn_edge"))!;

        Assert.False(bag.ReturnAll(Mate));
        Assert.NotNull(bag.Owner(coat.Id));
        bag.Discard(other.Id);
        Assert.True(bag.ReturnAll(Mate));
        Assert.Null(bag.Owner(coat.Id));
    }

    [Theory]
    [InlineData("a", "Cael", PrototypeStory.BeliefA)]
    [InlineData("b", "Mira", PrototypeStory.BeliefB)]
    public void The_opening_can_be_walked_and_the_other_character_is_met(string origin, string other, string belief)
    {
        var story = new StoryState();
        var told = PrototypeStory.For(origin);
        var solo = Ctx(partner: false, origin);
        var line = told.Opening.Start;
        for (var next = line; next is not null;)
        {
            line = next;
            var only = Assert.Single(story.Legal(line, solo));
            Assert.Equal(PartyChange.None, story.Choose(line, only, solo));
            next = only.Next is { } id ? told.Opening.Find(id) : null;
        }

        Assert.True(story.Knowledge.Knows(StoryState.Player, belief));
        Assert.True(story.Knowledge.Knows(StoryState.Player, PrototypeStory.Voice));
        Assert.Contains(told.Meeting.Lines, l => l.Speaker == other);
        Assert.Equal(PartyChange.Recruit, Say(story, told.Meeting, "offer", "Travel", solo));
        Assert.Contains(PrototypeStory.Met, story.Flags);
    }

    [Theory]
    [InlineData("Mira", PartyChange.PlayMira)]
    [InlineData("Cael", PartyChange.PlayCael)]
    public void The_player_says_who_they_are(string name, PartyChange expected)
    {
        var story = new StoryState();
        Assert.Equal(expected, Say(story, PrototypeStory.Choose, "start", name, Ctx(partner: false)));
        Assert.Contains(PrototypeStory.Chosen, story.Flags);
    }

    [Fact]
    public void Travelling_together_is_optional_and_never_adds_a_third()
    {
        var story = new StoryState();
        Assert.Null(Say(story, Told.Meeting, "offer", "Travel", Ctx()));
        Assert.Equal(PartyChange.None, Say(story, Told.Meeting, "offer", "I will look", Ctx(partner: false)));
        Assert.Equal(PartyChange.Recruit, Say(story, Told.Stranger, "start", "Travel", Ctx(partner: false)));

        // Someone who left comes back through a reunion, not a second first meeting.
        story.Departed(Mate);
        Assert.Null(Say(story, Told.Stranger, "start", "Travel", Ctx(partner: false)));
    }

    [Theory]
    [InlineData("a", true)]
    [InlineData("b", false)]
    public void Chapter_one_can_be_finished_with_or_without_a_partner(string origin, bool partner)
    {
        var story = new StoryState();
        var told = PrototypeStory.For(origin);
        var context = Ctx(partner, origin);
        Investigate(story, context);
        Assert.Null(Say(story, told.Witness, "start", "The page", context));
        Say(story, told.Archive, "found", "Turn", context);
        Assert.NotNull(Say(story, told.Witness, "start", "The page", context));
        Say(story, told.Witness, "visitor", "Then", context);

        Assert.Contains(PrototypeStory.ChapterOneDone, story.Flags);
        Assert.True(story.Knowledge.Knows(StoryState.Player, PrototypeStory.Visitor));
        Assert.Null(Say(story, told.Witness, "start", "The page", context));
    }

    [Theory]
    [InlineData("a", "Hand over", PrototypeStory.CrystalGiven, PrototypeStory.PromiseSylara)]
    [InlineData("b", "Offer", PrototypeStory.CrystalCopied, PrototypeStory.PromiseAurel)]
    [InlineData("b", "Refuse", PrototypeStory.CrystalKept, PrototypeStory.PromiseAurel)]
    public void Every_answer_to_the_envoy_ends_chapter_two_and_is_given_once(string origin, string answer, string flag, string promise)
    {
        var story = new StoryState();
        var told = PrototypeStory.For(origin);
        var solo = Ctx(partner: false, origin);
        Assert.Null(Say(story, told.Witness, "start", "Her name", solo));
        Say(story, told.Satchel, "tonight", "Keep", solo);
        Assert.NotNull(Say(story, told.Witness, "start", "Her name", solo));

        Say(story, told.Envoy, "start", answer, solo);
        // Walking off before the crystal has finished does not reopen the question.
        Assert.Contains(PrototypeStory.EnvoyAnswered, story.Flags);
        Assert.NotNull(Say(story, told.EnvoyWaits, "start", "Listen", solo));
        Assert.NotNull(Say(story, told.EnvoyWaits, "promise", "", solo));

        Assert.Contains(PrototypeStory.ChapterTwoDone, story.Flags);
        Assert.Single(story.Flags, f => f is PrototypeStory.CrystalGiven or PrototypeStory.CrystalCopied or PrototypeStory.CrystalKept);
        Assert.Contains(flag, story.Flags);
        Assert.True(story.Knowledge.Knows(StoryState.Player, promise));
    }

    [Fact]
    public void Eight_identities_give_56_pairings_and_8_solo_starts()
    {
        Assert.Equal(8, Identities.All.Select(i => i.Id).Distinct().Count());
        Assert.Equal(8, Identities.All.Select(i => i.Origin).Distinct().Count());
        Assert.All(Identities.All, i => Assert.Equal(7, Identities.Candidates(i).Count()));
        Assert.Equal(56, Identities.All.Sum(i => Identities.Candidates(i).Count()));
        Assert.All(Identities.All, i => Assert.False(i.KitComplete));
    }

    [Fact]
    public void Story_round_trips_and_older_saves_have_none()
    {
        var story = new StoryState();
        Investigate(story, Ctx());
        Say(story, Told.Partner, "start", "Show", Ctx());
        story.Departed(Mate);

        var save = SaveData.Capture(new Loadout(), new World.Pouch());
        save.Hero = Kit.Lancer.Id.Value;
        save.CaptureStory(story);
        var back = save.RestoreStory();

        Assert.Equal(story.Knowledge.Of(Mate.Value), back.Knowledge.Of(Mate.Value));
        Assert.Equal(story.Flags, back.Flags);
        Assert.Equal(Stance.Ally, back.With(Mate).Former);

        var path = Path.Combine(Directory.CreateTempSubdirectory().FullName, "save.json");
        var old = SaveData.Capture(new Loadout(), new World.Pouch());
        old.Hero = Kit.Lancer.Id.Value;
        old.Schema = 1;
        File.WriteAllText(path, SaveData.Write(old));
        Assert.Equal(LoadStatus.Loaded, new SaveStore(path).Load().Status);
    }

    [Fact]
    public void The_road_names_each_next_step_and_the_ending_is_due_once()
    {
        var story = new StoryState();
        string Next(bool atRisk = false) => MainRoad.Objective(story, atRisk);
        var steps = new List<string> { Next() };
        story.Flags.Add(MainRoad.TrialWon);
        steps.Add(Next());
        story.Flags.Add(PrototypeStory.Begun);
        Assert.Contains("Tamsin", Next());
        story.Knowledge.Learn(StoryState.Player, PrototypeStory.Testimony);
        Assert.Contains("ledger", Next());
        story.Knowledge.Learn(StoryState.Player, PrototypeStory.TornPage);
        Assert.Contains("missing page", Next());
        story.Flags.Add(PrototypeStory.ChapterOneDone);
        Assert.Contains("wild gate", Next());
        story.Knowledge.Learn(StoryState.Player, PrototypeStory.Recording);
        Assert.Contains("back to town", Next());
        story.Flags.Add(PrototypeStory.ChapterTwoDone);
        Assert.Equal(steps[1], Next());
        story.Flags.Add(MainRoad.CampCleared);
        steps.Add(Next(atRisk: true));
        story.Flags.Add(MainRoad.Banked);
        steps.Add(Next());
        story.Flags.Add(MainRoad.LairCleared);
        steps.Add(Next());
        Assert.Equal(Next(atRisk: true), steps[2]);
        Assert.False(MainRoad.EndingDue(story));
        story.Flags.Add(MainRoad.WardenBeaten);
        steps.Add(Next());
        Assert.Equal(6, steps.Distinct().Count());
        Assert.True(MainRoad.EndingDue(story));
        story.Flags.Add(MainRoad.EndingSeen);
        Assert.False(MainRoad.EndingDue(story));
    }
}
