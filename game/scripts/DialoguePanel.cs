using System.Collections.Generic;
using System.Linq;
using Godot;
using Shardbound.Core.Story;

namespace Shardbound.Game;

/// <summary>
/// Conversations and the journal. Replies are picked with number keys, and only legal ones are listed. The game
/// is paused while it is open. Portraits are placeholder monograms.
/// </summary>
public partial class DialoguePanel : CanvasLayer
{
    private readonly Boot _boot;
    // The plain-text representation is also the stable engine-smoke interface.
    private string _text = "";
    private ColorRect _back = null!;
    private VBoxContainer _page = null!;
    private Label _title = null!;
    private Label _speaker = null!;
    private Label _body = null!;
    private Label _choiceLabel = null!;
    private Label _footer = null!;
    private Label _monogram = null!;
    private ColorRect _portrait = null!;
    private PanelContainer _choiceCard = null!;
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

    // An original, restrained fantasy palette; no borrowed interface art.
    private const float FrameInset = 40f;
    private const float CardInset = 24f;
    private const float PortraitWidth = 132f;
    private const int PortraitGap = 24;

    private static readonly Color Ink = new(0.055f, 0.075f, 0.105f);
    private static readonly Color Slate = new(0.085f, 0.12f, 0.16f);
    private static readonly Color Ivory = new(0.94f, 0.92f, 0.85f);
    private static readonly Color Jade = new(0.52f, 0.85f, 0.76f);
    private static readonly Color Brass = new(0.81f, 0.68f, 0.44f);

    public override void _Ready()
    {
        _back = new ColorRect
        {
            Color = Ink,
            MouseFilter = Control.MouseFilterEnum.Stop,
            MouseForcePassScrollEvents = false,
        };
        AddChild(_back);
        _back.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);

        var card = new PanelContainer();
        _back.AddChild(card);
        card.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);
        card.OffsetLeft = FrameInset;
        card.OffsetTop = 32;
        card.OffsetRight = -FrameInset;
        card.OffsetBottom = -32;
        card.AddThemeStyleboxOverride("panel", CardStyle(Slate, Brass));

        var layout = new VBoxContainer();
        layout.AddThemeConstantOverride("separation", 16);
        card.AddChild(layout);

        _title = MakeLabel(24, Brass);
        layout.AddChild(_title);
        layout.AddChild(new HSeparator());

        // Scroll the content, not the header or the key hints. Disable horizontal scrolling so prose
        // always wraps in the current viewport instead of retaining a 1000-pixel minimum width.
        _scroll = new ScrollContainer
        {
            SizeFlagsVertical = Control.SizeFlags.ExpandFill,
            HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled,
            VerticalScrollMode = ScrollContainer.ScrollMode.Reserve,
        };
        layout.AddChild(_scroll);

        _page = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        _page.AddThemeConstantOverride("separation", 20);
        _scroll.AddChild(_page);

        var row = new HBoxContainer();
        row.AddThemeConstantOverride("separation", PortraitGap);
        _page.AddChild(row);

        // A compact monogram is a readable temporary portrait, not a new character design.
        _portrait = new ColorRect
        {
            Color = Slate,
            CustomMinimumSize = new Vector2(PortraitWidth, 152),
            SizeFlagsVertical = Control.SizeFlags.ShrinkBegin,
        };
        row.AddChild(_portrait);
        _monogram = MakeLabel(48, Ivory);
        _monogram.AutowrapMode = TextServer.AutowrapMode.Off;
        _monogram.HorizontalAlignment = HorizontalAlignment.Center;
        _monogram.VerticalAlignment = VerticalAlignment.Center;
        _portrait.AddChild(_monogram);
        _monogram.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);

        var prose = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        prose.AddThemeConstantOverride("separation", 12);
        row.AddChild(prose);
        _speaker = MakeLabel(23, Jade);
        prose.AddChild(_speaker);
        _body = MakeLabel(18, Ivory);
        prose.AddChild(_body);

        _choiceCard = new PanelContainer();
        _choiceCard.AddThemeStyleboxOverride("panel", CardStyle(Ink, Jade));
        _page.AddChild(_choiceCard);
        _choiceLabel = MakeLabel(18, Ivory);
        _choiceCard.AddChild(_choiceLabel);

        layout.AddChild(new HSeparator());
        _footer = MakeLabel(15, Jade);
        layout.AddChild(_footer);

        _back.Resized += UpdateWrapWidths;
        UpdateWrapWidths();
        Visible = false;
    }

    private static StyleBoxFlat CardStyle(Color fill, Color border) => new()
    {
        BgColor = fill,
        BorderColor = border,
        BorderWidthLeft = 1,
        BorderWidthTop = 1,
        BorderWidthRight = 1,
        BorderWidthBottom = 1,
        CornerRadiusTopLeft = 5,
        CornerRadiusTopRight = 5,
        CornerRadiusBottomLeft = 5,
        CornerRadiusBottomRight = 5,
        ContentMarginLeft = CardInset,
        ContentMarginTop = 18,
        ContentMarginRight = CardInset,
        ContentMarginBottom = 18,
    };

    private static Label MakeLabel(int size, Color color)
    {
        var label = new Label { AutowrapMode = TextServer.AutowrapMode.WordSmart };
        label.AddThemeFontSizeOverride("font_size", size);
        label.AddThemeColorOverride("font_color", color);
        return label;
    }

    // Godot 4.8 wrapping Labels require an explicit maximum width (or a propagated maximum).
    // Derive that width from the anchored modal, not from its content; reserve scrollbar space so
    // wrapping and vertical scrollbar visibility cannot feed back into each other.
    private void UpdateWrapWidths()
    {
        var viewportWidth = _back.Size.X > 0 ? _back.Size.X : GetViewport().GetVisibleRect().Size.X;
        var frameWidth = Mathf.Max(1f, viewportWidth - 2 * (FrameInset + CardInset));
        var scrollReserve = _scroll.GetVScrollBar().GetCombinedMinimumSize().X + 8f;
        var pageWidth = Mathf.Max(1f, frameWidth - scrollReserve);
        var proseWidth = Mathf.Max(1f, pageWidth - (_portrait.Visible ? PortraitWidth + PortraitGap : 0));
        _page.CustomMaximumSize = new Vector2(pageWidth, -1);
        _title.CustomMaximumSize = new Vector2(frameWidth, -1);
        _footer.CustomMaximumSize = new Vector2(frameWidth, -1);
        _speaker.CustomMaximumSize = new Vector2(proseWidth, -1);
        _body.CustomMaximumSize = new Vector2(proseWidth, -1);
        _choiceLabel.CustomMaximumSize = new Vector2(Mathf.Max(1f, pageWidth - 2 * CardInset), -1);
    }

    private void Render(string title, string body, string footer, string speaker = "", string options = "")
    {
        _title.Text = title;
        _speaker.Text = speaker;
        _speaker.Visible = speaker.Length > 0;
        _portrait.Visible = _speaker.Visible;
        if (_portrait.Visible)
        {
            _portrait.Color = Color.FromHsv(speaker.Length * 0.13f % 1f, 0.38f, 0.34f);
            _monogram.Text = speaker[..1].ToUpperInvariant();
        }
        _body.Text = body;
        _choiceLabel.Text = options;
        _choiceCard.Visible = options.Length > 0;
        _footer.Text = footer;

        // Settings is read each time a modal page is presented, including after a settings change.
        var large = _boot.Settings.LargeText;
        _title.AddThemeFontSizeOverride("font_size", large ? 28 : 24);
        _speaker.AddThemeFontSizeOverride("font_size", large ? 27 : 23);
        _body.AddThemeFontSizeOverride("font_size", large ? 22 : 18);
        _choiceLabel.AddThemeFontSizeOverride("font_size", large ? 22 : 18);
        _footer.AddThemeFontSizeOverride("font_size", large ? 18 : 15);
        UpdateWrapWidths();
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
        Render("INTERACTION", text,
            (optionText.Length > 0 ? "Number keys choose  ·  " : "") + "Esc closes  ·  Up/Down scroll",
            options: optionText);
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
        _text = $"PLACEHOLDER STORY   (Esc leaves)\n\n{line.Speaker}\n{line.Text}\n\n{optionText}";
        Render("CONVERSATION  ·  PLACEHOLDER STORY", line.Text,
            (optionText.Length > 0 ? "Number keys choose  ·  " : "") + "Esc leaves  ·  Up/Down scroll",
            line.Speaker, optionText);
    }

    private void OpenJournal()
    {
        var story = _boot.Story;
        var known = story.Knowledge.Of(StoryState.Player).Select(id => PrototypeStory.Facts[id]).ToList();
        var parts = new List<string> { "JOURNAL   (J or Esc closes)   placeholder text" };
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

        var bond = story.With(_boot.StoryContext.Companion);
        if (bond.Former is { } stance)
            parts.Add($"\nYour former partner left as: {stance}. They are following their own trail.");

        _talk = null;
        _menu = null;
        _line = null;
        _text = string.Join('\n', parts);
        Render("JOURNAL  ·  PLACEHOLDER TEXT", string.Join('\n', parts.Skip(1)).TrimStart('\n'),
            "J or Esc closes  ·  Up/Down scroll");
        Visible = true;
        GetTree().Paused = true;
    }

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
        else if (_talk is not null && key.Keycode >= Key.Key1 && key.Keycode - Key.Key1 < _choices.Count)
        {
            Pick(_choices[(int)(key.Keycode - Key.Key1)]);
        }

        else if (_menu is not null && key.Keycode >= Key.Key1 && key.Keycode - Key.Key1 < _actions.Count)
        {
            _actions[(int)(key.Keycode - Key.Key1)].Do();
            _boot.Save();
            ShowMenu();
        }

        GetViewport().SetInputAsHandled();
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
