using System.Text.Json;
using Shardbound.Core.Content;
using Shardbound.Core.Items;
using Shardbound.Core.Party;
using Shardbound.Core.Progression;
using Shardbound.Core.Story;
using Shardbound.Core.World;

namespace Shardbound.Core.Saves;

public sealed record SavedBond(int Trust, int Affection, int Respect, int Resentment, bool Committed, Stance? Former, int OwnProgress);

public sealed record SavedRealm(
    int Minutes, string? Member, Dictionary<string, int> Reputation, Dictionary<string, int> Strength,
    List<string> Awarded, string? Holder, string? Contract, string? Pledge, int DecidedDay, int Shards,
    bool Smith, bool Storage, bool HasPet = false);

public sealed record SavedItem(string Def, List<string> Inscriptions, string? Owner, string? Slot, bool Upgraded = false);

/// <summary>
/// A snapshot of one game, holding stable IDs and plain numbers only. A change to its meaning raises
/// <see cref="CurrentSchema"/> and needs a migration from the older number. Unknown fields are ignored.
/// </summary>
public sealed class SaveData
{
    /// <summary>2 added the story, 3 factions and clock, 4 reforging and the pet, 5 the first chapter, 6 the second. Older saves load without them.</summary>
    public const int CurrentSchema = 6;

    public int Schema { get; set; } = CurrentSchema;
    public int Generation { get; set; } = Wilderness.Version;
    public ulong WorldSeed { get; set; }
    public ulong LootState { get; set; }
    public ulong RollState { get; set; }
    public int Encounter { get; set; }

    public string Hero { get; set; } = "";
    public bool HasPartner { get; set; }
    public Checkpoint Checkpoint { get; set; }

    public int Xp { get; set; }
    public Dictionary<string, int[]> Skills { get; set; } = new();
    public List<SavedItem> Items { get; set; } = new();
    public Dictionary<string, int> Runes { get; set; } = new();
    public int Wards { get; set; }

    public List<string> PouchItems { get; set; } = new();
    public List<string> PouchRunes { get; set; } = new();
    public int PouchWards { get; set; }
    public List<int> ClearedCamps { get; set; } = new();

    public Dictionary<string, List<string>> Known { get; set; } = new();
    public List<string> Flags { get; set; } = new();
    public Dictionary<string, SavedBond> Bonds { get; set; } = new();

    public void CaptureStory(StoryState story)
    {
        Known = story.Knowledge.All.ToDictionary(p => p.Key, p => p.Value.ToList());
        Flags = story.Flags.ToList();
        Bonds = story.Relationships.ToDictionary(p => p.Key, p => new SavedBond(
            p.Value.Trust, p.Value.Affection, p.Value.Respect, p.Value.Resentment, p.Value.Committed,
            p.Value.Former, p.Value.OwnProgress));
    }

    public StoryState RestoreStory()
    {
        if (Known is null || Flags is null || Bonds is null)
            throw new InvalidDataException("A story section is missing.");

        var story = new StoryState();
        foreach (var (actor, facts) in Known)
        {
            foreach (var fact in facts ?? throw new InvalidDataException("A knowledge list is missing."))
            {
                if (!PrototypeStory.Facts.ContainsKey(fact))
                    throw new InvalidDataException($"Unknown fact: {fact}.");
                story.Knowledge.Learn(actor, fact);
            }
        }

        story.Flags.UnionWith(Flags.Where(f => f is not null));
        foreach (var (id, bond) in Bonds)
        {
            if (!Kits.Any(k => k.Id.Value == id) || bond is null || bond.Former is { } s && !Enum.IsDefined(s))
                throw new InvalidDataException($"Bad relationship: {id}.");

            var restored = story.With(StableId.Parse(id));
            restored.Adjust(bond.Trust, bond.Affection, bond.Respect, bond.Resentment);
            restored.Committed = bond.Committed;
            restored.Former = bond.Former;
            restored.OwnProgress = Math.Clamp(bond.OwnProgress, 0, 99);
        }

        return story;
    }

    public SavedRealm? Realm { get; set; }

    public void CaptureRealm(Realm realm) => Realm = new SavedRealm(
        realm.Minutes, realm.Member, new(realm.Reputation), new(realm.Strength), realm.Awarded.ToList(),
        realm.Holder, realm.Contract, realm.Pledge, realm.DecidedDay, realm.Shards, realm.Smith, realm.Storage,
        realm.HasPet);

    public Realm RestoreRealm()
    {
        var realm = new Realm(WorldSeed);
        if (Realm is not { } saved)
            return realm;

        bool Faction(string? id) => id is null || World.Realm.Factions.Any(f => f.Id == id);
        if (saved.Reputation is null || saved.Strength is null || saved.Awarded is null
            || saved.Minutes is < 0 or > 100_000_000 || saved.Shards is < 0 or > 1_000_000
            || saved.DecidedDay < -1 || saved.DecidedDay > saved.Minutes / World.Realm.MinutesPerDay
            || !Faction(saved.Member) || !Faction(saved.Holder) || !Faction(saved.Contract) || !Faction(saved.Pledge))
            throw new InvalidDataException("Bad world state.");

        foreach (var (id, value) in saved.Reputation)
        {
            if (!Faction(id) || value is < -100 or > 100)
                throw new InvalidDataException("Bad reputation.");
            realm.Reputation[id] = value;
        }

        foreach (var (id, value) in saved.Strength)
        {
            if (!Faction(id) || value is < 0 or > 200)
                throw new InvalidDataException("Bad faction strength.");
            realm.Strength[id] = value;
        }

        realm.Minutes = saved.Minutes;
        realm.Member = saved.Member;
        realm.Awarded.UnionWith(saved.Awarded.Where(a => a is not null));
        realm.Holder = saved.Holder;
        realm.Contract = saved.Contract;
        realm.Pledge = saved.Pledge;
        realm.DecidedDay = saved.DecidedDay;
        realm.Shards = saved.Shards;
        realm.Smith = saved.Smith;
        realm.Storage = saved.Storage;
        realm.HasPet = saved.HasPet;
        return realm;
    }

    private static readonly Kit[] Kits = { Kit.Lancer, Kit.Blade };

    public static SaveData Capture(Loadout loadout, Pouch pouch)
    {
        var save = new SaveData { Xp = loadout.Journey.Xp, Wards = loadout.Materials.Wards, PouchWards = pouch.Wards };
        foreach (var kit in Kits)
            save.Skills[kit.Id.Value] = Enum.GetValues<SkillNode>().Select(n => loadout.Journey.Rank(kit.Id, n)).ToArray();
        foreach (var item in loadout.Inventory.Items)
        {
            var place = loadout.Inventory.Owner(item.Id);
            save.Items.Add(new SavedItem(item.Def.Id.Value, item.Inscriptions.Select(i => i.Value).ToList(),
                place?.Character.Value, place?.Slot.ToString(), item.Upgraded));
        }

        foreach (var rune in loadout.Materials.Held)
            save.Runes[rune.Value] = loadout.Materials.Runes(rune);
        save.PouchItems = pouch.Items.Select(i => i.Value).ToList();
        save.PouchRunes = pouch.Runes.Select(i => i.Value).ToList();
        return save;
    }

    /// <summary>
    /// Rebuilds the game through the ordinary rules, so that anything they would refuse is refused here too.
    /// Throws <see cref="InvalidDataException"/> on a save that breaks them.
    /// </summary>
    public (Loadout Loadout, Pouch Pouch) Restore()
    {
        static void Require(bool ok, string problem)
        {
            if (!ok)
                throw new InvalidDataException(problem);
        }

        var content = PrototypeContent.Registry;
        StableId Item(string id)
        {
            Require(content.Items.Any(i => i.Id.Value == id), $"Unknown item: {id}.");
            return StableId.Parse(id);
        }

        StableId Enchant(string id)
        {
            Require(content.Enchants.Any(e => e.Id.Value == id), $"Unknown inscription: {id}.");
            return StableId.Parse(id);
        }

        StableId Character(string id)
        {
            Require(Kits.Any(k => k.Id.Value == id), $"Unknown character: {id}.");
            return StableId.Parse(id);
        }

        Require(Items is not null && Skills is not null && Runes is not null && PouchItems is not null
            && PouchRunes is not null && ClearedCamps is not null, "A section is missing.");
        Require(Enum.IsDefined(Checkpoint), "Unknown checkpoint.");
        Require(Xp >= 0 && Encounter >= 0 && Wards is >= 0 and <= 999 && PouchWards is >= 0 and <= 999, "A count is out of range.");
        Require(PouchItems!.Count <= 999 && PouchRunes!.Count <= 999, "The pouch is too large.");
        Require(ClearedCamps!.Distinct().Count() == ClearedCamps!.Count
            && ClearedCamps.All(c => c >= 0 && c <= Wilderness.CampCount), "Bad camp list.");
        Character(Hero);
        RestoreStory();

        var loadout = new Loadout();
        // The bigger bag must be there before the items are put back.
        if (RestoreRealm().Storage)
            loadout.Inventory.Enlarge(World.Realm.StorageBonus);
        loadout.Journey.Earn(Xp);
        foreach (var (id, ranks) in Skills!)
        {
            var character = Character(id);
            Require(ranks is { Length: 2 }, "Bad skill list.");
            var spend = ranks ?? throw new InvalidDataException("Bad skill list.");
            foreach (var node in Enum.GetValues<SkillNode>())
            {
                Require(spend[(int)node] is >= 0 and <= Journey.MaxRank, "Skill rank out of range.");
                for (var i = 0; i < spend[(int)node]; i++)
                    Require(loadout.Journey.Spend(character, node), "More skill points spent than earned.");
            }
        }

        foreach (var (id, count) in Runes!)
        {
            Require(count is >= 0 and <= 999, "Rune count out of range.");
            for (var i = 0; i < count; i++)
                loadout.Materials.AddRune(Enchant(id));
        }

        for (var i = 0; i < Wards; i++)
            loadout.Materials.AddWard();

        // Worn items first, so that they never count against the bag while loading.
        foreach (var saved in Items!.OrderBy(i => i.Owner is null))
        {
            var item = loadout.Inventory.Add(Item(saved.Def));
            Require(item is not null, "The bag holds too much.");
            item!.Upgraded = saved.Upgraded;
            foreach (var mark in saved.Inscriptions ?? new())
                Require(loadout.Inventory.Inscribe(item!.Id, Enchant(mark)), "An inscription does not fit.");
            if (saved.Owner is null)
                continue;

            var owner = Character(saved.Owner);
            Require(Enum.TryParse<GearSlot>(saved.Slot, out var slot) && Enum.IsDefined(slot)
                && loadout.Inventory.At(owner, slot) is null
                && loadout.Inventory.Equip(item!.Id, owner, slot) == GearResult.Ok, "Bad equipment slot.");
        }

        var pouch = new Pouch();
        foreach (var id in PouchItems!)
            pouch.Add(new Reward(0, Item(id), null, false));
        foreach (var id in PouchRunes!)
            pouch.Add(new Reward(0, null, Enchant(id), false));
        for (var i = 0; i < PouchWards; i++)
            pouch.Add(new Reward(0, null, null, true));

        return (loadout, pouch);
    }

    public static string Write(SaveData save) => JsonSerializer.Serialize(save, new JsonSerializerOptions { WriteIndented = true });
}
