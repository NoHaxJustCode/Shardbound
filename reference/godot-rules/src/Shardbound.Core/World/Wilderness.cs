using Shardbound.Core.Items;

namespace Shardbound.Core.World;

public readonly record struct Cell(int Column, int Row)
{
    public int Apart(Cell other) => Math.Max(Math.Abs(Column - other.Column), Math.Abs(Row - other.Row));
}

/// <summary>
/// The wilderness as data. The gate and outpost are authored; camps, the lair and rocks come from the seed.
/// Changing anything about generation must raise <see cref="Version"/>.
/// </summary>
public sealed record Wilderness(IReadOnlyList<Cell> Camps, Cell Lair, IReadOnlyList<Cell> Rocks)
{
    public const int Version = 1;
    public const int Columns = 16;
    public const int Rows = 10;
    public const int CampCount = 3;
    private const int RockCount = 14;

    /// <summary>
    /// Who stands with the guardian of a camp, or of the lair, which comes after the last camp. The first camp
    /// has nobody, so the wild starts gently, and each later one shows something new. Provisional.
    /// </summary>
    public static IReadOnlyList<EnemyKind> Pack(int camp) => camp switch
    {
        0 => Array.Empty<EnemyKind>(),
        1 => new[] { EnemyKind.Shardling, EnemyKind.Shardling },
        2 => new[] { EnemyKind.Shardling, EnemyKind.Spitter, EnemyKind.Burster },
        _ => new[] { EnemyKind.Shardling, EnemyKind.Mender },
    };

    public static readonly Cell Gate = new(1, 5);
    public static readonly Cell Outpost = new(3, 5);

    public static Wilderness Generate(ulong seed)
    {
        var random = new SeededRandom(seed);
        Cell Any() => new(1 + (int)(random.NextDouble() * (Columns - 2)), 1 + (int)(random.NextDouble() * (Rows - 2)));

        for (var attempt = 0; attempt < 500; attempt++)
        {
            var places = new List<Cell>();
            for (var tries = 0; places.Count <= CampCount && tries < 200; tries++)
            {
                var cell = Any();
                // Far enough that arriving does not start a fight, and that camps do not share one.
                if (cell.Apart(Gate) >= 5 && cell.Apart(Outpost) >= 4 && places.All(p => p.Apart(cell) >= 4))
                    places.Add(cell);
            }

            var rocks = new List<Cell>();
            for (var tries = 0; rocks.Count < RockCount && tries < 200; tries++)
            {
                var cell = Any();
                if (!rocks.Contains(cell) && places.Append(Gate).Append(Outpost).All(p => p.Apart(cell) >= 2))
                    rocks.Add(cell);
            }

            if (places.Count <= CampCount)
                continue;

            var layout = new Wilderness(places.Take(CampCount).ToList(), places[CampCount], rocks);
            if (layout.Problems().Count == 0)
                return layout;
        }

        throw new InvalidOperationException($"No valid wilderness for seed {seed}.");
    }

    /// <summary>Overlaps and places that cannot be walked to from the gate.</summary>
    public IReadOnlyList<string> Problems()
    {
        var problems = new List<string>();
        var places = Camps.Append(Lair).Append(Gate).Append(Outpost).ToList();
        if (places.Distinct().Count() != places.Count)
            problems.Add("Two places share a cell.");

        var seen = Reachable();
        problems.AddRange(places.Where(p => !seen.Contains(p)).Select(p => $"Unreachable: {p.Column},{p.Row}."));
        return problems;
    }

    /// <summary>
    /// Where the visitor's satchel hangs: three cells from the gate, so that it is off to one side on arrival, and
    /// nearer than any camp can be.
    /// </summary>
    public Cell Satchel()
    {
        var open = Reachable();
        return new Cell[] { new(2, 2), new(1, 2), new(3, 2), new(2, 8), new(1, 8), new(3, 8), new(4, 3), new(4, 7) }
            .Where(open.Contains).DefaultIfEmpty(new Cell(Gate.Column, Gate.Row + 1)).First();
    }

    /// <summary>Every cell that can be walked to from the gate.</summary>
    private HashSet<Cell> Reachable()
    {
        var blocked = Rocks.ToHashSet();
        var seen = new HashSet<Cell> { Gate };
        var queue = new Queue<Cell>(seen);
        while (queue.TryDequeue(out var cell))
        {
            foreach (var (dc, dr) in new[] { (1, 0), (-1, 0), (0, 1), (0, -1) })
            {
                var next = new Cell(cell.Column + dc, cell.Row + dr);
                if (next.Column >= 0 && next.Column < Columns && next.Row >= 0 && next.Row < Rows
                    && !blocked.Contains(next) && seen.Add(next))
                    queue.Enqueue(next);
            }
        }

        return seen;
    }
}
