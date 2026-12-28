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

    /// <summary>Q: a piercing lance fired toward the cursor. Provisional; no character kit is implied.</summary>
    private static readonly ActionDef Lance =
        new(StableId.Parse("ability.placeholder.lance"), Damage: 20f, Range: 450f, Cooldown: 3f, Cost: 30f);

    /// <summary>Space: a short dash toward the cursor.</summary>
    private static readonly ActionDef Dodge =
        new(StableId.Parse("ability.placeholder.dodge"), Damage: 0f, Range: 140f, Cooldown: 2f);

    private const float LanceSpeed = 800f;
    private const float DodgeSeconds = 0.15f;

    private float _dodgeLeft;
    private Vector2 _dodgeDirection;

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
        BindKey("ability_q", Key.Q);
        BindKey("dodge", Key.Space);
    }

    // Orders are handled as events, in the order they happen, so a tap shorter than a physics tick still
    // counts and the destination is where the cursor was at the moment of the click.
    public override void _UnhandledInput(InputEvent @event)
    {
        if (_vitals.IsDead)
            return;

        if (@event.IsActionPressed("ability_q"))
        {
            CastLance();
        }
        else if (@event.IsActionPressed("dodge"))
        {
            StartDodge();
        }
        else if (@event.IsActionPressed("stop"))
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

        if (_dodgeLeft > 0f)
        {
            // Only the part of this step that is still inside the dodge, so the distance is exact.
            var step = Mathf.Min(_dodgeLeft, (float)delta);
            _dodgeLeft -= (float)delta;
            Velocity = _dodgeDirection * (Dodge.Range / DodgeSeconds) * (step / (float)delta);
            MoveAndSlide();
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

    /// <summary>Text for the HUD: whether Q and Space are ready.</summary>
    public string AbilityStatus => $"Q lance: {Describe(Lance)}    Space dodge: {Describe(Dodge)}";

    private string Describe(ActionDef action) => CombatRules.CanUse(_vitals.Actor, action) switch
    {
        ActionResult.Ok => "ready",
        ActionResult.OnCooldown => $"{_vitals.Actor.CooldownRemaining(action.Id):0.0} s",
        ActionResult.NotEnoughResource => "no mana",
        _ => "-",
    };

    /// <summary>Drops every order, for a restart.</summary>
    public void ResetOrders()
    {
        _attackTarget = null;
        _dodgeLeft = 0f;
        _steering.Cancel();
        Stop();
        _tracer.Visible = false;
    }

    private Vector2 AimDirection() => Vector2.Right.Rotated(_aim.Rotation);

    private void CastLance()
    {
        var toCursor = GetGlobalMousePosition() - GlobalPosition;
        var direction = toCursor.LengthSquared() > 1f ? toCursor.Normalized() : AimDirection();
        if (CombatRules.Use(_vitals.Actor, Lance) != ActionResult.Ok)
            return;

        // A miss still costs mana and cooldown.
        var projectile = new Projectile();
        projectile.Launch(GlobalPosition, direction, LanceSpeed, Lance.Range, Lance.Damage, GetRid());
        GetParent().AddChild(projectile);
        projectile.ResetPhysicsInterpolation();
    }

    private void StartDodge()
    {
        var toCursor = GetGlobalMousePosition() - GlobalPosition;
        var direction = toCursor.LengthSquared() > 1f ? toCursor.Normalized() : AimDirection();
        if (CombatRules.Use(_vitals.Actor, Dodge) != ActionResult.Ok)
            return;

        // A still-held move button keeps steering after the dodge; only the current orders are dropped.
        _attackTarget = null;
        Stop();
        _dodgeDirection = direction;
        _dodgeLeft = DodgeSeconds;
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
