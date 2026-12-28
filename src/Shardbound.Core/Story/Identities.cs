namespace Shardbound.Core.Story;

/// <summary>A roster slot. Names, origins and races are placeholders until the owner approves them (D017, D018).</summary>
public sealed record Identity(StableId Id, string Label, StableId Origin, StableId Race, bool KitComplete);

public static class Identities
{
    public static readonly IReadOnlyList<Identity> All = Enumerable.Range(1, 8)
        .Select(n => new Identity(
            StableId.Parse($"identity.placeholder.n{n}"), $"Placeholder {n}",
            StableId.Parse($"origin.placeholder.n{n}"), StableId.Parse($"race.placeholder.n{n}"),
            KitComplete: false))
        .ToList();

    public static IEnumerable<Identity> Candidates(Identity protagonist) => All.Where(i => i.Id != protagonist.Id);
}
