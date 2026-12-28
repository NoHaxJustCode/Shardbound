using System.Collections.Generic;
using Godot;
using Shardbound.Core.Combat;

namespace Shardbound.Game;

/// <summary>A piercing skillshot: hits each enemy it crosses once, and stops at walls or at full range.</summary>
public partial class Projectile : Node2D
{
    private const float Width = 14f;

    private readonly HashSet<Vitals> _hit = new();
    private Vector2 _direction;
    private float _speed;
    private float _remaining;
    private float _damage;
    private Rid _ignore;

    public void Launch(Vector2 origin, Vector2 direction, float speed, float range, float damage, Rid ignore)
    {
        Position = origin;
        Rotation = direction.Angle();
        _direction = direction;
        _speed = speed;
        _remaining = range;
        _damage = damage;
        _ignore = ignore;
        AddToGroup("projectiles");
    }

    public override void _PhysicsProcess(double delta)
    {
        var step = Mathf.Min(_speed * (float)delta, _remaining);
        var from = GlobalPosition;
        var to = from + _direction * step;

        var query = PhysicsRayQueryParameters2D.Create(from, to, exclude: new Godot.Collections.Array<Rid> { _ignore });
        var wall = GetWorld2D().DirectSpaceState.IntersectRay(query);
        if (wall.Count > 0)
            to = (Vector2)wall["position"];

        foreach (var node in GetTree().GetNodesInGroup("enemies"))
        {
            var target = node.GetNode<Vitals>("Vitals");
            if (target.IsDead || _hit.Contains(target))
                continue;

            var center = target.GlobalPosition;
            if (!Skillshot.Sweeps(new(from.X, from.Y), new(to.X, to.Y), new(center.X, center.Y), target.Radius + Width / 2))
                continue;

            _hit.Add(target);
            var result = target.Hit(_damage);
            GD.Print($"lance hit {target.ActorId} for {result.Damage}, killed: {result.Killed}");
        }

        GlobalPosition = to;
        _remaining -= step;
        if (wall.Count > 0 || _remaining <= 0f)
            QueueFree();
    }

    public override void _Draw() => DrawRect(new Rect2(-18, -Width / 2, 36, Width), new Color(0.7f, 0.85f, 1f));
}
