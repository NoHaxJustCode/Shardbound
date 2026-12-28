using Godot;
using Shardbound.Core.World;

namespace Shardbound.Game;

/// <summary>Floor, walls and pillars. The colliders and the walkable area are untouched.</summary>
public partial class Boot
{
    private Sprite2D? _floorArt;
    private Sprite2D? _surround;

    private void SetUpArt()
    {
        var floor = GetNode<Node2D>("Floor");
        _surround = Art.Add(floor, "surround", new Vector2(2400, 1680));
        _floorArt = Art.Add(floor, "floor", new Vector2(1920, 1200));
        foreach (var (body, picture, size) in new[]
                 {
                     ("WallTop", "wall_long", new Vector2(1920, 40)), ("WallBottom", "wall_long", new Vector2(1920, 40)),
                     ("WallLeft", "wall_side", new Vector2(40, 1200)), ("WallRight", "wall_side", new Vector2(40, 1200)),
                     ("PillarA", "pillar", new Vector2(120, 120)), ("PillarB", "pillar", new Vector2(120, 120)),
                     ("Ledge", "ledge", new Vector2(320, 40)),
                 })
        {
            Cover(_arena.GetNode<Node2D>(body), _arena.GetNode<Polygon2D>(body + "/Visual"), picture, size);
        }
    }

    private static void Cover(Node2D body, Polygon2D plain, string picture, Vector2 size)
    {
        if (Art.Add(body, picture, size) is not null)
            plain.Visible = false;
    }

    /// <summary>One floor for every place, tinted so that a change of zone is felt.</summary>
    private void TintFloor()
    {
        if (_floorArt is not null)
            _floorArt.SelfModulate = _zone switch
            {
                Zone.Town => new Color(1.18f, 1.06f, 0.92f),
                Zone.Wilderness => new Color(0.9f, 1.12f, 0.9f),
                Zone.Boss => new Color(1.08f, 0.88f, 1.1f),
                _ => Colors.White,
            };
        // The trial ground's ruins; elsewhere the same growth, tinted with the floor.
        if (_surround is not null && _floorArt is not null)
            _surround.SelfModulate = _floorArt.SelfModulate;
    }
}
