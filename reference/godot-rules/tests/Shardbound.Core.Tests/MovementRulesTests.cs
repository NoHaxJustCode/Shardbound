using System.Numerics;
using Shardbound.Core.Movement;

namespace Shardbound.Core.Tests;

public class MovementRulesTests
{
    private const float Step = 1f / 60f;

    [Theory]
    [InlineData(500, 0)]
    [InlineData(0, -500)]
    [InlineData(500, 500)]
    public void Every_direction_moves_at_the_same_speed(float x, float y) =>
        Assert.Equal(200f, MovementRules.Toward(Vector2.Zero, new Vector2(x, y), 200f, Step).Length(), 3);

    [Fact]
    public void Last_step_lands_on_the_target()
    {
        var velocity = MovementRules.Toward(Vector2.Zero, new Vector2(1f, 0f), 200f, Step);

        Assert.Equal(1f, velocity.X * Step, 4);
    }

    [Fact]
    public void Standing_on_the_target_means_no_movement() =>
        Assert.Equal(Vector2.Zero, MovementRules.Toward(Vector2.One, Vector2.One, 200f, Step));

    [Theory]
    [InlineData(-1, 1)]
    [InlineData(200, 0)]
    public void Invalid_speed_or_time_step_is_rejected(float speed, float delta) =>
        Assert.Throws<ArgumentOutOfRangeException>(
            () => MovementRules.Toward(Vector2.Zero, Vector2.UnitX, speed, delta));
}
