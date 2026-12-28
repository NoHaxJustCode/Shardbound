using Godot;

namespace Shardbound.Game;

/// <summary>
/// The prototype art (see game/art/PROVENANCE.md). Drawing only: nothing here has a collider or changes a rule.
/// Every caller keeps its plain shape, which shows if a picture has not been imported.
/// </summary>
public static class Art
{
    public static Texture2D? Load(string name)
    {
        var path = $"res://art/{name}.svg";
        return ResourceLoader.Exists(path) ? GD.Load<Texture2D>(path) : null;
    }

    /// <summary>Adds a picture that covers <paramref name="size"/> game pixels, centred on the parent.</summary>
    public static Sprite2D? Add(Node2D parent, string name, Vector2 size)
    {
        if (Load(name) is not { } texture)
            return null;

        var sprite = new Sprite2D { TextureFilter = CanvasItem.TextureFilterEnum.LinearWithMipmaps };
        Show(sprite, texture, size);
        parent.AddChild(sprite);
        return sprite;
    }

    public static void Show(Sprite2D sprite, Texture2D texture, Vector2 size)
    {
        sprite.Texture = texture;
        sprite.Scale = size / texture.GetSize();
    }
}
