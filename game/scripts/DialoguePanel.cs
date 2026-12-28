using System.Collections.Generic;
using System.Linq;
using Godot;
using Shardbound.Core.Story;

namespace Shardbound.Game;

/// <summary>
/// Conversations and the journal. Replies are picked with number keys, and only legal ones are listed. The game
/// is paused while it is open. Talk sits along the bottom with the scene still in view; boards and the journal
/// get a page of their own. Portraits are placeholder monograms.
/// </summary>
public partial class DialoguePanel : CanvasLayer
{
    private readonly Boot _boot;
    // The plain-text representation is also the stable engine-smoke interface.
    private string _text = "";
    private ColorRect _back = null!;
    private PanelContainer _card = null!;
    private VBoxContainer _page = null!;
    private Label _title = null!;
    private Label _speaker = null!;
    private Label _body = null!;
    private Label _footer = null!;
    private Label _monogram = null!;
    private PanelContainer _portrait = null!;
    private VBoxContainer _options = null!;
    private ScrollContainer _scroll = null!;
    private Conversation? _talk;
    private Line? _line;
    private IReadOnlyList<Choice> _choices = new List<Choice>();
    private System.Func<(string Text, IReadOnlyList<(string Label, System.Action Do)> Actions)>? _menu;
    private IReadOnlyList<(string Label, System.Action Do)> _actions = new List<(string, System.Action)>();

    public DialoguePanel(Boot boot)
    {
        _boot = boot;
        ProcessMode = ProcessModeEnum.Always;
        Layer = 11;
    }

    // Read by the engine smoke tests.
    public string Text => Visible ? _text : "";

    private const float CardInset = 24f;
    private const float PortraitWidth = 112f;
    private const int PortraitGap = 24;
    private const float PageWidth = 860f;
    private const float TalkWidth = 1100f;

    public override void _Ready()
    {
        _back = new ColorRect
        {
            Color = new Color(Ui.Deep, 0.25f),
            MouseFilter = Control.MouseFilterEnum.Stop,
            MouseForcePassScrollEvents = false,
        };
        AddChild(_back);
        _back.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);

        var glass = new GlassPane();
        _back.AddChild(glass);
        // Drawn over the shade rather than behind it.
        glass.ShowBehindParent = false;
        _card = new PanelContainer();
        _back.AddChild(_card);
        _card.ItemRectChanged += () => glass.Set(_card.GetRect(), 34f, Ui.Clear);
        _card.AddThemeStyleboxOverride("panel", Ui.Frame(Colors.Transparent, Colors.Transparent, 18, 0, CardInset));

        var layout = new VBoxContainer();
        layout.AddThemeConstantOverride("separation", 12);
        _card.AddChild(layout);

        _title = MakeLabel(Ui.Title, Ui.Brass);
        layout.AddChild(_title);

        // Scroll the content, not the header or the key hints. Disable horizontal scrolling so prose
        // always wraps in the current viewport instead of retaining a fixed minimum width.
        _scroll = new ScrollContainer
        {
            SizeFlagsVertical = Control.SizeFlags.ExpandFill,
            HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled,
            VerticalScrollMode = ScrollContainer.ScrollMode.Reserve,
        };
        layout.AddChild(_scroll);

        _page = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        _page.AddThemeConstantOverride("separation", 16);
        _scroll.AddChild(_page);

        var row = new HBoxContainer();
        row.AddThemeConstantOverride("separation", PortraitGap);
        _page.AddChild(row);

        // A compact monogram is a readable temporary portrait, not a new character design.
        _portrait = new PanelContainer
        {
            CustomMinimumSize = new Vector2(PortraitWidth, 112),
            SizeFlagsVertical = Control.SizeFlags.ShrinkBegin,
        };
        _portrait.AddThemeStyleboxOverride("panel", Ui.Frame(Ui.Well, Ui.Jade, 56, 1));
        row.AddChild(_portrait);
        _monogram = MakeLabel(Ui.Title, Ui.Ivory);
        _monogram.AddThemeFontSizeOverride("font_size", 54);
        _monogram.AutowrapMode = TextServer.AutowrapMode.Off;
        _monogram.HorizontalAlignment = HorizontalAlignment.Center;
        _monogram.VerticalAlignment = VerticalAlignment.Center;
        _portrait.AddChild(_monogram);

        var prose = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        prose.AddThemeConstantOverride("separation", 6);
        row.AddChild(prose);
        _speaker = MakeLabel(Ui.Title, Ui.Jade);
        prose.AddChild(_speaker);
        _body = MakeLabel(Ui.Body, Ui.Ivory);
        prose.AddChild(_body);

        _options = new VBoxContainer();
        _options.AddThemeConstantOverride("separation", 6);
        _page.AddChild(_options);

        _footer = MakeLabel(Ui.Body, Ui.Muted);
        layout.AddChild(_footer);

        _back.Resized += Arrange;
        // Wrapped text only knows its height once it has been laid out.
        _page.MinimumSizeChanged += Fit;
        _card.MinimumSizeChanged += Fit;
        Visible = false;
    }

    private static Label MakeLabel(Font font, Color color)
    {
        var label = new Label { AutowrapMode = TextServer.AutowrapMode.WordSmart };
        label.AddThemeFontOverride("font", font);
        label.AddThemeColorOverride("font_color", color);
        return label;
    }

    /// <summary>
    /// Places the card and gives every wrapping label an explicit widest size, which Godot 4.8 needs. Scrollbar
    /// space is always set aside so that wrapping and the scrollbar cannot feed back into each other.
    /// </summary>
    private void Arrange()
    {
        var window = _back.Size.X > 0 ? _back.Size : GetViewport().GetVisibleRect().Size;
        var talking = _talk is not null;
        var width = Mathf.Min(window.X - 32, talking ? TalkWidth : PageWidth);
        var frameWidth = width - 2 * CardInset;
        var pageWidth = frameWidth - _scroll.GetVScrollBar().GetCombinedMinimumSize().X - 8f;
        var proseWidth = pageWidth - (_portrait.Visible ? PortraitWidth + PortraitGap : 0);
        _page.CustomMaximumSize = new Vector2(pageWidth, -1);
        _title.CustomMaximumSize = new Vector2(frameWidth, -1);
        _footer.CustomMaximumSize = new Vector2(frameWidth, -1);
        _speaker.CustomMaximumSize = new Vector2(proseWidth, -1);
        _body.CustomMaximumSize = new Vector2(proseWidth, -1);
        foreach (var option in _options.GetChildren().OfType<Control>())
            option.CustomMaximumSize = new Vector2(pageWidth, -1);
        Fit();
    }

    /// <summary>As tall as its content, up to the window or, for talk, the lower half. Longer pages scroll.</summary>
    private void Fit()
    {
        var window = _back.Size;
        var talking = _talk is not null;
        var width = Mathf.Min(window.X - 32, talking ? TalkWidth : PageWidth);
        var chrome = 2 * CardInset + _footer.GetCombinedMinimumSize().Y + 12
            + (_title.Visible ? _title.GetCombinedMinimumSize().Y + 12 : 0);
        var most = talking ? Mathf.Min(window.Y - 32, 400f) : window.Y - 64;
        var height = Mathf.Clamp(_page.GetCombinedMinimumSize().Y + chrome, Mathf.Min(260f, most), most);
        _card.Size = new Vector2(width, height);
        _card.Position = new Vector2((window.X - width) / 2, talking ? window.Y - height - 16 : (window.Y - height) / 2);
    }

    private void Render(string title, string body, string footer, string speaker = "", IEnumerable<string>? options = null)
    {
        var extra = _boot.Settings.LargeText ? 4 : 0;
        _title.Text = title;
        _title.Visible = title.Length > 0;
        _speaker.Text = speaker;
        _speaker.Visible = speaker.Length > 0;
        _portrait.Visible = _speaker.Visible;
        // "The envoy" is an E.
        var initial = speaker.StartsWith("The ") ? speaker[4..] : speaker;
        _monogram.Text = initial.Length > 0 ? initial[..1].ToUpperInvariant() : "";
        _body.Text = body;
        _footer.Text = footer;
        _title.AddThemeFontSizeOverride("font_size", 26 + extra);
        _speaker.AddThemeFontSizeOverride("font_size", 25 + extra);
        _body.AddThemeFontSizeOverride("font_size", 19 + extra);
        _footer.AddThemeFontSizeOverride("font_size", 15 + extra);

        foreach (var old in _options.GetChildren())
        {
            _options.RemoveChild(old);
            old.QueueFree();
        }

        var number = 0;
        foreach (var option in options ?? Enumerable.Empty<string>())
        {
            var index = number++;
            var button = new Button
            {
                Text = $"{number}.  {option}",
                Alignment = HorizontalAlignment.Left,
                AutowrapMode = TextServer.AutowrapMode.WordSmart,
                // Keys are handled below; a focused button would also react to Enter and Space.
                FocusMode = Control.FocusModeEnum.None,
            };
            button.AddThemeFontOverride("font", Ui.Bold);
            button.AddThemeFontSizeOverride("font_size", 17 + extra);
            button.AddThemeColorOverride("font_color", Ui.Ivory);
            button.AddThemeColorOverride("font_hover_color", Ui.Ivory);
            button.AddThemeColorOverride("font_pressed_color", Ui.Jade);
            button.AddThemeStyleboxOverride("normal", Ui.Frame(Ui.Raised, new Color(Ui.Brass, 0.2f), 16, 1, 8f));
            button.AddThemeStyleboxOverride("hover", Ui.Frame(Ui.Glow, Ui.Jade, 16, 1, 8f));
            button.AddThemeStyleboxOverride("pressed", Ui.Frame(Ui.Well, Ui.Jade, 16, 1, 8f));
            button.Pressed += () => Choose(index);
            _options.AddChild(button);
        }

        Arrange();
        _scroll.SetDeferred("scroll_vertical", 0);
    }

    /// <summary>A board of actions. The page is rebuilt after each one, so it always shows current state.</summary>
    public void OpenMenu(System.Func<(string Text, IReadOnlyList<(string Label, System.Action Do)> Actions)> page)
    {
        _talk = null;
        _menu = page;
        ShowMenu();
        Visible = true;
        GetTree().Paused = true;
    }

    private void ShowMenu()
    {
        var (text, actions) = _menu!();
        _actions = actions;
        var options = actions.Select((a, i) => $"{i + 1}. {a.Label}");
        var optionText = string.Join('\n', options);
        _text = $"{text}\n\n{optionText}\n\n(Esc closes)";
        // A page's first line is its heading. Capitals are for plain text only; real names keep theirs.
        var lines = text.Split('\n', 2);
        var heading = string.Join(' ', lines[0].Split(' ', System.StringSplitOptions.RemoveEmptyEntries)
            .Select((word, i) => word != word.ToUpperInvariant() ? word
                : i == 0 ? word[..1] + word[1..].ToLowerInvariant() : word.ToLowerInvariant()));
        Render(heading, lines.Length > 1 ? lines[1].Trim('\n') : "",
            (actions.Count > 0 ? "Click or press a number to choose. " : "") + "Up and Down scroll. Esc closes.",
            options: actions.Select(a => a.Label));
    }

    public void Open(Conversation talk)
    {
        _menu = null;
        _talk = talk;
        Show(talk.Start);
        Visible = true;
        GetTree().Paused = true;
    }

    private void Show(Line line)
    {
        _line = line;
        _choices = _boot.Story.Legal(line, _boot.StoryContext);
        var options = _choices.Select((choice, i) => $"{i + 1}. {choice.Text}");
        var optionText = string.Join('\n', options);
        _text = $"{line.Speaker}\n{line.Text}\n\n{optionText}";
        Render("", line.Text, (_choices.Count > 0 ? "Click or press a number to answer. " : "") + "Esc leaves.",
            line.Speaker, _choices.Select(choice => choice.Text));
    }

    private void OpenJournal()
    {
        var story = _boot.Story;
        var known = story.Knowledge.Of(StoryState.Player).Select(id => PrototypeStory.Facts[id]).ToList();
        var parts = new List<string> { "JOURNAL   (J or Esc closes)" };
        foreach (var (kind, title) in new[]
        {
            (FactKind.Belief, "What you were raised to believe"),
            (FactKind.Testimony, "What you have been told"),
            (FactKind.Evidence, "What you have proof of"),
        })
        {
            parts.Add($"\n{title}:");
            var facts = known.Where(f => f.Kind == kind).Select(f => $"  {f.Text}").ToList();
            parts.AddRange(facts.Count == 0 ? new List<string> { "  -" } : facts);
        }

        if (known.Any(f => f.Kind == FactKind.Evidence && known.Any(t => t.Kind == FactKind.Testimony && t.Claim == f.Claim && t.Supports == f.Supports)))
            parts.Add("\nThe testimony is backed by proof.");

        var side = SideStories.Journal(story);
        if (side.Count > 0)
        {
            parts.Add("\nSide stories:");
            parts.AddRange(side.Select(line => $"  {line}"));
        }

        var bond = story.With(_boot.StoryContext.Companion);
        if (bond.Former is { } stance)
            parts.Add($"\nYour former partner left as: {stance}. They are following their own trail.");

        _talk = null;
        _menu = null;
        _line = null;
        _text = string.Join('\n', parts);
        Render("Journal", string.Join('\n', parts.Skip(1)).TrimStart('\n'),
            "Up and Down scroll. J or Esc closes.");
        Visible = true;
        GetTree().Paused = true;
    }

    /// <summary>For an action that takes the player away from here.</summary>
    public void Leave() => Close();

    private void Close()
    {
        Visible = false;
        GetTree().Paused = false;
        _boot.Save();
    }

    public override void _Input(InputEvent @event)
    {
        if (@event is not InputEventKey { Pressed: true, Echo: false } key)
            return;

        if (!Visible)
        {
            // Never on top of another screen.
            if (key.Keycode != Key.J || GetTree().Paused)
                return;

            OpenJournal();
        }
        else if (key.Keycode == Key.Escape || (key.Keycode == Key.J && _talk is null && _menu is null))
        {
            Close();
        }
        else if (key.Keycode is Key.Up or Key.Down)
        {
            _scroll.ScrollVertical = System.Math.Max(0, _scroll.ScrollVertical + (key.Keycode == Key.Up ? -96 : 96));
        }
        else if (key.Keycode is >= Key.Key1 and <= Key.Key9)
        {
            Choose((int)(key.Keycode - Key.Key1));
        }

        GetViewport().SetInputAsHandled();
    }

    private void Choose(int index)
    {
        if (_talk is not null && index < _choices.Count)
        {
            Pick(_choices[index]);
        }
        else if (_menu is not null && index < _actions.Count)
        {
            _actions[index].Do();
            _boot.Save();
            // The action may have gone somewhere else.
            if (Visible)
                ShowMenu();
        }
    }

    private void Pick(Choice choice)
    {
        var change = _boot.Story.Choose(_line!, choice, _boot.StoryContext);
        if (change is null)
            return;

        _boot.Apply(change.Value);
        if (choice.Next is { } next)
            Show(_talk!.Find(next));
        else
            Close();
    }
}
