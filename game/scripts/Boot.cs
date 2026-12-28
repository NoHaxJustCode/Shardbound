using Godot;
using Shardbound.Core;

namespace Shardbound.Game;

public partial class Boot : Node2D
{
    public override void _Ready()
    {
        var avatar = StableId.Parse("character.placeholder");
        GD.Print($"Shardbound booted with {avatar}");
    }
}
