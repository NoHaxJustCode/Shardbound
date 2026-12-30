namespace Shardbound.Core.Story;

/// <summary>What the game needs to do to the party after a reply.</summary>
public enum PartyChange { None, Depart, Reunite, Recruit, PlayMira, PlayCael }

/// <summary>Everything the story remembers. One companion is "the partner" at a time, named by its ID.</summary>
public sealed class StoryState
{
    public const string Player = "actor.player";

    public Knowledge Knowledge { get; } = new();
    public SortedSet<string> Flags { get; } = new(StringComparer.Ordinal);
    public Dictionary<string, Relationship> Relationships { get; } = new();

    public Relationship With(StableId companion)
    {
        if (!Relationships.TryGetValue(companion.Value, out var relationship))
            Relationships[companion.Value] = relationship = new Relationship();
        return relationship;
    }

    /// <param name="Origin">"a" for Mira of the Covenant, "b" for Cael of the Dominion.</param>
    public sealed record Context(string Origin, StableId Companion, bool HasPartner);

    /// <summary>Flags starting with "bond." are remembered separately for each companion.</summary>
    private static string Key(string flag, Context context) =>
        flag.StartsWith("bond.", StringComparison.Ordinal) ? $"{flag}@{context.Companion.Value}" : flag;

    public bool Holds(Condition condition, Context context)
    {
        var bond = With(context.Companion);
        return condition.Kind switch
        {
            ConditionKind.Knows => Knowledge.Knows(Player, condition.Arg),
            ConditionKind.NotKnows => !Knowledge.Knows(Player, condition.Arg),
            ConditionKind.Flag => Flags.Contains(Key(condition.Arg, context)),
            ConditionKind.NotFlag => !Flags.Contains(Key(condition.Arg, context)),
            ConditionKind.HasPartner => context.HasPartner,
            ConditionKind.Solo => !context.HasPartner,
            ConditionKind.CanRecruit => !context.HasPartner && bond.Former is null,
            ConditionKind.CanCommit => context.HasPartner && bond.CanCommit,
            ConditionKind.Committed => bond.Committed,
            ConditionKind.NotCommitted => !bond.Committed,
            ConditionKind.CanReunite => !context.HasPartner && bond.CanReunite,
            ConditionKind.CannotReunite => bond.Former is not null && (context.HasPartner || !bond.CanReunite),
            ConditionKind.TrustedByAll => BrokenStories.TrustedByAll(this),
            ConditionKind.NotTrustedByAll => !BrokenStories.TrustedByAll(this),
            _ => false,
        };
    }

    public IReadOnlyList<Choice> Legal(Line line, Context context) =>
        line.Choices.Where(choice => (choice.If ?? Array.Empty<Condition>()).All(c => Holds(c, context))).ToList();

    /// <summary>
    /// Applies a reply that is legal right now; anything else changes nothing and returns null. Conditions are
    /// all checked before the first effect.
    /// </summary>
    public PartyChange? Choose(Line line, Choice choice, Context context)
    {
        if (!Legal(line, context).Contains(choice))
            return null;

        var bond = With(context.Companion);
        var partner = context.Companion.Value;
        var change = PartyChange.None;
        foreach (var effect in choice.Then ?? Array.Empty<Effect>())
        {
            switch (effect.Kind)
            {
                case EffectKind.Learn:
                    Knowledge.Learn(Player, effect.Arg);
                    break;
                case EffectKind.TellPartner when context.HasPartner:
                    Knowledge.Disclose(Player, partner, effect.Arg);
                    break;
                case EffectKind.SetFlag:
                    Flags.Add(Key(effect.Arg, context));
                    break;
                case EffectKind.Trust when context.HasPartner || bond.Former is not null:
                    bond.Adjust(trust: effect.Value);
                    break;
                case EffectKind.Affection when context.HasPartner:
                    bond.Adjust(affection: effect.Value);
                    break;
                case EffectKind.Respect when context.HasPartner:
                    bond.Adjust(respect: effect.Value);
                    break;
                case EffectKind.Resentment when context.HasPartner:
                    bond.Adjust(resentment: effect.Value);
                    break;
                case EffectKind.Commit when bond.CanCommit:
                    bond.Committed = true;
                    break;
                case EffectKind.Depart when context.HasPartner:
                    change = PartyChange.Depart;
                    break;
                case EffectKind.Reunite when bond.CanReunite:
                    change = PartyChange.Reunite;
                    break;
                case EffectKind.Recruit when !context.HasPartner && bond.Former is null:
                    change = PartyChange.Recruit;
                    break;
                case EffectKind.PlayAs:
                    change = effect.Arg == "a" ? PartyChange.PlayMira : PartyChange.PlayCael;
                    break;
            }
        }

        return change;
    }

    /// <summary>Records that the partner has left, with the stance their history gives.</summary>
    public void Departed(StableId companion)
    {
        var bond = With(companion);
        bond.Former = bond.PartingStance;
        bond.Committed = false;
        bond.OwnProgress = 0;
    }

    public void Reunited(StableId companion) => With(companion).Former = null;

    /// <summary>Those who left carry on with their own search.</summary>
    public void TimePasses()
    {
        foreach (var bond in Relationships.Values.Where(b => b.Former is not null))
            bond.OwnProgress = Math.Min(bond.OwnProgress + 1, 99);
    }
}
