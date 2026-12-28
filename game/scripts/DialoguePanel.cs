using System.Collections.Generic;
using System.Linq;
using Godot;
using Shardbound.Core.Story;

namespace Shardbound.Game;

/// <summary>
/// Conversations and the journal. Replies are picked with number keys, and only legal ones are listed. The game
/// is paused while it is open. Portraits are placeholder blocks.
/// </summary>
public partial class DialoguePanel : CanvasLayer
{
    private readonly Boot _boot;
    private Label _label = null!;
    private ColorRect _portrait = null!;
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
    public string Text => Visible ? _label.Text : "";

    public override void _Ready()
    {
        var back = new ColorRect { Color = new Color(0.05f, 0.06f, 0.09f) };
        back.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        AddChild(back);
        _portrait = new ColorRect { Position = new Vector2(40, 60), Size = new Vector2(160, 200) };
        AddChild(_portrait);
        _label = new Label
        {
            Position = new Vector2(230, 40),
            CustomMinimumSize = new Vector2(1000, 0),
            AutowrapMode = TextServer.AutowrapMode.WordSmart,
        };
        _label.AddThemeFontSizeOverride("font_size", 18);
        AddChild(_label);
        Visible = false;
    }

    /// <summary>A board of actions. The page is rebuilt after each one, so it always shows current state.</summary>
    public void OpenMenu(System.Func<(string Text, IReadOnlyList<(string Label, System.Action Do)> Actions)> page)
    {
        _talk = null;
        _menu = page;
        _portrait.Visible = false;
        ShowMenu();
        Visible = true;
        GetTree().Paused = true;
    }

    private void ShowMenu()
    {
        var (text, actions) = _menu!();
        _actions = actions;
        var options = actions.Select((a, i) => $"{i + 1}. {a.Label}");
        _label.Text = $"{text}\n\n{string.Join('\n', options)}\n\n(Esc closes)";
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
        _portrait.Visible = true;
        _portrait.Color = Color.FromHsv(line.Speaker.Length * 0.13f % 1f, 0.4f, 0.55f);
        var options = _choices.Select((choice, i) => $"{i + 1}. {choice.Text}");
        _label.Text = $"PLACEHOLDER STORY   (Esc leaves)\n\n{line.Speaker}\n{line.Text}\n\n{string.Join('\n', options)}";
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
        _portrait.Visible = false;
        _label.Text = string.Join('\n', parts);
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
