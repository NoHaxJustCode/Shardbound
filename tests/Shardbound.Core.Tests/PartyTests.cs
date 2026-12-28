using Shardbound.Core.Combat;
using Shardbound.Core.Party;

namespace Shardbound.Core.Tests;

public class PartyTests
{
    private static readonly StableId Lancer = Kit.Lancer.Id;
    private static readonly StableId Blade = Kit.Blade.Id;
    private static readonly StableId Third = StableId.Parse("character.prototype.third");
    private static readonly HashSet<StableId> Roster = [Lancer, Blade, Third];

    private static PartyState Duo()
    {
        var party = new PartyState(Lancer, Roster);
        Assert.Equal(PartyResult.Ok, party.Recruit(Blade));
        return party;
    }

    [Fact]
    public void Refuses_self_strangers_and_a_third_member()
    {
        var party = new PartyState(Lancer, Roster);
        Assert.Equal(PartyResult.CannotRecruitSelf, party.Recruit(Lancer));
        Assert.Equal(PartyResult.UnknownCharacter, party.Recruit(StableId.Parse("character.nobody")));
        Assert.Null(party.Partner);

        Assert.Equal(PartyResult.Ok, party.Recruit(Blade));
        Assert.Equal(PartyResult.PartnerSlotFull, party.Recruit(Third));
        Assert.Equal(Blade, party.Partner);
    }

    [Fact]
    public void Solo_cannot_swap_or_lose_a_partner()
    {
        var party = new PartyState(Lancer, Roster);
        Assert.Equal(PartyResult.NoPartner, party.Swap());
        Assert.Equal(PartyResult.NoPartner, party.Swap(forced: true));
        Assert.Equal(PartyResult.NoPartner, party.Depart());
        Assert.Equal(Lancer, party.Controlled);
    }

    [Fact]
    public void Swap_changes_control_not_identity_and_has_a_cooldown()
    {
        var party = Duo();
        Assert.Equal(PartyResult.Ok, party.Swap());
        Assert.Equal(Blade, party.Controlled);
        Assert.Equal(Lancer, party.Protagonist);
        Assert.Equal(PartyResult.SwapOnCooldown, party.Swap());
        Assert.Equal(Blade, party.Controlled);

        for (var i = 0; i < 60; i++)
            party.Advance(1f / 60f);
        Assert.Equal(PartyResult.Ok, party.Swap());
        Assert.Equal(Lancer, party.Controlled);
        Assert.Equal(PartyResult.Ok, party.Swap(forced: true));
    }

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public void Departure_returns_control_to_the_protagonist(bool controllingPartner)
    {
        var party = Duo();
        if (controllingPartner)
            party.Swap();

        Assert.Equal(PartyResult.Ok, party.Depart());
        Assert.Null(party.Partner);
        Assert.Equal(Lancer, party.Controlled);
        Assert.Equal(0f, party.SwapRemaining);
    }

    [Fact]
    public void Unknown_protagonist_is_rejected() =>
        Assert.Throws<ArgumentException>(() => new PartyState(StableId.Parse("character.nobody"), Roster));
}
