using Shardbound.Core.Items;
using Shardbound.Core.Saves;
using Shardbound.Core.World;

namespace Shardbound.Core.Tests;

public class RealmTests
{
    private const string A = "faction.placeholder.a";
    private const string B = "faction.placeholder.b";

    [Fact]
    public void Joining_happens_once_and_rank_follows_reputation()
    {
        var realm = new Realm(1);
        Assert.Equal(RealmResult.Unknown, realm.Join("faction.none"));
        Assert.Equal(0, realm.Rank(A));
        Assert.Equal(RealmResult.Ok, realm.Join(A));
        Assert.Equal(RealmResult.AlreadyMember, realm.Join(B));
        Assert.Equal(1, realm.Rank(A));

        Assert.Equal(RealmResult.Ok, realm.Accept(A));
        Assert.Equal(RealmResult.Busy, realm.Accept(B));
        realm.FightWon();
        Assert.Equal(2, realm.Rank(A));
        Assert.Equal(Realm.ContractReputation, realm.Reputation[A]);
        Assert.Equal(-Realm.RivalPenalty, realm.Reputation[B]);
        Assert.Equal(RealmResult.AlreadyDone, realm.Accept(A));
    }

    [Fact]
    public void A_skirmish_is_decided_once_a_day_the_same_way_every_time()
    {
        var one = new Realm(5);
        var two = new Realm(5);
        foreach (var realm in new[] { one, two })
        {
            Assert.Equal(RealmResult.Ok, realm.Back(B));
            Assert.Equal(RealmResult.Busy, realm.Back(A));
            Assert.Single(realm.FightWon());
        }

        Assert.Equal(B, one.Holder);
        Assert.Equal(one.Strength, two.Strength);
        Assert.Equal(RealmResult.AlreadyDone, one.Back(B));
        one.Pass(Realm.MinutesPerDay);
        Assert.Equal(RealmResult.Ok, one.Back(A));
    }

    [Fact]
    public void Unjoined_days_are_decided_and_strength_stays_in_bounds()
    {
        var realm = new Realm(3);
        realm.Pass(Realm.MinutesPerDay * 60);
        Assert.NotNull(realm.Holder);
        Assert.Equal(59, realm.DecidedDay);
        Assert.All(realm.Strength.Values, v => Assert.InRange(v, 95, 105));
    }

    [Fact]
    public void A_pledge_can_still_turn_the_crossing_after_a_long_absence()
    {
        for (ulong seed = 0; seed < 200; seed++)
        {
            var realm = new Realm(seed);
            realm.Pass(Realm.MinutesPerDay * 30);
            var underdog = realm.Holder == A ? B : A;
            realm.Back(underdog);
            realm.FightWon();
            Assert.Equal(underdog, realm.Holder);
        }
    }

    [Theory]
    [InlineData(1f / 30)]
    [InlineData(1f / 60)]
    [InlineData(1f / 144)]
    public void The_clock_and_weather_do_not_depend_on_frame_rate(float step)
    {
        var realm = new Realm(9);
        for (var t = 0f; t < 90f - step / 2; t += step)
            realm.Advance(step);

        Assert.InRange(realm.Minutes, 8 * 60 + 359, 8 * 60 + 361);
        var fresh = new Realm(9);
        fresh.Pass(realm.Minutes - fresh.Minutes);
        Assert.Equal(fresh.Weather, realm.Weather);
    }

    [Theory]
    [InlineData(5, true, false)]
    [InlineData(6, false, false)]
    [InlineData(8, false, true)]
    [InlineData(17, false, true)]
    [InlineData(18, false, false)]
    [InlineData(20, true, false)]
    public void Day_night_and_the_courier_follow_the_hour(int hour, bool night, bool square)
    {
        var realm = new Realm(1);
        realm.Pass((hour - 8 + 24) % 24 * 60);
        Assert.Equal(night, realm.IsNight);
        Assert.Equal(square, realm.CourierInSquare);
    }

    [Fact]
    public void Rain_supplies_are_claimed_once_on_a_rainy_day()
    {
        var realm = new Realm(4);
        while (realm.Weather != Weather.Rain)
        {
            Assert.Equal(RealmResult.Busy, realm.ClaimRainSupplies());
            realm.Pass(360);
        }

        Assert.Equal(RealmResult.Ok, realm.ClaimRainSupplies());
        Assert.Equal(RealmResult.AlreadyDone, realm.ClaimRainSupplies());
        Assert.Equal(Realm.ShardsPerWin, realm.Shards);

        void NextRain()
        {
            var day = realm.Day;
            while (realm.Day == day || realm.Weather != Weather.Rain)
                realm.Pass(60);
        }

        // Resting until it rains again is not enough; a won fight is.
        NextRain();
        Assert.Equal(RealmResult.AlreadyDone, realm.ClaimRainSupplies());
        realm.FightWon();
        Assert.Equal(RealmResult.Ok, realm.ClaimRainSupplies());
    }

    private static Realm Ranked()
    {
        var realm = new Realm(1);
        realm.Join(A);
        realm.Accept(A);
        realm.FightWon();
        return realm;
    }

    [Fact]
    public void Guild_costs_are_paid_once_and_only_when_allowed()
    {
        var bag = new Inventory(Content.PrototypeContent.Registry);
        Assert.Equal(RealmResult.RankTooLow, new Realm(1).HireSmith());

        var realm = Ranked();
        Assert.Equal(RealmResult.RankTooLow, realm.BuildStorage(bag));
        Assert.Equal(RealmResult.Ok, realm.HireSmith());
        Assert.Equal(RealmResult.AlreadyDone, realm.HireSmith());
        Assert.Equal(5, realm.Shards);
        Assert.Equal(RealmResult.NotEnoughShards, realm.BuildStorage(bag));
        for (var i = 0; i < 3; i++)
            realm.FightWon();
        Assert.Equal(RealmResult.Ok, realm.BuildStorage(bag));
        Assert.Equal(RealmResult.AlreadyDone, realm.BuildStorage(bag));
        Assert.Equal(30, bag.Capacity);
        Assert.Equal(0, realm.Shards);
    }

    [Fact]
    public void The_world_survives_a_save_and_a_full_bigger_bag_loads()
    {
        var realm = Ranked();
        realm.HireSmith();
        for (var i = 0; i < 3; i++)
            realm.FightWon();
        var loadout = new Loadout();
        realm.BuildStorage(loadout.Inventory);
        for (var i = 0; i < 30; i++)
            Assert.NotNull(loadout.Inventory.Add(StableId.Parse("item.weapon.worn_edge")));

        var save = SaveData.Capture(loadout, new Pouch());
        save.Hero = Party.Kit.Lancer.Id.Value;
        save.WorldSeed = 1;
        save.CaptureRealm(realm);

        var (back, _) = save.Restore();
        Assert.Equal(30, back.Inventory.Items.Count);
        var restored = save.RestoreRealm();
        Assert.Equal(realm.Rank(A), restored.Rank(A));
        Assert.Equal(realm.Minutes, restored.Minutes);
        Assert.True(restored.Storage);

        save.Realm = save.Realm! with { Member = "faction.none" };
        Assert.Throws<InvalidDataException>(() => save.Restore());
    }
}
