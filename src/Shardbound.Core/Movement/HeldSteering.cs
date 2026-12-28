namespace Shardbound.Core.Movement;

/// <summary>
/// Decides when a held move button may pick a new destination. Only a fresh press starts steering, so a
/// stop order stays in force while the button is still down, and held updates are rate limited.
/// </summary>
public sealed class HeldSteering
{
    // Absorbs float error so that, for example, six 1/60 s ticks count as 0.1 s.
    private const float Tolerance = 0.0001f;

    private float _elapsed;

    public bool Active { get; private set; }

    public void Press()
    {
        Active = true;
        _elapsed = 0f;
    }

    /// <summary>Called on button release and on a stop order.</summary>
    public void Cancel() => Active = false;

    /// <summary>Advances time and returns true when the destination should follow the cursor again.</summary>
    public bool Tick(float delta, float interval)
    {
        if (!Active)
            return false;

        _elapsed += delta;
        if (_elapsed + Tolerance < interval)
            return false;

        _elapsed = 0f;
        return true;
    }
}
