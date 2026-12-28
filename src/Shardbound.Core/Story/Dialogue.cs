namespace Shardbound.Core.Story;

public enum ConditionKind { Knows, NotKnows, Flag, NotFlag, HasPartner, Solo, CanRecruit, CanCommit, Committed, NotCommitted, CanReunite, CannotReunite, TrustedByAll, NotTrustedByAll }

public enum EffectKind { Learn, TellPartner, SetFlag, Trust, Affection, Respect, Resentment, Commit, Depart, Reunite, Recruit, PlayAs }

public sealed record Condition(ConditionKind Kind, string Arg = "");

public sealed record Effect(EffectKind Kind, string Arg = "", int Value = 0);

/// <summary>A reply. A null <paramref name="Next"/> ends the conversation.</summary>
public sealed record Choice(string Text, string? Next, Condition[]? If = null, Effect[]? Then = null);

public sealed record Line(string Id, string Speaker, string Text, Choice[] Choices);

public sealed record Conversation(string Id, IReadOnlyList<Line> Lines)
{
    public Line Start => Lines[0];
    public Line Find(string id) => Lines.First(line => line.Id == id);

    /// <summary>
    /// Every reply leads somewhere that exists, every line can be reached, facts named exist, and every line
    /// keeps an unconditional way towards the end, so no state can trap the player.
    /// </summary>
    public IReadOnlyList<string> Validate(IReadOnlySet<string> facts, IReadOnlySet<string> speakers)
    {
        var problems = new List<string>();
        if (Lines.Count == 0)
            return new[] { $"{Id}: no lines." };

        var ids = new HashSet<string>();
        foreach (var line in Lines)
        {
            if (!ids.Add(line.Id))
                problems.Add($"{Id}/{line.Id}: duplicate line.");
            if (!speakers.Contains(line.Speaker))
                problems.Add($"{Id}/{line.Id}: unknown speaker {line.Speaker}.");
        }

        foreach (var line in Lines)
        {
            foreach (var choice in line.Choices)
            {
                if (choice.Next is not null && !ids.Contains(choice.Next))
                    problems.Add($"{Id}/{line.Id}: missing line {choice.Next}.");

                var named = (choice.If ?? Array.Empty<Condition>())
                    .Where(c => c.Kind is ConditionKind.Knows or ConditionKind.NotKnows).Select(c => c.Arg)
                    .Concat((choice.Then ?? Array.Empty<Effect>())
                        .Where(e => e.Kind is EffectKind.Learn or EffectKind.TellPartner).Select(e => e.Arg));
                problems.AddRange(named.Where(f => !facts.Contains(f)).Select(f => $"{Id}/{line.Id}: unknown fact {f}."));
            }
        }

        if (problems.Count > 0)
            return problems;

        var reached = new HashSet<string> { Start.Id };
        var queue = new Queue<Line>(new[] { Start });
        while (queue.TryDequeue(out var line))
        {
            foreach (var next in line.Choices.Select(c => c.Next).OfType<string>())
            {
                if (reached.Add(next))
                    queue.Enqueue(Find(next));
            }
        }

        problems.AddRange(Lines.Where(l => !reached.Contains(l.Id)).Select(l => $"{Id}/{l.Id}: unreachable."));

        var exits = new HashSet<string>();
        for (var grew = true; grew;)
        {
            grew = false;
            foreach (var line in Lines.Where(l => !exits.Contains(l.Id)))
            {
                var leaving = line.Choices.Where(c => c.Next is null || exits.Contains(c.Next)).ToList();
                // Someone either has a partner or is alone, so a way for each is a way for everyone.
                bool For(ConditionKind kind) => leaving.Any(c => c.If is { Length: 1 } only && only[0].Kind == kind);
                if (leaving.Any(c => c.If is null or { Length: 0 }) || (For(ConditionKind.HasPartner) && For(ConditionKind.Solo)))
                    grew = exits.Add(line.Id);
            }
        }

        problems.AddRange(Lines.Where(l => !exits.Contains(l.Id)).Select(l => $"{Id}/{l.Id}: no sure way out."));
        return problems;
    }
}
