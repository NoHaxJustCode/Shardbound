using System.Numerics;

namespace Shardbound.Core.Movement;

public static class MovementRules
{
    /// <summary>
    /// Velocity toward a point. The last step is shortened so the actor lands on the point instead of
    /// overshooting and jittering around it.
    /// </summary>
    public static Vector2 Toward(Vector2 position, Vector2 target, float speed, float delta)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(speed);
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(delta);

        var offset = target - position;
        var distance = offset.Length();
        if (distance <= 0f)
            return Vector2.Zero;

        return offset / distance * MathF.Min(speed, distance / delta);
    }
}
