using System.Collections.Generic;
using System.Linq;
using Godot;
using Shardbound.Core;
using Shardbound.Core.Combat;
using Shardbound.Core.Movement;

namespace Shardbound.Game;

/// <summary>
/// The arena enemy. It marks the ground where it will strike; standing outside the circle when the circle
/// fills avoids the hit. The circle drawn is exactly the area that damages.
/// </summary>
public partial class Brute : Node2D
{
    private static readonly ActionDef Slam =
        new(StableId.Parse("ability.placeholder.slam"), Damage: 25f, Range: 90f, Cooldown: 0f);

    private const float Speed = 150f;
    private const float RepathInterval = 0.25f;

    /// <summary>Radius of the marked area.</summary>
    public float SlamRadius { get; private set; } = 70f;

    private const float NormalHealth = 300f;
    private const float MinibossHealth = 600f;

    public bool Miniboss { get; private set; }

    private float _power = 1f;

    [Export] public bool Aggressive { get; set; } = true;

    private readonly EnemyBrain _brain = new(aggroRange: 420f, attackRange: Slam.Range, windup: 0.8f, recovery: 0.9f);
    private Vitals _vitals = null!;
    private NavigationAgent2D _agent = null!;
    private Node2D _telegraph = null!;
    private float _repathIn;

    // Read by the engine smoke tests.
    public int Phase => (int)_brain.Phase;
    public Vector2 SlamCenter { get; private set; }
    public float WindupProgress => _brain.WindupProgress;

    public override void _Ready()
    {
        _vitals = GetNode<Vitals>("Vitals");
        _agent = GetNode<NavigationAgent2D>("Agent");
        _telegraph = GetNode<Node2D>("../Telegraph");
        _telegraph.Draw += DrawTelegraph;
    }

    /// <summary>The miniboss is the same fighter made bigger: more health and a wider marked area.</summary>
    public void Become(bool miniboss, float power = 1f)
    {
        Miniboss = miniboss;
        _power = power;
        SlamRadius = miniboss ? 110f : 70f;
        Scale = miniboss ? new Vector2(1.5f, 1.5f) : Vector2.One;
        _vitals.MaxHealth = (miniboss ? MinibossHealth : NormalHealth) * power;
        // Clicks and hits use this, so it has to grow with the drawing.
        _vitals.Radius = miniboss ? 33f : 22f;
        _vitals.ResetActor();
        ResetBrain();
    }

    public void ResetBrain()
    {
        _brain.Reset();
        _repathIn = 0f;
        _telegraph.Visible = false;
    }

    public override void _PhysicsProcess(double delta)
    {
        var target = NearestHero();
        var distance = Aggressive && target is not null
            ? GlobalPosition.DistanceTo(target.GlobalPosition)
            : float.MaxValue;
        if (Aggressive && _vitals.Actor.Health < _vitals.Actor.MaxHealth)
            _brain.Alert();

        var order = _brain.Tick((float)delta, distance, !_vitals.IsDead, target is not null);

        if (order == EnemyOrder.StartWindup)
        {
            // The spot is fixed when the warning appears, so moving away works.
            SlamCenter = target!.GlobalPosition;
            _telegraph.GlobalPosition = SlamCenter;
            // Otherwise the warning would visibly slide over from the previous spot.
            _telegraph.ResetPhysicsInterpolation();
        }
        else if (order == EnemyOrder.Strike && CombatRules.Use(_vitals.Actor, Slam) == ActionResult.Ok)
        {
            // The marked area hurts every hero standing in it.
            foreach (var hero in Heroes())
            {
                if (hero.GlobalPosition.DistanceTo(SlamCenter) > SlamRadius)
                    continue;

                var result = hero.Hit(Slam.Damage * _power);
                GD.Print($"slam hit {hero.ActorId} for {result.Damage}, killed: {result.Killed}");
            }
        }

        _telegraph.Visible = _brain.Phase == EnemyPhase.Windup;
        _telegraph.QueueRedraw();

        if (_brain.Phase == EnemyPhase.Chase && target is not null)
            Chase(target.GlobalPosition, (float)delta);
    }

    private IEnumerable<Vitals> Heroes()
    {
        foreach (var node in GetTree().GetNodesInGroup("heroes"))
        {
            var vitals = node.GetNode<Vitals>("Vitals");
            if (!vitals.IsDead)
                yield return vitals;
        }
    }

    private Vitals? NearestHero() =>
        Heroes().MinBy(hero => hero.GlobalPosition.DistanceSquaredTo(GlobalPosition));

    private void Chase(Vector2 goal, float delta)
    {
        // Paths are refreshed a few times a second rather than every step.
        _repathIn -= delta;
        if (_repathIn <= 0f)
        {
            _repathIn = RepathInterval;
            _agent.TargetPosition = goal;
        }

        var next = _agent.GetNextPathPosition();
        var velocity = MovementRules.Toward(
            new(GlobalPosition.X, GlobalPosition.Y), new(next.X, next.Y), Speed, delta);
        GlobalPosition += new Vector2(velocity.X, velocity.Y) * delta;
    }

    private void DrawTelegraph()
    {
        _telegraph.DrawCircle(Vector2.Zero, SlamRadius, new Color(0.95f, 0.3f, 0.2f, 0.25f));
        _telegraph.DrawCircle(Vector2.Zero, SlamRadius * _brain.WindupProgress, new Color(0.95f, 0.3f, 0.2f, 0.4f));
        _telegraph.DrawArc(Vector2.Zero, SlamRadius, 0, Mathf.Tau, 48, new Color(1f, 0.4f, 0.3f), 3f);
    }
}
