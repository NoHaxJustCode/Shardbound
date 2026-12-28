using Shardbound.Core.World;

namespace Shardbound.Core.Items;

public enum CraftResult { Ok, UnknownItem, AlreadyUpgraded, NoSmith, NotEnoughShards }

/// <summary>The one recipe: a smith reforges an item once, for shards. Numbers are provisional.</summary>
public static class Crafting
{
    public const int Cost = 15;
    public const float Health = 8f;
    public const float Damage = 2f;

    /// <summary>Changes the item and takes the shards together, or does neither.</summary>
    public static CraftResult Reforge(Inventory inventory, Realm realm, int itemId)
    {
        if (inventory.Find(itemId) is not { } item)
            return CraftResult.UnknownItem;
        if (!realm.Smith)
            return CraftResult.NoSmith;
        if (item.Upgraded)
            return CraftResult.AlreadyUpgraded;
        if (realm.Shards < Cost)
            return CraftResult.NotEnoughShards;

        realm.Spend(Cost);
        item.Upgraded = true;
        return CraftResult.Ok;
    }
}
