using System.Linq;
using Godot;
using Shardbound.Core;

namespace Shardbound.Game;

/// <summary>Pause and settings: remap the action keys, larger text, stronger warnings, restore defaults.</summary>
public partial class SettingsPanel : CanvasLayer
{
    private static readonly (string Action, string Label)[] Actions =
        { ("ability_q", "Skill"), ("dodge", "Dodge"), ("stop", "Stop") };

    private readonly Boot _boot;
    private Label _label = null!;
    private string? _waiting;
    private string _message = "";

    public SettingsPanel(Boot boot)
    {
        _boot = boot;
        ProcessMode = ProcessModeEnum.Always;
        Layer = 12;
    }

    // Read by the engine smoke tests.
    public string Text => Visible ? _label.Text : "";

    public override void _Ready()
    {
        var back = new ColorRect { Color = new Color(0.05f, 0.06f, 0.09f, 0.97f) };
        back.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        AddChild(back);
        _label = new Label { Position = new Vector2(80, 60) };
        _label.AddThemeFontSizeOverride("font_size", 22);
        AddChild(_label);
        Visible = false;
    }

    public void Open()
    {
        _waiting = null;
        _message = "";
        Visible = true;
        GetTree().Paused = true;
        Redraw();
    }

    public override void _Input(InputEvent @event)
    {
        if (!Visible || @event is not InputEventKey { Pressed: true, Echo: false } key)
            return;

        var settings = _boot.Settings;
        if (_waiting is { } action)
        {
            if (key.Keycode != Key.Escape)
            {
                var name = OS.GetKeycodeString(key.PhysicalKeycode != Key.None ? key.PhysicalKeycode : key.Keycode);
                _message = settings.Bind(action, name) ? "" : $"{name} is already used.";
            }

            _waiting = null;
        }
        else
        {
            switch (key.Keycode)
            {
                case Key.Escape:
                    Visible = false;
                    GetTree().Paused = false;
                    break;
                case Key.Key1 or Key.Key2 or Key.Key3:
                    _waiting = Actions[(int)(key.Keycode - Key.Key1)].Action;
                    _message = "";
                    break;
                case Key.Key4:
                    settings.LargeText = !settings.LargeText;
                    break;
                case Key.Key5:
                    settings.StrongTelegraphs = !settings.StrongTelegraphs;
                    break;
                case Key.Key6:
                    settings.Restore();
                    _message = "Defaults restored.";
                    break;
            }
        }

        _boot.ApplySettings();
        if (Visible)
            Redraw();
        GetViewport().SetInputAsHandled();
    }

    private void Redraw()
    {
        var settings = _boot.Settings;
        var keys = Actions.Select((a, i) =>
            $"{i + 1}. {a.Label} key: {(_waiting == a.Action ? "press a key..." : settings.Keys[a.Action])}");
        _label.Text = "PAUSED   (Esc resumes)\n\n" + string.Join('\n', keys) +
            $"\n4. Large text: {(settings.LargeText ? "on" : "off")}" +
            $"\n5. Stronger warnings: {(settings.StrongTelegraphs ? "on" : "off")}" +
            "\n6. Restore defaults\n\nMove is the right mouse button.\n" + _message;
    }
}
