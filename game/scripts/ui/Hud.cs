using Godot;

namespace Shardbound.Game;

/// <summary>
/// The combat interface: party top left, enemy top centre, place and goal top right, actions along the bottom.
/// It never takes mouse input, so clicking through it still moves and attacks.
/// </summary>
public partial class Hud : UiPage
{
    private const float Margin = 14f;
    private static readonly Color Back = new(Ui.Slate, 0.88f);

    public void Show(HudState s)
    {
        Begin();
        var scale = s.LargeText ? 1.18f : 1f;
        DrawParty(s, scale);
        if (s.Enemy is { } enemy)
            DrawEnemy(enemy, scale);
        DrawPlace(s, scale);
        if (s.Pointer is { } pointer && !s.FightOver)
            DrawPointer(pointer, scale);
        DrawScreens(s, scale);
        var top = DrawActions(s, scale);
        // The result panel has the middle of the screen to itself once a fight ends.
        if (!s.FightOver)
            DrawMessages(s, scale, top);
    }

    /// <summary>Circles the hero, who is always in the middle of the view.</summary>
    private void DrawPointer(HudPointer pointer, float scale)
    {
        Place(Size / 2, scale);
        var forward = Vector2.Right.Rotated(pointer.Angle);
        var side = forward.Orthogonal();
        var tip = forward * 168f;
        Shape(new[] { tip + forward * 6, tip - forward * 26 + side * 17, tip - forward * 16, tip - forward * 26 - side * 17 }, new Color(Ui.Deep, 0.85f));
        Shape(new[] { tip, tip - forward * 22 + side * 12, tip - forward * 14, tip - forward * 22 - side * 12 }, Ui.Jade);
        var width = Ui.Bold.GetStringSize(pointer.Name, HorizontalAlignment.Left, -1, 15).X + 18;
        // Clear of the arrow whichever way it points.
        var at = forward * (136f - Mathf.Abs(forward.X) * width / 2 - Mathf.Abs(forward.Y) * 12f) - new Vector2(width / 2, 12);
        Frame(new Rect2(at, new Vector2(width, 24)), Back, new Color(Ui.Jade, 0.5f), 6, 1);
        Text(Ui.Bold, pointer.Name, at + new Vector2(0, 3), 15, Ui.Ivory, width, HorizontalAlignment.Center);
    }

    private void DrawParty(HudState s, float scale)
    {
        for (var i = 0; i < s.Party.Count; i++)
        {
            var f = s.Party[i];
            Place(new Vector2(Margin, Margin + i * 66 * scale), scale);
            var fallen = f.Health <= 0f;
            Frame(new Rect2(18, 0, 292, 58), Back, f.Controlled ? Ui.Brass : new Color(Ui.Brass, 0.45f), 12);
            Frame(new Rect2(8, 3, 52, 52), Ui.Deep, f.Controlled ? Ui.Jade : new Color(Ui.Brass, 0.6f), 16);
            var tint = f.Lance ? Ui.Jade : Ui.Amber;
            Symbol(f.Lance ? Icon.Lance : Icon.Blade, new Vector2(34, 29), 30, fallen ? new Color(Ui.Muted, 0.5f) : tint);
            if (f.Controlled)
                Diamond(new Vector2(8, 29), 6, Ui.Jade);

            Text(Ui.Title, f.Name, new Vector2(70, 5), 19, fallen ? Ui.Muted : Ui.Ivory, 88);
            Text(Ui.Body, fallen ? "Fallen" : f.Controlled ? "You" : "Partner", new Vector2(70, 31), 14,
                fallen ? Ui.Crimson : f.Controlled ? Ui.Jade : Ui.Muted, 88);
            Bar(new Rect2(144, 14, 92, 11), f.Health / f.MaxHealth, Ui.Leaf);
            Text(Ui.Bold, $"{Mathf.Ceil(f.Health):0}/{f.MaxHealth:0}", new Vector2(238, 10), 14, Ui.Ivory, 64, HorizontalAlignment.Right);
            if (f.MaxResource <= 0f)
                continue;

            Bar(new Rect2(144, 36, 92, 8), f.Resource / f.MaxResource, f.Echo ? Ui.Amber : Ui.Sky);
            Text(Ui.Body, $"{Mathf.Floor(f.Resource):0}/{f.MaxResource:0}", new Vector2(238, 31), 14, Ui.Muted, 64, HorizontalAlignment.Right);
        }
    }

    private void DrawEnemy(HudEnemy enemy, float scale)
    {
        const float width = 400f;
        Place(new Vector2(Size.X / 2 - width / 2 * scale, 10), scale);
        Frame(new Rect2(95, 0, 210, 30), Back, Ui.Brass, 10);
        Text(Ui.Title, enemy.Phase > 0 ? $"{enemy.Name}  ·  phase {enemy.Phase}" : enemy.Name,
            new Vector2(100, 2), 18, Ui.Ivory, 200, HorizontalAlignment.Center);
        Frame(new Rect2(0, 29, width, 23), Back, Ui.Brass, 9);
        Bar(new Rect2(6, 34, width - 12, 13), enemy.Health / enemy.MaxHealth, Ui.Crimson);
        Text(Ui.Bold, $"{Mathf.Ceil(enemy.Health):0} / {enemy.MaxHealth:0}", new Vector2(0, 32), 13, Ui.Ivory, width, HorizontalAlignment.Center);
    }

    private void DrawPlace(HudState s, float scale)
    {
        const float width = 236f;
        var goal = s.Goal.Length > 0 ? Ui.Body.GetMultilineStringSize(s.Goal, HorizontalAlignment.Left, width - 44, 16).Y + 4 : 0f;
        var height = 58f + goal + (s.Unbanked > 0 ? 23 : 0);
        Place(new Vector2(Size.X - Margin - width * scale, Margin), scale);
        Frame(new Rect2(0, 0, width, height), Back, Ui.Brass, 12);
        Diamond(new Vector2(20, 19), 6, Ui.Jade, filled: false);
        Text(Ui.Title, s.Place, new Vector2(34, 5), 19, Ui.Ivory, width - 44);
        Text(Ui.Body, s.Clock, new Vector2(34, 31), 14, Ui.Muted, width - 44);
        var y = 53f;
        if (s.Goal.Length > 0)
        {
            Frame(new Rect2(14, y + 3, 13, 13), Ui.Deep, s.GoalDone ? Ui.Jade : Ui.Muted, 2, 1);
            if (s.GoalDone)
                Symbol(Icon.Check, new Vector2(20.5f, y + 9.5f), 11, Ui.Jade);
            Wrapped(Ui.Body, s.Goal, new Vector2(34, y), 16, s.GoalDone ? Ui.Muted : Ui.Ivory, width - 44);
            y += goal;
        }

        if (s.Unbanked > 0)
        {
            Symbol(Icon.Warning, new Vector2(20, y + 10), 15, Ui.Amber);
            Text(Ui.Bold, $"Unbanked finds: {s.Unbanked}", new Vector2(34, y), 16, Ui.Amber, width - 44);
        }
    }

    private void DrawScreens(HudState s, float scale)
    {
        var rows = new[] { ("I", "Gear"), ("J", "Journal"), ("Esc", "Settings") };
        for (var i = 0; i < rows.Length; i++)
        {
            Place(new Vector2(Margin, Size.Y - Margin - (rows.Length - i) * 35 * scale + 5 * scale), scale);
            Frame(new Rect2(0, 0, 116, 30), Back, new Color(Ui.Brass, 0.5f), 7, 1);
            var cap = Keycap(rows[i].Item1, new Vector2(4, 3.5f), size: 13);
            Text(Ui.Body, rows[i].Item2, new Vector2(cap + 12, 5), 16, Ui.Ivory, 104 - cap);
        }

        const float width = 172f;
        var tests = new[] { "Test keys: F1 hero", "F2 partner, F3 miniboss", "T talk to partner" };
        Place(new Vector2(Size.X - Margin - width * scale, Size.Y - Margin - 66 * scale), scale);
        Frame(new Rect2(0, 0, width, 66), Back, new Color(Ui.Brass, 0.3f), 7, 1);
        for (var i = 0; i < tests.Length; i++)
            Text(Ui.Body, tests[i], new Vector2(8, 5 + i * 19), 14, Ui.Muted, width - 16, HorizontalAlignment.Right);
    }

    /// <summary>Returns the height of the bar's top edge.</summary>
    private float DrawActions(HudState s, float scale)
    {
        const float width = 640f;
        const float height = 74f;
        var top = Size.Y - Margin - height * scale;
        Place(new Vector2(Size.X / 2 - width / 2 * scale, top), scale);
        Frame(new Rect2(0, 0, width, height), Back, Ui.Brass, 16);

        // Swap.
        var swapReady = s.Swap is { State: HudReady.Ready };
        Keycap("Tab", new Vector2(18, 14), swapReady, 14);
        Text(Ui.Body, "Switch", new Vector2(18, 43), 15, swapReady ? Ui.Ivory : new Color(Ui.Muted, 0.7f), 56);
        Rule(new Vector2(80, 12), new Vector2(80, height - 12), new Color(Ui.Brass, 0.4f));

        // The one skill there is.
        var ready = s.Skill.State == HudReady.Ready;
        Frame(new Rect2(92, 8, 208, 58), ready ? new Color(0.1f, 0.24f, 0.22f) : Ui.Deep, ready ? Ui.Jade : new Color(Ui.Brass, 0.5f), 10);
        Symbol(s.Skill.Name == "Lance" ? Icon.Lance : Icon.Blade, new Vector2(142, 38), 36, ready ? Ui.Jade : new Color(Ui.Muted, 0.6f));
        Keycap(s.Skill.Key, new Vector2(97, 12), size: 13);
        Text(Ui.Title, s.Skill.Name, new Vector2(170, 10), 19, Ui.Ivory, 80);
        DrawReadiness(s.Skill, new Rect2(170, 47, 120, 8), new Vector2(222, 14), 68);

        // Not designed yet, so shown as locked rather than as something that failed.
        var x = 312f;
        foreach (var key in s.LockedKeys)
        {
            Frame(new Rect2(x, 11, 52, 52), new Color(Ui.Deep, 0.7f), new Color(Ui.Muted, 0.35f), 8, 1);
            Symbol(Icon.Locked, new Vector2(x + 29, 40), 24, new Color(Ui.Muted, 0.45f));
            Text(Ui.Bold, key, new Vector2(x + 6, 12), 13, new Color(Ui.Muted, 0.8f));
            x += 58;
        }

        Rule(new Vector2(492, 12), new Vector2(492, height - 12), new Color(Ui.Brass, 0.4f));
        var dodge = s.Dodge.State == HudReady.Ready;
        Keycap(s.Dodge.Key, new Vector2(504, 11), dodge, 14);
        Text(Ui.Body, s.Dodge.Name, new Vector2(504, 37), 16, dodge ? Ui.Ivory : Ui.Muted, 60);
        DrawReadiness(s.Dodge, new Rect2(504, 58, 118, 7), new Vector2(562, 38), 60);
        return top;
    }

    /// <summary>Words as well as colour, so readiness never rests on hue alone.</summary>
    private void DrawReadiness(HudAction action, Rect2 bar, Vector2 at, float width)
    {
        var (word, color) = action.State switch
        {
            HudReady.Ready => ("Ready", Ui.Jade),
            HudReady.Cooling => ($"{action.Left:0.0}s", Ui.Ivory),
            HudReady.NoResource => ("Low", Ui.Amber),
            _ => ("", Ui.Muted),
        };
        Text(Ui.Bold, word, at, 14, color, width, HorizontalAlignment.Right);
        var share = action.State == HudReady.Cooling && action.Cooldown > 0f ? 1f - action.Left / action.Cooldown
            : action.State == HudReady.Ready ? 1f : 0f;
        Bar(bar, share, action.State == HudReady.Ready ? Ui.Jade : Ui.Sky);
    }

    private void DrawMessages(HudState s, float scale, float bottom)
    {
        if (s.Prompt.Length > 0)
        {
            var width = Ui.Bold.GetStringSize(s.Prompt, HorizontalAlignment.Left, -1, 17).X + 54;
            Place(new Vector2(Size.X / 2 - width / 2 * scale, bottom - 42 * scale), scale);
            Frame(new Rect2(0, 0, width, 34), Back, Ui.Jade, 8);
            Keycap("F", new Vector2(6, 5), size: 14);
            Text(Ui.Bold, s.Prompt, new Vector2(40, 6), 17, Ui.Ivory);
            bottom -= 42 * scale;
        }

        // A save problem stays up for the whole session, above whatever else is said.
        foreach (var (text, edge) in new[] { (s.Notice, Ui.Brass), (s.Problem, Ui.Amber) })
        {
            if (text.Length == 0)
                continue;

            const float most = 560f;
            var width = Mathf.Min(most, Ui.Body.GetStringSize(text, HorizontalAlignment.Left, -1, 17).X + 2);
            var height = Ui.Body.GetMultilineStringSize(text, HorizontalAlignment.Left, width, 17).Y;
            Place(new Vector2(Size.X / 2 - (width / 2 + 16) * scale, bottom - (height + 22) * scale), scale);
            Frame(new Rect2(0, 0, width + 32, height + 14), Back, new Color(edge, 0.7f), 8, 1);
            Wrapped(Ui.Body, text, new Vector2(16, 7), 17, Ui.Ivory, width);
            bottom -= (height + 22) * scale;
        }
    }
}
