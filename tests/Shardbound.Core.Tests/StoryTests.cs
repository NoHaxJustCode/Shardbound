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
        Assert.Contains("travel gate", Next());
        story.Flags.UnionWith(Tales.Select(t => t.Kept));
        Assert.Contains("five records", Next());
        story.Flags.Add(LastChapters.Torn);
        story.Flags.Add(LastChapters.FourDone);
        Assert.Contains("Warden", Next());

        // Someone who has not heard the bell follows the road alone.
        story.Flags.Remove(PrototypeStory.Begun);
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
        story.Flags.Add(PrototypeStory.Begun);
        Assert.Contains("find Ilse", Next());
        story.Flags.Add(LastChapters.MetIlse);
        Assert.Contains("Doorkeeper", Next());
        story.Flags.Add(LastChapters.DoorkeeperBeaten);
        Assert.Contains("to Ilse, behind", Next());
        story.Flags.Add(LastChapters.EndOne);
        steps.Add(Next());
        Assert.Equal(6, steps.Distinct().Count());
        Assert.True(MainRoad.EndingDue(story));
        Assert.Equal("One at a Time", MainRoad.EndingWords(story).Title);
        MainRoad.EndingShown(story);
        Assert.False(MainRoad.EndingDue(story));
    }

    private static readonly Tale[] Tales = BrokenStories.Tales.ToArray();

    /// <summary>Plays a tale to its choice, and gives the reply that starts with <paramref name="decision"/>'s place in the list.</summary>
    private static void PlayTale(StoryState story, Tale tale, string origin, string next)
    {
        var context = Ctx(partner: false, origin);
        Walk(story, tale.ContactNow(story), context);
        Assert.Null(tale.SecondNow(story, origin));
        story.Flags.Add(tale.Won);
        Walk(story, tale.SecondNow(story, origin)!, context);
        var answer = tale.SecondNow(story, origin)!;
        var choice = story.Legal(answer.Find("why"), context).FirstOrDefault(c => c.Next == next);
        Assert.NotNull(choice);
        story.Choose(answer.Find("why"), choice!, context);
    }

    /// <summary>Always gives the first reply.</summary>
    private static void Walk(StoryState story, Conversation talk, StoryState.Context context)
    {
        for (var line = talk.Start; ;)
        {
            var choice = story.Legal(line, context)[0];
            story.Choose(line, choice, context);
            if (choice.Next is not { } next)
                return;
            line = talk.Find(next);
        }
    }

    private static StoryState AfterChapterTwo(string crystal)
    {
        var story = new StoryState();
        story.Flags.UnionWith(new[] { PrototypeStory.Begun, MainRoad.TrialWon, PrototypeStory.ChapterTwoDone, crystal });
        return story;
    }

    [Fact]
    public void Every_tale_is_sound()
    {
        var facts = PrototypeStory.Facts.Keys.ToHashSet();
        Assert.Equal(5, Tales.Select(t => t.Id).Distinct().Count());
        Assert.All(Tales.SelectMany(t => t.All), talk => Assert.Empty(talk.Validate(facts, PrototypeStory.Speakers)));
        Assert.All(Tales.SelectMany(t => t.All).SelectMany(t => t.Lines), line => Assert.True(line.Text.Length is > 0 and < 420, line.Text));
    }

    [Theory]
    [InlineData("a", PrototypeStory.CrystalKept, "proved", true)]
    [InlineData("b", PrototypeStory.CrystalCopied, "proved", true)]
    [InlineData("a", PrototypeStory.CrystalGiven, "told", false)]
    [InlineData("b", PrototypeStory.CrystalKept, "kept", false)]
    public void Five_tales_can_be_played_in_any_order_to_any_end(string origin, string crystal, string end, bool trusted)
    {
        var story = AfterChapterTwo(crystal);
        foreach (var tale in Tales.Reverse())
        {
            Assert.False(BrokenStories.AllDone(story));
            Assert.Contains("5", MainRoad.Objective(story, false));
            PlayTale(story, tale, origin, end);
            Assert.True(tale.Done(story));
            Assert.Null(tale.SecondNow(story, origin));
            Assert.True(story.Knowledge.Knows(StoryState.Player, tale.Evidence));
            Assert.Equal(trusted, story.Flags.Contains(tale.Trust));
            Assert.Equal(end != "kept", story.Flags.Contains(tale.Told));
            Assert.NotEqual(story.Flags.Contains(tale.Told), story.Flags.Contains(tale.Kept));
        }

        Assert.True(BrokenStories.AllDone(story));
        Assert.Null(BrokenStories.NextStep(story));
    }

    [Theory]
    [InlineData("a", "covenant")]
    [InlineData("b", "dominion")]
    public void A_crystal_that_was_given_away_proves_nothing_until_it_is_asked_for(string origin, string own)
    {
        var story = AfterChapterTwo(PrototypeStory.CrystalGiven);
        var context = Ctx(partner: false, origin);
        var court = BrokenStories.Of("court").Answer.Find("why");
        Assert.DoesNotContain(story.Legal(court, context), c => c.Next == "proved");

        PlayTale(story, BrokenStories.Of(own), origin, "told");
        var asked = BrokenStories.Of(own).AnswerAsOwn;
        Assert.NotNull(Say(story, asked, "own", "You have", context));
        Assert.Null(Say(story, asked, "own", "I kept", context));
        Say(story, asked, "given", "Take", context);
        Assert.Single(story.Legal(court, context), c => c.Next == "proved");
    }

    [Fact]
    public void The_last_chapters_are_sound()
    {
        var facts = PrototypeStory.Facts.Keys.ToHashSet();
        foreach (var told in LastChapters.Tellings)
            Assert.All(told.All, talk => Assert.Empty(talk.Validate(facts, PrototypeStory.Speakers)));
    }

    [Theory]
    [InlineData("a", "told", 5, false)]
    [InlineData("b", "kept", 5, true)]
    [InlineData("b", "kept", 4, false)]
    [InlineData("a", "told", 0, true)]
    public void The_last_choice_takes_trust_only_for_the_third_ending(string origin, string end, int tell, bool partner)
    {
        var story = AfterChapterTwo(PrototypeStory.CrystalKept);
        var context = Ctx(partner, origin);
        foreach (var tale in Tales)
            PlayTale(story, tale, origin, end);

        Assert.True(LastChapters.TearDue(story));
        var tear = LastChapters.TearNow(story, origin);
        Assert.Contains(end == "told" ? "Half the town" : "Nine houses", tear.Find("taken").Text);
        Walk(story, tear, context);
        Assert.False(LastChapters.TearDue(story));

        var council = LastChapters.CouncilNow(story, origin);
        foreach (var tale in Tales.Take(tell))
            Assert.Equal(PartyChange.None, Say(story, council, "whom", $"Tell {tale.Contact}", context));
        foreach (var tale in Tales.Take(tell))
            Assert.Null(Say(story, council, "whom", $"Tell {tale.Contact}", context));
        var leaving = story.Legal(council.Find("whom"), context).Single(c => c.Text.StartsWith("That is everyone", StringComparison.Ordinal));
        Assert.Equal(partner ? "late" : "nyx", leaving.Next);
        Say(story, council, "door", "Then", context);
        Assert.False(LastChapters.DoorOpen(story));
        story.Flags.Add(MainRoad.WardenBeaten);
        Assert.True(LastChapters.DoorOpen(story));

        Walk(story, LastChapters.IlseNow(story, origin)!, context);
        story.Flags.Add(LastChapters.DoorkeeperBeaten);
        var last = LastChapters.IlseNow(story, origin)!;
        var replies = story.Legal(last.Find("early"), context).Select(c => c.Next).ToList();
        Assert.Contains("open", replies);
        Assert.Contains("shut", replies);
        Assert.Equal(Tales.All(t => story.Flags.Contains(t.Trust)), replies.Contains("one"));
        Assert.NotEqual(replies.Contains("one"), replies.Contains("who"));
        Assert.False(LastChapters.Ended(story));
    }

    [Theory]
    [InlineData("open", LastChapters.EndOpen)]
    [InlineData("shut", LastChapters.EndShut)]
    [InlineData("one", LastChapters.EndOne)]
    public void Each_ending_is_reached_alone_or_together_and_has_its_own_last_words(string line, string flag)
    {
        foreach (var partner in new[] { true, false })
        {
            var story = AfterChapterTwo(PrototypeStory.CrystalKept);
            var last = LastChapters.For("a").Last;
            story.Choose(last.Find(line), story.Legal(last.Find(line), Ctx(partner))[0], Ctx(partner));
            Assert.Single(story.Flags, f => f.StartsWith("ending.", StringComparison.Ordinal));
            Assert.Contains(flag, story.Flags);
            Assert.NotNull(LastChapters.Ending(story));
            Assert.Null(LastChapters.IlseNow(story, "a"));
        }
    }

    [Fact]
    public void Nyx_is_only_named_to_someone_who_promised_to_ask()
    {
        var story = AfterChapterTwo(PrototypeStory.CrystalKept);
        var queue = LastChapters.For("a").Queue;
        Assert.Null(Say(story, queue, "child", "What was", Ctx()));
        Say(story, LastChapters.For("a").Council, "nyx", "I will ask", Ctx());
        Assert.NotNull(Say(story, queue, "child", "What was", Ctx()));
        Assert.NotNull(Say(story, LastChapters.For("a").Last, "one_cost", "Take the woman", Ctx()));
    }
}
