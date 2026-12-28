using System.Collections.Generic;
using Godot;
using Shardbound.Core.Story;

namespace Shardbound.Game;

/// <summary>
/// The first screen, and the ending. The game stays paused behind it. A saved game is only replaced after a
/// second, separate yes.
/// </summary>
public partial class TitlePanel : CanvasLayer
{
    private enum View { Menu, Replace, Fighter, Ending }

    private readonly Boot _boot;
    private readonly UiPage _page = new();
    // The picture behind the glass, so that the panels can show it.
    private readonly UiPage _scene = new();
    private readonly List<(string Label, System.Action Do)> _choices = new();
    private View _view;

    public TitlePanel(Boot boot)
    {
        _boot = boot;
        ProcessMode = ProcessModeEnum.Always;
        // Under settings, which can be opened from here.
        Layer = 9;
    }

    // Read by the engine smoke tests.
    public string Text => Visible ? _page.Words : "";
    public string Clipped => _page.Clipped;

    /// <summary>Off while the settings lie on top, so that only the picture shows through them.</summary>
    public bool WordsVisible
    {
        set => _page.Visible = value;
    }

    public override void _Ready()
    {
        // Keeps clicks off the game, though it is paused anyway.
        var back = new ColorRect { Color = Ui.Deep };
        back.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        AddChild(back);
        AddChild(_scene);
        AddChild(_page);
        _page.Resized += () =>
        {
            if (Visible)
                Redraw();
        };
        Visible = false;
    }

    public void OpenMenu() => Open(View.Menu);

    public void OpenEnding() => Open(View.Ending);

    private void Open(View view)
    {
        _view = view;
        Visible = true;
        GetTree().Paused = true;
        Redraw();
    }

    private void Close()
    {
        Underway = true;
        Visible = false;
        GetTree().Paused = false;
    }

    public override void _Input(InputEvent @event)
    {
        if (!Visible || _boot.SettingsOpen)
            return;

        if (@event is InputEventMouseButton { Pressed: true, ButtonIndex: MouseButton.Left } click)
        {
            _page.Press(click.Position);
            GetViewport().SetInputAsHandled();
        }
        else if (@event is InputEventKey { Pressed: true, Echo: false } key)
        {
            if (key.Keycode is >= Key.Key1 and <= Key.Key9)
                Choose((int)(key.Keycode - Key.Key1));
            else if (key.Keycode is Key.Enter or Key.KpEnter && _view is View.Menu or View.Ending)
                Choose(0);
            else if (key.Keycode == Key.Escape && _view is View.Replace or View.Fighter)
                Open(View.Menu);
            GetViewport().SetInputAsHandled();
        }
    }

    private void Choose(int index)
    {
        if (index < _choices.Count)
            _choices[index].Do();
    }

    private void Start(bool blade)
    {
        Close();
        _boot.StartNewGame(blade);
    }

    private void Redraw()
    {
        _scene.Begin();
        _page.Begin();
        _choices.Clear();
        DrawScene();
        _page.Place((_page.GetViewportRect().Size - new Vector2(1280, 720)) / 2);
        switch (_view)
        {
            case View.Menu:
                DrawMenu();
                break;
            case View.Replace:
                DrawReplace();
                break;
            case View.Fighter:
                DrawFighters();
                break;
            default:
                DrawEnding();
                break;
        }
    }

    /// <summary>The arena floor under a dark wash, whatever the window's shape.</summary>
    private void DrawScene()
    {
        var window = _page.GetViewportRect().Size;
        if (Art.Load("floor") is { } floor)
        {
            var scale = Mathf.Max(window.X / floor.GetWidth(), window.Y / floor.GetHeight());
            var size = floor.GetSize() * scale;
            _scene.Picture(floor, new Rect2((window - size) / 2, size), new Color(0.42f, 0.5f, 0.52f));
        }

        _scene.Fill(new Rect2(Vector2.Zero, window), new Color(Ui.Deep, 0.25f));
        _scene.Place((window - new Vector2(1280, 720)) / 2);
    }

    private static void DrawFigure(UiPage page, string sheet, Rect2 area, int frame, bool flip, Color tint)
    {
        if (Art.Load(sheet) is not { } texture)
            return;

        var cell = texture.GetSize() / 4;
        page.Picture(texture, area, tint, new Rect2(new Vector2(frame % 4, frame / 4) * cell, cell), flip);
    }

    /// <summary>True once play has begun, so that it can be returned to even when saving is off.</summary>
    public bool Underway { get; set; }

    private bool CanContinue => Underway || _boot.HasSave;

    private void DrawMenu()
    {
        DrawFigure(_scene, "sentinel", new Rect2(420, 20, 440, 360), 0, false, new Color(0.35f, 0.42f, 0.45f));
        DrawFigure(_scene, "lancer", new Rect2(-40, 210, 606, 375), 0, false, Colors.White);
        DrawFigure(_scene, "blade", new Rect2(714, 210, 606, 375), 0, true, Colors.White);

        _page.Text(Ui.Title, "Shardbound", new Vector2(0, 90), 104, Ui.Ivory, 1280, HorizontalAlignment.Center);
        _page.Rule(new Vector2(440, 226), new Vector2(626, 226), Ui.Brass, 2f);
        _page.Rule(new Vector2(654, 226), new Vector2(840, 226), Ui.Brass, 2f);
        _page.Diamond(new Vector2(640, 226), 8, Ui.Jade);

        if (CanContinue)
            _choices.Add(($"Continue: {_boot.SaveSummary}", Close));
        _choices.Add(("New game", () => Open(CanContinue ? View.Replace : View.Fighter)));
        _choices.Add(("Settings", _boot.OpenSettings));
        _choices.Add(("Quit", _boot.Quit));
        _page.Glass(new Rect2(464, 384, 352, _choices.Count * 54 + 24), 38);
        DrawChoices(new Vector2(480, 400), 320);
        if (_boot.SavingOff.Length > 0)
            _page.Wrapped(Ui.Body, _boot.SavingOff, new Vector2(340, 640), 16, Ui.Amber, 600, 3);
    }

    private void DrawChoices(Vector2 at, float width)
    {
        for (var i = 0; i < _choices.Count; i++)
        {
            var (label, press) = _choices[i];
            _page.Button(new Rect2(at + new Vector2(0, i * 54), new Vector2(width, 46)), (i + 1).ToString(), press, label, 20, lit: i == 0);
        }
    }

    private void DrawReplace()
    {
        _page.Glass(new Rect2(360, 210, 560, 280), 34);
        _page.Text(Ui.Title, "Start over?", new Vector2(392, 230), 34, Ui.Ivory);
        _page.Wrapped(Ui.Body, $"A new game replaces your saved one ({_boot.SaveSummary}). You cannot get it back.",
            new Vector2(392, 286), 19, Ui.Ivory, 496, 3);
        _choices.Add(("Keep my game", () => Open(View.Menu)));
        _choices.Add(("Replace it", () => Open(View.Fighter)));
        DrawChoices(new Vector2(392, 366), 496);
    }

    private void DrawFighters()
    {
        _page.Text(Ui.Title, "Who are you?", new Vector2(0, 56), 48, Ui.Ivory, 1280, HorizontalAlignment.Center);
        _choices.Add(("Mira Saren", () => Start(blade: false)));
        _choices.Add(("Cael Varyn", () => Start(blade: true)));
        DrawFighter(110, 0, "lancer", Icon.Lance, Ui.Jade, "Looks after memories. Fights with a lance, from a distance.", "Easier to stay out of danger");
        DrawFighter(660, 1, "blade", Icon.Blade, Ui.Amber, "Recovers relics. Fights with a blade, up close.", "Tougher, and has to get near");
        _page.Button(new Rect2(560, 648, 160, 40), "Esc", () => Open(View.Menu), "Back", 18);
    }

    private void DrawFighter(float x, int index, string sheet, Icon icon, Color tint, string about, string hint)
    {
        var (name, press) = _choices[index];
        var card = new Rect2(x, 140, 510, 490);
        _page.Glass(card, 34);
        DrawFigure(_page, sheet, new Rect2(x + 12, 160, 486, 300), 0, index == 1, Colors.White);
        _page.Keycap((index + 1).ToString(), new Vector2(x + 28, 478), size: 18);
        _page.Text(Ui.Title, name, new Vector2(x + 70, 468), 34, Ui.Ivory, 360);
        _page.Symbol(icon, new Vector2(x + 462, 492), 38, tint);
        _page.Wrapped(Ui.Body, about, new Vector2(x + 30, 522), 19, Ui.Ivory, 450, 2);
        _page.Text(Ui.Bold, hint, new Vector2(x + 30, 588), 17, tint, 450);
        _page.Clickable(card, press);
    }

    private void DrawEnding()
    {
        DrawFigure(_scene, "lancer", new Rect2(-60, 250, 606, 375), 0, false, new Color(0.8f, 0.85f, 0.85f));
        DrawFigure(_scene, "blade", new Rect2(734, 250, 606, 375), 0, true, new Color(0.8f, 0.85f, 0.85f));
        _page.Glass(new Rect2(330, 100, 620, 520), 38);
        _page.Text(Ui.Title, PrototypeStory.EndingTitle, new Vector2(350, 122), 42, Ui.Ivory, 580, HorizontalAlignment.Center);
        _page.Rule(new Vector2(440, 188), new Vector2(840, 188), new Color(Ui.Brass, 0.7f), 2f);
        _page.Wrapped(Ui.Body, PrototypeStory.EndingText, new Vector2(370, 206), 20, Ui.Ivory, 540, 8);
        _page.Text(Ui.Bold, _boot.EndingSummary, new Vector2(350, 446), 18, Ui.Jade, 580, HorizontalAlignment.Center);
        _choices.Add(("Keep playing", () => Finish(toMenu: false)));
        _choices.Add(("Back to the title", () => Finish(toMenu: true)));
        DrawChoices(new Vector2(480, 490), 320);
    }

    private void Finish(bool toMenu)
    {
        Close();
        _boot.EndingShown();
        if (toMenu)
            OpenMenu();
    }
}
