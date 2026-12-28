using static Shardbound.Core.Story.Script;

namespace Shardbound.Core.Story;

/// <summary>
/// The opening at the dead gateway and chapters 1 and 2, and what the companion says. Chapter 3 is in
/// <see cref="BrokenStories"/> and the rest in <see cref="LastChapters"/>. The approved outline is in
/// docs/design/story.md. Fact IDs are written to saves, so they never change.
/// </summary>
public static class PrototypeStory
{
    public const string BeliefA = "fact.belief.a";
    public const string BeliefB = "fact.belief.b";
    public const string Voice = "fact.testimony.voice";
    public const string Testimony = "fact.testimony.witness";
    public const string Record = "fact.evidence.record";
    public const string TornPage = "fact.evidence.torn_page";
    public const string Visitor = "fact.testimony.visitor";

    /// <summary>The player has said who they are.</summary>
    public const string Chosen = "opening.chosen";

    /// <summary>The opening has been heard, or left early. Set by the game, not by a reply.</summary>
    public const string Begun = "opening.begun";

    /// <summary>The player has answered the other traveller, one way or the other.</summary>
    public const string Met = "opening.met";
    public const string ChapterOneDone = "chapter1.done";

    public const string Recording = "fact.evidence.recording";
    public const string PromiseAurel = "fact.evidence.promise_aurel";
    public const string PromiseSylara = "fact.evidence.promise_sylara";
    public const string EnvoyAnswered = "envoy.answered";
    public const string ChapterTwoDone = "chapter2.done";

    /// <summary>What was done with the crystal. Exactly one is set when chapter 2 ends.</summary>
    public const string CrystalGiven = "chapter2.given", CrystalKept = "chapter2.kept", CrystalCopied = "chapter2.copied";

    /// <summary>The words of the screen shown in town after the first win over the Warden. True for any player, whatever they have found.</summary>
    public const string EndingTitle = "Locked From This Side";
    public const string EndingText =
        "The Warden is down, and its key is warm in your hand. For three hundred years everyone has said it was " +
        "guarding the town from whatever lay beyond that door. But the lock is on this side.\n\n" +
        "Behind the stone, very faintly, a bell is ringing. It is early. Somebody is still giving you time.\n\n" +
        "The rest of the story is waiting in town.";

    public static readonly IReadOnlyDictionary<string, Fact> Facts = new[]
    {
        new Fact(BeliefA, FactKind.Belief, "claim.makers_overreached", true, "You were raised to believe the makers of the Archive dug too deep, and nature broke. Nobody could have stopped it."),
        new Fact(BeliefB, FactKind.Belief, "claim.saboteurs", true, "You were raised to believe saboteurs destroyed the Archive in the night, without warning."),
        new Fact(Voice, FactKind.Testimony, "claim.warning_delivered", true, "A woman's voice in the dead gateway said the warning was delivered, and asked why nobody had opened the gates."),
        new Fact(Testimony, FactKind.Testimony, "claim.warning_delivered", true, "Tamsin's family has always remembered a bell, rung hours before the end, and people waiting for an answer."),
        new Fact(Record, FactKind.Evidence, "claim.warning_delivered", true, "A dated dispatch warned that the gate was failing. The Dominion and Covenant offices both stamped it received, four hours before the end."),
        new Fact(TornPage, FactKind.Evidence, "claim.still_hidden", true, "The page after the warning has been torn out of the ledger, and recently."),
        new Fact(Visitor, FactKind.Testimony, "claim.still_hidden", true, "Tamsin says a visitor with faction papers read the ledger after harvest, then left by the wild gate."),
        new Fact(Recording, FactKind.Evidence, "claim.keeper_rang_it", true, "Ilse, keeper of the Archive, recorded that she was shutting it down and rang the bell early. She had been promised the gates would be held open."),
        new Fact(PromiseAurel, FactKind.Evidence, "claim.founder_promised", true, "Ilse thanked someone called Aurel for promising to hold the gate. It is the name of the Dominion's founder, and of every Chancellor since."),
        new Fact(PromiseSylara, FactKind.Evidence, "claim.founder_promised", true, "Ilse thanked someone called Sylara for promising to hold the gate. It is the name of the Covenant's founder, and of every Matriarch since."),
    }.Concat(BrokenStories.Facts).Concat(LastChapters.Facts).ToDictionary(f => f.Id);

    public static readonly IReadOnlySet<string> Speakers = new HashSet<string>
    {
        "The market", "The gateway", "The guardian", "Teacher", "Children", "A woman's voice",
        "Tamsin", "Old ledger", "Cael", "Mira", "The wild gate", "Ilse", "The envoy",
    }.Union(BrokenStories.Speakers).Union(LastChapters.Speakers).Union(SideStories.Speakers).Union(FirstDay.Speakers).ToHashSet();

    /// <summary>What differs between the two playable tellings. Origin "a" is Mira, "b" is Cael.</summary>
    private sealed record Voicing(
        string Name, string Belief, string Lesson, string TamsinDoubts,
        string Compare, string Offer, string Joined, string Alone, string Waiting,
        string Idle, string Asked, string Shown, string Hidden, string Confront, string Forgiven, string Angry,
        string Vow, string Leave, string FormerStart, string FormerBack, string FormerRefused,
        string AboutIlse, string AllFive, string EnvoyGreets, string Founder, string Promise, string Title);

    private static readonly Voicing Mira = new(
        "Mira", BeliefA,
        Lesson: "The makers dug too deep, and the roots of the world let go. Nobody could have stopped it. We remember it!",
        TamsinDoubts: "Nobody could have stopped it. That is how the Covenant tells it. Then who was the bell for?",
        Compare: "I hoped you would know. My grove keeps ten thousand memories of that day, and there is no bell in any of them.",
        Offer: "Mira Saren. I look after memories for the Covenant, and I have just heard one nobody gave me. Two of us heard it. We should not have to carry it separately.",
        Joined: "Good. There is a records keeper here called Tamsin. People say she never throws anything away.",
        Alone: "Then go gently. Start with Tamsin, the records keeper. I will be in the town if you want company.",
        Waiting: "I keep hearing her. She did not sound afraid. She sounded patient, and that is worse.",
        Idle: "You have the look of someone holding something heavy. What is it?",
        Asked: "I think somebody loved those people enough to ring a bell for them. I would have liked to sit with her a while. Thank you for asking.",
        Shown: "Our stamp. We sing that nobody could have known, and it was stamped received. You could have spared me this. Thank you for not sparing me.",
        Hidden: "You have been quiet since the ledger. I will not pull it out of you.",
        Confront: "You knew our office had the warning. You let me sing that song at the fire and said nothing.",
        Forgiven: "It was mine to know. Next time, let me be hurt by the truth while you are standing there.",
        Angry: "Then you are keeping people's memories from them. I know what that is called.",
        Vow: "I have kept other people's promises all my life. I would like one of my own. If you mean it, yes.",
        Leave: "Then I will take the grove road. There are people out there missing pieces of themselves.",
        FormerStart: "I have been asking people what they dream about. More of them hear a bell than you would think. Did you come to help, or to ask?",
        FormerBack: "I missed having someone to be wrong with. Yes.",
        FormerRefused: "No. I am not ready to be easy with you again.",
        AboutIlse: "She told them to help whoever was standing next to them. People who want to break the world don't say that. I am glad she has a name.",
        AllFive: "All five. And ours pulled the roots out because she was frightened for a forest. I have been that frightened. Thank you for reading it to me yourself. Will you sit here until I have finished being quiet?",
        EnvoyGreets: "Keeper Saren. The grove has been worried about you. That crystal you are carrying is not a well thing. Let us look after it for you.",
        Founder: "Sylara", Promise: PromiseSylara, Title: "Matriarch");

    private static readonly Voicing Cael = new(
        "Cael", BeliefB,
        Lesson: "Saboteurs came in the night and broke what they could never build. Nobody was warned. We remember it!",
        TamsinDoubts: "Nobody was warned. That is how the Dominion tells it. Then tell me what the bell was for.",
        Compare: "I was hoping you would tell me. In the history I was taught, nobody rang anything.",
        Offer: "Cael Varyn. I recover relics for the Dominion, with a licence and everything. I came to look at a dead gate and it spoke to me. I would rather not follow that up alone.",
        Joined: "Good. There is a records keeper in town called Tamsin. If anyone wrote it down, she still has it.",
        Alone: "Fair enough. Start with Tamsin, the records keeper. I will be around the town if you change your mind.",
        Waiting: "I have filled six pages on one bell. Tell me you have something better.",
        Idle: "You have that look. Out with it.",
        Asked: "I think a relic does not get to change its story, and people do. So I would trust the relic. Nobody usually asks me, you know.",
        Shown: "Received. That is our stamp. I have worn that stamp on my coat. You could have burned this and let me go on being proud. Thank you.",
        Hidden: "You closed that ledger quickly. I noticed. I notice things for a living.",
        Confront: "You knew our office had the warning, and you let me stand there defending them.",
        Forgiven: "All right. I would have been tempted too. Do not do it twice.",
        Angry: "That is what they said as well, I expect. For our own good.",
        Vow: "I am better with old things than with people. But yes. If you mean it, yes.",
        Leave: "Then I will follow this on my own. Those people were owed an answer, and I mean to find it.",
        FormerStart: "I have been knocking on doors about that bell. Most of them shut again. What do you want?",
        FormerBack: "Once more, then. I kept your place in my notes.",
        FormerRefused: "No. I check my sources now, and I have checked you.",
        AboutIlse: "So the saboteur in my schoolbook was the keeper, and she warned them first. There is a crossed-out bell on my licence. I always thought it was just a pattern.",
        AllFive: "He sold the gate. My family has a very old house, and no idea how we came by it. I think I have an idea now. Thank you for telling me yourself. Let me write it down. My hand is not very steady.",
        EnvoyGreets: "Mister Varyn. Excellent work. The Dominion has been looking for that crystal for some time. I will sign for it, and you can be home by supper.",
        Founder: "Aurel", Promise: PromiseAurel, Title: "Chancellor");

    /// <summary>Everything one protagonist can hear, with the other as the traveller they meet.</summary>
    public sealed record Telling(
        Conversation Opening, Conversation Meeting, Conversation MeetingInTown, Conversation Stranger, Conversation Witness,
        Conversation Archive, Conversation Satchel, Conversation Envoy, Conversation EnvoyWaits, Conversation Partner, Conversation Former)
    {
        public IReadOnlyList<Conversation> All => new[] { Opening, Meeting, MeetingInTown, Stranger, Witness, Archive, Satchel, Envoy, EnvoyWaits, Partner, Former };
    }

    private static Telling Tell(Voicing hero, Voicing other) => new(
        OpeningFor(hero), MeetingWith(other), MeetingInTownWith(other), StrangerIs(other), WitnessFor(hero), Ledger, Bag, EnvoyFor(hero), EnvoyWaitsFor(hero), PartnerIs(other), FormerIs(other));

    public static readonly Conversation Choose = new("talk.choose", new Line[]
    {
        new("start", "The market", "Two people will stop walking today when everyone else goes on. Which of them are you?", new Choice[]
        {
            new("Mira Saren, who looks after memories. She fights with a lance, from a distance.", null,
                Then: Then(Do(EffectKind.SetFlag, Chosen), Do(EffectKind.PlayAs, "a"))),
            new("Cael Varyn, who recovers relics. He fights with a blade, up close.", null,
                Then: Then(Do(EffectKind.SetFlag, Chosen), Do(EffectKind.PlayAs, "b"))),
        }),
    });

    private static Conversation OpeningFor(Voicing hero) => new("talk.opening", new Line[]
    {
        new("start", "The market", "Market day, in the shade of a gateway that died three hundred years ago. Children sit in a half circle around their teacher. You had this same lesson at their age.",
            new Choice[] { new("Stop and listen.", "teacher") }),
        new("teacher", "Teacher", "And what do we know about the day the world broke?",
            new Choice[] { new("You know this one.", "children") }),
        new("children", "Children", hero.Lesson,
            new Choice[] { new("You remember it too. Everyone does.", "bell", Then: Then(Do(EffectKind.Learn, hero.Belief))) }),
        new("bell", "The gateway", "The dead stone lights up. Somewhere inside it, a bell rings.",
            new Choice[] { new("Go closer.", "early") }),
        new("early", "A woman's voice", "It's early. I know it's early. That's so you have time.",
            new Choice[] { new("Time for what?", "gates") }),
        new("gates", "A woman's voice", "The warning was delivered. Why haven't they opened the gates?",
            new Choice[] { new("Look around for her.", "alone", Then: Then(Do(EffectKind.Learn, Voice))) }),
        new("alone", "The market", "Nobody else has looked up. A man goes on weighing apples. Only one other person in the whole crowd has stopped walking, and they are staring at the gate too.",
            new Choice[] { new("Call out to them.", "wake") }),
        new("wake", "The gateway", "Stone grinds. The guardian beside the arch, still for three hundred years, lifts its fists towards the light. You are standing between them.",
            new Choice[] { new("Hold your ground.", null) }),
    });

    private static Conversation MeetingWith(Voicing other) => new("talk.meeting", FirstMeeting(other, "It won't answer. I tried asking the gate already. You heard her too, didn't you?").Prepend(
        new("start", "The guardian", "It lies in pieces. When it speaks, it uses the teacher's voice. \"Please. Remember it the way you were told.\"",
            new Choice[] { new("Who told you to say that?", "heard") })).ToArray());

    /// <summary>For a player who left the gate without answering.</summary>
    private static Conversation MeetingInTownWith(Voicing other) =>
        new("talk.meeting_in_town", FirstMeeting(other, "You were at the gate. You heard her too, didn't you?"));

    private static Line[] FirstMeeting(Voicing other, string greeting) => new Line[]
    {
        new("heard", other.Name, greeting, new Choice[]
        {
            new("The bell, and the woman.", "compare"),
            new("Heard who?", "compare"),
        }),
        new("compare", other.Name, other.Compare, new Choice[] { new("There is no bell in mine either.", "offer") }),
        new("offer", other.Name, other.Offer, new Choice[]
        {
            new("Travel with me.", "joined", If(Is(ConditionKind.CanRecruit)),
                Then(Do(EffectKind.SetFlag, Met), Do(EffectKind.Recruit))),
            new("I will look into it alone.", "alone", If(Is(ConditionKind.CanRecruit)), Then(Do(EffectKind.SetFlag, Met))),
            new("Let me think about it.", null, Then: Then(Do(EffectKind.SetFlag, Met))),
        }),
        new("joined", other.Name, other.Joined, new Choice[] { new("Then we start there.", null) }),
        new("alone", other.Name, other.Alone, new Choice[] { new("Thank you.", null) }),
    };

    private static Conversation StrangerIs(Voicing other) => new("talk.stranger", new Line[]
    {
        new("start", other.Name, other.Waiting, new Choice[]
        {
            new("Travel with me.", "joined", If(Is(ConditionKind.CanRecruit)), Then(Do(EffectKind.Recruit))),
            new("Not yet.", null),
        }),
        new("joined", other.Name, "I was hoping you would say that. Lead on.", new Choice[] { new("Come on, then.", null) }),
    });

    private static Conversation WitnessFor(Voicing hero) => new("talk.witness", new Line[]
    {
        new("start", "Tamsin", "Records, deeds, births and lost goats. You don't look like you have lost a goat.", new Choice[]
        {
            new("Tell her what you were taught.", "taught", If(Is(ConditionKind.NotKnows, Testimony)), Then(Do(EffectKind.Learn, hero.Belief))),
            new("The page after the warning is gone.", "torn", If(Is(ConditionKind.Knows, TornPage), Is(ConditionKind.NotFlag, ChapterOneDone))),
            new("Her name was Ilse.", "named", If(Is(ConditionKind.Knows, Recording), Is(ConditionKind.NotFlag, "tamsin.named")), Then(Do(EffectKind.SetFlag, "tamsin.named"))),
            new("Ask about the bell again.", "again", If(Is(ConditionKind.Knows, Testimony))),
            new("Leave.", null),
        }),
        new("taught", "Tamsin", hero.TamsinDoubts, new Choice[] { new("You know about the bell?", "bell") }),
        new("bell", "Tamsin", "All my life. So did my mother, and hers. The same bell, hours before the end, and people standing about waiting for an answer. I have never told a soul.",
            new Choice[] { new("Why hide it?", "ink", Then: Then(Do(EffectKind.Learn, Testimony))) }),
        new("ink", "Tamsin", "Because it is only a memory, and memories can be handed down wrong. Ink has to be changed on purpose. The old ledger is across the square. Read it before you believe me.",
            new Choice[] { new("Go and read it.", null) }),
        new("again", "Tamsin", "Same bell. Same hour. I was nine when I first heard it, and I hid under this desk.", new Choice[] { new("Leave her to her work.", null) }),
        new("named", "Tamsin", "Ilse. Let me write that down. My mother used to say good night to whoever rang that bell, you know. She never had a name to say it to.", new Choice[] { new("Let her write.", null) }),
        new("torn", "Tamsin", "Gone? It was there at harvest. I dust that shelf myself.", new Choice[] { new("Who has read it since?", "visitor") }),
        new("visitor", "Tamsin", "One visitor. Faction papers, good boots, better manners. Thanked me twice and left by the wild gate. Three hundred years on, and somebody is still tidying up.",
            new Choice[]
            {
                new("Then somebody knows what was on it.", null,
                    Then: Then(Do(EffectKind.Learn, Visitor), Do(EffectKind.SetFlag, ChapterOneDone))),
            }),
    });

    private static readonly Conversation Ledger = new("talk.record", new Line[]
    {
        new("start", "Old ledger", "Three hundred years of messages, most of them ruined by water.", new Choice[]
        {
            new("Search for the warning.", "found", If(Is(ConditionKind.Knows, Testimony)), Then(Do(EffectKind.Learn, Record))),
            new("Close it.", null),
        }),
        new("found", "Old ledger", "\"Gate failing. Begin evacuation. Do not wait for us.\" It was sent four hours before the end. Two offices stamped it received: the Auric Dominion and the Verdant Covenant.",
            new Choice[] { new("Turn the page.", "torn", Then: Then(Do(EffectKind.Learn, TornPage))) }),
        new("torn", "Old ledger", "There is no next page. It has been torn out, and the torn edge is still white. Old paper yellows. This was done recently.",
            new Choice[] { new("Copy what is left.", null) }),
    });

    /// <summary>Found in the wilderness, by the gate the visitor left through.</summary>
    private static readonly Conversation Bag = new("talk.satchel", new Line[]
    {
        new("start", "The wild gate", "A grey satchel hangs from a branch, as if somebody meant to come straight back for it. The mud is full of the prints of very good boots.", new Choice[]
        {
            new("Open it.", "crystal"),
            new("Leave it.", null),
        }),
        new("crystal", "The wild gate", "The torn page is not inside. There is only a splinter of crystal, wrapped in a clean handkerchief. When you touch it, the gate behind you lights up.",
            new Choice[] { new("Listen.", "ilse") }),
        new("ilse", "Ilse", "Is this working? Good. My name is Ilse. I keep the Archive. If you are hearing this, then I have rung the bell before I was told to.",
            new Choice[] { new("It is her.", "tonight") }),
        new("tonight", "Ilse", "I am shutting it down tonight. They have promised to hold the gates open until everybody is through. So don't run. Help whoever is standing next to you.",
            new Choice[] { new("Keep the crystal.", null, Then: Then(Do(EffectKind.Learn, Recording))) }),
    });

    /// <summary>Someone from the player's own side, waiting in town for the crystal.</summary>
    private static Conversation EnvoyFor(Voicing hero) => new("talk.envoy", new Line[]
    {
        new("start", "The envoy", hero.EnvoyGreets, EnvoyAsks()),
        new("again", "The envoy", "So. The crystal?", EnvoyAsks()),
        new("boots", "The envoy", "Thank you. They are. I was asked to keep an old book tidy, and I did not ask why. You would sleep better if you didn't either.",
            new Choice[] { new("About the crystal.", "again") }),
        new("rest", "The envoy", "Nothing that would help anybody. That is not a threat. I have listened to it, and I wish I had not.",
            new Choice[] { new("About the crystal.", "again") }),
        new("given", "The envoy", "Thank you. It will be kept safe. I know how that sounds, and I do mean it kindly.", new Choice[] { new("Wait. It is still playing.", "promise") }),
        new("copied", "The envoy", "They will not be happy with a copy. But it is something to carry home, and it buys us both a little time.", new Choice[] { new("Wait. It is still playing.", "promise") }),
        new("kept", "The envoy", "Then I did not find you today. I can say that once. Please don't make me say it twice.", new Choice[] { new("Wait. It is still playing.", "promise") }),
    }.Concat(Promise(hero)).ToArray());

    /// <summary>For a player who walked off after answering, before the crystal had finished.</summary>
    private static Conversation EnvoyWaitsFor(Voicing hero) => new("talk.envoy_waits", new Line[]
    {
        new("start", "The envoy", "You walked off before it had finished. It is still playing. I would sooner you heard it than me.", new Choice[]
        {
            new("Listen.", "promise"),
            new("Not now.", null),
        }),
    }.Concat(Promise(hero)).ToArray());

    private static Choice[] EnvoyAsks() => new Choice[]
    {
        new("Those are good boots.", "boots", If(Is(ConditionKind.NotFlag, "envoy.boots")), Then(Do(EffectKind.SetFlag, "envoy.boots"))),
        new("What is on the rest of it?", "rest", If(Is(ConditionKind.NotFlag, "envoy.rest")), Then(Do(EffectKind.SetFlag, "envoy.rest"))),
        new("Hand over the crystal.", "given", Then: Then(Do(EffectKind.SetFlag, CrystalGiven), Do(EffectKind.SetFlag, EnvoyAnswered))),
        new("Offer a copy, and keep the crystal.", "copied", Then: Then(Do(EffectKind.SetFlag, CrystalCopied), Do(EffectKind.SetFlag, EnvoyAnswered))),
        new("Refuse.", "kept", Then: Then(Do(EffectKind.SetFlag, CrystalKept), Do(EffectKind.SetFlag, EnvoyAnswered))),
        new("Not now.", null),
    };

    private static Line[] Promise(Voicing hero) => new Line[]
    {
        new("promise", "Ilse", $"One more thing. {hero.Founder}, thank you for promising to hold the gate. I know what they will say to you. I will see you in the morning.",
            new Choice[] { new($"{hero.Founder}. Our first {hero.Title}.", "quiet", Then: Then(Do(EffectKind.Learn, hero.Promise), Do(EffectKind.SetFlag, ChapterTwoDone))) }),
        new("quiet", "The envoy", $"Yes. And every {hero.Title} since has carried that name. It was the part I wished I had not heard.", new Choice[] { new("Let them go.", null) }),
    };

    private static Conversation PartnerIs(Voicing who) => new("talk.partner", new Line[]
    {
        new("start", who.Name, who.Idle, new Choice[]
        {
            new("Show them the record.", "shown",
                If(Is(ConditionKind.Knows, Record), Is(ConditionKind.NotFlag, "bond.decided")),
                Then(Do(EffectKind.TellPartner, Record), Do(EffectKind.TellPartner, Testimony), Do(EffectKind.TellPartner, TornPage),
                    Do(EffectKind.Trust, value: 20), Do(EffectKind.SetFlag, "bond.decided"), Do(EffectKind.SetFlag, "bond.revealed"))),
            new("Keep what you found to yourself.", "hidden",
                If(Is(ConditionKind.Knows, Record), Is(ConditionKind.NotFlag, "bond.decided")),
                Then(Do(EffectKind.SetFlag, "bond.decided"), Do(EffectKind.SetFlag, "bond.withheld"))),
            new("Tell them about Ilse.", "ilse", If(Is(ConditionKind.Knows, Recording), Is(ConditionKind.NotFlag, "bond.ilse")),
                Then(Do(EffectKind.TellPartner, Recording), Do(EffectKind.Trust, value: 10), Do(EffectKind.SetFlag, "bond.ilse"))),
            new("Read them all five records.", "five", If(Is(ConditionKind.Flag, LastChapters.Torn), Is(ConditionKind.NotFlag, "bond.five")),
                Then(BrokenStories.Facts.Select(f => Do(EffectKind.TellPartner, f.Id)).Append(Do(EffectKind.Trust, value: 15)).Append(Do(EffectKind.SetFlag, "bond.five")).ToArray())),
            new("About what I kept from you.", "confront", If(Is(ConditionKind.Flag, "bond.withheld"), Is(ConditionKind.NotFlag, "bond.confronted"))),
            new("Ask them to stand with you, as more than a companion.", "vow", If(Is(ConditionKind.CanCommit))),
            new("Ask what they make of all this.", "asked", If(Is(ConditionKind.NotFlag, "bond.asked")),
                Then(Do(EffectKind.Trust, value: 10), Do(EffectKind.SetFlag, "bond.asked"))),
            new("Ask them to leave.", "leave"),
            new("Nothing.", null),
        }),
        new("ilse", who.Name, who.AboutIlse, new Choice[] { new("I thought you should know.", null) }),
        new("five", who.Name, who.AllFive, new Choice[] { new("Stay with them.", null) }),
        new("asked", who.Name, who.Asked, new Choice[] { new("I wanted to know.", null) }),
        new("shown", who.Name, who.Shown, new Choice[] { new("We carry it together.", null) }),
        new("hidden", who.Name, who.Hidden, new Choice[] { new("It is nothing.", null) }),
        new("confront", who.Name, who.Confront, new Choice[]
        {
            new("Tell the truth and apologise.", "forgiven",
                Then: Then(Do(EffectKind.TellPartner, Record), Do(EffectKind.Trust, value: 10), Do(EffectKind.Respect, value: 10), Do(EffectKind.SetFlag, "bond.confronted"))),
            new("I promised to stand with you. Trust that.", "forgiven",
                If(Is(ConditionKind.Committed)),
                Then(Do(EffectKind.TellPartner, Record), Do(EffectKind.Trust, value: 15), Do(EffectKind.Affection, value: 10), Do(EffectKind.SetFlag, "bond.confronted"))),
            new("I would do it again.", "angry",
                Then: Then(Do(EffectKind.Trust, value: -30), Do(EffectKind.Resentment, value: 40), Do(EffectKind.SetFlag, "bond.confronted"))),
            new("Not now.", null),
        }),
        new("forgiven", who.Name, who.Forgiven, new Choice[] { new("Agreed.", null) }),
        new("angry", who.Name, who.Angry, new Choice[] { new("Let them go.", null, Then: Then(Do(EffectKind.Depart))), new("Ask them to stay.", null) }),
        new("vow", who.Name, who.Vow, new Choice[]
        {
            new("I mean it.", null, Then: Then(Do(EffectKind.Commit), Do(EffectKind.Affection, value: 20))),
            new("Forget I asked.", null),
        }),
        new("leave", who.Name, who.Leave, new Choice[]
        {
            new("It is time. Go well.", null, Then: Then(Do(EffectKind.Depart))),
            new("No. Stay.", null),
        }),
    });

    private static Conversation FormerIs(Voicing who) => new("talk.former", new Line[]
    {
        new("start", who.Name, who.FormerStart, new Choice[]
        {
            new("Travel together again.", "back", If(Is(ConditionKind.CanReunite))),
            new("Travel together again.", "refused", If(Is(ConditionKind.CannotReunite))),
            new("Nothing. Good luck.", null),
        }),
        new("back", who.Name, who.FormerBack, new Choice[] { new("Set out.", null, Then: Then(Do(EffectKind.Reunite))) }),
        new("refused", who.Name, who.FormerRefused, new Choice[] { new("Understood.", null) }),
    });

    // Last, because static fields are filled in order and these use the ones above.
    private static readonly Telling AsMira = Tell(Mira, Cael);
    private static readonly Telling AsCael = Tell(Cael, Mira);

    public static readonly IReadOnlyList<Telling> Tellings = new[] { AsMira, AsCael };

    public static Telling For(string origin) => origin == "a" ? AsMira : AsCael;
}
