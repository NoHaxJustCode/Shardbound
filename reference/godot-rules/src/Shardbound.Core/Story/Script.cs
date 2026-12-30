namespace Shardbound.Core.Story;

/// <summary>Short ways to write conversations. Kept apart from the texts, so that those can be set up in any order.</summary>
internal static class Script
{
    public static Condition[] If(params Condition[] c) => c;
    public static Effect[] Then(params Effect[] e) => e;
    public static Condition Is(ConditionKind kind, string arg = "") => new(kind, arg);
    public static Effect Do(EffectKind kind, string arg = "", int value = 0) => new(kind, arg, value);
    public static Effect Set(string flag) => new(EffectKind.SetFlag, flag);
    public static Choice[] Go(string reply, string? next, params Effect[] effects) => new[] { new Choice(reply, next, Then: effects) };

    /// <summary>
    /// A reply for someone who can play Ilse's crystal: it was never handed over, or it has been given back.
    /// Only one of the two is ever on offer.
    /// </summary>
    public static Choice[] WithCrystal(string reply, string next, params Effect[] effects) => new[]
    {
        new Choice(reply, next, If(Is(ConditionKind.NotFlag, PrototypeStory.CrystalGiven)), effects),
        new Choice(reply, next, If(Is(ConditionKind.Flag, BrokenStories.CrystalReturned)), effects),
    };
}
