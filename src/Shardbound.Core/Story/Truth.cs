namespace Shardbound.Core.Story;

public enum FactKind { Belief, Testimony, Evidence }

/// <summary>Something one can know about a claim, for or against it. Knowing it does not make the claim true.</summary>
public sealed record Fact(string Id, FactKind Kind, string Claim, bool Supports, string Text);

/// <summary>Who knows what. Nothing is shared unless it is disclosed.</summary>
public sealed class Knowledge
{
    private readonly Dictionary<string, SortedSet<string>> _known = new();

    public IReadOnlyCollection<string> Of(string actor) =>
        _known.TryGetValue(actor, out var facts) ? facts : Array.Empty<string>();

    public bool Knows(string actor, string fact) => _known.TryGetValue(actor, out var facts) && facts.Contains(fact);

    public void Learn(string actor, string fact)
    {
        if (!_known.TryGetValue(actor, out var facts))
            _known[actor] = facts = new SortedSet<string>(StringComparer.Ordinal);
        facts.Add(fact);
    }

    /// <summary>Passes one fact on. Refused if the teller does not know it.</summary>
    public bool Disclose(string from, string to, string fact)
    {
        if (!Knows(from, fact))
            return false;

        Learn(to, fact);
        return true;
    }

    public IReadOnlyDictionary<string, SortedSet<string>> All => _known;
}
