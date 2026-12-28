using static Shardbound.Core.Story.Script;
using static Shardbound.Core.Story.SideStories;

namespace Shardbound.Core.Story;

/// <summary>Side stories of Veyr, the Dominion's city of lamps. Each comes at the lamps' secret from the side.</summary>
public static class Veyr
{
    private const string Summer = "veyr.summer", Dance = "veyr.dance", Clock = "veyr.clock";

    /// <summary>How each story was settled. Exactly one of each group is set when it ends.</summary>
    public const string SummerReturned = "side.veyr.summer.returned", SummerTold = "side.veyr.summer.told", SummerKept = "side.veyr.summer.kept";
    public const string DanceShared = "side.veyr.dance.shared", DanceOstrey = "side.veyr.dance.ostrey", DanceFinn = "side.veyr.dance.finn";
    public const string ClockLeft = "side.veyr.clock.left", ClockMended = "side.veyr.clock.mended", ClockExplained = "side.veyr.clock.explained";

    private static Conversation Talk(string id, params Line[] lines) => new($"talk.side.{id}", lines);

    private static Conversation Says(string id, string who, string text, string reply) => Talk(id, new Line("start", who, text, Go(reply, null)));

    private static SideStory TheLostSummer() => new(Summer, "The Lost Summer", "dominion", new SideStep[]
    {
        new("", "dominion.bakery", "The bakery", Talk("summer.ask",
            new Line("start", "Hanne", "Two loaves, was it? Sit, sit, you look like weather. May I ask you something odd? What did you do last summer?", Go("This and that. Why?", "gap")),
            new Line("gap", "Hanne", "I ask everybody. I have spring, with the flour shortage. Then I have the apples coming in. And there's nothing in between. My whole street is the same. A summer can't just fall down the back of something.", new Choice[]
            {
                new("I will look for it.", "lamp"),
                new("Perhaps it was a dull one.", null),
            }),
            new Line("lamp", "Hanne", "Would you? Start with the lamp outside. It's new since then, and it's ever so bright. It smells of swimming. I know how that sounds.", Go("I will start with the lamp.", null, Ends(Summer, 0))))),
        new("Look at the bright lamp outside Hanne's bakery.", "dominion.lamp", "A bright lamp", Talk("summer.lamp",
            new Line("start", "The lamp", "It is warm, and it does smell of canal water. When you put your ear to the glass, there are voices in it.", Go("Listen.", "swim")),
            new Line("swim", "The lamp", "Children, jumping off a bridge. A woman laughing, and counting them as they come up. \"Four, five, six. Wim, not from the top! Six. Six. Where is seven?\"", Go("Keep listening.", "seal")),
            new Line("seal", "The lamp", "It stops there, and starts again at the jumping. On the base there is a seller's mark. It isn't Hanne's. It says: \"Pell, at number nine, for the whole street.\"", Go("Find number nine.", null, Ends(Summer, 1))))),
        new("Ask Pell, at number nine, what he sold.", "dominion.nine", "Number nine", Talk("summer.pell",
            new Line("start", "Pell", "Whatever it is, I have already bought one. Oh. You have been listening to the lamp.", Go("Who is Wim?", "wim")),
            new Line("wim", "Pell", "Hanne's boy. He was seven. She sat on that bridge until the leaves came down. She didn't bake. She didn't eat. We thought we would lose the pair of them.", Go("So you sold it.", "sold")),
            new Line("sold", "Pell", "They only take the whole of a thing, and it was in all of us, so we all gave it. The street voted. She got up the next day and lit the ovens. I hear her singing in the mornings. You tell me that was wrong. Go on. I would honestly like somebody to.", new Choice[]
            {
                new("She keeps asking people about the summer.", "asks"),
            }),
            new Line("asks", "Pell", "I know. She has asked me eleven times. I say that it was dull. Here, this is the key to the lamp. I'm too old to be the one who decides it twice.", Go("Take the key.", null, Ends(Summer, 2))))),
        new("Go back to Hanne with the key to the lamp, and decide what she hears.", "dominion.bakery", "The bakery", Talk("summer.end",
            new Line("start", "Hanne", "You found it. You did, you have found it, it's all over your face. Was it a nice one? Tell me it was a nice one.", new Choice[]
            {
                new("Give her the key. \"It is yours. It isn't all nice.\"", "returned", Then: Then(Ends(Summer, 3), Set(SummerReturned))),
                new("Tell her that she had a son.", "told", Then: Then(Ends(Summer, 3), Set(SummerTold))),
                new("\"It was dull. It rained.\"", "kept", Then: Then(Ends(Summer, 3), Set(SummerKept))),
                new("Not yet. Buy a loaf.", null),
            }),
            new Line("returned", "Hanne", "She is gone a long time. The lamp goes out, and the street is a good deal darker. When she comes back in, she takes a very small pair of shoes out from behind the flour bins. \"I wondered whose these were,\" she says. \"I kept nearly giving them away.\"", Go("Sit with her.", null)),
            new Line("told", "Hanne", "Wim. No. I'm so sorry, I don't. What colour was his hair? You don't know either. Well. Somebody had better find out. Somebody had better sit down with me and find out.", Go("Fetch Pell from number nine.", null)),
            new Line("kept", "Hanne", "Rain! Well, there you are. All that fuss over a bit of rain. Here, have the end loaf, it's the best one. I always put one by, you know, and I never know who it's for.", Go("Take the loaf.", null)))),
    }, story => story.Flags.Contains(SummerReturned)
        ? Says("summer.after_returned", "Hanne", "Good days and the other kind. I make a bun with his name on it, for the ones who swim. Number seven is always free.", "Buy a bun.")
        : story.Flags.Contains(SummerTold)
        ? Says("summer.after_told", "Hanne", "It was brown, his hair. It stuck up at the back. Pell comes on Sundays and tells me one thing more each time. I am making it last.", "Leave them to it.")
        : Says("summer.after_kept", "Hanne", "Two loaves, was it? You look like weather. May I ask you something odd? What did you do last summer?", "\"It rained.\""));

    private static SideStory TheFirstDance() => new(Dance, "Whose First Dance", "dominion", new SideStep[]
    {
        new("", "dominion.claims", "The claims office", Talk("dance.ask",
            new Line("start", "Clerk Dorrit", "Next! No, you aren't next. You aren't anybody. Wonderful. Are you related to an Ostrey? Or to a Finn?", Go("Neither.", "case")),
            new Line("case", "Clerk Dorrit", "Then you are the most impartial person I have met since spring. Two families, one crystal. It holds somebody's first dance. Each family has a receipt, and both receipts are perfect. I have moved them to separate benches.", new Choice[]
            {
                new("I will hear them both.", "go"),
                new("That sounds like your job.", null),
            }),
            new Line("go", "Clerk Dorrit", "Bless you. Start with Madam Ostrey. She has an umbrella, and she has been here longer than the bench.", Go("Mind the umbrella.", null, Ends(Dance, 0))))),
        new("Hear Madam Ostrey's side.", "dominion.bench_left", "Madam Ostrey", Talk("dance.ostrey",
            new Line("start", "Madam Ostrey", "My grandmother's. Her first dance, at the canal ball, with my grandfather. She sold it in a hard winter and she was sorry ever after. I promised her that I would get it back. I was nine.", Go("What did she tell you about it?", "tune")),
            new Line("tune", "Madam Ostrey", "That he trod on her foot in the second turn, and that she laughed so hard they had to stop. Grandfather always said he couldn't remember any such thing. Men don't.", Go("Thank her.", null, Ends(Dance, 1))))),
        new("Hear the Finn family's side.", "dominion.bench_right", "Young Finn", Talk("dance.finn",
            new Line("start", "Joss Finn", "It's my great-uncle Abel's. He never married. He used to hum one tune and look at the wall. When he was dying he said, \"I sold it to pay for the doctor, and I got better, more fool me.\"", Go("Did he say who the dance was with?", "who")),
            new Line("who", "Joss Finn", "He wouldn't. He only said that he had trodden on her foot. He laughed when he said it. It's the only time I ever heard him laugh.", Go("Thank him.", null, Ends(Dance, 2))))),
        new("Listen to the crystal, and tell Clerk Dorrit whose it is.", "dominion.claims", "The claims office", Talk("dance.end",
            new Line("start", "The crystal", "A band, a little flat. Two people breathing hard. A yelp, and then a girl laughing so much that she can't stop. \"Oh, Abel. Oh, Abel, your face!\"", Go("Look at both benches.", "whose")),
            new Line("whose", "Clerk Dorrit", "Abel. That isn't Madam Ostrey's grandfather. So they both had it, and they both sold it. The same three minutes, twice, to the same office. We never even checked. Well, impartial person? I have to write down something.", new Choice[]
            {
                new("Play it for both of them, together.", "shared", Then: Then(Ends(Dance, 3), Set(DanceShared))),
                new("It belongs to Madam Ostrey. Say nothing about Abel.", "ostrey", Then: Then(Ends(Dance, 3), Set(DanceOstrey))),
                new("It belongs to Joss Finn. It was all that Abel had.", "finn", Then: Then(Ends(Dance, 3), Set(DanceFinn))),
                new("I need to think.", null),
            }),
            new Line("shared", "Madam Ostrey", "That's her. That's her laugh. Who is Abel? Oh. Oh, Grandmother. Young man, move your coat. Sit here. No, here, on this bench. Tell me about the humming.", Go("Leave them the crystal.", null)),
            new Line("ostrey", "Madam Ostrey", "Thank you. I shall play it tonight, for the two of them, by their picture. You have gone a funny colour. Is there anything I ought to know?", Go("\"Only that she sounds very happy.\"", null)),
            new Line("finn", "Joss Finn", "You mean it? I'll put it by his chair. I know that he's not in it. Is the old lady all right? She has dropped her umbrella.", Go("Pick up the umbrella.", null)))),
    }, story => story.Flags.Contains(DanceShared)
        ? Says("dance.after_shared", "Clerk Dorrit", "They come in on Thursdays, the pair of them, and argue about who gets the bench. I have sent a note upstairs about the receipts. I don't expect that it will make me popular.", "Wish her luck.")
        : story.Flags.Contains(DanceOstrey)
        ? Says("dance.after_ostrey", "Clerk Dorrit", "She came back. She had listened to it properly. She asked me who Abel was, and I said that I would look into it, and I have put it at the bottom of the pile. It's a very tall pile.", "Leave her to it.")
        : Says("dance.after_finn", "Clerk Dorrit", "Joss Finn sent flowers. Madam Ostrey sent back her receipt, torn in four, with a note to say that she had been nine. I don't know which drawer that goes in.", "Leave her to it."));

    private static SideStory TheWrongClock() => new(Clock, "The Clock That Is Always Wrong", "dominion", new SideStep[]
    {
        new("", "dominion.clock", "The street clock", Talk("clock.ask",
            new Line("start", "Bram", "Don't set your watch by it. Everyone does, once. Best movement in the city, and it strikes eight at four in the afternoon. My father mended it. His mother mended it. I mended it on Monday.", Go("And today?", "today")),
            new Line("today", "Bram", "Eight o'clock, at four. The council wants it melted down. I have asked for one more day. There's a part in there that isn't on any drawing. I have always taken it for dirt. You have smaller hands than me.", new Choice[]
            {
                new("Let me look.", null, Then: Then(Ends(Clock, 0))),
                new("I had better keep my hands.", null),
            }))),
        new("Look for the extra part inside the street clock.", "dominion.clockwork", "Inside the clock", Talk("clock.inside",
            new Line("start", "The clock", "Behind the last wheel there is one more, no bigger than a coin. It isn't dirt. It has been polished by three hundred years of being in the way.", Go("Turn it to the light.", "words")),
            new Line("words", "The clock", "Somebody has scratched words round the edge, a few at a time, as if in a hurry. \"Set to the hour they were told. Not to the hour it fell. Four hours. Do not mend me.\"", Go("Show it to Bram.", null, Ends(Clock, 1))))),
        new("Show Bram the little wheel, and decide about the clock.", "dominion.clock", "The street clock", Talk("clock.end",
            new Line("start", "Bram", "Four hours. So it was never wrong. It has been telling us something every single day, and three of us in a row have gone at it with a hammer. Told what, though? Who was told?", new Choice[]
            {
                new("Tell him what you know about a warning.", "explained", Then: Then(Ends(Clock, 2), Set(ClockExplained))),
                new("\"I don't know. But I wouldn't mend it.\"", "left", Then: Then(Ends(Clock, 2), Set(ClockLeft))),
                new("Take the wheel out. The clock keeps its place on the street.", "mended", Then: Then(Ends(Clock, 2), Set(ClockMended))),
                new("Let me think.", null),
            }),
            new Line("explained", "Bram", "Four hours. You could walk my whole street to the gate in one. I would have knocked on every door. Wouldn't you? Hand me that brush. If it's going to say a thing like that, it's going to say it with a clean face.", Go("Hold the ladder.", null)),
            new Line("left", "Bram", "No. No, I don't believe I will. I'll tell the council that it's historical. They are frightened of that word. It usually means money.", Go("Hold the ladder.", null)),
            new Line("mended", "Bram", "There. Four o'clock, at four. It's what I always wanted. Funny. It sounds like any other clock. You keep the little wheel, would you? I don't like it looking at me.", Go("Take the wheel.", null)))),
    }, story => story.Flags.Contains(ClockExplained)
        ? Says("clock.after_explained", "Bram", "I put a card in the window that says what it means. People stop and read it. Then they stand there until it strikes. Yesterday there were thirty of them. Nobody said a word.", "Wait for it to strike.")
        : story.Flags.Contains(ClockLeft)
        ? Says("clock.after_left", "Bram", "Eight o'clock, at four. I have stopped apologising for it. I tell people that it's early.", "Set your watch by it.")
        : Says("clock.after_mended", "Bram", "It hasn't lost a second. I come by at four, most days, and listen. I couldn't tell you what for.", "Listen with him."));

    public static readonly IReadOnlyList<SideStory> Stories = new[] { TheLostSummer(), TheFirstDance(), TheWrongClock() };

    /// <summary>Everyone who speaks in the steps and afterwards.</summary>
    public static readonly IReadOnlyList<string> Speakers = Stories
        .SelectMany(s => s.Steps).SelectMany(s => s.Talk.Lines).Select(l => l.Speaker).Distinct().ToList();
}
