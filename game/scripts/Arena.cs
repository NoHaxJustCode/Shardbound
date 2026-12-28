using Godot;

namespace Shardbound.Game;

/// <summary>Builds the walkable area from the wall colliders, so moving a wall needs no manual rebake.</summary>
public partial class Arena : NavigationRegion2D
{
    public override void _Ready() => BakeNavigationPolygon(onThread: false);
}
