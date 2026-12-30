using Shardbound.Core.Content;
using Shardbound.Core.Items;
using Shardbound.Core.Party;
using Shardbound.Core.Progression;
using Shardbound.Core.Saves;
using Shardbound.Core.World;

namespace Shardbound.Core.Tests;

public class PersistenceTests : IDisposable
{
    private readonly string _folder = Directory.CreateTempSubdirectory("shardbound").FullName;

    private string Path_ => Path.Combine(_folder, "save.json");

    public void Dispose() => Directory.Delete(_folder, recursive: true);

    private static StableId Id(string value) => StableId.Parse(value);

    private static Reward Drop => new(0, Id("item.weapon.worn_edge"), Id("enchant.deep_well"), true);

    private static SaveData Geared(int xp = 250)
    {
        var loadout = new Loadout();
        loadout.Take(new Reward(xp, Id("item.armor.patched_coat"), Id("enchant.deep_well"), true));
        loadout.Take(new Reward(0, Id("item.weapon.worn_edge"), Id("enchant.deep_well"), false));
        var coat = loadout.Inventory.Items[0];
        loadout.Inventory.Equip(coat.Id, Kit.Blade.Id, GearSlot.Armor);
        Inscribing.Apply(PrototypeContent.Registry, loadout.Inventory, loadout.Materials, coat.Id, Id("enchant.deep_well"), false, 0);
        loadout.Journey.Spend(Kit.Lancer.Id, SkillNode.Edge);
        var pouch = new Pouch();
        pouch.Add(Drop);

        var save = SaveData.Capture(loadout, pouch);
        save.Hero = Kit.Lancer.Id.Value;
        save.HasPartner = true;
        save.WorldSeed = 42;
        save.Checkpoint = Checkpoint.Outpost;
        return save;
    }

    [Fact]
    public void A_save_round_trips()
    {
        var original = Geared();
        var store = new SaveStore(Path_);
        store.Save(original);

        var loaded = store.Load();
        Assert.Equal(LoadStatus.Loaded, loaded.Status);
        var (loadout, pouch) = loaded.Save!.Restore();
        var again = SaveData.Capture(loadout, pouch);
        again.Hero = original.Hero;
        again.HasPartner = true;
        again.WorldSeed = 42;
        again.Checkpoint = Checkpoint.Outpost;
        Assert.Equal(SaveData.Write(original), SaveData.Write(again));
        Assert.Equal(3, pouch.Count);
    }

    [Fact]
    public void A_damaged_save_falls_back_and_is_kept()
    {
        var store = new SaveStore(Path_);
        store.Save(Geared(100));
        store.Save(Geared(200));
        File.WriteAllText(Path_, "{ half a fi");

        var recovered = store.Load();
        Assert.Equal(LoadStatus.RecoveredBackup, recovered.Status);
        Assert.Equal(100, recovered.Save!.Xp);

        store.Save(Geared(300));
        Assert.True(File.Exists(Path_ + ".damaged"));
        Assert.Equal(300, store.Load().Save!.Xp);
        File.Delete(Path_);
        // The damaged file never replaced the good backup.
        Assert.Equal(100, store.Load().Save!.Xp);
    }

    [Fact]
    public void An_interrupted_write_leaves_the_last_save()
    {
        var store = new SaveStore(Path_);
        store.Save(Geared(100));
        File.WriteAllText(Path_ + ".tmp", "{ half");
        Assert.Equal(100, store.Load().Save!.Xp);
    }

    [Fact]
    public void Newer_missing_and_impossible_saves_are_refused()
    {
        var store = new SaveStore(Path_);
        Assert.Equal(LoadStatus.None, store.Load().Status);
        store.Save(Geared());
        store.Save(Geared());

        File.WriteAllText(Path_, "{\"Schema\": 99}");
        Assert.Equal(LoadStatus.TooNew, store.Load().Status);
        File.Delete(Path_ + ".bak");

        foreach (var spoil in new Action<SaveData>[]
        {
            s => s.Hero = "character.nobody",
            s => s.Items.Add(new SavedItem("item.missing", new(), null, null)),
            s => s.Items.Add(new SavedItem("item.armor.patched_coat", new(), Kit.Blade.Id.Value, "Armor")),
            s => s.Skills[Kit.Lancer.Id.Value] = new[] { 3, 3 },
            s => s.Items[0].Inscriptions.Add("enchant.deep_well"),
            s => s.Runes["enchant.deep_well"] = -1,
            s => s.Items = null!,
        })
        {
            var save = Geared();
            spoil(save);
            File.WriteAllText(Path_, SaveData.Write(save));
            Assert.Equal(LoadStatus.Unreadable, store.Load().Status);
        }
    }

    [Fact]
    public void A_locked_save_is_not_treated_as_damaged()
    {
        if (!OperatingSystem.IsWindows())
            return; // Other systems do not enforce file locks.

        var store = new SaveStore(Path_);
        store.Save(Geared(100));
        using (new FileStream(Path_, FileMode.Open, FileAccess.Read, FileShare.None))
        {
            Assert.Equal(LoadStatus.Busy, store.Load().Status);
            Assert.Throws<IOException>(() => store.Save(Geared(200)));
        }

        Assert.Equal(100, store.Load().Save!.Xp);
    }

    [Fact]
    public void Banking_moves_loot_once_and_only_at_an_outpost()
    {
        var loadout = new Loadout();
        var pouch = new Pouch();
        pouch.Add(Drop);

        Assert.Equal(0, pouch.Bank(loadout, atOutpost: false));
        Assert.Empty(loadout.Inventory.Items);
        Assert.Equal(3, pouch.Bank(loadout, atOutpost: true));
        Assert.Equal(0, pouch.Bank(loadout, atOutpost: true));
        Assert.Single(loadout.Inventory.Items);
        Assert.Equal(1, loadout.Materials.Wards);
    }

    [Fact]
    public void A_full_bag_keeps_the_rest_in_the_pouch()
    {
        var loadout = new Loadout();
        var pouch = new Pouch();
        for (var i = 0; i < loadout.Inventory.Capacity + 2; i++)
            pouch.Add(new Reward(0, Id("item.weapon.worn_edge"), null, false));

        pouch.Bank(loadout, atOutpost: true);
        Assert.Equal(2, pouch.Items.Count);
        Assert.Equal(loadout.Inventory.Capacity, loadout.Inventory.Items.Count);
    }

    [Theory]
    [InlineData(0)]
    [InlineData(1)]
    [InlineData(3)]
    public void Death_loses_only_the_unbanked_and_only_once(int drops)
    {
        var loadout = new Loadout();
        loadout.Take(Drop);
        var pouch = new Pouch();
        for (var i = 0; i < drops; i++)
            pouch.Add(Drop);

        Assert.Equal(drops * 3, pouch.Lose());
        Assert.Equal(0, pouch.Lose());
        Assert.Single(loadout.Inventory.Items);
        Assert.Equal(1, loadout.Materials.Wards);
    }

    [Theory]
    [InlineData(1, 1f)]
    [InlineData(3, 1f)]
    [InlineData(4, 1.25f)]
    [InlineData(6, 1.25f)]
    [InlineData(7, 1.5f)]
    [InlineData(10, 1.5f)]
    public void Only_the_wilderness_scales(int level, float wild)
    {
        Assert.Equal(wild, Difficulty.Scale(Zone.Wilderness, level));
        Assert.Equal(1f, Difficulty.Scale(Zone.Story, level));
        Assert.Throws<ArgumentOutOfRangeException>(() => Difficulty.Scale(Zone.Story, 0));
    }

    [Fact]
    public void Every_seed_gives_the_same_reachable_wilderness()
    {
        foreach (var seed in Enumerable.Range(0, 3000).Select(i => (ulong)i).Append(ulong.MaxValue))
        {
            var one = Wilderness.Generate(seed);
            var two = Wilderness.Generate(seed);
            Assert.Empty(one.Problems());
            Assert.True(one.Satchel().Apart(Wilderness.Gate) is 3);
            Assert.DoesNotContain(one.Satchel(), one.Rocks);
            Assert.All(one.Camps.Append(one.Lair), camp => Assert.True(camp.Apart(one.Satchel()) >= 2));
            Assert.Equal(one.Camps, two.Camps);
            Assert.Equal(one.Lair, two.Lair);
            Assert.Equal(one.Rocks, two.Rocks);
            Assert.Equal(Wilderness.CampCount, one.Camps.Count);
        }
    }

    [Fact]
    public void A_walled_in_camp_is_reported()
    {
        var camp = new Cell(10, 4);
        var rocks = new Cell[] { new(9, 4), new(11, 4), new(10, 3), new(10, 5) };
        var layout = new Wilderness(new[] { camp }, new Cell(12, 7), rocks);
        Assert.Contains("Unreachable: 10,4.", layout.Problems());
    }
}
