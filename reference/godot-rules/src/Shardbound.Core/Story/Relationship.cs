namespace Shardbound.Core.Story;

public enum Stance { Ally, Rival, Hostile }

/// <summary>
/// How one companion feels about the protagonist. Affection alone never decides anything: parting depends on
/// trust and resentment. All thresholds are provisional.
/// </summary>
public sealed class Relationship
{
    private const int Limit = 100;

    public int Trust { get; set; }
    public int Affection { get; set; }
    public int Respect { get; set; }
    public int Resentment { get; set; }
    public bool Committed { get; set; }

    /// <summary>Set while this companion has left. Null while travelling or never met.</summary>
    public Stance? Former { get; set; }

    /// <summary>How far a companion who left has got with their own search.</summary>
    public int OwnProgress { get; set; }

    private static int Clamp(int value) => Math.Clamp(value, -Limit, Limit);

    public void Adjust(int trust = 0, int affection = 0, int respect = 0, int resentment = 0)
    {
        Trust = Clamp(Trust + trust);
        Affection = Clamp(Affection + affection);
        Respect = Clamp(Respect + respect);
        Resentment = Math.Clamp(Resentment + resentment, 0, Limit);
    }

    public bool CanCommit => !Committed && Former is null && Trust >= 10;

    public Stance PartingStance => Resentment >= 30 ? Stance.Hostile : Trust >= 10 ? Stance.Ally : Stance.Rival;

    public bool CanReunite => Former is { } stance && stance != Stance.Hostile && Trust >= 0;
}
