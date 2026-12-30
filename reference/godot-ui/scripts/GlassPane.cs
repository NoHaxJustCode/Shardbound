using Godot;

namespace Shardbound.Game;

/// <summary>One see-through panel, drawn behind its parent. The look is in shaders/glass.gdshader.</summary>
public partial class GlassPane : ColorRect
{
    private const float Margin = 20f;
    private static Shader? _shader;
    private readonly ShaderMaterial? _glass;
    private (Rect2, float, Color) _set;

    public GlassPane()
    {
        const string path = "res://shaders/glass.gdshader";
        ShowBehindParent = true;
        MouseFilter = MouseFilterEnum.Ignore;
        _shader ??= ResourceLoader.Exists(path) ? ResourceLoader.Load<Shader>(path) : null;
        if (_shader is not null)
            Material = _glass = new ShaderMaterial { Shader = _shader };
    }

    public void Set(Rect2 area, float radius, Color tint)
    {
        if (_set == (area, radius, tint))
            return;

        _set = (area, radius, tint);
        var whole = _glass is null ? area : area.Grow(Margin);
        (Position, Size) = (whole.Position, whole.Size);
        Color = new Color(tint, 0.9f);
        _glass?.SetShaderParameter("size", area.Size);
        _glass?.SetShaderParameter("margin", Margin);
        _glass?.SetShaderParameter("radius", radius);
        _glass?.SetShaderParameter("tint", tint);
    }
}
