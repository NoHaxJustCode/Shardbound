using Shardbound.Core.Content;

namespace Shardbound.Core.Items;

public enum GearSlot { Weapon, Armor, AccessoryA, AccessoryB, Artifact }

public enum GearResult { Ok, UnknownItem, WrongSlot, BagFull, NotEquipped, Equipped }

/// <summary>One piece of gear that somebody owns.</summary>
public sealed class ItemInstance
{
    internal readonly List<StableId> Inscribed = new();

    internal ItemInstance(int id, ItemDef def)
    {
        Id = id;
        Def = def;
    }

    public int Id { get; }
    public ItemDef Def { get; }
    public IReadOnlyList<StableId> Inscriptions => Inscribed;

    /// <summary>Reforged once, at the guild.</summary>
    public bool Upgraded { get; internal set; }

    public float Health => Def.Health + (Upgraded && Def.Health > 0f ? Crafting.Health : 0f);
    public float Damage => Def.Damage + (Upgraded && Def.Damage > 0f ? Crafting.Damage : 0f);
}

/// <summary>
/// The party's gear. Each instance is in exactly one place: the bag or one slot of one character. A rejected
/// command changes nothing.
/// </summary>
public sealed class Inventory
{
    private readonly ContentRegistry _content;
    private readonly List<ItemInstance> _items = new();
    private readonly Dictionary<int, (StableId Character, GearSlot Slot)> _equipped = new();
    private int _nextId = 1;

    public Inventory(ContentRegistry content, int capacity = 20)
    {
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(capacity);
        _content = content;
        Capacity = capacity;
    }

    /// <summary>How many unequipped items fit.</summary>
    public int Capacity { get; private set; }

    public int BagCount => _items.Count - _equipped.Count;

    public IReadOnlyList<ItemInstance> Items => _items;

    internal void Enlarge(int slots) => Capacity += slots;

    public ItemInstance? Find(int id) => _items.Find(item => item.Id == id);

    public (StableId Character, GearSlot Slot)? Owner(int id) =>
        _equipped.TryGetValue(id, out var place) ? place : null;

    /// <summary>A new item into the bag, or null if the bag is full.</summary>
    public ItemInstance? Add(StableId def)
    {
        if (BagCount >= Capacity)
            return null;

        var item = new ItemInstance(_nextId++, _content.Item(def));
        _items.Add(item);
        return item;
    }

    public static bool Fits(ItemKind kind, GearSlot slot) => kind switch
    {
        ItemKind.Weapon => slot == GearSlot.Weapon,
        ItemKind.Armor => slot == GearSlot.Armor,
        ItemKind.Accessory => slot is GearSlot.AccessoryA or GearSlot.AccessoryB,
        ItemKind.Artifact => slot == GearSlot.Artifact,
        _ => false,
    };

    /// <summary>Puts an item in a slot. Whatever was there goes back to the bag.</summary>
    public GearResult Equip(int id, StableId character, GearSlot slot)
    {
        if (Find(id) is not { } item)
            return GearResult.UnknownItem;
        if (!Fits(item.Def.Kind, slot))
            return GearResult.WrongSlot;

        var previous = At(character, slot);
        // Taking an item off someone else while also displacing one needs a free space.
        if (previous is not null && previous.Id != id && _equipped.ContainsKey(id) && BagCount >= Capacity)
            return GearResult.BagFull;

        if (previous is not null)
            _equipped.Remove(previous.Id);
        _equipped[id] = (character, slot);
        return GearResult.Ok;
    }

    public GearResult Unequip(int id)
    {
        if (Find(id) is null)
            return GearResult.UnknownItem;
        if (!_equipped.ContainsKey(id))
            return GearResult.NotEquipped;
        if (BagCount >= Capacity)
            return GearResult.BagFull;

        _equipped.Remove(id);
        return GearResult.Ok;
    }

    /// <summary>
    /// TEMPORARY while D025 is open: a companion who leaves hands their gear back. All of it or nothing, so a
    /// full bag stops the departure and nothing is ever lost.
    /// </summary>
    public bool ReturnAll(StableId character)
    {
        var worn = EquippedBy(character).Select(item => item.Id).ToList();
        if (BagCount + worn.Count > Capacity)
            return false;

        foreach (var id in worn)
            _equipped.Remove(id);
        return true;
    }

    /// <summary>Puts a saved inscription back, within the item's room and without repeats.</summary>
    internal bool Inscribe(int id, StableId enchant)
    {
        if (Find(id) is not { } item || item.Inscriptions.Contains(enchant)
            || _content.Enchant(enchant).Cost > Inscribing.FreeCapacity(_content, item))
            return false;

        item.Inscribed.Add(enchant);
        return true;
    }

    /// <summary>Throws an unworn item away for good.</summary>
    public GearResult Discard(int id)
    {
        if (Find(id) is not { } item)
            return GearResult.UnknownItem;
        if (_equipped.ContainsKey(id))
            return GearResult.Equipped;

        _items.Remove(item);
        return GearResult.Ok;
    }

    /// <summary>Removes an item for good, even one that is worn.</summary>
    internal void Destroy(int id)
    {
        _equipped.Remove(id);
        _items.RemoveAll(item => item.Id == id);
    }

    public ItemInstance? At(StableId character, GearSlot slot) =>
        _items.Find(item => Owner(item.Id) == (character, slot));

    /// <summary>Which item is in each filled slot of a character.</summary>
    public IReadOnlyDictionary<GearSlot, StableId> WornBy(StableId character) => EquippedBy(character)
        .ToDictionary(item => Owner(item.Id)!.Value.Slot, item => item.Def.Id);

    public IEnumerable<ItemInstance> EquippedBy(StableId character) =>
        _items.Where(item => Owner(item.Id)?.Character == character);
}
