using Godot;

namespace Shardbound.Game;

/// <summary>
/// Loads the placeholder art and lays it over the plain shapes. Presentation only: nothing here touches collision,
/// navigation or rules, and a missing texture leaves the original shape showing.
/// Provenance is in assets/art/PROVENANCE.md.
/// </summary>
public static class Art
{
    /// <summary>Sprites are drawn at twice their size in the world, to stay sharp on larger windows.</summary>
    public const float Scale = 0.5f;

    public static Texture2D? Load(string name)
    {
        var path = $"res://assets/art/{name}.svg";
        return ResourceLoader.Exists(path) ? GD.Load<Texture2D>(path) : null;
    }

    /// <summary>Gives a fighter its sprite, in the place of its "Body" polygon so bars and flashes stay on top.</summary>
    public static Sprite2D Dress(Node2D fighter, string name)
    {
        var body = fighter.GetNode<Polygon2D>("Body");
        var sprite = fighter.GetNodeOrNull<Sprite2D>("Art");
        if (sprite is null)
        {
            sprite = new Sprite2D
            {
                Name = "Art",
                Scale = new Vector2(Scale, Scale),
                // Turned and bobbed every rendered frame, like the aim pointer.
                PhysicsInterpolationMode = Node.PhysicsInterpolationModeEnum.Off,
            };
            fighter.AddChild(sprite);
            fighter.MoveChild(sprite, body.GetIndex() + 1);
        }

        sprite.Texture = Load(name);
        body.Visible = sprite.Texture is null;
        return sprite;
    }

    /// <summary>Repeats a texture across a polygon. The polygon keeps its flat colour if there is none.</summary>
    public static void Tile(Polygon2D polygon, string name, Color tint, Vector2 offset = default)
    {
        if (Load(name) is not { } texture)
            return;

        polygon.Texture = texture;
        polygon.TextureRepeat = CanvasItem.TextureRepeatEnum.Enabled;
        polygon.TextureOffset = offset;
        polygon.Color = tint;
    }

    /// <summary>Covers an obstacle's flat shape with a picture stretched to exactly its collision size.</summary>
    public static void Cover(Node2D body, Polygon2D flat, string name, Vector2 size)
    {
        if (Load(name) is not { } texture)
            return;

        body.AddChild(new Sprite2D { Texture = texture, Scale = size / texture.GetSize() });
        flat.Visible = false;
    }
}
