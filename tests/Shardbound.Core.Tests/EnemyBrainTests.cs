using System.Numerics;
using Shardbound.Core.Combat;

namespace Shardbound.Core.Tests;

public class EnemyBrainTests
{
    private const float Step = 0.1f;

    private static EnemyBrain Brain() => new(aggroRange: 400f, attackRange: 80f, windup: 0.8f, recovery: 0.5f);

    private static EnemyOrder[] Run(EnemyBrain brain, int ticks, float distance, bool alive = true, bool target = true) =>
        Enumerable.Range(0, ticks).Select(_ => brain.Tick(Step, distance, alive, target)).ToArray();

    [Fact]
    public void Ignores_a_target_out_of_sight_range()
    {
        var brain = Brain();
        Run(brain, 10, 401f);
        Assert.Equal(EnemyPhase.Idle, brain.Phase);
    }

    [Fact]
    public void Being_hurt_starts_the_chase_from_any_distance()
    {
        var brain = Brain();
        brain.Alert();
        brain.Tick(Step, 1000f, true, true);
        Assert.Equal(EnemyPhase.Chase, brain.Phase);
    }

    [Fact]
    public void Warns_for_the_full_windup_then_strikes_once_and_recovers()
    {
        var brain = Brain();
        brain.Tick(Step, 50f, true, true);
        Assert.Equal(EnemyOrder.StartWindup, brain.Tick(Step, 50f, true, true));

        Assert.All(Run(brain, 7, 50f), order => Assert.Equal(EnemyOrder.None, order));
        Assert.Equal(EnemyOrder.Strike, brain.Tick(Step, 50f, true, true));
        Assert.All(Run(brain, 5, 50f), order => Assert.Equal(EnemyOrder.None, order));
        Assert.Equal(EnemyPhase.Chase, brain.Phase);
    }

    [Theory]
    [InlineData(false, true)]
    [InlineData(true, false)]
    public void Death_on_either_side_cancels_the_attack(bool alive, bool target)
    {
        var brain = Brain();
        Run(brain, 3, 50f);

        Assert.DoesNotContain(EnemyOrder.Strike, Run(brain, 20, 50f, alive, target));
        Assert.Equal(EnemyPhase.Idle, brain.Phase);
    }

    [Theory]
    [InlineData(50, 0, true)]
    [InlineData(50, 19, true)]
    [InlineData(50, 21, false)]
    [InlineData(-30, 0, false)]
    [InlineData(130, 0, false)]
    public void Skillshot_sweep_covers_the_whole_step(float x, float y, bool hit) =>
        Assert.Equal(hit, Skillshot.Sweeps(Vector2.Zero, new Vector2(100, 0), new Vector2(x, y), 20f));
}
