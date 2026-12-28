using System;
using System.Collections.Generic;
using Godot;
using Shardbound.Core.Party;

namespace Shardbound.Game;

/// <summary>A hero's marked circle: after its delay it hits each enemy inside once, then fades.</summary>
public partial class Blast : Node2D
{
    private const float FadeSeconds = 0.2f;

    private Ability _ability = null!;
    private float _left;
    private bool _struck;

    // Read by the sound.
    public bool Landed => _struck;
    public Ability Ability => _ability;

    /// <summary>Told about each enemy hit.</summary>
    public Action<Vitals>? Struck { get; set; }

    public void Place(Vector2 at, Ability ability)
    {
        Position = at;
        _ability = ability;
        _left = ability.Delay;
        // Cleared with the projectiles when a fight ends.
        AddToGroup("projectiles");
    }

    public override void _PhysicsProcess(double delta)
    {
        // Cleared by a restart, but still here until the end of the frame.
        if (IsQueuedForDeletion())
            return;

        QueueRedraw();
        _left -= (float)delta;
        if (_struck)
        {
            if (_left <= 0f)
                QueueFree();
            return;
        }

        if (_left > 0.0001f)
            return;

        _struck = true;
        _left = FadeSeconds;
        foreach (var target in Inside())
        {
            var result = target.Strike(_ability.Action);
            GD.Print($"{_ability.Name} hit {target.ActorId} for {result.Damage}, killed: {result.Killed}");
            Struck?.Invoke(target);
        }
    }

    private List<Vitals> Inside()
    {
        var inside = new List<Vitals>();
        foreach (var node in GetTree().GetNodesInGroup("enemies"))
        {
            var target = node.GetNode<Vitals>("Vitals");
            if (!target.IsDead && GlobalPosition.DistanceTo(target.GlobalPosition) - target.Radius <= _ability.Radius)
                inside.Add(target);
        }

        return inside;
    }

    public override void _Draw()
    {
        // Blue, and never red: red circles are the enemy's.
        var color = new Color(0.45f, 0.85f, 1f);
        var fill = _struck ? 1f : 1f - Mathf.Clamp(_left / Mathf.Max(_ability.Delay, 0.001f), 0f, 1f);
        DrawCircle(Vector2.Zero, _ability.Radius, new Color(color, _struck ? 0.5f : 0.12f));
        DrawCircle(Vector2.Zero, _ability.Radius * fill, new Color(color, 0.15f));
        DrawArc(Vector2.Zero, _ability.Radius, 0, Mathf.Tau, 48, color, 3f);
    }
}
