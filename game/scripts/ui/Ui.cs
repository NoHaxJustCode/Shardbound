using System.Collections.Generic;
using Godot;
using Shardbound.Core.Content;

namespace Shardbound.Game;

/// <summary>The interface's colours, fonts and frames, shared by the HUD and every screen.</summary>
public static class Ui
{
    // Clear glass, white text and light blue for what is active. Every screen takes its colours from here.
    public static readonly Color Slate = new("1b2440");
    public static readonly Color Deep = new("0c1120");
    public static readonly Color Raised = new("ffffff1f");
    // How much of its own colour a pane has, over what shows through it.
    public static readonly Color Clear = new(Slate, 0.24f);
    // Pressed into the glass: key caps, icons and empty boxes.
    public static readonly Color Well = new("060a1866");
    public static readonly Color Ivory = new("ffffff");
    public static readonly Color Muted = new("e0e5f4");
    public static readonly Color Jade = new("7fe3ff");
    public static readonly Color Brass = new("ffffff");
    public static readonly Color Leaf = new("6cf09a");
    public static readonly Color Sky = new("6db8ff");
    public static readonly Color Crimson = new("ff4d67");
    public static readonly Color Amber = new("ffc873");
    public static readonly Color Glow = new("4fc3ff66");

    private static Font? _title;
    private static Font? _body;
    private static Font? _bold;

    public static Font Title => _title ??= Load("Alegreya.ttf", 700);
    public static Font Body => _body ??= Load("AlegreyaSans-Regular.ttf");
    public static Font Bold => _bold ??= Load("AlegreyaSans-Bold.ttf");

    /// <summary>Falls back to the engine's own font if a file is missing, so text never disappears.</summary>
    private static Font Load(string file, int weight = 0)
    {
        var path = "res://assets/ui/fonts/" + file;
        if (!ResourceLoader.Exists(path) || ResourceLoader.Load<Font>(path) is not { } font)
            return ThemeDB.FallbackFont;

        var text = TextServerManager.GetPrimaryInterface();
        var shaped = new FontVariation
        {
            BaseFont = font,
            // Figures as tall as capitals. Asking for even widths too brings the small ones back.
            OpentypeFeatures = new Godot.Collections.Dictionary { [text.NameToTag("lnum")] = 1 },
        };
        if (weight > 0)
            shaped.VariationOpentype = new Godot.Collections.Dictionary { [text.NameToTag("wght")] = weight };
        return shaped;
    }

    /// <summary>A flat rounded frame, for what lies on the glass.</summary>
    public static StyleBoxFlat Frame(Color fill, Color border, int cut = 10, int width = 2, float margin = 0f)
    {
        var box = new StyleBoxFlat { BgColor = fill, BorderColor = border, CornerDetail = 8, AntiAliasing = true };
        box.SetCornerRadiusAll(cut);
        box.SetBorderWidthAll(width);
        box.SetContentMarginAll(margin);
        return box;
    }

    public static Color Of(Rarity rarity) => rarity switch
    {
        Rarity.Common => Muted,
        Rarity.Uncommon => Leaf,
        Rarity.Rare => Sky,
        Rarity.Epic => new Color(0.76f, 0.6f, 0.95f),
        Rarity.Legendary => Amber,
        _ => new Color(0.98f, 0.5f, 0.5f),
    };
}

public enum Icon { Lance, Blade, Dodge, Locked, Check, Warning }

/// <summary>
/// A screen described as a list of things to draw. The same list gives the text the tests read, so they can
/// only see what the player sees, and it notes any text that does not fit its space.
/// </summary>
public partial class UiPage : Control
{
    private readonly List<System.Action> _drawing = new();
    private readonly List<string> _words = new();
    private readonly List<string> _clipped = new();
    private readonly List<(Rect2 Area, System.Action Press)> _buttons = new();
    private readonly Dictionary<(Color, Color, int, int), StyleBoxFlat> _frames = new();
    private readonly List<GlassPane> _panes = new();
    private int _used;
    private Transform2D _place = Transform2D.Identity;

    public string Words => string.Join(' ', _words);

    /// <summary>Text cut short or outside the window, if any.</summary>
    public string Clipped => string.Join(" | ", _clipped);

    public UiPage()
    {
        MouseFilter = MouseFilterEnum.Ignore;
        TextureFilter = TextureFilterEnum.LinearWithMipmaps;
        SetAnchorsPreset(LayoutPreset.FullRect);
    }

    public void Begin()
    {
        _drawing.Clear();
        _words.Clear();
        _clipped.Clear();
        _buttons.Clear();
        _used = 0;
        _place = Transform2D.Identity;
        QueueRedraw();
    }

    /// <summary>Moves and scales everything added after this.</summary>
    public void Place(Vector2 origin, float scale = 1f)
    {
        _place = new Transform2D(0f, new Vector2(scale, scale), 0f, origin);
        _drawing.Add(() => DrawSetTransform(origin, 0f, new Vector2(scale, scale)));
    }

    /// <summary>Presses whatever is under a point. False if there is nothing there.</summary>
    public bool Press(Vector2 point)
    {
        for (var i = _buttons.Count - 1; i >= 0; i--)
        {
            if (!_buttons[i].Area.HasPoint(point))
                continue;

            _buttons[i].Press();
            return true;
        }

        return false;
    }

    /// <summary>
    /// A pane of glass. Panes lie under everything else on the page and see only the game, so one is never put on
    /// another. Without the shader it is a plain dark panel.
    /// </summary>
    public void Glass(Rect2 area, float radius = 20f, Color? tint = null)
    {
        var placed = _place * area;
        radius *= _place.X.X;
        if (_used == _panes.Count)
        {
            var added = new GlassPane();
            _panes.Add(added);
            AddChild(added);
        }

        _panes[_used++].Set(placed, radius, tint ?? Ui.Clear);
    }

    public void Frame(Rect2 area, Color fill, Color border, int cut = 10, int width = 2)
    {
        if (!_frames.TryGetValue((fill, border, cut, width), out var box))
            _frames[(fill, border, cut, width)] = box = Ui.Frame(fill, border, cut, width);
        _drawing.Add(() => DrawStyleBox(box, area));
    }

    public void Fill(Rect2 area, Color color) => _drawing.Add(() => DrawRect(area, color));

    public void Picture(Texture2D texture, Rect2 area, Color tint, Rect2? part = null, bool flip = false)
    {
        // A negative width mirrors the picture in place.
        var target = flip ? new Rect2(area.Position, new Vector2(-area.Size.X, area.Size.Y)) : area;
        _drawing.Add(() => DrawTextureRectRegion(texture, target, part ?? new Rect2(Vector2.Zero, texture.GetSize()), tint));
    }

    public void Rule(Vector2 from, Vector2 to, Color color, float width = 1f) =>
        _drawing.Add(() => DrawLine(from, to, color, width));

    public void Shape(Vector2[] points, Color color) => _drawing.Add(() => DrawColoredPolygon(points, color));

    /// <summary>A gauge with round ends.</summary>
    public void Bar(Rect2 area, float share, Color color)
    {
        share = Mathf.Clamp(share, 0f, 1f);
        var round = (int)(area.Size.Y / 2);
        Frame(area, new Color(0f, 0.01f, 0.05f, 0.55f), Colors.Transparent, round, 0);
        if (share <= 0f)
            return;

        var full = new Rect2(area.Position, new Vector2(Mathf.Max(area.Size.X * share, area.Size.Y), area.Size.Y));
        Frame(full, color, Colors.Transparent, round, 0);
        Frame(new Rect2(full.Position + new Vector2(round * 0.6f, 1), new Vector2(full.Size.X - round * 1.2f, area.Size.Y * 0.35f)),
            new Color(1f, 1f, 1f, 0.35f), Colors.Transparent, round / 2, 0);
    }

    public void Diamond(Vector2 at, float size, Color color, bool filled = true)
    {
        var points = new[] { at + new Vector2(0, -size), at + new Vector2(size, 0), at + new Vector2(0, size), at + new Vector2(-size, 0) };
        if (filled)
            Shape(points, color);
        else
            _drawing.Add(() => DrawPolyline(new[] { points[0], points[1], points[2], points[3], points[0] }, color, 1.6f, true));
    }

    /// <summary>One line of text whose top left corner is at <paramref name="at"/>. Returns its width.</summary>
    public float Text(Font font, string text, Vector2 at, int size, Color color, float width = -1f,
        HorizontalAlignment align = HorizontalAlignment.Left)
    {
        if (text.Length == 0)
            return 0f;

        var measured = font.GetStringSize(text, HorizontalAlignment.Left, -1, size);
        _words.Add(text);
        NoteFit(text, new Rect2(at, width > 0f ? new Vector2(width, measured.Y) : measured), width > 0f && measured.X > width + 0.5f);
        var baseline = at + new Vector2(0, font.GetAscent(size));
        _drawing.Add(() => DrawString(font, baseline, text, align, width, size, color));
        return measured.X;
    }

    /// <summary>Text wrapped to a width. Returns its height.</summary>
    public float Wrapped(Font font, string text, Vector2 at, int size, Color color, float width, int lines = -1)
    {
        if (text.Length == 0)
            return 0f;

        var whole = font.GetMultilineStringSize(text, HorizontalAlignment.Left, width, size).Y;
        var shown = lines < 0 ? whole : Mathf.Min(whole, font.GetMultilineStringSize(text, HorizontalAlignment.Left, width, size, lines).Y);
        _words.Add(text);
        NoteFit(text, new Rect2(at, new Vector2(width, shown)), shown < whole - 0.5f);
        var baseline = at + new Vector2(0, font.GetAscent(size));
        _drawing.Add(() => DrawMultilineString(font, baseline, text, HorizontalAlignment.Left, width, size, lines, color));
        return shown;
    }

    private void NoteFit(string text, Rect2 area, bool cut)
    {
        var placed = _place * area;
        var window = GetViewportRect().Grow(0.5f);
        if (cut || !window.HasPoint(placed.Position) || !window.HasPoint(placed.End))
            _clipped.Add(text);
    }

    /// <summary>A key as printed on a keyboard. Returns its width.</summary>
    public float Keycap(string key, Vector2 at, bool lit = true, int size = 15)
    {
        var width = Mathf.Max(size + 11f, Ui.Bold.GetStringSize(key, HorizontalAlignment.Left, -1, size).X + 14f);
        Frame(new Rect2(at, new Vector2(width, size + 10f)), Ui.Well, new Color(Ui.Brass, lit ? 0.55f : 0.2f), 7, 1);
        Text(Ui.Bold, key, at + new Vector2(0, 3), size, lit ? Ui.Ivory : new Color(Ui.Muted, 0.6f), width, HorizontalAlignment.Center);
        return width;
    }

    /// <summary>A labelled key that can also be clicked.</summary>
    public void Button(Rect2 area, string cap, System.Action press, string label, int size, bool on = true, bool lit = false)
    {
        Frame(area, lit ? Ui.Glow : Ui.Raised, lit ? Ui.Jade : new Color(Ui.Brass, on ? 0.3f : 0.12f), (int)(area.Size.Y / 2), 1);
        var capWidth = Keycap(cap, area.Position + new Vector2(6, (area.Size.Y - 23) / 2), on, 13);
        var height = Ui.Body.GetHeight(size);
        Text(Ui.Bold, label, area.Position + new Vector2(capWidth + 14, (area.Size.Y - height) / 2), size,
            on ? Ui.Ivory : new Color(Ui.Muted, 0.6f), area.Size.X - capWidth - 20);
        if (on)
            Clickable(area, press);
    }

    public void Clickable(Rect2 area, System.Action press) => _buttons.Add((_place * area, press));

    /// <summary>Original line icons, drawn to fill a square of the given size around a centre.</summary>
    public void Symbol(Icon icon, Vector2 at, float size, Color color)
    {
        Vector2 P(float x, float y) => at + new Vector2(x, y) * size / 2f;
        switch (icon)
        {
            case Icon.Lance:
                Rule(P(-0.9f, 0.9f), P(0.25f, -0.25f), color, size * 0.09f);
                Shape(new[] { P(0.95f, -0.95f), P(0.5f, 0.02f), P(0.2f, -0.2f), P(-0.02f, -0.5f) }, color);
                Rule(P(-0.18f, -0.28f), P(0.28f, 0.18f), color, size * 0.08f);
                Rule(P(-0.75f, 0.35f), P(-0.4f, 0f), new Color(color, 0.5f), size * 0.05f);
                Rule(P(-0.35f, 0.75f), P(0f, 0.4f), new Color(color, 0.5f), size * 0.05f);
                break;
            case Icon.Blade:
                Shape(new[] { P(0.95f, -0.95f), P(0.78f, -0.25f), P(-0.22f, 0.58f), P(-0.58f, 0.22f), P(0.25f, -0.78f) }, color);
                Rule(P(-0.75f, 0.05f), P(-0.05f, 0.75f), color, size * 0.1f);
                Rule(P(-0.45f, 0.45f), P(-0.9f, 0.9f), color, size * 0.13f);
                break;
            case Icon.Dodge:
                foreach (var x in new[] { -0.75f, -0.1f })
                    Shape(new[] { P(x, -0.65f), P(x + 0.3f, -0.65f), P(x + 0.85f, 0f), P(x + 0.3f, 0.65f), P(x, 0.65f), P(x + 0.5f, 0f) }, color);
                break;
            case Icon.Locked:
                _drawing.Add(() => DrawArc(at, size * 0.4f, 0, Mathf.Tau, 32, color, size * 0.09f, true));
                Rule(P(-0.55f, -0.55f), P(0.55f, 0.55f), color, size * 0.09f);
                break;
            case Icon.Check:
                Rule(P(-0.7f, 0f), P(-0.2f, 0.55f), color, size * 0.18f);
                Rule(P(-0.25f, 0.55f), P(0.8f, -0.6f), color, size * 0.18f);
                break;
            case Icon.Warning:
                Shape(new[] { P(0f, -0.9f), P(0.95f, 0.8f), P(-0.95f, 0.8f) }, color);
                Rule(P(0f, -0.35f), P(0f, 0.3f), Ui.Deep, size * 0.13f);
                Rule(P(0f, 0.45f), P(0f, 0.62f), Ui.Deep, size * 0.13f);
                break;
        }
    }

    public override void _Draw()
    {
        for (var i = 0; i < _panes.Count; i++)
            _panes[i].Visible = i < _used;
        foreach (var draw in _drawing)
            draw();
    }
}
