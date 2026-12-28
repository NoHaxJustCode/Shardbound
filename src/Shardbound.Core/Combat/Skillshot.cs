using System.Numerics;

namespace Shardbound.Core.Combat;

public static class Skillshot
{
    /// <summary>
    /// Whether something that moved from one point to another this step came within reach of a centre. Testing
    /// the whole segment means a fast projectile cannot skip over a target between steps.
    /// </summary>
    public static bool Sweeps(Vector2 from, Vector2 to, Vector2 center, float reach)
    {
        var path = to - from;
        var lengthSquared = path.LengthSquared();
        var t = lengthSquared <= 0f ? 0f : Math.Clamp(Vector2.Dot(center - from, path) / lengthSquared, 0f, 1f);
        return Vector2.Distance(from + path * t, center) <= reach;
    }
}
