using static Shardbound.Core.Story.Script;

namespace Shardbound.Core.Story;

/// <summary>
/// One faction's story in chapter 3. <see cref="Id"/> is also the ID of its place, and is written to saves.
/// The order is: ask, win the fight there, find the evidence, answer the leader.
/// </summary>
public sealed record Tale(
    string Id, string Name, string Contact, string Leader, string Evidence, string Lead, string Search,
    Conversation Ask, Conversation Waiting, Conversation Find, Conversation Answer, Conversation AnswerAsOwn, Conversation AfterTold, Conversation AfterKept)
{
    /// <summary>The fight there has been won. Set by the game.</summary>
    public string Won => $"place.{Id}.won";
    public string Asked => $"tale.{Id}.asked";

    /// <summary>The people there know. Exactly one of this and <see cref="Kept"/> is set when the tale ends.</summary>
    public string Told => $"tale.{Id}.told";
    public string Kept => $"tale.{Id}.kept";

    /// <summary>Somebody there would stand up for the player later.</summary>
    public string Trust => $"trust.{Id}";

    /// <summary>Their friend has been told everything, in chapter 4.</summary>
    public string Heard => $"heard.{Id}";

    public bool Done(StoryState story) => story.Flags.Contains(Told) || story.Flags.Contains(Kept);
    public bool Found(StoryState story) => story.Knowledge.Knows(StoryState.Player, Evidence);

    /// <summary>What the person who asked for help says now.</summary>
    public Conversation ContactNow(StoryState story) =>
        story.Flags.Contains(Told) ? AfterTold : story.Flags.Contains(Kept) ? story.Flags.Contains(Heard) ? AfterHeard : AfterKept
        : story.Flags.Contains(Asked) ? Waiting : Ask;

    /// <summary>What waits at the other spot, or null while the fight is still on or once all is said.</summary>
    public Conversation? SecondNow(StoryState story, string origin) =>
        !story.Flags.Contains(Won) || !story.Flags.Contains(Asked) || Done(story) ? null
        : !Found(story) ? Find
        : BrokenStories.OwnPlace(origin) == Id ? AnswerAsOwn : Answer;

    /// <summary>For someone who was kept in the dark first, and told in the end.</summary>
    private Conversation AfterHeard { get; } = new($"talk.tale.{Id}.heard", new Line[]
    {
        new("start", Contact, "You told me in the end. I haven't forgotten either half of that. Go on. I am only getting my coat.", Script.Go("See you there.", null)),
    });

    public IReadOnlyList<Conversation> All => new[] { AfterHeard, Ask, Waiting, Find, Answer, AnswerAsOwn, AfterTold, AfterKept }.Distinct().ToList();
}

/// <summary>Chapter 3: five factions, five true records, in any order. What was done with Ilse's crystal decides what can be proved.</summary>
public static class BrokenStories
{
    public const string BoughtPlaces = "fact.evidence.bought_places";
    public const string FailedOrder = "fact.evidence.failed_order";
    public const string ShutOrder = "fact.evidence.shut_order";
    public const string NewArchive = "fact.evidence.new_archive";
    public const string Pact = "fact.evidence.pact";

    /// <summary>The crystal was handed over in chapter 2 and has been given back.</summary>
    public const string CrystalReturned = "chapter3.returned";

    private const string CrystalDiscussed = "chapter3.crystal_discussed";

    public static readonly IReadOnlyList<Fact> Facts = new Fact[]
    {
        new(BoughtPlaces, FactKind.Evidence, "claim.gates_were_sold", true, "A Dominion list of names, sums and gate numbers, dated the morning of the warning. The first places through the gates were sold."),
        new(FailedOrder, FactKind.Evidence, "claim.shutdown_was_broken", true, "An order under the seal of the first Sylara, telling the wardens to pull the roots out of the Archive while it was being shut down. The keeper's reply says that this will tear it."),
        new(ShutOrder, FactKind.Evidence, "claim.gates_were_closed", true, "The first Kharos, recorded in his own voice, ordering the Legion's gate shut with the Legion's own rearguard still outside."),
        new(NewArchive, FactKind.Evidence, "claim.archive_can_be_built", true, "Plans for a second Archive, in this year's ink. About half of it has been built."),
        new(Pact, FactKind.Evidence, "claim.founders_agreed", true, "A pact signed by all five founders. They agreed to tell five stories that must not match, and wrote that this is what keeps the Realms apart."),
    };

    /// <summary>The place whose leader sent the envoy in chapter 2.</summary>
    public static string OwnPlace(string origin) => origin == "a" ? "covenant" : "dominion";

    private static Conversation Talk(string id, params Line[] lines) => new($"talk.tale.{id}", lines);

    /// <summary>
    /// The three ways to end a tale. Playing Ilse's voice proves it and wins somebody over. Saying it without proof
    /// still tells people. Keeping it quiet is a bargain.
    /// </summary>
    private static Choice[] Decide(string id, string prove, string tell, string keep) =>
        WithCrystal(prove, "proved", Set($"tale.{id}.told"), Set($"trust.{id}"))
            .Append(new Choice(tell, "told", Then: Then(Set($"tale.{id}.told"))))
            .Append(new Choice(keep, "kept", Then: Then(Set($"tale.{id}.kept"))))
            .Append(new Choice("I need time to think.", null)).ToArray();

    /// <summary>The leader who sent the envoy speaks of the crystal before anything else.</summary>
    private static Conversation Own(Conversation answer, string leader, string welcome, string given, string copied, string kept) => new(
        answer.Id + "_own", new Line[]
        {
            new Line("own", leader, welcome, new Choice[]
            {
                new("You have my crystal.", "given", If(Is(ConditionKind.Flag, PrototypeStory.CrystalGiven), Is(ConditionKind.NotFlag, CrystalReturned))),
                new("I sent you a copy.", "copied", If(Is(ConditionKind.Flag, PrototypeStory.CrystalCopied), Is(ConditionKind.NotFlag, CrystalDiscussed)), Then(Set(CrystalDiscussed))),
                new("I kept the crystal.", "kept_it", If(Is(ConditionKind.Flag, PrototypeStory.CrystalKept), Is(ConditionKind.NotFlag, CrystalDiscussed)), Then(Set(CrystalDiscussed))),
                new("That is not why I came.", answer.Start.Id),
                new("Another time.", null),
            }),
            new Line("given", leader, given, Go("Take it back.", answer.Start.Id, Set(CrystalReturned))),
            new Line("copied", leader, copied, Go("Then you know what she says.", answer.Start.Id)),
            new Line("kept_it", leader, kept, Go("I would do it again.", answer.Start.Id)),
        }.Concat(answer.Lines).ToArray());

    private static Tale Dominion()
    {
        const string id = "dominion";
        var answer = Talk("dominion.answer",
            new Line("start", "Aurel", "You found the list. My great-grandmother's great-grandmother is on the second page. She paid with a vineyard. I have always hoped it was a good vineyard.",
                Go("You sold places on the way out.", "why")),
            new Line("why", "Aurel", "He did. The first one. He sold the front of the queue, and the money built this street. Publish that, and by Friday there is no street. Leave it with me, and every lamp in the poor quarter burns oil from tonight. I will sign it now.",
                Decide(id,
                    "Play Ilse's recording out in the street, with the list beside it.",
                    "Pin the list to the door for everyone to read.",
                    "Take the bargain. Oil lamps, and silence.")),
            new Line("proved", "Aurel", "\"They have promised to hold the gates open until everybody is through.\" He had already sold the front of the queue, and she believed him. No, leave the window open. They should hear it. I should have to hear them hear it.", Go("Stay and answer them.", null)),
            new Line("told", "Aurel", "They will say it is forged. Then they will say it is not. Then somebody will throw a brick. I would stand back from the glass.", Go("Stand back from the glass.", null)),
            new Line("kept", "Aurel", "There. Signed. Nobody in that quarter will ever know what you did for them, or what you didn't. That is most of governing, I am afraid.", Go("Watch the lamps change.", null)));
        return new Tale(id, "Auric Dominion", "Eren", "Aurel", BoughtPlaces,
            Lead: "Help Eren in the Dominion's lamp quarter.", Search: "Open the lamp works' strongbox in the Dominion.",
            Ask: Talk("dominion.ask",
                new Line("start", "Eren", "Mind the ladder. Mind the other ladder. Hello! Eren. I built these lamps. They never smoke, they never go out, and I would very much like them to stop.", Go("What is wrong with them?", "wrong")),
                new Line("wrong", "Eren", "The baker forgot her husband's name on Tuesday. The street next to hers has lost a whole summer. My lamps run on memories, and nobody told me whose. I should have asked. I did not ask very loudly.", Go("Can you put them out?", "out")),
                new Line("out", "Eren", "Not while the works are guarded. The machine down there takes me for a thief. Get past it, and open the strongbox. The contract will say who has been selling them.",
                    Go("I will get past it.", null, Set($"tale.{id}.asked")))),
            Waiting: Talk("dominion.wait",
                new Line("start", "Eren", "I have told the baker her husband's name four times today. She is so pleased every time.", Go("I am working on it.", null))),
            Find: Talk("dominion.find",
                new Line("start", "The strongbox", "There is no contract for the lamps. The bottom drawer holds one sheet, three hundred years old and very well looked after. Names, sums, gate numbers.", Go("Read the date.", "date")),
                new Line("date", "The strongbox", "It is dated the morning of the warning. These people bought their way to the front of the queue. The last line, in a different hand: \"No more room for the rest. Do not tell them.\"",
                    Go("Take the list.", "steps", Do(EffectKind.Learn, BoughtPlaces))),
                new Line("steps", "The strongbox", "There are steps behind you. An old man in a very good coat, alone, with no guards. He looks as if he has been expecting this for years.", Go("Face him.", null))),
            Answer: answer,
            AnswerAsOwn: Own(answer, "Aurel", "Mister Varyn. Last time I sent somebody polite to ask for me. I thought that today I had better come down the steps myself.",
                given: "So I do. I have played it every night since it came. I had it in mind to put it in a vault, and then I found I could not stop listening. Here. It should be with somebody who is less of a coward about it.",
                copied: "You did, with a very correct covering letter. I have listened to it most nights. The copy hisses a little. It is almost a comfort.",
                kept: "My envoy swore they never found you. My envoy is a dreadful liar and a decent person, so I have promoted them somewhere quiet."),
            AfterTold: Talk("dominion.told",
                new Line("start", "Eren", "Three windows, one brick and a petition. And the baker read that list out loud on the steps, all of it, in her baking apron. I am building a new lamp. It runs on oil. It is terrible. I am so proud of it.", Go("Mind the ladder.", null))),
            AfterKept: Talk("dominion.kept",
                new Line("start", "Eren", "Oil in every lamp by midnight, and nobody will say why. You don't have to tell me what it cost. I would just like somebody to know that I noticed.", Go("Mind the ladder.", null))));
    }

    private static Tale Covenant()
    {
        const string id = "covenant";
        var answer = Talk("covenant.answer",
            new Line("start", "Sylara", "You have read it, then. I read it when I was nineteen. They give it to you the night before they give you the name. I was sick in a flower bed.", Go("Your founder tore the Archive.", "why")),
            new Line("why", "Sylara", "She was frightened for the forest, so she pulled our roots out early, and it all came down. We teach that nobody could have stopped it. Half of these people get up in the morning because of that. The forest heals if we stop singing it a lie. But I do not know what heals them.",
                Decide(id,
                    "Play Ilse's recording at the evening song, with the order beside it.",
                    "Read the order out at the evening song.",
                    "Leave them their comfort. Change the song, not the story.")),
            new Line("proved", "Sylara", "\"Help whoever is standing next to you.\" She says it to the people we failed. Listen. They have stopped singing. No, wait. They have only changed the words.", Go("Listen with her.", null)),
            new Line("told", "Sylara", "Then I will stand up first, so that they have somebody to be angry with. It is what the name is for. I think it is the only thing the name is for.", Go("Stand near her.", null)),
            new Line("kept", "Sylara", "A new song by spring, with the hard part left out. The trees will take it. I will know, and you will know, and we will both be very kind to people for no reason they can see.", Go("Let her write it.", null)));
        return new Tale(id, "Verdant Covenant", "Ivo", "Sylara", FailedOrder,
            Lead: "Help Ivo in the Covenant's fading forest.", Search: "Look under the oldest tree in the Covenant's forest.",
            Ask: Talk("covenant.ask",
                new Line("start", "Ivo", "Shh. That oak is trying to remember leaves. It had one on Monday. We were all very encouraging.", Go("The forest is forgetting?", "forget")),
                new Line("forget", "Ivo", "I'm Ivo. I do the watering. Every tree here learned to grow from the song we sing about the old days. Lately they listen to it, and then they stop, like someone who has noticed a mistake.", Go("A mistake in the song?", "mistake")),
                new Line("mistake", "Ivo", "I'm a gardener. I only know that the oldest tree is holding something in its roots and won't let us look. And something has got up to guard it. Would you ask it nicely? And then the other way?",
                    Go("Nicely first.", null, Set($"tale.{id}.asked")))),
            Waiting: Talk("covenant.wait",
                new Line("start", "Ivo", "The oak lost its leaf. I have told it that it does not matter. I have told it twice, in case.", Go("I will look at the old tree.", null))),
            Find: Talk("covenant.find",
                new Line("start", "The oldest tree", "The roots let go one at a time, like fingers. Inside is a clay tube, sealed with the first Matriarch's own seal.", Go("Open it.", "order")),
                new Line("order", "The oldest tree", "\"To the wardens. Do not wait for the keeper to finish. Pull our roots out of the Archive tonight.\" Under it, in another hand, very fast: \"Please don't. If you pull while I am closing it, it will tear. Ilse.\"",
                    Go("Read it again.", "steps", Do(EffectKind.Learn, FailedOrder))),
                new Line("steps", "The oldest tree", "Somebody sits down on the root beside you, slowly, as people do when their knees are bad. She is wearing the Matriarch's green, and gardening gloves.", Go("Turn to her.", null))),
            Answer: answer,
            AnswerAsOwn: Own(answer, "Sylara", "Keeper Saren. You used to fall asleep in the third row. I always envied you that.",
                given: "I do. My envoy brought it to me in a clean handkerchief. I buried it, and dug it up, and buried it. Look at the state of these gloves. Please take it. I am too old to keep digging.",
                copied: "You did. It was thoughtful of you. I played it to the oak, once. It grew a leaf, and then it dropped it.",
                kept: "I know. I was angry for about an hour. Then I was so relieved that I had to sit down."),
            AfterTold: Talk("covenant.told",
                new Line("start", "Ivo", "Some of them have gone home. Some of them are shouting at a hill, which is healthy. And look. Look! Two leaves!", Go("Be encouraging.", null))),
            AfterKept: Talk("covenant.kept",
                new Line("start", "Ivo", "There is a new verse. It's lovely. I asked what became of the old one, and she gave me a biscuit. But look. Two leaves!", Go("Be encouraging.", null))));
    }

    private static Tale Legion()
    {
        const string id = "legion";
        var answer = Talk("legion.answer",
            new Line("start", "Kharos", "Turn it off. I know how it ends. I have eleven thousand people out there who march because somebody else shut that gate. What do you imagine they do in the morning, if nobody else did?", Go("They go home.", "why")),
            new Line("why", "Kharos", "Home. We carry it on our backs because he locked us out of it. Hate kept us fed, and it kept us in step. Take it away if you like. But you will be here when they sit down in the road, and I want you to look at them.",
                Decide(id,
                    "Play the order, and then play Ilse. Both, to all of them.",
                    "Walk out and tell the front rank what he did.",
                    "Ask him to call it off, and let him choose the reason.")),
            new Line("proved", "Kharos", "They are sitting down. I said they would. That old sergeant is laughing. She says that somebody rang a bell for us. Three hundred years, and she never knew that anybody rang a bell for us.", Go("Look at them.", null)),
            new Line("told", "Kharos", "Look at them, then. I did ask you to. No, stay. I will need someone to help me hand out the bread.", Go("Hand out the bread.", null)),
            new Line("kept", "Kharos", "Bad water ahead. We turn back at dawn. They will believe it, because I have never lied to them about water. You have cost me that. It is a fair price.", Go("Leave him to give the order.", null)));
        return new Tale(id, "Ashen Legion", "Rovan", "Kharos", ShutOrder,
            Lead: "Help Rovan in the Legion's marching camp.", Search: "Listen to the old standard in the Legion's camp.",
            Ask: Talk("legion.ask",
                new Line("start", "Rovan", "If you are here to sell boots, you are a week late. If you are here to stop a war, you are about on time. Rovan. I used to give orders in this camp.", Go("Whom are they marching on?", "whom")),
                new Line("whom", "Rovan", "Whoever shut the gate on us. We have settled on the nearest people with a gate. Three towns. One of them makes very good cheese. I don't think any of them shut anything.", Go("How would you prove it?", "prove")),
                new Line("prove", "Rovan", "The old standard. The first Marshal's own banner, with a crystal in the shaft. It is said to hold his last command. Nobody may listen to it, and they have set a guard so that nobody does. That has bothered me for eleven years.",
                    Go("Let us be bothered together.", null, Set($"tale.{id}.asked")))),
            Waiting: Talk("legion.wait",
                new Line("start", "Rovan", "They have started sharpening things. It is a very peaceful sound, if you don't think about it.", Go("Then I will be quick.", null))),
            Find: Talk("legion.find",
                new Line("start", "The old standard", "The banner is mostly thread. The crystal in the shaft is whole. Under it somebody has stitched: \"Not to be heard.\"", Go("Listen.", "order")),
                new Line("order", "The old standard", "A man's voice, hoarse, over a great deal of shouting. \"This is Kharos. Shut it. I know the rearguard is still out there. I can count. If we wait, it takes everyone. Shut the gate. Tell them it was the others.\"",
                    Go("Play it once more, to be sure.", "steps", Do(EffectKind.Learn, ShutOrder))),
                new Line("steps", "The old standard", "The camp behind you has gone quiet. The Marshal is standing there with his helmet under his arm. He came running, and he is trying not to look it.", Go("Face him.", null))),
            Answer: answer,
            AnswerAsOwn: answer,
            AfterTold: Talk("legion.told",
                new Line("start", "Rovan", "No war. A lot of crying, and some very bad singing. Some of them have gone to look for the names of the rearguard. I gave them my grandmother's. It is good to have it said out loud.", Go("Sit with Rovan a while.", null))),
            AfterKept: Talk("legion.kept",
                new Line("start", "Rovan", "Bad water, he says. I have drunk from that river. It is excellent. But three towns are asleep tonight, so I will hold my tongue. I don't promise to hold it for ever.", Go("Fair enough.", null))));
    }

    private static Tale Court()
    {
        const string id = "court";
        var answer = Talk("court.answer",
            new Line("start", "Elyth", "They are not prisoners. They go home every evening. I only take the day away from them at the door, so that nobody is tempted to talk. I leave them a feeling of having worked hard.", Go("You are building it again.", "why")),
            new Line("why", "Elyth", "Every other faction inherited land, or bread, or an army. We were left the drawings of a thing that everyone else got to use. I wanted it to be ours. I am aware of how that sounds. And yet with a second Archive, nobody need ever lose anyone again.",
                Decide(id,
                    "Play the builders the keeper who chose to shut it down.",
                    "Tell the builders what they do all day, and burn the plans.",
                    "Leave it half built. Take the plans with you, and say nothing.")),
            new Line("proved", "Elyth", "They have put down their tools. Nobody told them to. She had the only one in the world, she loved it, and she still rang the bell. I would have liked to be envied by somebody like that.", Go("Give them back their days.", null)),
            new Line("told", "Elyth", "It burns quite prettily. Thirty people are crying in my library about birthdays they did not know they had missed. Please go. I should like to apologise to them without an audience.", Go("Leave her to it.", null)),
            new Line("kept", "Elyth", "You are taking the only copy. So now you have it, and I want it, and we shall both have to live with what that is like. You will find it is very heavy, for paper.", Go("Take the plans.", null)));
        return new Tale(id, "Veiled Court", "Seris", "Elyth", NewArchive,
            Lead: "Help Seris in the Court's sealed library.", Search: "Search the walled-up reading room in the Court.",
            Ask: Talk("court.ask",
                new Line("start", "Seris", "You may whisper or you may leave. I was expelled from this library, so I whisper. Seris. Eleven of my colleagues have vanished.", Go("Vanished how?", "how")),
                new Line("how", "Seris", "Politely. They go to work, they come home, and they cannot tell their children one thing about their day. I checked their ink. They get through a bottle a week. On what?", Go("Where do they go?", "where")),
                new Line("where", "Seris", "There are forty reading rooms on the plan and forty-one windows outside. I counted. It is why I was expelled, more or less. Something in the hall stops people who count. I would be obliged if you stopped it first.",
                    Go("Forty-one. Understood.", null, Set($"tale.{id}.asked")))),
            Waiting: Talk("court.wait",
                new Line("start", "Seris", "I have counted the windows again. It is still forty-one. I find that very steadying.", Go("I will find the room.", null))),
            Find: Talk("court.find",
                new Line("start", "The hidden room", "Behind the last shelf there is a door that everyone seems to have agreed not to mention. Inside are thirty desks, thirty lamps, and thirty cups of cold tea.", Go("Look at the desks.", "plans")),
                new Line("plans", "The hidden room", "They are drawing the Archive. It is not a history of the old one. The ink is this year's, and the walls of the great hall beyond are already up to your shoulder.",
                    Go("Read the title on the plans.", "steps", Do(EffectKind.Learn, NewArchive))),
                new Line("steps", "The hidden room", "\"Second Archive. For the Court alone.\" A woman in a long veil sits at the thirtieth desk. She has been there the whole time. She pours you a cup of tea.", Go("Sit down.", null))),
            Answer: answer,
            AnswerAsOwn: answer,
            AfterTold: Talk("court.told",
                new Line("start", "Seris", "A woman stopped me on the stairs to say that she remembers me. We shared a desk for two years, it seems. I was wondering why I missed somebody I had never met.", Go("Whisper goodbye.", null))),
            AfterKept: Talk("court.kept",
                new Line("start", "Seris", "The forty-first window is dark. My colleagues have stopped going there, and they still cannot say where they went. You know. I can see it on you. I shall find out, you understand. It is nothing personal.", Go("Whisper goodbye.", null))));
    }

    private static Tale Freebound()
    {
        const string id = "freebound";
        var answer = Talk("freebound.answer",
            new Line("start", "Ren", "Well. That is the most dangerous piece of paper in the world, and you have got jam on it. Sit down before you fall in.", Go("All five of them signed.", "why")),
            new Line("why", "Ren", "All five. Agree on what happened, and the Realms lean towards each other. Agree all at once, and they come together like carts on a bridge. So we say that nobody can know. We say it at every inn. And now you are walking about comparing notes, and I have gates opening under people's kitchens.",
                Decide(id,
                    "Play Ilse to the towns, and tell them how to stay safe.",
                    "Warn the towns, and tell them exactly why.",
                    "Keep the guild's secret, and move the towns quietly.")),
            new Line("proved", "Ren", "\"Don't run. Help whoever is standing next to you.\" Do you know, in thirty years of managing this, it never crossed my mind to ask them to help? Look at that. They have made a line. They are passing the babies along it.", Go("Join the line.", null)),
            new Line("told", "Ren", "They ran. Of course they ran. Nobody died, and somebody has lost a very good piano. They know now, though. I have never been so frightened, and I slept like a stone.", Go("Help with the piano.", null)),
            new Line("kept", "Ren", "Bad drains. That is what we told them. Four towns moved up the hill over bad drains. It is the best lie I ever told. I wish I were less good at it.", Go("Help to carry things up the hill.", null)));
        return new Tale(id, "Freebound", "Liora", "Ren", Pact,
            Lead: "Help Liora in the Freebound bridge town.", Search: "Look in the crack under the Freebound bridge.",
            Ask: Talk("freebound.ask",
                new Line("start", "Liora", "Don't pet that one. That one is fine. That one is a hat. Liora! I look after whatever falls out of the gates, and this week it has been raining foxes.", Go("Out of which gate?", "which")),
                new Line("which", "Liora", "That's the thing. There isn't a gate here. There's a bridge, and a bakery, and since Monday there has been a crack under the bridge with stars in it. The guild says it's the drains.", Go("Drains don't have stars.", "stars")),
                new Line("stars", "Liora", "Thank you! The foxes run from something down there. It isn't cruel. I think it is guarding a nest, only the nest is a box with five locks. Could you move it along? Gently, if it lets you.",
                    Go("Gently, if it lets me.", null, Set($"tale.{id}.asked")))),
            Waiting: Talk("freebound.wait",
                new Line("start", "Liora", "Nine foxes and a hat. The hat has started moving. I may have been wrong about the hat.", Go("I will see to the crack.", null))),
            Find: Talk("freebound.find",
                new Line("start", "The box with five locks", "Five locks, and all of them rusted through. Whoever hid this trusted the hiding place more than the box. There is one sheet inside.", Go("Unfold it.", "pact")),
                new Line("pact", "The box with five locks", "\"We will tell five stories. They must not agree. While they do not agree, the Realms stay apart, and those we saved stay saved. We ask those we left to forgive us. We do not expect it.\" Five names.",
                    Go("Read the names.", "steps", Do(EffectKind.Learn, Pact))),
                new Line("steps", "The box with five locks", "Aurel. Sylara. Kharos. Elyth. Ren. Above your head, somebody lets out a long breath. The Guildmaster is lying flat on the bridge, looking down at you through the crack.", Go("Climb up.", null))),
            Answer: answer,
            AnswerAsOwn: answer,
            AfterTold: Talk("freebound.told",
                new Line("start", "Liora", "Everyone has taken a fox home. I didn't even ask. I said they were lost, and nobody here is feeling very fond of that word today.", Go("Take the hat.", null))),
            AfterKept: Talk("freebound.kept",
                new Line("start", "Liora", "Drains! He looked me in the eye and said drains! You were standing right behind him. I thought you'd say something. The foxes thought so too.", Go("Say nothing.", null))));
    }

    /// <summary>In the order they are listed to the player. Any order can be played.</summary>
    public static readonly IReadOnlyList<Tale> Tales = new[] { Dominion(), Covenant(), Legion(), Court(), Freebound() };

    public static readonly IReadOnlyList<string> Speakers = Tales
        .SelectMany(t => t.All).SelectMany(c => c.Lines).Select(l => l.Speaker).Distinct().ToList();

    public static Tale Of(string id) => Tales.First(t => t.Id == id);

    /// <summary>The places can be visited once chapter 2 is over, and stay open.</summary>
    public static bool Open(StoryState story) => story.Flags.Contains(PrototypeStory.ChapterTwoDone);

    public static bool AllDone(StoryState story) => Tales.All(t => t.Done(story));

    /// <summary>Somebody in every faction would stand up for the player.</summary>
    public static bool TrustedByAll(StoryState story) => Tales.All(t => story.Flags.Contains(t.Trust));

    /// <summary>The next step of chapter 3, or null when none waits.</summary>
    public static string? NextStep(StoryState story)
    {
        if (!Open(story) || AllDone(story))
            return null;
        // Whatever has been started comes before anything new.
        var tale = Tales.FirstOrDefault(t => !t.Done(story) && story.Flags.Contains(t.Asked));
        if (tale is null)
            return $"Use the travel gate in town. Five factions, five stories: {Tales.Count(t => t.Done(story))} of 5 heard.";
        return !story.Flags.Contains(tale.Won) ? tale.Lead
            : !tale.Found(story) ? tale.Search
            : $"Give {tale.Leader} your answer.";
    }
}
