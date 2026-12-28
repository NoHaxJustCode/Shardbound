using Godot;
using Shardbound.Core;

namespace Shardbound.Game;

/// <summary>Pause and settings: remap the action keys, larger text, stronger warnings, restore defaults.</summary>
public partial class SettingsPanel : CanvasLayer
{
    private static readonly (string Action, string Label)[] Actions =
        {
            ("ability_q", "Ability 1"), ("ability_w", "Ability 2"), ("ability_e", "Ability 3"), ("ability_r", "Ability 4"),
            ("dodge", "Dodge"), ("stop", "Stop"),
        };

    private readonly Boot _boot;
    private readonly UiPage _page = new();
    private string? _waiting;
    private string _message = "";

    public SettingsPanel(Boot boot)
    {
        _boot = boot;
        ProcessMode = ProcessModeEnum.Always;
        Layer = 12;
    }

    // Read by the engine smoke tests.
    public string Text => Visible ? _page.Words : "";
    public string Clipped => _page.Clipped;

    public override void _Ready()
    {
        var back = new ColorRect { Color = new Color(Ui.Deep, 0.3f) };
        back.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        AddChild(back);
        AddChild(_page);
        _page.Resized += () =>
        {
            if (Visible)
                Redraw();
        };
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
        if (Visible && @event is InputEventMouseButton { Pressed: true, ButtonIndex: MouseButton.Left } click)
        {
            _page.Press(click.Position);
            GetViewport().SetInputAsHandled();
            return;
        }

        if (!Visible || @event is not InputEventKey { Pressed: true, Echo: false } key)
            return;

        Press(key.Keycode, key);
        GetViewport().SetInputAsHandled();
    }

    /// <summary>A key, or the button that stands for it. A click has no key to bind, so it cancels a rebind.</summary>
    private void Press(Key pressed, InputEventKey? key = null)
    {
        if (key is null)
            _waiting = null;

        var settings = _boot.Settings;
        if (_waiting is { } action && key is not null)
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
            switch (pressed)
            {
                case Key.Escape:
                    Visible = false;
                    // Opened from the title screen, it goes back to it.
                    GetTree().Paused = _boot.TitleOpen;
                    break;
                case Key.T when !_boot.TitleOpen:
                    Visible = false;
                    _boot.BackToTitle();
                    break;
                case Key.X when !_boot.TitleOpen:
                    _boot.Quit();
                    break;
                case >= Key.Key1 and <= Key.Key6:
                    _waiting = Actions[(int)(pressed - Key.Key1)].Action;
                    _message = "";
                    break;
                case Key.Key7:
                    settings.LargeText = !settings.LargeText;
                    break;
                case Key.Key8:
                    settings.StrongTelegraphs = !settings.StrongTelegraphs;
                    break;
                case Key.M:
                    settings.MusicVolume = Louder(settings.MusicVolume);
                    break;
                case Key.E:
                    settings.SfxVolume = Louder(settings.SfxVolume);
                    break;
                case Key.Key9:
                    settings.Restore();
                    _message = "Defaults restored.";
                    break;
            }
        }

        _boot.ApplySettings();
        if (Visible)
            Redraw();
    }

    private void Redraw()
    {
        var settings = _boot.Settings;
        var extra = settings.LargeText ? 2 : 0;
        _page.Begin();
        _page.Place((_page.GetViewportRect().Size - new Vector2(1280, 720)) / 2);
        _page.Glass(new Rect2(330, 20, 620, 680), 34);
        _page.Diamond(new Vector2(370, 60), 8, Ui.Jade);
        _page.Text(Ui.Title, _boot.TitleOpen ? "Settings" : "Paused", new Vector2(386, 38), 32, Ui.Ivory);
        _page.Button(new Rect2(786, 44, 134, 34), "Esc", () => Press(Key.Escape), _boot.TitleOpen ? "Back" : "Resume", 16 + extra);
        if (!_boot.TitleOpen)
        {
            _page.Button(new Rect2(512, 44, 154, 34), "T", () => Press(Key.T), "Title screen", 16 + extra);
            _page.Button(new Rect2(674, 44, 104, 34), "X", () => Press(Key.X), "Quit", 16 + extra);
        }

        _page.Rule(new Vector2(360, 90), new Vector2(920, 90), new Color(Ui.Brass, 0.5f));

        var y = 102f;
        for (var i = 0; i < Actions.Length; i++)
        {
            var (action, label) = Actions[i];
            Row(ref y, Key.Key1 + i, $"{label} key:", _waiting == action ? "press a key..." : settings.Keys[action], _waiting == action, extra);
        }

        Row(ref y, Key.Key7, "Large text:", settings.LargeText ? "on" : "off", settings.LargeText, extra);
        Row(ref y, Key.Key8, "Stronger warnings:", settings.StrongTelegraphs ? "on" : "off", settings.StrongTelegraphs, extra);
        Volume(ref y, Key.M, "Music:", settings.MusicVolume, extra);
        Volume(ref y, Key.E, "Effects:", settings.SfxVolume, extra);
        Row(ref y, Key.Key9, "Restore defaults", "", false, extra);

        _page.Text(Ui.Bold, _message, new Vector2(362, y + 2), 16 + extra, Ui.Amber, 556);
        y += 26;
        _page.Text(Ui.Title, "Controls", new Vector2(362, y), 21, Ui.Brass);
        _page.Wrapped(Ui.Body, "Right mouse button moves and attacks. " +
            $"{settings.Keys["ability_q"]}, {settings.Keys["ability_w"]}, {settings.Keys["ability_e"]}, {settings.Keys["ability_r"]} abilities, {settings.Keys["dodge"]} dodge, {settings.Keys["stop"]} stop, Tab switch fighter, " +
            "F interact, T talk to partner, I gear, J journal.",
            new Vector2(362, y + 32), 16 + extra, Ui.Ivory, 556);
    }

    private void Volume(ref float y, Key key, string label, float value, int extra)
    {
        var bar = new Rect2(620, y + 14, 210, 10);
        Row(ref y, key, label, $"{value * 100:0}%", false, extra);
        _page.Bar(bar, value, Ui.Jade);
    }

    private void Row(ref float y, Key key, string label, string value, bool lit, int extra)
    {
        var row = new Rect2(360, y, 560, 38);
        _page.Button(row, OS.GetKeycodeString(key), () => Press(key), label, 17 + extra, lit: lit);
        _page.Text(Ui.Bold, value, row.Position + new Vector2(300, 9), 17 + extra, lit ? Ui.Jade : Ui.Ivory, 244, HorizontalAlignment.Right);
        y += 42;
    }

    /// <summary>A fifth louder, and from full back to silent, so that one key or click is enough.</summary>
    private static float Louder(float volume) => volume >= 0.99f ? 0f : Mathf.Min(1f, (Mathf.Floor(volume * 5f + 0.01f) + 1f) / 5f);
}
