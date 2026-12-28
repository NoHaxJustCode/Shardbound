namespace Shardbound.Core.Story;

/// <summary>
/// STAND-IN TEXT, to be rewritten by the owner. It exercises the rules and settles no names, places or history.
/// </summary>
public static class PrototypeStory
{
    public const string BeliefA = "fact.belief.a";
    public const string BeliefB = "fact.belief.b";
    public const string Testimony = "fact.testimony.witness";
    public const string Record = "fact.evidence.record";

    public static readonly IReadOnlyDictionary<string, Fact> Facts = new[]
    {
        new Fact(BeliefA, FactKind.Belief, "claim.others_did_it", true, "You were raised to believe the other side caused the damage."),
        new Fact(BeliefB, FactKind.Belief, "claim.others_did_it", false, "You were raised to believe nobody caused it; it simply happened."),
        new Fact(Testimony, FactKind.Testimony, "claim.own_leaders_knew", true, "The witness says your own leaders knew beforehand."),
        new Fact(Record, FactKind.Evidence, "claim.own_leaders_knew", true, "A dated record shows the warning reached your leaders."),
    }.ToDictionary(f => f.Id);

    public static readonly IReadOnlySet<string> Speakers = new HashSet<string> { "Witness", "Record", "Partner", "Former partner", "You" };

    private static Condition[] If(params Condition[] c) => c;
    private static Effect[] Then(params Effect[] e) => e;
    private static Condition Is(ConditionKind kind, string arg = "") => new(kind, arg);
    private static Effect Do(EffectKind kind, string arg = "", int value = 0) => new(kind, arg, value);

    public static readonly Conversation Witness = new("talk.witness", new Line[]
    {
        new("start", "Witness", "You are asking about what happened. What do you think you know?", new Choice[]
        {
            new("Recite what you were taught.", "a", If(Is(ConditionKind.Origin, "a")), Then(Do(EffectKind.Learn, BeliefA))),
            new("Recite what you were taught.", "b", If(Is(ConditionKind.Origin, "b")), Then(Do(EffectKind.Learn, BeliefB))),
            new("Leave.", null),
        }),
        new("a", "Witness", "Blaming the other side is easy. Your own leaders were warned.", new Choice[]
        {
            new("Remember that.", null, Then: Then(Do(EffectKind.Learn, Testimony))),
        }),
        new("b", "Witness", "Nothing simply happens. Your own leaders were warned.", new Choice[]
        {
            new("Remember that.", null, Then: Then(Do(EffectKind.Learn, Testimony))),
        }),
    });

    public static readonly Conversation Archive = new("talk.record", new Line[]
    {
        new("start", "Record", "An old ledger of messages, most of it water damaged.", new Choice[]
        {
            new("Search for the warning.", "found", If(Is(ConditionKind.Knows, Testimony)), Then(Do(EffectKind.Learn, Record))),
            new("Close it. You do not know what to look for yet.", null),
        }),
        new("found", "Record", "There it is, dated, with a receipt mark.", new Choice[] { new("Keep a copy.", null) }),
    });

    public static readonly Conversation Partner = new("talk.partner", new Line[]
    {
        new("start", "Partner", "What is on your mind?", new Choice[]
        {
            new("Show them the record.", "shown",
                If(Is(ConditionKind.Knows, Record), Is(ConditionKind.NotFlag, "bond.decided")),
                Then(Do(EffectKind.TellPartner, Record), Do(EffectKind.TellPartner, Testimony),
                    Do(EffectKind.Trust, value: 20), Do(EffectKind.SetFlag, "bond.decided"), Do(EffectKind.SetFlag, "bond.revealed"))),
            new("Keep what you found to yourself.", "hidden",
                If(Is(ConditionKind.Knows, Record), Is(ConditionKind.NotFlag, "bond.decided")),
                Then(Do(EffectKind.SetFlag, "bond.decided"), Do(EffectKind.SetFlag, "bond.withheld"))),
            new("About what I kept from you.", "confront", If(Is(ConditionKind.Flag, "bond.withheld"), Is(ConditionKind.NotFlag, "bond.confronted"))),
            new("Ask them to stand with you, as more than a companion.", "vow", If(Is(ConditionKind.CanCommit))),
            new("Ask what they make of all this.", "asked", If(Is(ConditionKind.NotFlag, "bond.asked")),
                Then(Do(EffectKind.Trust, value: 10), Do(EffectKind.SetFlag, "bond.asked"))),
            new("Ask them to leave.", "leave"),
            new("Nothing.", null),
        }),
        new("asked", "Partner", "I would rather find out than guess. I am glad you asked.", new Choice[] { new("So would I.", null) }),
        new("shown", "Partner", "You could have hidden this. Thank you.", new Choice[] { new("We carry it together.", null) }),
        new("hidden", "Partner", "You are quiet since the archive.", new Choice[] { new("It is nothing.", null) }),
        new("confront", "Partner", "So you knew, and let me walk on believing otherwise.", new Choice[]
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
        new("forgiven", "Partner", "Do not do it again.", new Choice[] { new("Agreed.", null) }),
        new("angry", "Partner", "Then we are done.", new Choice[] { new("Let them go.", null, Then: Then(Do(EffectKind.Depart))), new("Ask them to stay.", null) }),
        new("vow", "Partner", "Yes, if you mean it.", new Choice[]
        {
            new("I mean it.", null, Then: Then(Do(EffectKind.Commit), Do(EffectKind.Affection, value: 20))),
            new("Forget I asked.", null),
        }),
        new("leave", "Partner", "If that is what you want.", new Choice[]
        {
            new("It is. Go well.", null, Then: Then(Do(EffectKind.Depart))),
            new("No. Stay.", null),
        }),
    });

    public static readonly Conversation Former = new("talk.former", new Line[]
    {
        new("start", "Former partner", "I have been following my own trail. What do you want?", new Choice[]
        {
            new("Travel together again.", "back", If(Is(ConditionKind.CanReunite))),
            new("Travel together again.", "refused", If(Is(ConditionKind.CannotReunite))),
            new("Nothing. Good luck.", null),
        }),
        new("back", "Former partner", "Once more, then.", new Choice[] { new("Set out.", null, Then: Then(Do(EffectKind.Reunite))) }),
        new("refused", "Former partner", "No. Not now.", new Choice[] { new("Understood.", null) }),
    });

    public static readonly IReadOnlyList<Conversation> All = new[] { Witness, Archive, Partner, Former };
}
