using Godot;
using Shardbound.Core.World;

namespace Shardbound.Game;

/// <summary>Floor and obstacle art for each zone.</summary>
public partial class Boot
{
    private static readonly Vector2 WallTileOffset = new(20, 20);

    private void SetUpArt()
    {
        foreach (var name in new[] { "WallTop", "WallBottom", "WallLeft", "WallRight" })
            Art.Tile(_arena.GetNode<Polygon2D>($"{name}/Visual"), "wall", Colors.White, WallTileOffset);

        foreach (var (name, picture, size) in new[]
        {
            ("PillarA", "pillar", new Vector2(120, 120)),
            ("PillarB", "pillar", new Vector2(120, 120)),
            ("Ledge", "ledge", new Vector2(320, 40)),
        })
            Art.Cover(_arena.GetNode<Node2D>(name), _arena.GetNode<Polygon2D>($"{name}/Visual"), picture, size);

        DressFloor();
    }

    private void DressFloor()
    {
        var (name, tint) = _zone switch
        {
            Zone.Town => ("floor_town", Colors.White),
            Zone.Wilderness => ("floor_wild", Colors.White),
            // The boss room is the trial stone under a violet light.
            Zone.Boss => ("floor_stone", new Color(0.95f, 0.82f, 1f)),
            _ => ("floor_stone", Colors.White),
        };
        Art.Tile(GetNode<Polygon2D>("Floor"), name, tint);
    }

    private void DressRock(StaticBody2D body, Polygon2D flat, Vector2 size)
    {
        if (_zone == Zone.Wilderness)
        {
            Art.Cover(body, flat, "grove", size);
            return;
        }

        // Town buildings are seen from above: a tiled roof with a dark eave around it.
        Art.Tile(flat, "roof", Colors.White, size / 2);
        body.AddChild(new Line2D
        {
            Points = flat.Polygon,
            Closed = true,
            Width = 6f,
            DefaultColor = new Color(0.22f, 0.13f, 0.12f),
        });
    }
}
