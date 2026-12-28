using static Shardbound.Core.Story.Script;

namespace Shardbound.Core.Story;

/// <summary>
/// Chapters 4 to 6: what comparing the five records does, the evening behind the Warden's door, and the last choice.
/// All three endings can be reached alone.
/// </summary>
public static class LastChapters
{
    public const string Taken = "fact.testimony.town_taken";
    public const string Waiting = "fact.evidence.still_waiting";

    /// <summary>The records have been laid side by side.</summary>
    public const string Torn = "chapter4.torn";
    public const string FourDone = "chapter4.done";

    /// <summary>The place behind the Warden's door, and what winning there sets.</summary>
    public const string Place = "unwritten";
    public const string DoorkeeperBeaten = "place.unwritten.won";
    public const string MetIlse = "chapter5.met";

    /// <summary>Exactly one is set when the story ends.</summary>
    public const string EndOpen = "ending.open", EndShut = "ending.shut", EndOne = "ending.one";

    public static readonly IReadOnlyList<Fact> Facts = new Fact[]
    {
        new(Taken, FactKind.Testimony, "claim.agreeing_pulls_realms", true, "When the five records were read together, the gate in the square opened by itself and took part of the town. Ren says that agreeing is what pulls."),
        new(Waiting, FactKind.Evidence, "claim.people_left_behind", true, "The people left outside the gates are still there, still queueing. For them it has been one evening."),
    };

    /// <summary>What the other traveller says in these chapters, when they are there.</summary>
    private sealed record Mate(string Name, string Late, string Open, string Shut, string One);

    private static readonly Mate Mira = new("Mira",
        Late: "You read all five aloud in there. I was outside, holding your coat. I would have liked to hear the end of the world from you, and not through a door.",
        Open: "I have somebody's grandfather by the hand, and I don't know whose. We will find out. It is only a very large lost property office.",
        Shut: "I will keep this with you. I said I would carry things with you, and I did not say only the good ones. But I will never sing that song again.",
        One: "Mine is called Tobin. He is frightened of stairs, and he makes his own cheese. I have only had his memory for an hour, and I would fight anyone for him.");

    private static readonly Mate Cael = new("Cael",
        Late: "Six pages I wrote on that bell. You had the other five hundred, and you let me go on guessing. I would have shared mine.",
        Open: "Well, the history books are ruined. Good. Hold that end of the stretcher, would you? I will start on a new one tomorrow.",
        Shut: "I am going to write it all down, and seal it, and put a date on the seal. Somebody after us can be braver. Don't ask me to burn it.",
        One: "I carried mine all the way up the hill and gave her back to her own great-great-grandchildren. She told them to stand up straight. Best relic I ever recovered.");

    /// <summary>Everything one protagonist hears from chapter 4 on.</summary>
    public sealed record Telling(
        Conversation Tear, Conversation TearLoud, Conversation Council, Conversation CouncilLater,
        Conversation Queue, Conversation QueueLater, Conversation Ilse, Conversation Last)
    {
        public IReadOnlyList<Conversation> All => new[] { TamsinAtTheEdge, TamsinAfter, TamsinHome, Tear, TearLoud, Council, CouncilLater, Queue, QueueLater, Ilse, Last };
    }

    private static Conversation TearOf(bool loud) => new(loud ? "talk.tear_loud" : "talk.tear", new Line[]
    {
        new("start", "Tamsin", "Put them down here. Mind the ink. A list, an order, a voice, a drawing and a pact. Some are only your own copies, but you copy very neatly. Nobody has ever had all five on one desk.", Go("Read them through, in order.", "read")),
        new("read", "The five records", "They fit together like a broken plate. He sold the places. She pulled the roots. He shut the gate. She kept the drawings. And all five of them promised to say something else.", new Choice[]
        {
            new("So that is what happened.", "open", If(Is(ConditionKind.HasPartner)), Then(Set("bond.at_tear"))),
            new("So that is what happened.", "open", If(Is(ConditionKind.Solo))),
            new("Put them away again.", null),
        }),
        new("open", "The gateway", "Outside, the dead gate lights up. It has done that before. This time it opens, and then it goes on opening.", Go("Run.", "taken", Do(EffectKind.Learn, Taken), Set(Torn))),
        loud
            ? new("taken", "The gateway", "Half the town is gone. The market, the school, the whole of Well Street. There is no rubble. There is only an edge, very clean, with evening light on the other side.", Go("Why so much?", "much"))
            : new("taken", "The gateway", "Nine houses and the school are gone. There is no rubble. There is only an edge, very clean, with evening light on the other side.", Go("Why so much?", "much")),
        loud
            ? new("much", "The gateway", "People have been talking about your records for days, in every inn. It had a great deal to pull on.", Go("The school.", "ren"))
            : new("much", "The gateway", "You had kept most of it quiet. It was still enough.", Go("The school.", "ren")),
        new("ren", "Ren", "You think we lied because we're cowards. Some of us are. We're also the reason your town was still here this morning.", Go("There were children in there.", "bell")),
        new("bell", "Tamsin", "Hush. Listen at the edge. That's the school bell. Somebody in there has got them all in a line and is counting them. They aren't dead. They're only somewhere else.",
            Go("Then we go and fetch them.", null)),
    });

    /// <summary>One faction's friend is told everything. Late, if they were kept in the dark about their own part.</summary>
    private static IEnumerable<Choice> Tell(string id, string whom) => new[]
    {
        new Choice($"Tell {whom} all of it.", id, If(Is(ConditionKind.NotFlag, $"heard.{id}"), Is(ConditionKind.Flag, $"tale.{id}.told")), Then(Set($"heard.{id}"), Set($"trust.{id}"))),
        new Choice($"Tell {whom} all of it.", id + "_late", If(Is(ConditionKind.NotFlag, $"heard.{id}"), Is(ConditionKind.Flag, $"tale.{id}.kept")), Then(Set($"heard.{id}"), Set($"trust.{id}"))),
    };

    private static Choice[] Whom(params Choice[] then) =>
        Tell("dominion", "Eren").Concat(Tell("covenant", "Ivo")).Concat(Tell("legion", "Rovan"))
            .Concat(Tell("court", "Seris")).Concat(Tell("freebound", "Liora")).Concat(then).ToArray();

    private static IEnumerable<Line> Answers()
    {
        Line Said(string id, string who, string text) => new(id, who, text, Go("Who else?", "whom"));
        return new[]
        {
            Said("dominion", "Eren", "So they bought the front of the queue, and I built the lamps that kept the receipt warm. Right. What do you need? I can do ladders. I can do a great many ladders."),
            Said("dominion_late", "Eren", "You knew, when the oil came. I did wonder what it cost. I wish you had said. I am cross, and I will be cross later. What do you need?"),
            Said("covenant", "Ivo", "All five of them. Well. When a bed's gone bad you don't shout at the soil. You get everyone out with a spade. I'll ask at the grove."),
            Said("covenant_late", "Ivo", "Oh. Oh, that's why there was a biscuit. You could have told me, you know. I talk to trees all day. I'm very used to bad news."),
            Said("legion", "Rovan", "Then the rearguard never crossed. They could still be standing there, in step. Give me a day. I will bring people who know how to walk in a line, and how to bring one home."),
            Said("legion_late", "Rovan", "There was nothing wrong with that water. I said I would not hold my tongue for ever. I am glad that I don't have to. I will bring people."),
            Said("court", "Seris", "Five sources, independent, hostile to one another, and in agreement. Do you know how rare that is? I think I need to sit down. I also think I know thirty people who are owed something useful to do."),
            Said("court_late", "Seris", "I found out on Thursday, as it happens. I said that I would. I have been waiting to see whether you would tell me. Thank you. That was going to be a very unpleasant letter."),
            Said("freebound", "Liora", "So everything that fell out of the gates was running from the same evening. The foxes weren't lost. They were early! I'll get the wagons."),
            Said("freebound_late", "Liora", "Not drains, then. I knew it wasn't drains! Next time just tell me, and I'll shout for a bit, and then I'll get the wagons. See? I'm getting the wagons."),
        };
    }

    /// <summary>
    /// Exactly one way on is on offer: past a partner who was there for the tear and was never told, past Nyx unless
    /// already met, and to the door.
    /// </summary>
    private static Choice[] Enough()
    {
        const string text = "That is everyone who needs to know.";
        var there = Is(ConditionKind.Flag, "bond.at_tear");
        var notThere = Is(ConditionKind.NotFlag, "bond.at_tear");
        var told = Is(ConditionKind.Flag, "bond.five");
        var untold = Is(ConditionKind.NotFlag, "bond.five");
        var partner = Is(ConditionKind.HasPartner);
        var next = new (Condition Nyx, string Line)[] { (Is(ConditionKind.NotFlag, "nyx.met"), "nyx"), (Is(ConditionKind.Flag, "nyx.met"), "door") };
        return next.SelectMany(n => new[]
            {
                new Choice(text, n.Line, If(n.Nyx, Is(ConditionKind.Solo))),
                new Choice(text, n.Line, If(n.Nyx, partner, told)),
                new Choice(text, n.Line, If(n.Nyx, partner, untold, notThere)),
            })
            .Prepend(new Choice(text, "late", If(partner, untold, there)))
            .Append(new Choice("Give me a moment.", null)).ToArray();
    }

    private static Effect[] ToldLate(int trust, EffectKind kind, int value) => BrokenStories.Facts
        .Select(f => Do(EffectKind.TellPartner, f.Id))
        .Append(Do(EffectKind.Trust, value: trust)).Append(Do(kind, value: value)).Append(Set("bond.five")).ToArray();

    private static Conversation CouncilWith(Mate mate) => new("talk.council", new Line[]
    {
        new("start", "Ren", "They have come. All of them, in one room, and nobody has thrown a chair. Every one you tell is another pair of hands. It is also another thread for that thing to pull on. So. Who hears what?", Whom(Enough())),
        new("whom", "Ren", "The edge has moved. A yard, perhaps. I would call that a fair price, if it stops there. Who else?", Whom(Enough())),
        new("late", mate.Name, mate.Late, new Choice[]
        {
            new("You are right. I should have told you first.", "nyx", Then: ToldLate(-5, EffectKind.Respect, 5)),
            new("There was no time.", "nyx", Then: ToldLate(-15, EffectKind.Resentment, 15)),
        }),
        new("nyx", "Nyx", "Nobody invited me, so I came in through the wall. Nyx. I have been listening. I don't remember being born, you see. I do remember queueing. If anyone in there is short of a child, would you ask them what it was called?",
            new Choice[]
            {
                new("I will ask.", "door", Then: Then(Set("nyx.promised"), Set("nyx.met"))),
                new("I can't promise anything.", "door", Then: Then(Set("nyx.met"))),
            }),
        new("door", "Ren", "The way in is behind the Warden. It always was. That lock isn't there to keep something out, and the Warden carries the key. Take a coat. It's evening in there. It is always evening in there.",
            Go("Then I know where to go.", null, Set(FourDone))),
    }.Concat(Answers()).ToArray());

    /// <summary>For telling the rest of them after all.</summary>
    private static readonly Conversation Later = new("talk.council_later", new Line[]
    {
        new("start", "Ren", "Most of them are still here. They say it's for the soup. Is there anyone else who ought to know?", Whom(new Choice("Not now.", null))),
        new("whom", "Ren", "I will find another chair. Who else?", Whom(new Choice("That is all.", null))),
    }.Concat(Answers()).ToArray());

    private static readonly Line RopeAsks = new("child", "Woman at the rope", "Excuse me. You came from the front. Did you see a child go under the rope? Small. Very quick. I only looked down to find the tickets.", new Choice[]
    {
        new("What was the child called?", "nyx", If(Is(ConditionKind.Flag, "nyx.promised")), Then(Set("nyx.named"))),
        new("I will keep an eye out.", null),
    });

    private static readonly Line RopeAnswers = new("nyx", "Woman at the rope", "Nyx. After my mother. Would you tell them I'm not cross? I have kept their place.", Go("I will tell them.", null));

    private static readonly Conversation QueueTalk = new("talk.queue", new Line[]
    {
        new("start", "Man with two bags", "Back of the line is that way, friend. No, don't apologise, everyone does it. It's moving. Well. It was moving. I packed sandwiches. They're still fresh, isn't that a thing?", new Choice[]
        {
            new("How long have you been waiting?", "long"),
            new("Is there a school here?", "school"),
            new("Leave him to his sandwiches.", null),
        }),
        new("long", "Man with two bags", "Since supper. My wife went through just ahead of me, with the little one. She'll have the kettle on by now.", new Choice[]
        {
            new("Is there a school here?", "school"),
            new("I'm sure she will.", null),
        }),
        new("school", "Teacher", "We are quite all right, thank you. Everyone is holding hands. I told them it was an outing. We have met some people who say that it is still the day the world broke. I do not know what to teach them. What do I teach them?", new Choice[]
        {
            new("Stay in line. I will get you home.", "child"),
        }),
        RopeAsks,
        RopeAnswers,
    });

    private static readonly Conversation QueueAfter = new("talk.queue_later", new Line[]
    {
        new("start", "Man with two bags", "Here, that's odd. My sandwiches have gone stale. And I'm hungry. I haven't been hungry since supper. What time is it?", new Choice[]
        {
            new("Look for the woman at the rope.", "child", If(Is(ConditionKind.Flag, "nyx.promised"), Is(ConditionKind.NotFlag, "nyx.named"))),
            new("It's getting late.", null),
        }),
        RopeAsks,
        RopeAnswers,
    });

    /// <summary>Before the fight.</summary>
    private static readonly Conversation Keeper = new("talk.ilse", new Line[]
    {
        new("start", "Ilse", "Oh, you're from the other side! Is it morning? They said they'd open in the morning.", Go("You're Ilse.", "calm")),
        new("calm", "Ilse", "I am. Have we met? I'm sorry, it has been such a long evening. I go up and down the line and tell people it won't be much longer. I think I have told some of them twice.", Go("Why hasn't the morning come?", "keeper")),
        new("keeper", "Ilse", "It's the Doorkeeper. The founders left him to keep order until the gates opened. He takes it very seriously. He has decided that if they open in the morning, then it had better not be morning. I have asked him. He's bigger than I am.",
            Go("I will ask him.", null, Set(MetIlse), Do(EffectKind.Learn, Waiting))),
    });

    private static Conversation LastTalk(Mate mate) => new("talk.last", new Line[]
    {
        new("start", "Ilse", "I'm Ilse. I look after the line. The candles are burning down. They never burned down. And that little boy has just yawned. What did you do? No. Tell me the other thing first. How long has it been?", new Choice[]
        {
            new("Three hundred years.", "years", Then: Then(Set(MetIlse), Do(EffectKind.Learn, Waiting))),
            new("Not now. I will come back.", null),
        }),
        new("years", "Ilse", "Three hundred. I told that man his wife would have the kettle on.", Go("Sit down with her.", "through")),
        new("through", "Ilse", "Did they get through? The ones at the front? Was there enough time?", Go("Everyone I have ever met is here because there was.", "early")),
        new("early", "Ilse", "Then it was worth being early. All right. Up we get. They'll be hungry soon, and then cold, and I can't tell them it won't be much longer unless it's true. You know what's out there. What do we do?", Choices()),
        new("again", "Ilse", "I'm listening. But the candles are quite short. What do we do?", Choices()),
        new("who", "Ilse", "One at a time. I like that. But each of them needs somebody out there who'll carry them home and mean it. From every side, or we are only choosing who gets left again. Do you have people like that? In all five?",
            new Choice[]
            {
                new("Not yet. I can still go and ask.", null),
                new("What else could we do?", "again"),
            }),

        new("open", "The gateway", "You go up to the bell. It has been three hundred years, and the rope is still warm from her hands. You ring it early. You ring it so that they have time.", Go("Open every gate.", "open_cost", Set(EndOpen))),
        new("open_cost", "The gateway", "The Realms come together like carts on a bridge. Towers fall. Two rivers try to use one bed. For three days nobody knows whose street they are standing in.", Go("Keep ringing.", "open_hurt")),
        new("open_hurt", "The gateway", "Many are hurt, on both sides, and some of them do not get up. And everywhere, people who don't know each other are passing children along a line.",
            Go("Look for Ilse.", "open_ilse")),
        new("open_ilse", "Ilse", "It's morning. Look at it. It's a dreadful morning. I counted them all out. The school went first. I'm going to go and help whoever is standing next to me. You should too.", After("Help whoever is standing next to you.", "open_mate")),
        new("open_mate", mate.Name, mate.Open, Go("Take the other end.", null)),

        new("shut", "Ilse", "The ones who came this week can still go back. The teacher and her children. The gate remembers them. The rest of us are much too long ago. I see. No, I do see. Somebody has already done these sums once.", Go("I'm sorry.", "shut_cost", Set(EndShut))),
        new("shut_cost", "Teacher", "All present. All holding hands. What do I tell them? They have met those people. That boy gave one of mine a sandwich.", Go("\"Remember it the way I tell you.\"", "shut_ilse")),
        new("shut_ilse", "Ilse", "Go on, then. Quickly, while they aren't looking. I'll tell them it won't be much longer. I'm good at that. Would you leave me the lamp?", After("Leave her the lamp.", "shut_mate")),
        new("shut_mate", mate.Name, mate.Shut, Go("Turn the key.", null)),

        new("one", "Ilse", "One stranger each. You hold their memory, and you walk them home, and you don't let go until somebody there knows their name. It'll take years. Good. I'd have liked to do it slowly the first time.", Go("Who goes first?", "one_first", Set(EndOne))),
        new("one_first", "The gateway", "The teacher and her class walk out first, all holding hands. Then the man with two bags, with the baker from the lamp quarter. He has a great many great-grandchildren, and one of them has his ears. A sergeant takes a soldier of the rearguard by the arm, in step.", Go("And the next.", "one_cost")),
        new("one_cost", "The gateway", "Some of those who offered cannot bear it, and hand the memory back in tears, and somebody else has to start again. The line gets shorter by one, and then by one.",
            new Choice[]
            {
                new("Take the woman at the rope to Nyx.", "one_nyx", If(Is(ConditionKind.Flag, "nyx.named"))),
                new("Keep going.", "one_ilse"),
            }),
        new("one_nyx", "Nyx", "She says I'm late for supper. She says she kept my place. I had a joke ready, you know. I had it ready for years.", Go("Give them the room.", "one_ilse")),
        new("one_ilse", "Ilse", "I'll go last, of course. Somebody has to keep the line. Is it all right if I ask who's got me?", Go("Tamsin. Her family has remembered your bell for three hundred years.", "one_home")),
        new("one_home", "Tamsin", "Come along, dear. Mind the step. It's morning.", After("Blow out the last candle, and walk behind them.", "one_mate")),
        new("one_mate", mate.Name, mate.One, Go("Go home.", null)),
    });

    private static Choice[] Choices() => new Choice[]
    {
        new("Open the gates. Tell everyone, all at once.", "open"),
        new("Keep them shut. Take back only the ones from this week.", "shut"),
        new("Take them home one at a time.", "one", If(Is(ConditionKind.TrustedByAll))),
        // The same words, for someone who still has people to win over.
        new("Take them home one at a time.", "who", If(Is(ConditionKind.NotTrustedByAll))),
        new("Give me a moment.", null),
    };

    /// <summary>One reply, after which a partner has a word if there is one.</summary>
    private static Choice[] After(string reply, string mate) => new Choice[]
    {
        new(reply, mate, If(Is(ConditionKind.HasPartner))),
        new(reply, null, If(Is(ConditionKind.Solo))),
    };

    private static readonly Conversation TamsinAtTheEdge = new("talk.tamsin_edge", new Line[]
    {
        new("start", "Tamsin", "Mind the edge. I have moved the desk back from it twice. They rang the school bell again at noon. I think they do it so that we'll know.", Go("We will get them back.", null)),
    });

    private static readonly Conversation TamsinAfter = new("talk.tamsin_after", new Line[]
    {
        new("start", "Tamsin", "The school is back. One of the little ones brought me a drawing, a long line of people holding bags. I haven't filed it. I don't know what to file it under.", Go("Leave it out on the desk.", null)),
    });

    private static readonly Conversation TamsinHome = new("talk.tamsin_home", new Line[]
    {
        new("start", "Tamsin", "Shh. She's asleep in the good chair. She wanted to know whether anybody was waiting for her to do anything, and I said no, and she went out like a lamp.", Go("Close the door quietly.", null)),
    });

    private static Telling Tell(Mate mate) =>
        new(TearOf(loud: false), TearOf(loud: true), CouncilWith(mate), Later, QueueTalk, QueueAfter, Keeper, LastTalk(mate));

    private static readonly Telling AsMira = Tell(Cael);
    private static readonly Telling AsCael = Tell(Mira);

    public static readonly IReadOnlyList<Telling> Tellings = new[] { AsMira, AsCael };

    public static Telling For(string origin) => origin == "a" ? AsMira : AsCael;

    public static readonly IReadOnlyList<string> Speakers = Tellings
        .SelectMany(t => t.All).SelectMany(c => c.Lines).Select(l => l.Speaker).Distinct().ToList();

    /// <summary>What Tamsin says once the town has changed, or null while she still has chapters 1 to 3 to talk about.</summary>
    public static Conversation? TamsinNow(StoryState story, string origin) =>
        TearDue(story) ? TearNow(story, origin)
        : story.Flags.Contains(EndOne) ? TamsinHome
        : Ended(story) ? TamsinAfter
        : story.Flags.Contains(Torn) ? TamsinAtTheEdge : null;

    public static bool TearDue(StoryState story) => BrokenStories.AllDone(story) && !story.Flags.Contains(Torn);

    private static bool Loud(StoryState story) => BrokenStories.Tales.Count(t => story.Flags.Contains(t.Told)) >= 3;

    /// <summary>The more people already knew, the more of the town goes.</summary>
    public static Conversation TearNow(StoryState story, string origin) =>
        Loud(story) ? For(origin).TearLoud : For(origin).Tear;

    /// <summary>The five are in town from the tear until the end, for anyone who still has to be told.</summary>
    public static bool CouncilOpen(StoryState story) => story.Flags.Contains(Torn) && !Ended(story)
        && (!story.Flags.Contains(FourDone) || BrokenStories.Tales.Any(t => !story.Flags.Contains($"heard.{t.Id}")));

    public static Conversation CouncilNow(StoryState story, string origin) =>
        story.Flags.Contains(FourDone) ? For(origin).CouncilLater : For(origin).Council;

    /// <summary>The Warden's key opens the way once the player knows what it is for.</summary>
    public static bool DoorOpen(StoryState story) => story.Flags.Contains(FourDone) && story.Flags.Contains(MainRoad.WardenBeaten) && !Ended(story);

    public static Conversation QueueNow(StoryState story, string origin) =>
        story.Flags.Contains(DoorkeeperBeaten) ? For(origin).QueueLater : For(origin).Queue;

    public static Conversation? IlseNow(StoryState story, string origin) =>
        Ended(story) ? null : story.Flags.Contains(DoorkeeperBeaten) ? For(origin).Last : For(origin).Ilse;

    public static bool Ended(StoryState story) => Ending(story) is not null;

    /// <summary>The words of the last screen, or null while the story goes on.</summary>
    public static (string Title, string Text)? Ending(StoryState story) =>
        story.Flags.Contains(EndOpen) ? ("It Was a Dreadful Morning",
            "Everyone knows. Nobody agrees yet about what to do with it, but for the first time they are all disagreeing about the same thing.\n\n" +
            "The two rivers have settled on one bed. There is a wall in the new market with the names of those who were hurt when the Realms met. People add to it, and people bring it flowers, and nobody has ever tried to tidy it.\n\n" +
            "Every morning, at an hour that is slightly too early, somebody rings the bell.")
        : story.Flags.Contains(EndShut) ? ("The Sixth Story",
            "The school is back, and so are the houses. " + (Loud(story)
                ? "You took back everything you had told them. The records were forged, you said, and it was only a storm. The founders"
                : "It was a storm, you said. A strange one. The founders") + " told five stories, and now there is a sixth, and it is yours.\n\n" +
            "The Realms are quiet. Nobody's kitchen has stars in it. It is a good peace, and you will be thanked for it all your life.\n\n" +
            "On some evenings you walk past the sealed door and put your hand on the stone. Somebody on the other side is telling people that it won't be much longer.")
        : story.Flags.Contains(EndOne) ? ("One at a Time",
            "It took eleven years. There were quarrels, and there was a winter when hardly anyone came to carry. The line got shorter by one, and then by one.\n\n" +
            "In every town now there is somebody who talks a little oddly and is very surprised by the price of bread. Nobody sings the old lesson. The children have a better one, and they argue about it.\n\n" +
            "Tamsin's desk has two chairs. At night, when they put out the lamp, she says good night to Ilse, and Ilse says it back.")
        : null;

    /// <summary>The next step of these chapters, or null when none waits.</summary>
    public static string? NextStep(StoryState story)
    {
        if (!BrokenStories.AllDone(story) || Ended(story))
            return null;
        if (!story.Flags.Contains(Torn))
            return "Take the five records to Tamsin in town.";
        if (!story.Flags.Contains(FourDone))
            return "All five factions have come to town. Decide who hears the truth.";
        if (!story.Flags.Contains(MainRoad.WardenBeaten))
            return "Beat the Warden behind the sealed door in town. It carries the key.";
        if (story.Flags.Contains(DoorkeeperBeaten))
            return "Go to Ilse, behind the sealed door, and decide what happens to them.";
        return !story.Flags.Contains(MetIlse)
            ? "Use the Warden's key on the sealed door in town, and find Ilse."
            : "Beat the Doorkeeper, who will not let the morning come.";
    }
}
