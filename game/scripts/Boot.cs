using Godot;
using Shardbound.Core;

namespace Shardbound.Game;

public partial class Boot : Node2D
{
    private Player _player = null!;
    private Brute _brute = null!;
    private Label _status = null!;
    private Label _outcome = null!;
    private Vector2 _playerStart;
    private Vector2 _bruteStart;

    public override void _Ready()
    {
        var avatar = StableId.Parse("character.placeholder");
        GD.Print($"Shardbound booted with {avatar}");

        _player = GetNode<Player>("Player");
        _brute = GetNode<Brute>("Brute");
        _status = GetNode<Label>("Hud/Status");
        _outcome = GetNode<Label>("Hud/Outcome");
        _playerStart = _player.Position;
        _bruteStart = _brute.Position;
    }

    public override void _Process(double delta)
    {
        _status.Text = _player.AbilityStatus;

        var lost = _player.GetNode<Vitals>("Vitals").IsDead;
        var won = _brute.GetNode<Vitals>("Vitals").IsDead;
        // A lance still in flight must not turn a defeat into a double knockout.
        if (lost)
            ClearProjectiles();

        _outcome.Visible = lost || won;
        _outcome.Text = lost ? "Defeated. Press Enter to try again." : "Victory. Press Enter to fight again.";
    }

    public override void _UnhandledInput(InputEvent @event)
    {
        if (_outcome.Visible && @event.IsActionPressed("ui_accept") && @event is InputEventKey { Keycode: not Key.Space })
            Restart();
    }

    private void ClearProjectiles()
    {
        foreach (var projectile in GetTree().GetNodesInGroup("projectiles"))
            projectile.QueueFree();
    }

    /// <summary>Puts both fighters back with full health and no leftover orders or projectiles.</summary>
    public void Restart()
    {
        ClearProjectiles();

        _player.Position = _playerStart;
        _brute.Position = _bruteStart;
        _player.GetNode<Vitals>("Vitals").ResetActor();
        _brute.GetNode<Vitals>("Vitals").ResetActor();
        _player.ResetOrders();
        _brute.ResetBrain();
        _player.ResetPhysicsInterpolation();
        _brute.ResetPhysicsInterpolation();
        _outcome.Visible = false;
    }
}
