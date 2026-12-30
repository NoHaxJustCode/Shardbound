namespace Shardbound.Core.Party;

public enum PartyResult
{
    Ok,
    UnknownCharacter,
    CannotRecruitSelf,
    PartnerSlotFull,
    NoPartner,
    SwapOnCooldown,
}

/// <summary>
/// Who the player is, who travels with them and who is being controlled. The protagonist never changes, and
/// there is at most one partner. A rejected command changes nothing.
/// </summary>
public sealed class PartyState
{
    public const float SwapCooldown = 1f;

    private const float Tolerance = 0.0001f;

    private readonly IReadOnlySet<StableId> _roster;

    public PartyState(StableId protagonist, IReadOnlySet<StableId> roster)
    {
        if (!roster.Contains(protagonist))
            throw new ArgumentException($"Unknown protagonist: {protagonist}.", nameof(protagonist));

        Protagonist = Controlled = protagonist;
        _roster = roster;
    }

    public StableId Protagonist { get; }
    public StableId? Partner { get; private set; }
    public StableId Controlled { get; private set; }
    public float SwapRemaining { get; private set; }

    public PartyResult Recruit(StableId character)
    {
        if (!_roster.Contains(character))
            return PartyResult.UnknownCharacter;
        if (character == Protagonist)
            return PartyResult.CannotRecruitSelf;
        if (Partner is not null)
            return PartyResult.PartnerSlotFull;

        Partner = character;
        return PartyResult.Ok;
    }

    /// <summary>The partner leaves, and control returns to the protagonist in the same step.</summary>
    public PartyResult Depart()
    {
        if (Partner is null)
            return PartyResult.NoPartner;

        Partner = null;
        Controlled = Protagonist;
        SwapRemaining = 0f;
        return PartyResult.Ok;
    }

    /// <summary>Changes who is controlled. A forced swap, used when a fighter falls, skips the cooldown.</summary>
    public PartyResult Swap(bool forced = false)
    {
        if (Partner is not { } partner)
            return PartyResult.NoPartner;
        if (!forced && SwapRemaining > Tolerance)
            return PartyResult.SwapOnCooldown;

        Controlled = Controlled == Protagonist ? partner : Protagonist;
        SwapRemaining = SwapCooldown;
        return PartyResult.Ok;
    }

    public void Advance(float seconds) => SwapRemaining = MathF.Max(0f, SwapRemaining - seconds);
}
