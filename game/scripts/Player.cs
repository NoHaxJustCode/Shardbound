using Godot;
using Shardbound.Core.Movement;

namespace Shardbound.Game;

/// <summary>
/// Right-click to move, as in League of Legends. Godot finds the path and handles collision.
/// Q, W, E and R are reserved for abilities.
/// </summary>
public partial class Player : CharacterBody2D
{
    /// <summary>Pixels per second. Provisional; adjust in the inspector.</summary>
    [Export(PropertyHint.Range, "0,1000,10")]
    public float Speed { get; set; } = 260f;

    private Node2D _aim = null!;
    private Node2D _marker = null!;
    private NavigationAgent2D _agent = null!;
    private bool _moving;

    public override void _Ready()
    {
        _aim = GetNode<Node2D>("Aim");
        _agent = GetNode<NavigationAgent2D>("Agent");
        _marker = GetNode<Node2D>("../MoveMarker");
        BindMouse("move_to", MouseButton.Right);
        BindKey("stop", Key.S);
    }

    public override void _PhysicsProcess(double delta)
    {
        // Holding the button keeps steering toward the cursor.
        if (Input.IsActionPressed("move_to"))
            MoveTo(GetGlobalMousePosition());

        if (Input.IsActionJustPressed("stop"))
            Stop();

        if (!_moving)
            return;

        // Asking for the next point also updates the agent's path, so do it before checking for arrival.
        var next = _agent.GetNextPathPosition();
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
    public override void _Process(double delta) =>
        _aim.Rotation = (GetGlobalMousePosition() - GlobalPosition).Angle();

    private void MoveTo(Vector2 point)
    {
        // A click inside a wall or off the map goes to the closest reachable spot.
        var reachable = NavigationServer2D.MapGetClosestPoint(GetWorld2D().NavigationMap, point);
        _agent.TargetPosition = reachable;
        _marker.GlobalPosition = reachable;
        _marker.Visible = true;
        _moving = true;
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
