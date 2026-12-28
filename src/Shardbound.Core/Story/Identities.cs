namespace Shardbound.Core.Story;

/// <summary>One of the eight selectable characters. Only the kits of the first playable build exist so far.</summary>
public sealed record Identity(StableId Id, string Label, StableId Origin, StableId Race, bool KitComplete);

public static class Identities
{
    private static Identity Of(string id, string label, string origin, string race) => new(
        StableId.Parse($"character.{id}"), label, StableId.Parse($"origin.{origin}"), StableId.Parse($"race.{race}"),
        KitComplete: false);

    public static readonly IReadOnlyList<Identity> All = new[]
    {
        Of("cael", "Cael Varyn", "auric.relic_hunter", "human"),
        Of("mira", "Mira Saren", "verdant.memory_seeker", "sylven"),
        Of("seris", "Seris", "veiled.exiled_archivist", "vaelari"),
        Of("rovan", "Rovan", "ashen.broken_standard", "dhoran"),
        Of("liora", "Liora", "freebound.wildkeeper", "sylven"),
        Of("nyx", "Nyx", "veiled.unremembered", "nythari"),
        Of("eren", "Eren", "auric.sparkwright", "human"),
        Of("vesper", "Vesper", "ashen.gravity_warden", "vaelari"),
    };

    public static IEnumerable<Identity> Candidates(Identity protagonist) => All.Where(i => i.Id != protagonist.Id);
}
