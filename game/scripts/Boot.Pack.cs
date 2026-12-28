using System.Collections.Generic;
using System.Linq;
using Godot;
using Shardbound.Core.World;

namespace Shardbound.Game;

/// <summary>The lesser enemies that stand with a guardian in the wild or in a story place. A fight is won when all of them are down.</summary>
public partial class Boot
{
    private readonly List<Brute> _pack = new();

    /// <summary>Every enemy of this fight has fallen.</summary>
    private bool AllDown => BruteVitals.IsDead && _pack.All(add => add.GetNode<Vitals>("Vitals").IsDead);

    /// <summary>Someone in this fight has noticed the party.</summary>
    internal bool FightOn => _brute.ProcessMode != ProcessModeEnum.Disabled
        && _pack.Append(_brute).Any(enemy => enemy.Phase != 0 && !enemy.GetNode<Vitals>("Vitals").IsDead);

    /// <summary>The lesser enemies of this fight, for the sound.</summary>
    internal IReadOnlyList<Brute> Others => _pack;

    // Read by the engine smoke tests.
    public int PackSize => _pack.Count;

    private void PlacePack(float power)
    {
        foreach (var add in _pack)
        {
            RemoveChild(add);
            add.QueueFree();
        }

        _pack.Clear();
        var kinds = _zone == Zone.Wilderness && _camp >= 0 ? Wilderness.Pack(_camp)
            : _zone == Zone.Place && !Quiet ? PlaceFoe.Pack : System.Array.Empty<EnemyKind>();

        for (var i = 0; i < kinds.Count; i++)
        {
            var add = Brute.NewLesser(kinds[i]);
            // Beside the guardian's node, so whatever is drawn over it is drawn over them too.
            AddChild(add);
            MoveChild(add, _brute.GetIndex() + 1);
            add.AddToGroup("enemies");
            add.Position = _brute.Position + Vector2.FromAngle(Mathf.Tau * i / kinds.Count + 0.5f) * 80f;
            add.StrongWarnings = Settings.StrongTelegraphs;
            add.Aggressive = _brute.Aggressive;
            add.BecomeLesser(power);
            add.Visible = true;
            add.ResetPhysicsInterpolation();
            _pack.Add(add);
        }
    }

    /// <summary>A camp fights together: once one is after you, so are the rest.</summary>
    private void TickPack()
    {
        if (_pack.Count == 0 || !FightOn)
            return;

        foreach (var enemy in _pack.Append(_brute).Where(enemy => enemy.Aggressive))
            enemy.Alert();
    }
}
