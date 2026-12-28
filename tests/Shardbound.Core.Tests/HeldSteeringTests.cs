using Shardbound.Core.Movement;

namespace Shardbound.Core.Tests;

public class HeldSteeringTests
{
    private const float Interval = 0.1f;

    private static int Updates(HeldSteering steering, float delta, int ticks) =>
        Enumerable.Range(0, ticks).Count(_ => steering.Tick(delta, Interval));

    [Theory]
    [InlineData(30)]
    [InlineData(60)]
    [InlineData(120)]
    public void Held_updates_are_limited_to_the_interval_at_any_tick_rate(int rate)
    {
        var steering = new HeldSteering();
        steering.Press();

        Assert.Equal(10, Updates(steering, 1f / rate, rate));
    }

    [Fact]
    public void Nothing_happens_without_a_press() =>
        Assert.Equal(0, Updates(new HeldSteering(), 1f / 60f, 60));

    [Fact]
    public void Cancel_stays_in_force_until_a_fresh_press()
    {
        var steering = new HeldSteering();
        steering.Press();
        steering.Cancel();

        Assert.Equal(0, Updates(steering, 1f / 60f, 60));

        steering.Press();
        Assert.Equal(10, Updates(steering, 1f / 60f, 60));
    }
}
