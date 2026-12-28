using static Shardbound.Core.Story.Script;

namespace Shardbound.Core.Story;

/// <summary>
/// The first day, written to be acted: one ordinary day with Wren, and the evening the gate takes her. Play carries
/// the story between the scenes (noted on each). Comments in square brackets are for camera, movement and face.
/// A draft until the owner has reacted to the outline; not yet wired into the game.
/// </summary>
public static class FirstDay
{
    /// <summary>The scenes in the order they are played.</summary>
    public sealed record Telling(
        Conversation WakeUp, Conversation Kite, Conversation Stranger, Conversation Grandad,
        Conversation Lamps, Conversation Bell, Conversation Stands, Conversation After)
    {
        public IReadOnlyList<Conversation> All => new[] { WakeUp, Kite, Stranger, Grandad, Lamps, Bell, Stands, After };
    }

    private static Conversation Scene(string id, params Line[] lines) => new($"talk.day.{id}", lines);

    private static Choice[] Both(string one, string other, string? next) => new Choice[] { new(one, next), new(other, next) };

    // [Attic, morning. Close on the hero's face from below: a small hand with an ink brush. Wren's tongue is out.]
    private static Conversation WakeUp() => Scene("wake",
        new Line("start", "Wren", "Hold still. You've got a very boring face. I'm helping.", Both("Is that ink?", "Make it a good one.", "moustache")),
        // [She leans back to admire it, very serious.]
        new Line("moustache", "Wren", "It's a captain's moustache. You can be in charge of things now.", Both("In charge of what?", "I was in charge of sleeping.", "mother")),
        // [A voice from below. Wren freezes with the brush behind her back.]
        new Line("mother", "Marta", "Wren! Is our lodger alive up there?", Both("Barely.", "I have been promoted.", "kite")),
        // [Wren at the stairs, already gone, then her head comes back up.] Play: walk down through the house.
        new Line("kite", "Wren", "Get up. It's lamp-lighting tonight and you said you'd help with the kite. You said it with your mouth.", Go("I said it. I'm up.", null)));

    // [The doorstep. Wren holds up a kite with no tail. Behind her, a goat chews and looks straight into the camera.]
    private static Conversation Kite() => Scene("kite",
        new Line("start", "Wren", "He ate the tail. He ate the tail and now he's looking at me.", Both("I tied those knots.", "He looks pleased.", "tamsin")),
        // [Tamsin does not look up from her ledger.]
        new Line("tamsin", "Tamsin", "The Chancellor is not my goat. He is a goat I have failed to get rid of.", Both("He has our kite.", "Can you call him?", "call")),
        new Line("call", "Tamsin", "He doesn't come. He goes. There he goes.", Go("After him!", "go")),
        // Play: chase him through the market, block and herd him with one ability.
        new Line("go", "Wren", "Left! Your other left! You're a very slow captain!", Go("Run.", null)));

    // [Crash. Papers in the air. The stranger kneels among them, holding very still. The goat takes one.]
    private static Conversation Stranger(string other, string first, string about) => Scene("stranger",
        new Line("start", other, first, Both("Sorry. It's the goat.", "Is that one important?", "wren")),
        // [Wren, hands on hips, the same height as the kneeling stranger.]
        new Line("wren", "Wren", "He's eating your homework. You can help or you can be sad.", Go("Wait for an answer.", "help")),
        // [A long look at the goat. Sleeves go up.] Play: corner him together.
        new Line("help", other, about, Go("You take the left.", "after")),
        // [Later. All three on the ground, out of breath. Wren has the tail, very wet.]
        new Line("after", "Wren", "You can come to lamp-lighting. You can't have a bun. You can smell one.", Go("That's an honour. Trust me.", "thanks")),
        new Line("thanks", other, "I've been in this town two days. That is the first thing anyone's asked me to.", Go("Bring the goat.", null)));

    // [The dead gate, gold afternoon. The guardian kneels beside it, moss on its shoulders. Wren pats its foot.]
    private static Conversation Grandad() => Scene("grandad",
        new Line("start", "Wren", "That's Grandad. Don't step on Gerald. Gerald's the big toe.", Both("Sorry, Gerald.", "Do they all have names?", "bun")),
        // [She takes a bun from her pocket, brushes off the fluff, sets it down with both hands.]
        new Line("bun", "Wren", "I leave him one every day. So he's not hungry when he gets up.", Both("What if he never gets up?", "That's kind.", "play")),
        // [She climbs onto the plinth and raises both fists. It is the pose the guardian will take tonight.]
        new Line("play", "Wren", "Then he's had loads of buns. Now I'm him. When I do this, you get out of the way. Ready? You're not ready. Good.", Go("Come on, then.", "down")),
        // Play: guardians and heroes. Teaches the dodge.
        new Line("down", "Wren", "You're squashed. Do a good one. Longer. Put your legs in.", Go("Die magnificently.", "quiet")),
        // [Both lying on warm stone, looking up at the arch. Small voice, not looking over.]
        new Line("quiet", "Wren", "Are you going at the end of the season? Lodgers go.", new Choice[]
        {
            new("Not without saying.", "good"),
            new("I might have to.", "maybe"),
        }),
        new Line("good", "Wren", "Say it really loud, then. So I hear.", Go("I will.", null)),
        new Line("maybe", "Wren", "Then you have to leave your moustache.", Go("It's yours.", null)));

    // [Dusk. Lamps going up one by one. The hero and the stranger talk; Wren tugs a sleeve, holding up half a bun.]
    private static Conversation Lamps(string other) => Scene("lamps",
        new Line("start", "Wren", "Half for you, half for me, and Grandad gets a whole one. Come on.", new Choice[]
        {
            new("In a minute.", "minute"),
            new("Go on. I'm right behind you.", "promise"),
        }),
        new Line("minute", "Wren", "Is it a real minute or a grown-up one?", Go("A real one.", "promise")),
        // [She holds out her little finger and waits until it is taken.]
        new Line("promise", "Wren", "Say it properly.", Go("Save me half. I'm right behind you. Promise.", "squash")),
        new Line("squash", "Wren", "I'll hold yours. Don't be long. It goes squashy.", Go("Watch her go.", "talk")),
        // [Hold on her back, skipping between lamps, the half bun held up high. Then turn to the stranger.]
        new Line("talk", other, "She's decided you belong to her. You know that?", Both("I know.", "I'm only the lodger.", null)));

    // [Mid-sentence, both heads turn. No one else in the crowd moves differently. The dead stone fills with light.]
    private static Conversation Bell(string other) => Scene("bell",
        new Line("start", other, "Do you hear a bell?", Go("Yes.", "early")),
        new Line("early", "A woman's voice", "It's early. I know it's early. That's so you have time.", Go("Look for Wren.", "gates")),
        new Line("gates", "A woman's voice", "The warning was delivered. Why haven't they opened the gates?", new Choice[]
        {
            new("Wren!", "look", Then: Then(Do(EffectKind.Learn, PrototypeStory.Voice))),
        }),
        // [Wren on the threshold, lit from the front, delighted. She has not heard anything.]
        new Line("look", "Wren", "Look! Grandad's door's on!", Both("Stop. Stay there.", "Wait for me.", "half")),
        // [She half turns, holds up the bun so the hero can see it is safe, and steps back into the light.]
        new Line("half", "Wren", "I'm only looking. I've got your half.", Go("Run.", null)));

    // [Grit falls. The guardian rises between the hero and the gate. Low angle: it fills the frame.]
    private static Conversation Stands(string other) => Scene("stands",
        new Line("start", other, "It's between us and her.", new Choice[]
        {
            new("Move, Grandad.", null),
            new("She fed you every day.", null),
        }));
    // Play: the guardian fight, with the stranger.

    // [It comes down on its knees. In a teacher's gentle voice. Behind it the arch is grey again.]
    private static Conversation After(string other, string guilt) => Scene("after",
        new Line("start", "The guardian", "Please. Remember it the way you were told.", Go("Get up. Open it.", "mother")),
        // [Marta, floury hands, Wren's coat over her arm. Smiling, until she sees the hero's face.]
        new Line("mother", "Marta", "There you are. Have you seen her? It's turned cold and she's gone without this.", new Choice[]
        {
            new("She went through the gate.", "gate"),
            new("I was meant to be with her.", "gate"),
        }),
        // [She looks at the dead stone a long while. She folds the coat over once, carefully.]
        new Line("gate", "Marta", "That gate's been dead three hundred years. You've had a knock. She'll be hiding. She's very good at it.", Go("I saw her.", "coat")),
        new Line("coat", "Marta", "Then she'll want her coat.", Go("Take the coat.", "guilt")),
        // [Alone on the step with the stranger. Half a bun on the stone, a little squashed.]
        new Line("guilt", other, guilt, new Choice[]
        {
            new("She asked me to come with her and I said in a minute. I am not saying that to anyone again.", "go"),
            new("We both heard it. That means it was real.", "go"),
        }),
        new Line("go", other, "Then tell me where we start. I'm coming.", Go("Pick up the half bun.", null)));

    private static Telling Tell(string other, string first, string about, string guilt) => new(
        WakeUp(), Kite(), Stranger(other, first, about), Grandad(), Lamps(other), Bell(other), Stands(other), After(other, guilt));

    private static readonly Telling AsMira = Tell("Cael",
        first: "Those were in order. They were in order for nearly a whole morning.",
        about: "I have recovered relics from a flooded vault. I can recover a sheet of paper from a goat. Which end do you want me at?",
        guilt: "I wrote down the time. That's what I did. She was walking into it and I wrote down the time.");

    private static readonly Telling AsCael = Tell("Mira",
        first: "Careful! Don't step there. That one's somebody's wedding.",
        about: "I've talked a widow out of a locked room. I can talk to a goat. Stand there and look harmless.",
        guilt: "I heard her feet on the step. I heard them, and I went on listening to the voice.");

    public static readonly IReadOnlyList<Telling> Tellings = new[] { AsMira, AsCael };

    public static Telling For(string origin) => origin == "a" ? AsMira : AsCael;

    public static readonly IReadOnlyList<string> Speakers = Tellings
        .SelectMany(t => t.All).SelectMany(c => c.Lines).Select(l => l.Speaker).Distinct().ToList();
}
