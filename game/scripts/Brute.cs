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

    private EnemyBrain _brain = NewBrain();
    private BossRules? _boss;
    private BossStrike? _strike;

    private static EnemyBrain NewBrain() => new(aggroRange: 420f, attackRange: Slam.Range, windup: 0.8f, recovery: 0.9f);

    public bool IsBoss => _boss is not null;
    public int BossPhase => _boss?.Phase ?? 0;

    /// <summary>True while the marked circle is the safe place rather than the dangerous one.</summary>
    public bool Inverted => _strike?.Attack == BossAttack.Ring;

    public bool StrongWarnings { get; set; }
    // Drawn facing left, feet near the bottom, much taller than the body that collides and is measured.
    private static readonly Vector2 PictureSize = new(136, 134);
    private Sprite2D? _picture;
    private Vector2 _pictureScale;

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
        var plain = GetNode<Polygon2D>("Body");
        if (Art.Add(this, "sentinel", PictureSize) is { } picture)
        {
            _picture = picture;
            _pictureScale = picture.Scale;
            MoveChild(picture, plain.GetIndex() + 1);
            plain.Visible = false;
        }
    }

    /// <summary>The miniboss is the same fighter made bigger: more health and a wider marked area.</summary>
    public void Become(bool miniboss, float power = 1f)
    {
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
        Dress(1f);
        ResetBrain();
    }

    /// <summary>The placeholder boss. Its attacks and phases come from <see cref="BossRules"/>.</summary>
    public void BecomeBoss()
    {
        _boss = new BossRules();
        _strike = null;
        _brain = new EnemyBrain(aggroRange: 700f, attackRange: 260f, windup: 1f, recovery: 1.2f);
        Miniboss = false;
        _power = 1f;
        Scale = new Vector2(2f, 2f);
        _vitals.MaxHealth = BossRules.Health;
        _vitals.Radius = 44f;
        _vitals.ResetActor();
        // The node is already twice the size, so the picture grows less.
        Dress(0.8f);
        ResetBrain();
    }

    public void ResetBrain()
    {
        _brain.Reset();
        _repathIn = 0f;
        _telegraph.Visible = false;
    }

    private void Dress(float size)
    {
        if (_picture is null)
            return;

        _picture.Scale = _pictureScale * size;
        // Feet stay just under the body whatever the size.
        _picture.Position = new Vector2(0f, 20f - 67f * size);
        _vitals.Lift = 134f * size - 8f;
    }

    public bool PictureHas(Vector2 point) =>
        _picture is not null && _picture.IsPixelOpaque(_picture.ToLocal(point));

    public override void _Process(double delta)
    {
        ZIndex = (int)GlobalPosition.Y;
        if (_picture is not null && !_vitals.IsDead && NearestHero() is { } hero)
            _picture.FlipH = hero.GlobalPosition.X > GlobalPosition.X;
    }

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
            SlamCenter = target!.GlobalPosition;
            if (_boss is not null)
            {
                _strike = _boss.Next();
                _brain.SetWindup(_strike.Windup);
                SlamRadius = _strike.Radius;
                if (_strike.Attack == BossAttack.Ring)
                {
                    // The safe spot is a short walk from the target, towards the middle of the room.
                    var toMiddle = new Vector2(960, 600) - target.GlobalPosition;
                    SlamCenter += toMiddle.LengthSquared() > 1f ? toMiddle.Normalized() * 200f : new Vector2(0, 200);
                }
            }

            _telegraph.GlobalPosition = SlamCenter;
            // Otherwise the warning would visibly slide over from the previous spot.
            _telegraph.ResetPhysicsInterpolation();
        }
        else if (order == EnemyOrder.Strike && CombatRules.Use(_vitals.Actor, Slam) == ActionResult.Ok)
        {
            // The marked area hurts every hero standing in it.
            foreach (var hero in Heroes())
            {
                var distanceFromMark = hero.GlobalPosition.DistanceTo(SlamCenter);
                if (!BossRules.Hurts(_strike?.Attack ?? BossAttack.Circle, distanceFromMark, SlamRadius))
                    continue;

                var result = hero.Hit((_strike?.Damage ?? Slam.Damage) * _power);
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
        var fill = _brain.WindupProgress;
        var danger = new Color(0.95f, 0.3f, 0.2f, StrongWarnings ? 0.45f : 0.25f);
        var edge = StrongWarnings ? Colors.White : new Color(1f, 0.4f, 0.3f);
        var width = StrongWarnings ? 7f : 3f;

        if (Inverted)
        {
            const float far = 2200f;
            _telegraph.DrawArc(Vector2.Zero, (SlamRadius + far) / 2, 0, Mathf.Tau, 96, danger, far - SlamRadius);
            _telegraph.DrawArc(Vector2.Zero, SlamRadius, 0, Mathf.Tau, 48, new Color(0.4f, 1f, 0.5f), width + 2f);
            _telegraph.DrawArc(Vector2.Zero, SlamRadius * (2f - fill), 0, Mathf.Tau, 48, edge, 2f);
        }
        else
        {
            _telegraph.DrawCircle(Vector2.Zero, SlamRadius, danger);
            _telegraph.DrawCircle(Vector2.Zero, SlamRadius * fill, new Color(0.95f, 0.3f, 0.2f, 0.4f));
            const int dashes = 28;
            for (var i = 0; i < dashes; i++)
            {
                var from = Mathf.Tau * i / dashes;
                var to = from + Mathf.Tau / dashes * 0.65f;
                _telegraph.DrawArc(Vector2.Zero, SlamRadius, from, to, 6, new Color(0.25f, 0.05f, 0.05f), width + 4f);
                _telegraph.DrawArc(Vector2.Zero, SlamRadius, from, to, 6, edge, width + 1f);
            }
        }

        // Words as well as colour, so the two kinds of warning never rely on hue.
        if (_boss is not null || StrongWarnings)
        {
            _telegraph.DrawStringOutline(ThemeDB.FallbackFont, new Vector2(-60, 6), Inverted ? "SAFE HERE" : "MOVE OUT",
                HorizontalAlignment.Center, 120, 20, 6, new Color(0.1f, 0.05f, 0.1f));
            _telegraph.DrawString(ThemeDB.FallbackFont, new Vector2(-60, 6), Inverted ? "SAFE HERE" : "MOVE OUT",
                HorizontalAlignment.Center, 120, 20, Colors.White);
        }
    }
}
