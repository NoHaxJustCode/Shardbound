namespace Shardbound.Core.Progression;

public enum SkillNode { Vigor, Edge }

/// <summary>
/// One level for the whole party, and each character's own skill points. A character gets one point per level,
/// so a partner who joins late has as many to spend as anyone. Curve and nodes are provisional.
/// </summary>
public sealed class Journey
{
    public const int XpPerLevel = 100;
    public const int MaxLevel = 10;
    public const int MaxRank = 3;
    public const float VigorHealth = 10f;
    public const float EdgeDamage = 2f;

    private readonly Dictionary<(StableId, SkillNode), int> _ranks = new();

    public int Xp { get; private set; }
    public int Level => 1 + Xp / XpPerLevel;

    public void Earn(int xp)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(xp);
        Xp = (int)Math.Min((long)Xp + xp, (MaxLevel - 1) * XpPerLevel);
    }

    public int Rank(StableId character, SkillNode node) => _ranks.GetValueOrDefault((character, node));

    public int PointsLeft(StableId character) =>
        Level - 1 - Enum.GetValues<SkillNode>().Sum(node => Rank(character, node));

    public bool Spend(StableId character, SkillNode node)
    {
        if (!Enum.IsDefined(node) || PointsLeft(character) <= 0 || Rank(character, node) >= MaxRank)
            return false;

        _ranks[(character, node)] = Rank(character, node) + 1;
        return true;
    }

    /// <summary>Gives a character all of their points back.</summary>
    public void Refund(StableId character)
    {
        foreach (var node in Enum.GetValues<SkillNode>())
            _ranks.Remove((character, node));
    }
}
