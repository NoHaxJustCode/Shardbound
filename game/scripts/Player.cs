using Godot;
using Shardbound.Core;
using Shardbound.Core.Combat;
using Shardbound.Core.Content;
using Shardbound.Core.Items;
using Shardbound.Core.Movement;
using Shardbound.Core.Party;

namespace Shardbound.Game;

/// <summary>
/// A party member. While controlled: right-click to move, as in League of Legends. Otherwise the partner AI
/// drives it through the same actions. Godot finds the path and handles collision.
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

    /// <summary>Space: a short dash toward the cursor.</summary>
    private static readonly ActionDef Dodge =
        new(StableId.Parse("ability.placeholder.dodge"), Damage: 0f, Range: 140f, Cooldown: 2f);

    private const float RepathInterval = 0.25f;

    private Procs _procs = new(System.Array.Empty<EnchantDef>());

    /// <summary>How far through an enemy wind-up the partner reacts, so it is not instant.</summary>
    private const float PartnerReaction = 0.4f;

    private const float LanceSpeed = 800f;
    private const float DodgeSeconds = 0.15f;

    private float _dodgeLeft;
    private Vector2 _dodgeDirection;

    private float _ringTime;
    private float _repathIn;

    // The figures are drawn off centre (the weapon reaches forward), with their feet near the bottom.
    private static readonly Vector2 PictureSize = new(124, 92);
    private static readonly Vector2 SwordPictureSize = new(124, 98);
    private const float FeetBelow = 18f;

    private Sprite2D _picture = null!;
    private Vector2 _pictureCentre;
    private float _stride;

    private readonly HeldSteering _steering = new();
    private Vitals _vitals = null!;
    private Vitals? _attackTarget;
    private Line2D _tracer = null!;
    private float _tracerTime;
    private Node2D _aim = null!;
    private Node2D _marker = null!;
    private NavigationAgent2D _agent = null!;
    private bool _moving;

    public Kit Kit { get; private set; } = Kit.Lancer;

    /// <summary>True for the one hero that takes the player's input. Set by the party.</summary>
    public bool Controlled { get; set; }

    /// <summary>Lets the partner AI drive even the controlled hero. Used by tests and tuning runs.</summary>
    public bool Autopilot { get; set; }

    public Vitals Vitals => _vitals;

    public override void _Ready()
    {
        _aim = GetNode<Node2D>("Aim");
        _agent = GetNode<NavigationAgent2D>("Agent");
        _marker = GetNode<Node2D>("../MoveMarker");
        _vitals = GetNode<Vitals>("Vitals");
        _picture = new Sprite2D { TextureFilter = TextureFilterEnum.LinearWithMipmaps, Visible = false };
        AddChild(_picture);
        // Where the plain body sits, so the aim pointer and health bar still draw on top.
        MoveChild(_picture, GetNode("Body").GetIndex() + 1);
        _tracer = new Line2D
        {
            TopLevel = true,
            Visible = false,
            Width = 4f,
            DefaultColor = new Color(1f, 0.95f, 0.7f),
            PhysicsInterpolationMode = PhysicsInterpolationModeEnum.Off,
        };
        AddChild(_tracer);
        BindMouse("move_to", MouseButton.Right);
        BindKey("stop", Key.S);
        BindKey("ability_q", Key.Q);
        BindKey("dodge", Key.Space);
    }

    // Orders are handled as events, in the order they happen, so a tap shorter than a physics tick still
    // counts and the destination is where the cursor was at the moment of the click.
    public override void _UnhandledInput(InputEvent @event)
    {
        if (!Controlled || _vitals.IsDead)
            return;

        if (@event.IsActionPressed("ability_q"))
        {
            var toCursor = GetGlobalMousePosition() - GlobalPosition;
            CastSkill(toCursor.LengthSquared() > 1f ? toCursor.Normalized() : AimDirection());
        }
        else if (@event.IsActionPressed("dodge"))
        {
            var toCursor = GetGlobalMousePosition() - GlobalPosition;
            StartDodge(toCursor.LengthSquared() > 1f ? toCursor.Normalized() : AimDirection());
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
        FadeEffects((float)delta);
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

        if (!Controlled || Autopilot)
        {
            RunPartner((float)delta);
            FollowPath((float)delta);
            return;
        }

        PursueAttackTarget();

        // The release event can be lost, for example when the window loses focus.
        if (!Input.IsActionPressed("move_to"))
            _steering.Cancel();

        if (_steering.Tick((float)delta, HeldRetargetInterval))
            MoveTo(GetGlobalMousePosition(), MinRetargetDistance);

        FollowPath((float)delta);
    }

    private void FollowPath(float delta)
    {
        if (!_moving)
            return;

        // Asking for the next point also updates the agent's path, so do it before checking for arrival.
        var next = _agent.GetNextPathPosition();

        // The path ends short of the order when the spot cannot be reached, so mark where it really ends.
        if (Controlled)
            _marker.GlobalPosition = _agent.GetFinalPosition();

        if (_agent.IsNavigationFinished())
        {
            Stop();
            return;
        }

        var velocity = MovementRules.Toward(ToRules(GlobalPosition), ToRules(next), Speed, delta);
        Velocity = new Vector2(velocity.X, velocity.Y);
        MoveAndSlide();
    }

    // Runs every rendered frame so the ability aim tracks the cursor without lag.
    public override void _Process(double delta)
    {
        // Whoever stands lower on the screen is drawn in front.
        ZIndex = (int)GlobalPosition.Y;
        Animate((float)delta);
        _aim.Visible = Controlled;
        if (!Controlled)
            return;

        var toCursor = GetGlobalMousePosition() - GlobalPosition;

        // With the cursor on the character there is no direction, so keep the last one.
        if (toCursor.LengthSquared() > 1f)
            _aim.Rotation = toCursor.Angle();
    }

    /// <summary>Faces the way of travel, or the cursor while standing, with a small step bounce.</summary>
    private void Animate(float delta)
    {
        if (_vitals.IsDead)
            return;

        var walking = _moving;
        var look = walking ? Velocity.X : Controlled ? GetGlobalMousePosition().X - GlobalPosition.X : 0f;
        if (Mathf.Abs(look) > 4f)
            _picture.FlipH = look < 0f;

        _stride = walking ? _stride + delta * 16f : 0f;
        var forward = _picture.FlipH ? -1f : 1f;
        _picture.Position = new Vector2(_pictureCentre.X * forward,
            _pictureCentre.Y + FeetBelow - Mathf.Abs(Mathf.Sin(_stride)) * 2f);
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
        if (Controlled)
        {
            _marker.GlobalPosition = target;
            _marker.Visible = true;
        }

        _moving = true;
    }

    /// <summary>Takes a kit and restores the fighter to full. Starting a new fight only.</summary>
    public void Configure(Kit kit, Procs? procs = null)
    {
        Kit = kit;
        _procs = procs ?? new Procs(System.Array.Empty<EnchantDef>());
        ProcCount = 0;
        _vitals.ActorId = kit.Id.Value;
        _vitals.MaxHealth = kit.MaxHealth;
        _vitals.MaxResource = kit.MaxResource;
        _vitals.ResourcePerSecond = kit.ResourcePerSecond;
        _vitals.StartsEmpty = kit.StartsEmpty;
        _vitals.ResetActor();
        GetNode<Polygon2D>("Body").Color = kit.Shape == SkillShape.Line
            ? new Color(0.2f, 0.75f, 0.7f)
            : new Color(0.85f, 0.65f, 0.25f);
        var texture = Art.Load(kit.Shape == SkillShape.Line ? "lancer" : "blade");
        if (texture is not null)
        {
            var lance = kit.Shape == SkillShape.Line;
            Art.Show(_picture, texture, lance ? PictureSize : SwordPictureSize);
            _pictureCentre = lance ? new Vector2(12f, -38f) : new Vector2(12f, -41f);
            _vitals.Lift = lance ? 76f : 80f;
        }
        _picture.Visible = texture is not null;
        GetNode<Polygon2D>("Body").Visible = texture is null;
        ResetOrders();
    }

    /// <summary>Text for the HUD: whether Q and Space are ready.</summary>
    public string AbilityStatus =>
        $"{KeyName("ability_q")} {(Kit.Shape == SkillShape.Line ? "lance" : "cleave")}: {Describe(Kit.Skill)}    " +
        $"{KeyName("dodge")} dodge: {Describe(Dodge)}";

    private static string KeyName(string action) =>
        InputMap.ActionGetEvents(action)[0] is InputEventKey key ? OS.GetKeycodeString(key.PhysicalKeycode) : "?";

    private string Describe(ActionDef action) => CombatRules.CanUse(_vitals.Actor, action) switch
    {
        ActionResult.Ok => "ready",
        ActionResult.OnCooldown => $"{_vitals.Actor.CooldownRemaining(action.Id):0.0} s",
        ActionResult.NotEnoughResource => Kit.StartsEmpty ? "need echo" : "no mana",
        _ => "-",
    };

    /// <summary>Drops every order, for a restart or a change of control.</summary>
    public void ResetOrders()
    {
        _dodgeLeft = 0f;
        DropOrders();
    }

    /// <summary>Forgets move and attack orders but lets a dodge already under way finish.</summary>
    public void DropOrders()
    {
        _attackTarget = null;
        _repathIn = 0f;
        _steering.Cancel();
        Stop();
        _tracer.Visible = false;
        _ringTime = 0f;
        QueueRedraw();
    }

    public override void _Draw()
    {
        if (_ringTime > 0f)
            DrawArc(Vector2.Zero, Kit.Skill.Range, 0, Mathf.Tau, 64, new Color(1f, 0.8f, 0.3f), 6f);
    }

    private Vector2 AimDirection() => Vector2.Right.Rotated(_aim.Rotation);

    private void CastSkill(Vector2 direction)
    {
        if (CombatRules.Use(_vitals.Actor, Kit.Skill) != ActionResult.Ok)
            return;

        // A miss still costs the resource and the cooldown.
        if (Kit.Shape == SkillShape.Line)
        {
            var projectile = new Projectile();
            projectile.Launch(GlobalPosition, direction, LanceSpeed, Kit.Skill, GetRid());
            projectile.Struck = OnSkillHit;
            GetParent().AddChild(projectile);
            projectile.ResetPhysicsInterpolation();
            return;
        }

        _ringTime = 0.15f;
        QueueRedraw();
        foreach (var node in GetTree().GetNodesInGroup("enemies"))
        {
            var target = node.GetNode<Vitals>("Vitals");
            if (!target.IsDead && GlobalPosition.DistanceTo(target.GlobalPosition) - target.Radius <= Kit.Skill.Range)
            {
                target.Strike(Kit.Skill);
                OnSkillHit(target);
            }
        }
    }

    private void OnSkillHit(Vitals target) => Fire(Trigger.SkillHit, target);

    private void Fire(Trigger trigger, Vitals? target)
    {
        foreach (var name in _procs.Fire(trigger, _vitals.Actor, target?.Actor, Kit.Skill.Id))
        {
            GD.Print($"inscription: {name}");
            ProcCount++;
        }

        target?.QueueRedraw();
    }

    /// <summary>Inscriptions that have fired this fight. Read by the tests.</summary>
    public int ProcCount { get; private set; }

    private void StartDodge(Vector2 direction)
    {
        if (CombatRules.Use(_vitals.Actor, Dodge) != ActionResult.Ok)
            return;

        // A still-held move button keeps steering after the dodge; only the current orders are dropped.
        Fire(Trigger.Dodge, null);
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

        var distance = DistanceTo(_attackTarget);
        if (distance > Kit.Basic.Range)
        {
            MoveTo(_attackTarget.GlobalPosition, MinRetargetDistance);
            return;
        }

        Stop();
        BasicHit(_attackTarget, distance);
    }

    private float DistanceTo(Vitals target) => GlobalPosition.DistanceTo(target.GlobalPosition) - target.Radius;

    private void BasicHit(Vitals target, float distance)
    {
        if (CombatRules.Attack(_vitals.Actor, target.Actor, Kit.Basic, distance, out var hit) != ActionResult.Ok)
            return;

        _picture.FlipH = target.GlobalPosition.X < GlobalPosition.X;
        CombatRules.Gain(_vitals.Actor, Kit.ResourcePerBasicHit);
        target.ShowHit(hit);
        Fire(Trigger.BasicHit, target);
        _tracer.Points = new[] { GlobalPosition, target.GlobalPosition };
        _tracer.Visible = true;
        _tracerTime = 0.08f;
    }

    private void RunPartner(float delta)
    {
        var enemy = NearestEnemy();
        var leader = OtherHero() ?? this;
        var brute = enemy?.GetParent() as Brute;
        var inDanger = brute is not null && !brute.Inverted && brute.WindupProgress >= PartnerReaction
            && GlobalPosition.DistanceTo(brute.SlamCenter) <= brute.SlamRadius;

        var view = new PartnerView(
            ToLeader: GlobalPosition.DistanceTo(leader.GlobalPosition),
            ToEnemy: enemy is null ? float.MaxValue : DistanceTo(enemy),
            LeaderToEnemy: enemy is null ? float.MaxValue : leader.GlobalPosition.DistanceTo(enemy.GlobalPosition),
            EnemyAlive: enemy is not null,
            InDanger: inDanger,
            DodgeReady: CombatRules.CanUse(_vitals.Actor, Dodge) == ActionResult.Ok);

        _repathIn -= delta;

        // While a ring is on the ground, get well inside and stay there: nothing may lead back out.
        if (brute is not null && brute.Inverted && brute.WindupProgress >= 0.15f)
        {
            if (GlobalPosition.DistanceTo(brute.SlamCenter) > brute.SlamRadius * 0.5f)
            {
                Head(brute.SlamCenter);
                return;
            }

            Stop();
            if (enemy is not null && view.ToEnemy <= Kit.Basic.Range)
                BasicHit(enemy, view.ToEnemy);
            return;
        }

        switch (PartnerBrain.Choose(_vitals.Actor, Kit, view))
        {
            case PartnerOrder.Dodge:
                StartDodge(AwayFrom(brute!));
                break;
            case PartnerOrder.Retreat:
                Head(brute!.SlamCenter + AwayFrom(brute) * (brute.SlamRadius + 24f));
                break;
            case PartnerOrder.Follow:
                Head(leader.GlobalPosition);
                break;
            case PartnerOrder.Approach:
                Head(enemy!.GlobalPosition);
                break;
            case PartnerOrder.BasicAttack:
                Stop();
                BasicHit(enemy!, view.ToEnemy);
                break;
            case PartnerOrder.Skill:
                Stop();
                CastSkill((enemy!.GlobalPosition - GlobalPosition).Normalized());
                break;
            default:
                Stop();
                break;
        }
    }

    /// <summary>Out of the marked area; if standing dead centre, away from the enemy itself.</summary>
    private Vector2 AwayFrom(Brute brute)
    {
        var away = GlobalPosition - brute.SlamCenter;
        if (away.LengthSquared() <= 1f)
            away = GlobalPosition - brute.GlobalPosition;

        return away.LengthSquared() > 1f ? away.Normalized() : Vector2.Left;
    }

    /// <summary>Path toward a moving goal, refreshed a few times a second.</summary>
    private void Head(Vector2 goal)
    {
        if (_moving && _repathIn > 0f)
            return;

        _repathIn = RepathInterval;
        MoveTo(goal, minChange: 0f);
    }

    private Vitals? NearestEnemy()
    {
        Vitals? nearest = null;
        foreach (var node in GetTree().GetNodesInGroup("enemies"))
        {
            var vitals = node.GetNode<Vitals>("Vitals");
            if (!vitals.IsDead && (nearest is null || DistanceTo(vitals) < DistanceTo(nearest)))
                nearest = vitals;
        }

        return nearest;
    }

    private Player? OtherHero()
    {
        foreach (var node in GetTree().GetNodesInGroup("heroes"))
        {
            if (node is Player other && other != this && !other.Vitals.IsDead)
                return other;
        }

        return null;
    }

    private void FadeEffects(float delta)
    {
        _tracerTime -= delta;
        if (_tracerTime <= 0f)
            _tracer.Visible = false;

        if (_ringTime > 0f)
        {
            _ringTime -= delta;
            QueueRedraw();
        }
    }

    private Vitals? EnemyAt(Vector2 point)
    {
        // A little slack makes moving targets easier to click.
        const float slack = 8f;
        foreach (var node in GetTree().GetNodesInGroup("enemies"))
        {
            var vitals = node.GetNode<Vitals>("Vitals");
            // Anywhere on the drawn figure counts too; attack reach is still measured from its body.
            var onPicture = node is Brute brute && brute.PictureHas(point);
            if (!vitals.IsDead && (onPicture || vitals.GlobalPosition.DistanceTo(point) <= vitals.Radius + slack))
                return vitals;
        }

        return null;
    }

    private void Stop()
    {
        _moving = false;
        if (Controlled)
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
