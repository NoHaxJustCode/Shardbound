using Shardbound.Core.Items;

namespace Shardbound.Core.World;

public enum Weather { Clear, Rain, Fog }

public enum RealmResult { Ok, AlreadyMember, NotMember, Unknown, Busy, AlreadyDone, NotEnoughShards, RankTooLow }

/// <summary>A faction. The two IDs predate the names and are written to saves, so they stay.</summary>
public sealed record FactionDef(string Id, string Name);

/// <summary>
/// The changing world: membership and reputation, one contested territory, a game clock with weather, and the
/// guild. No armies and no offline simulation. Every number is provisional.
/// </summary>
public sealed class Realm
{
    public static readonly IReadOnlyList<FactionDef> Factions = new FactionDef[]
    {
        new("faction.placeholder.a", "Auric Dominion"),
        new("faction.placeholder.b", "Verdant Covenant"),
    };

    public const int MinutesPerDay = 1440;
    public const int MinutesPerSecond = 4;
    public const int RankTwo = 30;
    public const int RankThree = 80;
    public const int ContractReputation = 30;
    public const int RivalPenalty = 10;
    public const int SkirmishReputation = 20;
    public const int ShardsPerWin = 5;
    public const int ContractShards = 10;
    public const int SmithCost = 10;
    public const int StorageCost = 20;
    public const int StorageBonus = 10;
    public const int PetCost = 10;
    private const int Support = 30;
    // A narrow band, so that neither side can run away with the crossing and a pledge can always turn it.
    private const int MinStrength = 95;
    private const int MaxStrength = 105;
    private const int Swing = 5;

    private readonly ulong _seed;
    private float _fraction;

    public Realm(ulong seed) => _seed = seed;

    /// <summary>Minutes of game time since the start. A new game begins at 08:00.</summary>
    public int Minutes { get; internal set; } = 8 * 60;

    public string? Member { get; internal set; }
    public Dictionary<string, int> Reputation { get; } = Factions.ToDictionary(f => f.Id, _ => 0);
    public Dictionary<string, int> Strength { get; } = Factions.ToDictionary(f => f.Id, _ => 100);
    public SortedSet<string> Awarded { get; } = new(StringComparer.Ordinal);
    public string? Holder { get; internal set; }

    /// <summary>The faction whose contract is open, if any.</summary>
    public string? Contract { get; internal set; }

    /// <summary>The side promised for today's skirmish, if any.</summary>
    public string? Pledge { get; internal set; }

    /// <summary>The last day whose skirmish has been decided. Days start at 0.</summary>
    public int DecidedDay { get; internal set; } = -1;

    public int Shards { get; internal set; }
    public bool Smith { get; internal set; }
    public bool Storage { get; internal set; }
    public bool HasPet { get; internal set; }

    internal void Spend(int shards) => Shards -= shards;

    /// <summary>A pet from the guild, once the storeroom gives it somewhere to sleep.</summary>
    public RealmResult Adopt()
    {
        if (HasPet)
            return RealmResult.AlreadyDone;
        if (!Storage)
            return RealmResult.RankTooLow;
        if (Shards < PetCost)
            return RealmResult.NotEnoughShards;

        Shards -= PetCost;
        HasPet = true;
        return RealmResult.Ok;
    }

    public int Day => Minutes / MinutesPerDay;
    public int Hour => Minutes % MinutesPerDay / 60;
    public bool IsNight => Hour < 6 || Hour >= 20;
    public bool SkirmishOpen => DecidedDay < Day;

    /// <summary>Where the courier is: in the square by day, at the gate otherwise.</summary>
    public bool CourierInSquare => Hour is >= 8 and < 18;

    /// <summary>The same seed and time always give the same weather; it changes every six hours.</summary>
    public Weather Weather => (Weather)(int)(new SeededRandom(_seed ^ (ulong)(Minutes / 360 + 1) * 7919UL).NextDouble() * 3);

    private static bool Known(string faction) => Factions.Any(f => f.Id == faction);

    public static string Name(string faction) => Factions.First(f => f.Id == faction).Name;

    /// <summary>0 for an outsider; members start at 1.</summary>
    public int Rank(string faction) => Member != faction ? 0
        : Reputation[faction] >= RankThree ? 3 : Reputation[faction] >= RankTwo ? 2 : 1;

    /// <summary>Time passes. A skirmish nobody joined is decided when its day ends.</summary>
    public void Advance(float seconds)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(seconds);
        _fraction += seconds * MinutesPerSecond;
        var whole = (int)_fraction;
        _fraction -= whole;
        Pass(whole);
    }

    /// <summary>Skips ahead, so that nothing ever has to be waited for.</summary>
    public void Pass(int minutes)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(minutes);
        var target = Minutes + minutes;
        while (target / MinutesPerDay > Day)
        {
            if (SkirmishOpen)
                Decide(playerFought: false);
            Minutes = (Day + 1) * MinutesPerDay;
        }

        Minutes = target;
    }

    /// <summary>Defecting is not supported while D023 is open, so joining happens once.</summary>
    public RealmResult Join(string faction)
    {
        if (!Known(faction))
            return RealmResult.Unknown;
        if (Member is not null)
            return RealmResult.AlreadyMember;

        Member = faction;
        return RealmResult.Ok;
    }

    public RealmResult Accept(string faction)
    {
        if (!Known(faction))
            return RealmResult.Unknown;
        if (Contract is not null)
            return RealmResult.Busy;
        if (Awarded.Contains(ContractId(faction)))
            return RealmResult.AlreadyDone;

        Contract = faction;
        return RealmResult.Ok;
    }

    public static string ContractId(string faction) => "contract." + faction;

    public RealmResult Back(string faction)
    {
        if (!Known(faction))
            return RealmResult.Unknown;
        if (!SkirmishOpen)
            return RealmResult.AlreadyDone;
        if (Pledge is not null)
            return RealmResult.Busy;

        Pledge = faction;
        return RealmResult.Ok;
    }

    private void Gain(string faction, int amount) => Reputation[faction] = Math.Clamp(Reputation[faction] + amount, -100, 100);

    /// <summary>A won wilderness fight: pays shards, completes an open contract and fights a pledged skirmish.</summary>
    public IReadOnlyList<string> FightWon()
    {
        var news = new List<string>();
        Shards += ShardsPerWin;
        Awarded.Remove(RainSpent);

        if (Contract is { } client && Awarded.Add(ContractId(client)))
        {
            Gain(client, ContractReputation);
            foreach (var rival in Factions.Where(f => f.Id != client))
                Gain(rival.Id, -RivalPenalty);
            Shards += ContractShards;
            Contract = null;
            news.Add($"Contract for the {Name(client)} done");
        }

        if (Pledge is { } side && SkirmishOpen && Awarded.Add($"skirmish.{Day}"))
        {
            Gain(side, SkirmishReputation);
            Decide(playerFought: true);
            news.Add($"The {Name(Holder!)} holds the crossing");
        }

        return news;
    }

    private void Decide(bool playerFought)
    {
        var random = new SeededRandom(_seed ^ (ulong)(Day + 1) * 104729UL);
        var scored = Factions
            .Select(f => (f.Id, Score: Strength[f.Id] + random.NextDouble() * 20
                + (playerFought && Pledge == f.Id ? Support : 0)))
            .ToList();
        Holder = scored.MaxBy(s => s.Score).Id;
        foreach (var faction in Factions)
            Strength[faction.Id] = Math.Clamp(
                Strength[faction.Id] + (faction.Id == Holder ? Swing : -Swing), MinStrength, MaxStrength);

        DecidedDay = Day;
        Pledge = null;
    }

    private const string RainSpent = "rain.spent";

    /// <summary>
    /// A small event: once on any day, while it rains, the courier has supplies to hand out. The next lot takes a
    /// won fight, so that resting through the days earns nothing.
    /// </summary>
    public RealmResult ClaimRainSupplies()
    {
        if (Weather != Weather.Rain)
            return RealmResult.Busy;
        if (Awarded.Contains(RainSpent) || !Awarded.Add($"rain.{Day}"))
            return RealmResult.AlreadyDone;

        Awarded.Add(RainSpent);

        Shards += ShardsPerWin;
        return RealmResult.Ok;
    }

    /// <summary>A smith for the guild: a service, not a companion. Needs rank 2 somewhere.</summary>
    public RealmResult HireSmith()
    {
        if (Smith)
            return RealmResult.AlreadyDone;
        if (Member is null || Rank(Member) < 2)
            return RealmResult.RankTooLow;
        if (Shards < SmithCost)
            return RealmResult.NotEnoughShards;

        Shards -= SmithCost;
        Smith = true;
        return RealmResult.Ok;
    }

    public RealmResult BuildStorage(Inventory inventory)
    {
        if (Storage)
            return RealmResult.AlreadyDone;
        if (!Smith)
            return RealmResult.RankTooLow;
        if (Shards < StorageCost)
            return RealmResult.NotEnoughShards;

        Shards -= StorageCost;
        Storage = true;
        inventory.Enlarge(StorageBonus);
        return RealmResult.Ok;
    }
}
