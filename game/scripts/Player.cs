using Godot;
using Shardbound.Core;
using Shardbound.Core.Combat;
using Shardbound.Core.Movement;

namespace Shardbound.Game;

/// <summary>
/// Right-click to move, as in League of Legends. Godot finds the path and handles collision.
/// Right-click an enemy to walk into range and attack it. Q, W, E and R are reserved for abilities.
/// All tuning values are provisional.
/// </summary>
public partial class Player : CharacterBody2D
{
    /// <summary>Pixels per second.</summary>
    [Export(PropertyHint.Range, "0,1000,10")]
    public float Speed { get; set; } = 260f;

    /// <summary>Seconds between destination updates while the move button is held.</summary>
    [Export(PropertyHint.Range, "0.02,0.5,0.01")]
    public float HeldRetargetInterval { get; set; } = 0.1f;

    /// <summary>Held updates that move the destination by less than this many pixels are ignored.</summary>
    [Export(PropertyHint.Range, "0,50,1")]
    public float MinRetargetDistance { get; set; } = 8f;

    /// <summary>Basic attack. Provisional.</summary>
    private static readonly ActionDef BasicAttack =
        new(StableId.Parse("ability.placeholder.basic"), Damage: 10f, Range: 150f, Cooldown: 0.7f);

    private readonly HeldSteering _steering = new();
    private Vitals _vitals = null!;
    private Vitals? _attackTarget;
    private Line2D _tracer = null!;
    private float _tracerTime;
    private Node2D _aim = null!;
    private Node2D _marker = null!;
    private NavigationAgent2D _agent = null!;
    private bool _moving;

    public override void _Ready()
    {
        _aim = GetNode<Node2D>("Aim");
        _agent = GetNode<NavigationAgent2D>("Agent");
        _marker = GetNode<Node2D>("../MoveMarker");
        _vitals = GetNode<Vitals>("Vitals");
        _tracer = GetNode<Line2D>("../Tracer");
        BindMouse("move_to", MouseButton.Right);
        BindKey("stop", Key.S);
    }

    // Orders are handled as events, in the order they happen, so a tap shorter than a physics tick still
    // counts and the destination is where the cursor was at the moment of the click.
    public override void _UnhandledInput(InputEvent @event)
    {
        if (_vitals.IsDead)
            return;

        if (@event.IsActionPressed("stop"))
        {
            _attackTarget = null;
            _steering.Cancel();
            Stop();
        }
        else if (@event is InputEventMouseButton click && click.IsAction("move_to"))
        {
            if (!click.Pressed)
            {
                _steering.Cancel();
                return;
            }

            var local = (InputEventMouseButton)MakeInputLocal(click);
            var point = ToGlobal(local.Position);
            _attackTarget = EnemyAt(point);
            if (_attackTarget is not null)
            {
                // An attack order must not be overwritten by held steering.
                _steering.Cancel();
                Stop();
                return;
            }

            _steering.Press();
            MoveTo(point, minChange: 0f);
        }
    }

    public override void _PhysicsProcess(double delta)
    {
        FadeTracer((float)delta);
        if (_vitals.IsDead)
        {
            Stop();
            return;
        }

        PursueAttackTarget();

        // The release event can be lost, for example when the window loses focus.
        if (!Input.IsActionPressed("move_to"))
            _steering.Cancel();

        if (_steering.Tick((float)delta, HeldRetargetInterval))
            MoveTo(GetGlobalMousePosition(), MinRetargetDistance);

        if (!_moving)
            return;

        // Asking for the next point also updates the agent's path, so do it before checking for arrival.
        var next = _agent.GetNextPathPosition();

        // The path ends short of the order when the spot cannot be reached, so mark where it really ends.
        _marker.GlobalPosition = _agent.GetFinalPosition();

        if (_agent.IsNavigationFinished())
        {
            Stop();
            return;
        }

        var velocity = MovementRules.Toward(ToRules(GlobalPosition), ToRules(next), Speed, (float)delta);
        Velocity = new Vector2(velocity.X, velocity.Y);
        MoveAndSlide();
    }

    // Runs every rendered frame so the ability aim tracks the cursor without lag.
    public override void _Process(double delta)
    {
        var toCursor = GetGlobalMousePosition() - GlobalPosition;

        // With the cursor on the character there is no direction, so keep the last one.
        if (toCursor.LengthSquared() > 1f)
            _aim.Rotation = toCursor.Angle();
    }

    private void MoveTo(Vector2 point, float minChange)
    {
        // The navigation map is empty until its first synchronisation.
        var map = GetWorld2D().NavigationMap;
        if (NavigationServer2D.MapGetIterationId(map) == 0)
            return;

        // A click inside a wall or off the map goes to the closest walkable spot.
        var target = NavigationServer2D.MapGetClosestPoint(map, point);
        var current = _moving ? _agent.TargetPosition : GlobalPosition;
        if (minChange > 0f && target.DistanceTo(current) < minChange)
            return;

        _agent.TargetPosition = target;
        _marker.GlobalPosition = target;
        _marker.Visible = true;
        _moving = true;
    }

    private void PursueAttackTarget()
    {
        if (_attackTarget is null)
            return;

        if (_attackTarget.IsDead)
        {
            _attackTarget = null;
            Stop();
            return;
        }

        var distance = GlobalPosition.DistanceTo(_attackTarget.GlobalPosition) - _attackTarget.Radius;
        if (distance > BasicAttack.Range)
        {
            MoveTo(_attackTarget.GlobalPosition, MinRetargetDistance);
            return;
        }

        Stop();
        var result = CombatRules.Attack(_vitals.Actor, _attackTarget.Actor, BasicAttack, distance, out var hit);
        if (result != ActionResult.Ok)
            return;

        _attackTarget.ShowHit(hit);
        _tracer.Points = new[] { GlobalPosition, _attackTarget.GlobalPosition };
        _tracer.Visible = true;
        _tracerTime = 0.08f;
    }

    private void FadeTracer(float delta)
    {
        _tracerTime -= delta;
        if (_tracerTime <= 0f)
            _tracer.Visible = false;
    }

    private Vitals? EnemyAt(Vector2 point)
    {
        // A little slack makes moving targets easier to click.
        const float slack = 8f;
        foreach (var node in GetTree().GetNodesInGroup("enemies"))
        {
            var vitals = node.GetNode<Vitals>("Vitals");
            if (!vitals.IsDead && vitals.GlobalPosition.DistanceTo(point) <= vitals.Radius + slack)
                return vitals;
        }

        return null;
    }

    private void Stop()
    {
        _moving = false;
        _marker.Visible = false;
        Velocity = Vector2.Zero;
    }

    private static System.Numerics.Vector2 ToRules(Vector2 v) => new(v.X, v.Y);

    private static void BindKey(string action, Key key) =>
        Bind(action, new InputEventKey { PhysicalKeycode = key });

    private static void BindMouse(string action, MouseButton button) =>
        Bind(action, new InputEventMouseButton { ButtonIndex = button });

    private static void Bind(string action, InputEvent input)
    {
        if (InputMap.HasAction(action))
            return;

        InputMap.AddAction(action);
        InputMap.ActionAddEvent(action, input);
    }
}
