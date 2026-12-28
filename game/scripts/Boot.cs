using System.Collections.Generic;
using Godot;
using Shardbound.Core;
using Shardbound.Core.Party;

namespace Shardbound.Game;

/// <summary>
/// The arena session: who is in the party, who is controlled, and winning, losing and restarting.
/// F1 picks which prototype you are, F2 adds or removes the other one as partner, Tab swaps control.
/// These keys are placeholders for a proper selection screen.
/// </summary>
public partial class Boot : Node2D
{
    private static readonly HashSet<StableId> Roster = new() { Kit.Lancer.Id, Kit.Blade.Id };

    private Player _player = null!;
    private Player _partner = null!;
    private Brute _brute = null!;
    private Camera2D _camera = null!;
    private Node2D _marker = null!;
    private Label _status = null!;
    private Label _outcome = null!;
    private Vector2 _playerStart;
    private Vector2 _bruteStart;
    private Kit _hero = Kit.Lancer;
    private PartyState _party = new(Kit.Lancer.Id, Roster);

    // Read by the engine smoke tests.
    public bool HasPartner => _party.Partner is not null;
    public bool ControllingPartner => _party.Controlled != _party.Protagonist;

    public override void _Ready()
    {
        _player = GetNode<Player>("Player");
        _partner = GetNode<Player>("Partner");
        _brute = GetNode<Brute>("Brute");
        _camera = GetNode<Camera2D>("Player/Camera");
        _marker = GetNode<Node2D>("MoveMarker");
        _status = GetNode<Label>("Hud/Status");
        _outcome = GetNode<Label>("Hud/Outcome");
        _playerStart = _player.Position;
        _bruteStart = _brute.Position;
        NewRun(Kit.Lancer, withPartner: false);
        GD.Print($"Shardbound booted with {_party.Protagonist}");
    }

    /// <summary>A different protagonist is a different run: the identity never changes within one.</summary>
    public void ChooseHero(bool blade)
    {
        NewRun(blade ? Kit.Blade : Kit.Lancer, HasPartner);
    }

    private void NewRun(Kit hero, bool withPartner)
    {
        _hero = hero;
        _party = new PartyState(hero.Id, Roster);
        if (withPartner)
            _party.Recruit(Companion.Id);
        Restart();
    }

    private Kit Companion => _hero == Kit.Lancer ? Kit.Blade : Kit.Lancer;

    /// <summary>Changing the party starts the fight over, so it cannot be used to heal or to undo a defeat.</summary>
    public void TogglePartner()
    {
        if (_outcome.Visible)
            return;

        if (HasPartner)
            _party.Depart();
        else
            _party.Recruit(Companion.Id);

        Restart();
    }

    public void SwapControl()
    {
        // Nobody swaps onto a fallen fighter.
        var next = ControllingPartner ? _player : _partner;
        if (!HasPartner || next.Vitals.IsDead)
            return;

        if (_party.Swap() == PartyResult.Ok)
            ApplyControl();
    }

    private void ShowPartner()
    {
        _partner.Visible = HasPartner;
        _partner.ProcessMode = HasPartner ? ProcessModeEnum.Inherit : ProcessModeEnum.Disabled;
        if (HasPartner && !_partner.IsInGroup("heroes"))
            _partner.AddToGroup("heroes");
        else if (!HasPartner && _partner.IsInGroup("heroes"))
            _partner.RemoveFromGroup("heroes");
    }

    private void ApplyControl()
    {
        var active = ControllingPartner ? _partner : _player;
        var idle = ControllingPartner ? _player : _partner;
        if (active.Controlled && !idle.Controlled)
            return;

        // Orders given by hand or by the AI do not carry across a change of control.
        idle.DropOrders();
        active.DropOrders();
        idle.Controlled = false;
        active.Controlled = true;
        _marker.Visible = false;

        if (_camera.GetParent() != active)
        {
            _camera.Reparent(active, keepGlobalTransform: false);
            _camera.ResetPhysicsInterpolation();
        }
    }

    public override void _PhysicsProcess(double delta)
    {
        _party.Advance((float)delta);

        // If the controlled fighter falls, control passes to the survivor without waiting.
        var active = ControllingPartner ? _partner : _player;
        var other = ControllingPartner ? _player : _partner;
        if (HasPartner && active.Vitals.IsDead && !other.Vitals.IsDead && _party.Swap(forced: true) == PartyResult.Ok)
            ApplyControl();
    }

    public override void _Process(double delta)
    {
        var active = ControllingPartner ? _partner : _player;
        var party = HasPartner ? $"with {Companion.Name}" : "solo";
        var swap = !HasPartner ? ""
            : _party.SwapRemaining > 0f ? $"    Tab swap: {_party.SwapRemaining:0.0} s"
            : "    Tab swap: ready";
        _status.Text = $"You: {(ControllingPartner ? Companion : _hero).Name} ({party})    {active.AbilityStatus}{swap}";

        var lost = _player.Vitals.IsDead && (!HasPartner || _partner.Vitals.IsDead);
        var won = _brute.GetNode<Vitals>("Vitals").IsDead;
        // A lance still in flight must not turn a defeat into a double knockout.
        if (lost)
            ClearProjectiles();

        _outcome.Visible = lost || won;
        _outcome.Text = lost ? "Defeated. Press Enter to try again." : "Victory. Press Enter to fight again.";
    }

    public override void _UnhandledInput(InputEvent @event)
    {
        if (@event is not InputEventKey { Pressed: true, Echo: false } key)
            return;

        switch (key.Keycode)
        {
            case Key.F1:
                ChooseHero(_hero == Kit.Lancer);
                break;
            case Key.F2:
                TogglePartner();
                break;
            case Key.Tab:
                SwapControl();
                break;
            case Key.Enter or Key.KpEnter when _outcome.Visible:
                Restart();
                break;
        }
    }

    private void ClearProjectiles()
    {
        foreach (var projectile in GetTree().GetNodesInGroup("projectiles"))
            projectile.QueueFree();
    }

    /// <summary>Same party, everyone back at the start with full health and no leftover orders.</summary>
    public void Restart()
    {
        ClearProjectiles();

        // A fresh fight: same members, control on the protagonist, no swap cooldown.
        var hadPartner = HasPartner;
        _party = new PartyState(_hero.Id, Roster);
        if (hadPartner)
            _party.Recruit(Companion.Id);

        _player.Position = _playerStart;
        _partner.Position = _playerStart + new Vector2(-70, 0);
        _brute.Position = _bruteStart;
        _player.Configure(_hero);
        _partner.Configure(Companion);
        _brute.GetNode<Vitals>("Vitals").ResetActor();
        _brute.ResetBrain();
        ShowPartner();
        ApplyControl();
        _player.ResetPhysicsInterpolation();
        _partner.ResetPhysicsInterpolation();
        _brute.ResetPhysicsInterpolation();
        _outcome.Visible = false;
    }
}
