using System.Collections.Generic;
using System.Linq;
using Godot;
using Shardbound.Core;
using Shardbound.Core.Combat;
using Shardbound.Core.Movement;
using Shardbound.Core.World;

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

    private EnemyBrain _brain = NewBrain();
    private BossRules? _boss;
    private BossStrike? _strike;
    private Foe? _foe;
    private bool _backing;

    private static EnemyBrain NewBrain() => new(aggroRange: 420f, attackRange: Slam.Range, windup: 0.8f, recovery: 0.9f);

    public bool IsBoss => _boss is not null && _foe is null or { IsBoss: true };
    public int BossPhase => IsBoss ? _boss!.Phase : 0;

    /// <summary>True while the marked circle is the safe place rather than the dangerous one.</summary>
    public bool Inverted => _strike?.Attack == BossAttack.Ring;

    public bool StrongWarnings { get; set; }
    private readonly Figure _figure = new();
    private readonly Node2D _warningTop = new() { ZIndex = 4000 };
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
        Art.Raise(_vitals);
        _agent = GetNode<NavigationAgent2D>("Agent");
        // The guardian's marker is in the scene; each shardling brings its own.
        _telegraph = Lesser ? GetNode<Node2D>("Telegraph") : GetNode<Node2D>("../Telegraph");
        if (Lesser)
            (_telegraph.TopLevel, _telegraph.ZAsRelative) = (true, false);
        _telegraph.Draw += DrawTelegraph;
        _telegraph.AddChild(_warningTop);
        _warningTop.Draw += DrawWarningTop;
        AddChild(_figure);
        MoveChild(_figure, GetNode("Body").GetIndex() + 1);
    }

    /// <summary>The miniboss is the same fighter made bigger: more health and a wider marked area.</summary>
    public void Become(bool miniboss, float power = 1f)
    {
        _foe = null;
        _boss = null;
        _strike = null;
        _brain = NewBrain();
        Miniboss = miniboss;
        _power = power;
        SlamRadius = miniboss ? 110f : 70f;
        Scale = miniboss ? new Vector2(1.5f, 1.5f) : Vector2.One;
        _vitals.MaxHealth = (miniboss ? MinibossHealth : NormalHealth) * power;
        // Clicks and hits use this, so it has to grow with the drawing.
        _vitals.Radius = miniboss ? 33f : 22f;
        _vitals.ResetActor();
        Dress(0.72f);
        ResetBrain();
    }

    /// <summary>What kind of lesser enemy this is, or nothing for the guardian and its like.</summary>
    private EnemyKind? _kind;

    private bool Lesser => _kind is not null;

    /// <summary>Its mark hurts nobody.</summary>
    public bool Harmless => _kind is { Mends: > 0f };

    // Read by the engine smoke tests.
    public string KindId => _kind?.Id ?? "";

    /// <summary>Makes a lesser enemy's node, with the parts the guardian has in the scene.</summary>
    public static Brute NewLesser(EnemyKind kind)
    {
        var brute = new Brute { _kind = kind, Visible = false };
        brute.AddChild(new Node2D { Name = "Telegraph", Visible = false });
        brute.AddChild(new Polygon2D
        {
            Name = "Body", Color = new Color(0.75f, 0.35f, 0.3f),
            Polygon = new Vector2[] { new(-12, -12), new(12, -12), new(12, 12), new(-12, 12) },
        });
        brute.AddChild(new Vitals { Name = "Vitals", ActorId = $"enemy.{kind.Id}", IsEnemy = true, MaxHealth = kind.Health });
        brute.AddChild(new NavigationAgent2D { Name = "Agent", PathDesiredDistance = 6f, TargetDesiredDistance = 2f });
        return brute;
    }

    public void BecomeLesser(float power)
    {
        var kind = _kind!;
        _brain = new EnemyBrain(aggroRange: 420f, attackRange: kind.Reach, windup: kind.Windup, recovery: kind.Recovery);
        _power = power;
        SlamRadius = kind.Radius;
        _vitals.MaxHealth = kind.Health * power;
        _vitals.Radius = 16f;
        _vitals.ResetActor();
        Dress(kind.Bursts ? 0.46f : 0.4f);
        // Until each kind has a figure of its own.
        _figure.SelfModulate = kind.Bursts ? new Color(1.35f, 0.7f, 0.55f)
            : kind.Mends > 0f ? new Color(0.7f, 1.3f, 0.85f)
            : kind.KeepsAway > 0f ? new Color(0.85f, 0.75f, 1.4f) : Colors.White;
        ResetBrain();
    }

    /// <summary>Joins a fight that has started, however far away it is.</summary>
    public void Alert() => _brain.Alert();

    /// <summary>The placeholder boss. Its attacks and phases come from <see cref="BossRules"/>.</summary>
    public void BecomeBoss()
    {
        _foe = null;
        _boss = new BossRules();
        _strike = null;
        _brain = new EnemyBrain(aggroRange: 700f, attackRange: 260f, windup: 1f, recovery: 1.2f);
        Miniboss = false;
        _power = 1f;
        Scale = new Vector2(2f, 2f);
        _vitals.MaxHealth = BossRules.Health;
        _vitals.Radius = 44f;
        _vitals.ResetActor();
        Dress(0.62f);
        ResetBrain();
    }

    /// <summary>Whoever holds a story place, with strikes of their own.</summary>
    public void BecomeFoe(Foe foe)
    {
        Become(miniboss: false);
        _foe = foe;
        _boss = new BossRules(foe.Phases);
        _brain = new EnemyBrain(aggroRange: Place.Sight, attackRange: foe.Reach, windup: 1f, recovery: foe.Recovery);
        Scale = foe.IsBoss ? new Vector2(2f, 2f) : new Vector2(1.4f, 1.4f);
        _vitals.MaxHealth = foe.Health;
        _vitals.Radius = foe.IsBoss ? 44f : 31f;
        _vitals.ResetActor();
        Dress(foe.IsBoss ? 0.62f : 0.72f);
        ResetBrain();
    }

    public void ResetBrain()
    {
        _brain.Reset();
        _repathIn = 0f;
        _telegraph.Visible = false;
    }

    private float _size;

    /// <summary>Drawing only. The size is on top of the node's own scale, which the rules already set.</summary>
    private void Dress(float size)
    {
        _size = size;
        GetNode<Polygon2D>("Body").Visible = !_figure.Wear("sentinel", size);
    }

    public override void _Process(double delta)
    {
        ZIndex = (int)GlobalPosition.Y;
        // Above the figure, but never past the top of the view while the feet can be seen.
        var top = (GetCanvasTransform().AffineInverse() * Vector2.Zero).Y;
        _vitals.Lift = _figure.Visible ? Mathf.Min(205f * _size, (GlobalPosition.Y - top) / Scale.Y - 8f) : 0f;
        if (_vitals.IsDead)
            return;

        var hero = NearestHero();
        if (_brain.Phase == EnemyPhase.Windup)
            _figure.Face(SlamCenter.X - GlobalPosition.X);
        else if (hero is not null)
            _figure.Face(hero.GlobalPosition.X - GlobalPosition.X);
        _figure.Step((float)delta, (_brain.Phase == EnemyPhase.Chase || _backing) && hero is not null, 1f,
            _brain.Phase == EnemyPhase.Windup ? Mathf.Max(0.01f, _brain.WindupProgress) : 0f);
    }

    /// <summary>Whether a point in the world is on the drawn guardian, for clicks.</summary>
    public bool PictureCovers(Vector2 point) => _figure.Covers(point);

    /// <summary>True for a spot that the blow being wound up will hit: inside the mark, or outside a safe ring.</summary>
    public bool Threatens(Vector2 point) =>
        !Harmless && WindupProgress > 0f && point.DistanceTo(SlamCenter) <= SlamRadius != Inverted;

    public override void _PhysicsProcess(double delta)
    {
        var target = NearestHero();
        var distance = Aggressive && target is not null
            ? GlobalPosition.DistanceTo(target.GlobalPosition)
            : float.MaxValue;
        if (Aggressive && _vitals.Actor.Health < _vitals.Actor.MaxHealth)
            _brain.Alert();

        if (_boss is not null && _boss.Update(_vitals.Actor.Health / _vitals.Actor.MaxHealth))
            GD.Print($"boss phase {_boss.Phase}");

        var order = _brain.Tick((float)delta, distance, !_vitals.IsDead, target is not null);

        if (order == EnemyOrder.StartWindup)
        {
            // The spot is fixed when the warning appears, so moving away works.
            SlamCenter = _kind is { Bursts: true } or { Mends: > 0f } ? GlobalPosition : target!.GlobalPosition;
            _strike = _boss?.Next();
            if (_strike is not null)
            {
                _brain.SetWindup(_strike.Windup);
                SlamRadius = _strike.Radius;
                if (_strike.Attack == BossAttack.Ring)
                {
                    // The safe spot is a short walk from the target, towards the middle of the room.
                    var toMiddle = new Vector2(960, 600) - target!.GlobalPosition;
                    SlamCenter += toMiddle.LengthSquared() > 1f ? toMiddle.Normalized() * 200f : new Vector2(0, 200);
                }
            }

            _telegraph.GlobalPosition = SlamCenter;
            // Otherwise the warning would visibly slide over from the previous spot.
            _telegraph.ResetPhysicsInterpolation();
        }
        else if (order == EnemyOrder.Strike && CombatRules.Use(_vitals.Actor, Slam) == ActionResult.Ok)
        {
            _figure.Strike();
            if (_kind is { Mends: > 0f })
                Mend(_kind.Mends);
            // The marked area hurts every hero standing in it.
            foreach (var hero in Harmless ? Enumerable.Empty<Vitals>() : Heroes())
            {
                var distanceFromMark = hero.GlobalPosition.DistanceTo(SlamCenter);
                if (!BossRules.Hurts(_strike?.Attack ?? BossAttack.Circle, distanceFromMark, SlamRadius))
                    continue;

                var result = hero.Hit((_strike?.Damage ?? _kind?.Damage ?? Slam.Damage) * _power);
                CombatRules.Slow(hero.Actor, _strike?.Slow ?? 0f, _strike?.SlowSeconds ?? 0f);
                GD.Print($"slam hit {hero.ActorId} for {result.Damage}, killed: {result.Killed}");
            }
        }

        if (order == EnemyOrder.Strike && _kind is { Bursts: true })
            _vitals.Harm(_vitals.Health);

        // Someone who fights from afar uses every free moment to stay there.
        _backing = _kind is { KeepsAway: > 0f } shy && target is not null && distance < shy.KeepsAway
            && _brain.Phase is EnemyPhase.Recover or EnemyPhase.Chase;
        if (_backing)
            Chase(GlobalPosition + (GlobalPosition - target!.GlobalPosition).Normalized() * 160f, (float)delta);

        _telegraph.Visible = _brain.Phase == EnemyPhase.Windup;
        _telegraph.QueueRedraw();
        _warningTop.QueueRedraw();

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

    /// <summary>Gives everyone hurt inside the mark some of their health back.</summary>
    private void Mend(float share)
    {
        foreach (var other in GetTree().GetNodesInGroup("enemies").OfType<Brute>())
        {
            if (other.GlobalPosition.DistanceTo(SlamCenter) <= SlamRadius)
                CombatRules.Heal(other._vitals.Actor, other._vitals.Actor.MaxHealth * share);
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
            new(GlobalPosition.X, GlobalPosition.Y), new(next.X, next.Y), (_kind?.Speed ?? Speed) * _vitals.Actor.SpeedFactor, delta);
        GlobalPosition += new Vector2(velocity.X, velocity.Y) * delta;
        // Elbowing aside must not push anyone into a rock.
        var push = Elbow();
        if (push != Vector2.Zero)
            GlobalPosition = NavigationServer2D.MapGetClosestPoint(GetWorld2D().NavigationMap, GlobalPosition + push * delta);
    }

    /// <summary>A push away from the others, so that a pack does not stand in one spot. Lesser enemies make way for a guardian, never the reverse.</summary>
    private Vector2 Elbow()
    {
        var push = Vector2.Zero;
        foreach (var node in GetTree().GetNodesInGroup("enemies"))
        {
            if (node is not Brute other || other == this || other._vitals.IsDead || (other.Lesser && !Lesser))
                continue;

            var apart = GlobalPosition - other.GlobalPosition;
            var room = _vitals.Radius + other._vitals.Radius + 34f;
            if (apart.Length() < room)
                push += (apart.LengthSquared() > 0.01f ? apart.Normalized() : Vector2.Right.Rotated(GetIndex())) * (room - apart.Length()) * 5f;
        }

        return push;
    }

    private void DrawTelegraph()
    {
        var fill = _brain.WindupProgress;
        // A strike that holds is violet, and its words differ too.
        var holds = _strike is { Slow: > 0f };
        var danger = holds ? new Color(0.5f, 0.35f, 1f, StrongWarnings ? 0.5f : 0.35f) : new Color(0.95f, 0.3f, 0.2f, StrongWarnings ? 0.45f : 0.25f);
        var edge = StrongWarnings ? Colors.White : holds ? new Color(0.75f, 0.65f, 1f) : new Color(1f, 0.4f, 0.3f);
        var width = StrongWarnings ? 7f : 3f;

        if (Harmless)
        {
            // Nothing to run from, so only a thin ring that closes in.
            var kind = new Color(0.4f, 1f, 0.6f, 0.7f);
            _telegraph.DrawArc(Vector2.Zero, SlamRadius, 0, Mathf.Tau, 64, new Color(kind, 0.35f), 2f, true);
            _telegraph.DrawArc(Vector2.Zero, SlamRadius * (1f - fill), 0, Mathf.Tau, 64, kind, 3f, true);
        }
        else if (Inverted)
        {
            const float far = 2200f;
            // Wedges rather than one wide arc, whose two ends overlap and look like a beam.
            const int wedges = 48;
            for (var i = 0; i < wedges; i++)
            {
                var (one, two) = (Vector2.FromAngle(Mathf.Tau * i / wedges), Vector2.FromAngle(Mathf.Tau * (i + 1) / wedges));
                _telegraph.DrawColoredPolygon(new[] { one * SlamRadius, one * far, two * far, two * SlamRadius }, danger);
            }

            _telegraph.DrawArc(Vector2.Zero, SlamRadius, 0, Mathf.Tau, 48, new Color(0.4f, 1f, 0.5f), width + 2f);
            _telegraph.DrawArc(Vector2.Zero, SlamRadius * (2f - fill), 0, Mathf.Tau, 48, edge, 2f);
        }
        else
        {
            _telegraph.DrawCircle(Vector2.Zero, SlamRadius, danger);
            _telegraph.DrawCircle(Vector2.Zero, SlamRadius * fill, new Color(danger, 0.4f));
            // A dark line under the rim keeps it clear of the textured floor.
            _telegraph.DrawArc(Vector2.Zero, SlamRadius, 0, Mathf.Tau, 64, new Color(0.2f, 0.03f, 0.05f, 0.8f), width + 4f, true);
            _telegraph.DrawArc(Vector2.Zero, SlamRadius, 0, Mathf.Tau, 64, edge, width, true);
        }
    }

    /// <summary>The same rim, faintly, and the words, drawn over the tall figures so they are never hidden.</summary>
    private void DrawWarningTop()
    {
        if (Harmless)
            return;

        var rim = Inverted ? new Color(0.4f, 1f, 0.5f, 0.55f) : StrongWarnings ? Colors.White
            : _strike is { Slow: > 0f } ? new Color(0.75f, 0.65f, 1f, 0.55f) : new Color(1f, 0.4f, 0.3f, 0.55f);
        _warningTop.DrawArc(Vector2.Zero, SlamRadius, 0, Mathf.Tau, 64, rim, StrongWarnings ? 7f : 3f, true);

        var words = Inverted ? "SAFE HERE" : _strike is { Slow: > 0f } ? "HOLDS YOU" : "MOVE OUT";
        // Words as well as colour, so the kinds of warning never rely on hue.
        if (_strike is not null || StrongWarnings)
        {
            _warningTop.DrawStringOutline(ThemeDB.FallbackFont, new Vector2(-60, 6), words,
                HorizontalAlignment.Center, 120, 20, 8, new Color(0.08f, 0.05f, 0.1f));
            _warningTop.DrawString(ThemeDB.FallbackFont, new Vector2(-60, 6), words,
                HorizontalAlignment.Center, 120, 20, Colors.White);
        }
    }
}
