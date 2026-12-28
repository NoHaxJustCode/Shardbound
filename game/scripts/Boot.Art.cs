using Godot;
using Shardbound.Core.World;

namespace Shardbound.Game;

/// <summary>Floor, ruins and obstacles. The colliders and the walkable area are untouched.</summary>
public partial class Boot
{
    private Sprite2D? _floorArt;
    private Sprite2D? _ruinsArt;

    private void SetUpArt()
    {
        var floor = GetNode<Node2D>("Floor");
        _floorArt = Art.Add(floor, "floor", new Vector2(1920, 1200));
        // One picture for the four outer walls and the ruins beyond them; its middle is clear.
        _ruinsArt = Art.Add(floor, "ruins", new Vector2(3160, 1860));
        foreach (var wall in new[] { "WallTop", "WallBottom", "WallLeft", "WallRight" })
            _arena.GetNode<Polygon2D>(wall + "/Visual").Visible = _ruinsArt is null;
        foreach (var (body, picture) in new[] { ("PillarA", "pillar"), ("PillarB", "pillar"), ("Ledge", "ledge") })
            Cover(_arena.GetNode<Node2D>(body), _arena.GetNode<Polygon2D>(body + "/Visual"), picture);
    }

    /// <summary>Hides a plain obstacle behind its picture, which may stand taller than the footprint.</summary>
    private static void Cover(Node2D body, Polygon2D plain, string picture)
    {
        var (size, offset) = picture switch
        {
            "ledge" => (new Vector2(440, 140), new Vector2(0, -20)),
            "house" => (new Vector2(480, 320), new Vector2(0, -50)),
            "hall" => (new Vector2(620, 270), new Vector2(0, -45)),
            _ => (new Vector2(220, 250), new Vector2(0, -35)),
        };
        if (Art.Add(body, picture, size, offset) is not { } sprite)
            return;

        // Fighters further up the screen pass behind it.
        sprite.ZIndex = (int)body.Position.Y;
        plain.Visible = false;
    }

    /// <summary>One floor for every place, tinted so that a change of zone is felt.</summary>
    private void TintFloor()
    {
        var tint = _zone switch
        {
            Zone.Town => new Color(1.28f, 1.18f, 1.06f),
            Zone.Wilderness => new Color(1.02f, 1.18f, 1.02f),
            Zone.Boss => new Color(0.98f, 0.9f, 1.08f),
            Zone.Place => PlaceFloor(),
            _ => new Color(1.2f, 1.17f, 1.1f),
        };
        foreach (var sprite in new[] { _floorArt, _ruinsArt })
        {
            if (sprite is not null)
                sprite.SelfModulate = tint;
        }

        _glow.QueueRedraw();
    }
}
