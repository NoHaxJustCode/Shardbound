namespace Shardbound.Core.Content;

/// <summary>
/// The one source of item, inscription and loot definitions. Building it checks everything at once, so a bad
/// entry is reported by name and never reaches the game.
/// </summary>
public sealed class ContentRegistry
{
    private readonly Dictionary<StableId, ItemDef> _items;
    private readonly Dictionary<StableId, EnchantDef> _enchants;
    private readonly Dictionary<StableId, LootTable> _tables;

    private ContentRegistry(IEnumerable<ItemDef> items, IEnumerable<EnchantDef> enchants, IEnumerable<LootTable> tables)
    {
        _items = items.ToDictionary(item => item.Id);
        _enchants = enchants.ToDictionary(enchant => enchant.Id);
        _tables = tables.ToDictionary(table => table.Id);
    }

    public IReadOnlyCollection<ItemDef> Items => _items.Values;
    public IReadOnlyCollection<EnchantDef> Enchants => _enchants.Values;

    public ItemDef Item(StableId id) => _items[id];
    public EnchantDef Enchant(StableId id) => _enchants[id];
    public LootTable Table(StableId id) => _tables[id];

    public static IReadOnlyList<string> Validate(
        IReadOnlyList<ItemDef> items, IReadOnlyList<EnchantDef> enchants, IReadOnlyList<LootTable> tables)
    {
        var errors = new List<string>();
        var seen = new HashSet<StableId>();
        foreach (var id in items.Select(i => i.Id).Concat(enchants.Select(e => e.Id)).Concat(tables.Select(t => t.Id)))
        {
            if (id.Value is null)
                errors.Add("A definition has no ID.");
            else if (!seen.Add(id))
                errors.Add($"Duplicate ID: {id}.");
        }

        foreach (var item in items)
        {
            if (string.IsNullOrWhiteSpace(item.Name))
                errors.Add($"{item.Id}: name is empty.");
            if (item.Capacity < 0 || item.Health < 0f || item.Damage < 0f)
                errors.Add($"{item.Id}: capacity and bonuses cannot be negative.");
        }

        foreach (var enchant in enchants)
        {
            if (string.IsNullOrWhiteSpace(enchant.Name))
                errors.Add($"{enchant.Id}: name is empty.");
            if (enchant.Cost < 1 || enchant.Every < 1 || enchant.Value <= 0f)
                errors.Add($"{enchant.Id}: cost, frequency and value must be positive.");
            if (!(enchant.Chance > 0f && enchant.Chance <= 1f))
                errors.Add($"{enchant.Id}: chance must be above 0 and at most 1.");
            if (!(enchant.Risk >= 0 && enchant.Risk <= 1))
                errors.Add($"{enchant.Id}: risk must be from 0 to 1.");
        }

        var rewards = items.Select(i => i.Id).Concat(enchants.Select(e => e.Id)).ToHashSet();
        foreach (var table in tables)
        {
            if (table.Entries.Count == 0)
                errors.Add($"{table.Id}: table is empty.");
            foreach (var entry in table.Entries)
            {
                if (entry.Weight <= 0)
                    errors.Add($"{table.Id}: weight for {entry.Id} must be positive.");
                if (!rewards.Contains(entry.Id))
                    errors.Add($"{table.Id}: unknown reference {entry.Id}.");
            }
        }

        return errors;
    }

    public static ContentRegistry Build(
        IReadOnlyList<ItemDef> items, IReadOnlyList<EnchantDef> enchants, IReadOnlyList<LootTable> tables)
    {
        var errors = Validate(items, enchants, tables);
        if (errors.Count > 0)
            throw new ArgumentException("Invalid content:\n" + string.Join('\n', errors));

        return new ContentRegistry(items, enchants, tables);
    }
}
