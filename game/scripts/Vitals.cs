using Godot;
using Shardbound.Core;
using Shardbound.Core.Combat;

namespace Shardbound.Game;

/// <summary>
/// Gives its parent a combat actor, and draws the health bar and hit flash. The rules live in Core.
/// </summary>
public partial class Vitals : Node2D
{
    [Export] public string ActorId { get; set; } = "character.placeholder";
    [Export] public bool IsEnemy { get; set; }
    [Export] public float MaxHealth { get; set; } = 100f;
    [Export] public float MaxResource { get; set; }
    [Export] public float ResourcePerSecond { get; set; }
    [Export] public bool StartsEmpty { get; set; }

    /// <summary>Body radius used for clicks and attack reach.</summary>
    [Export] public float Radius { get; set; } = 22f;

    /// <summary>How far above the body the bars sit, for figures drawn taller than their body.</summary>
    public float Lift { get; set; }

    private float _flash;

    public Actor Actor { get; private set; } = null!;

    // Read by the engine smoke tests.
    public float Health => Actor.Health;
    public bool IsDead => Actor.IsDead;
    public float Shield => Actor.Shield;
    public float SpeedFactor => Actor.SpeedFactor;
    public float Resource => Actor.Resource?.Current ?? 0f;

    public override void _Ready() => ResetActor();

    public float MaxHealthNow => Actor.MaxHealth;

    public void ResetActor()
    {
        var pool = MaxResource > 0f ? new ResourcePool(MaxResource, ResourcePerSecond, StartsEmpty) : null;
        Actor = new Actor(StableId.Parse(ActorId), IsEnemy ? Team.Enemy : Team.Player, MaxHealth, pool);
        _flash = 0f;
        Resonances = 0;
        QueueRedraw();
    }

    /// <summary>Takes plain damage. For test scripts, which cannot receive a hit result.</summary>
    public void Harm(float amount) => Hit(amount);

    /// <summary>Grants earned resource.</summary>
    public void Charge(float amount) => CombatRules.Gain(Actor, amount);

    public HitResult Hit(float damage)
    {
        var result = CombatRules.ApplyHit(Actor, damage);
        ShowHit(result);
        return result;
    }

    /// <summary>A connecting skill, which may set off a Resonance reaction.</summary>
    public StrikeResult Strike(ActionDef action)
    {
        var result = CombatRules.Strike(action, Actor);
        if (result.Resonated)
        {
            Resonances++;
            GD.Print($"resonance {Resonances} on {ActorId}: +{result.Bonus.Damage}");
        }

        ShowHit(new HitResult(result.Damage, result.Killed));
        return result;
    }

    /// <summary>Reactions this fighter has suffered. Read by the tests.</summary>
    public int Resonances { get; private set; }

    public void ShowHit(HitResult result)
    {
        if (result.Damage > 0f)
            _flash = 0.12f;
        QueueRedraw();
    }

    public override void _PhysicsProcess(double delta)
    {
        CombatRules.Advance(Actor, (float)delta);
        _flash = Mathf.Max(0f, _flash - (float)delta);

        // Grey out a dead body so it does not look alive. Someone slowed is violet.
        GetParent<CanvasItem>().Modulate = Actor.IsDead ? new Color(0.35f, 0.35f, 0.35f)
            : Actor.SpeedFactor < 1f ? new Color(0.75f, 0.75f, 1.25f) : Colors.White;
        QueueRedraw();
    }

    public override void _Draw()
    {
        const float width = 48f;
        var top = new Vector2(-width / 2, -Mathf.Max(Radius + 16, Lift));

        DrawRect(new Rect2(top, new Vector2(width, 6)), new Color(0.1f, 0.1f, 0.1f));
        var fill = IsEnemy ? new Color(0.9f, 0.3f, 0.3f) : new Color(0.35f, 0.85f, 0.4f);
        DrawRect(new Rect2(top, new Vector2(width * Actor.Health / Actor.MaxHealth, 6)), fill);

        // A shield sits over the right-hand end of the bar.
        if (Actor.Shield > 0f)
        {
            var shield = width * Mathf.Min(1f, Actor.Shield / Actor.MaxHealth);
            DrawRect(new Rect2(top + new Vector2(width - shield, 0), new Vector2(shield, 6)), new Color(0.85f, 0.95f, 1f));
        }

        if (Actor.SpeedFactor < 1f && !Actor.IsDead)
            DrawArc(Vector2.Zero, Radius + 5f, 0, Mathf.Tau, 32, new Color(0.45f, 0.75f, 1f), 3f);

        if (Actor.Resource is { } resource)
        {
            var size = new Vector2(width * resource.Current / resource.Max, 4);
            DrawRect(new Rect2(top + new Vector2(0, 7), size), new Color(0.35f, 0.55f, 0.95f));
        }

        if (_flash > 0f)
            DrawCircle(Vector2.Zero, Radius, new Color(1f, 1f, 1f, 0.55f));
    }
}
