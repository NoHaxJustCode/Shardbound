using System.Collections.Generic;
using Godot;

namespace Shardbound.Game;

/// <summary>
/// The prototype art (see game/art/PROVENANCE.md). Drawing only: nothing here has a collider or changes a rule.
/// Every caller keeps its plain shape, which shows if a picture is missing or has not been imported.
/// </summary>
public static class Art
{
    public static Texture2D? Load(string name)
    {
        foreach (var kind in new[] { "webp", "svg" })
        {
            var path = $"res://art/{name}.{kind}";
            if (ResourceLoader.Exists(path) && GD.Load<Texture2D>(path) is { } texture)
                return texture;
        }

        return null;
    }

    /// <summary>Above every fighter and obstacle, for what a player must always see; warning words go higher still.</summary>
    public const int Overlay = 3500;

    /// <summary>Draws a node over the tall pictures, whatever its parent's depth.</summary>
    public static void Raise(CanvasItem item) => (item.ZAsRelative, item.ZIndex) = (false, Overlay);

    /// <summary>Adds a picture that covers <paramref name="size"/> game pixels, centred on the parent plus an offset.</summary>
    public static Sprite2D? Add(Node2D parent, string name, Vector2 size, Vector2 offset = default)
    {
        if (Load(name) is not { } texture)
            return null;

        var sprite = new Sprite2D
        {
            Texture = texture,
            Scale = size / texture.GetSize(),
            Position = offset,
            TextureFilter = CanvasItem.TextureFilterEnum.LinearWithMipmaps,
        };
        parent.AddChild(sprite);
        return sprite;
    }
}

/// <summary>
/// A fighter's sheet of sixteen pictures: four of rest, eight of running and four of striking.
/// It only shows what the fighter is already doing.
/// </summary>
public partial class Figure : Sprite2D
{
    /// <summary>Game pixels per cell, and where the feet stand in it measured from the middle.</summary>
    private static readonly Dictionary<string, (Vector2 Cell, Vector2 Feet, bool FacesLeft)> Sheets = new()
    {
        ["lancer"] = (new Vector2(252, 156), new Vector2(-18, 48), false),
        ["blade"] = (new Vector2(252, 156), new Vector2(-18, 48), false),
        ["sentinel"] = (new Vector2(420, 344), new Vector2(58, 82), true),
    };

    // The feet stand where the rules say the fighter is, so warnings can be judged by eye.
    private const float FeetBelow = 8f;
    private const float StrikeSeconds = 0.32f;

    private Vector2 _feet;
    private bool _facesLeft;
    private float _size = 1f;
    private float _clock;
    private float _strike;

    public Figure()
    {
        Hframes = 4;
        Vframes = 4;
        TextureFilter = TextureFilterEnum.LinearWithMipmaps;
        Visible = false;
    }

    /// <summary>False if there is no picture; the caller then shows its plain shape.</summary>
    public bool Wear(string name, float size = 1f)
    {
        Visible = false;
        if (Art.Load(name) is not { } texture)
            return false;

        var (cell, feet, facesLeft) = Sheets[name];
        Texture = texture;
        Scale = cell * 4 / texture.GetSize() * size;
        (_feet, _facesLeft, _size, _strike) = (feet, facesLeft, size, 0f);
        Frame = 0;
        Stand();
        return Visible = true;
    }

    /// <summary>True for a point on the drawn figure itself, not on the empty space around it.</summary>
    public bool Covers(Vector2 point) => Visible && IsPixelOpaque(ToLocal(point));

    public void Face(float direction)
    {
        if (Mathf.Abs(direction) <= 4f)
            return;

        // A blow keeps the side it was aimed at until it is over.
        if (_strike > 0f)
            return;

        FlipH = direction < 0f != _facesLeft;
        Stand();
    }

    /// <param name="direction">Which side the blow goes to; zero keeps the side already faced.</param>
    public void Strike(float direction = 0f)
    {
        _strike = 0f;
        Face(direction);
        _strike = StrikeSeconds;
    }

    /// <param name="pace">Steps per second while moving.</param>
    /// <param name="windup">How far a slow blow is drawn back, or zero.</param>
    public void Step(float delta, bool moving, float pace = 1.8f, float windup = 0f)
    {
        _clock += delta;
        _strike = Mathf.Max(0f, _strike - delta);
        if (windup > 0f)
            Frame = windup < 0.3f ? 12 : 13;
        else if (_strike > 0f)
            Frame = _facesLeft ? (_strike > StrikeSeconds / 2 ? 14 : 15) : 12 + (int)((1f - _strike / StrikeSeconds) * 3.99f);
        else if (moving)
            Frame = 4 + (int)(_clock * pace * 8f) % 8;
        else
            Frame = (int)(_clock * 4f) % 4;
    }

    private void Stand() =>
        Position = new Vector2(FlipH ? _feet.X : -_feet.X, -_feet.Y) * _size + new Vector2(0f, FeetBelow);
}
