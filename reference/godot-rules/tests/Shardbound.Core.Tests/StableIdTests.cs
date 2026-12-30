using Shardbound.Core;

namespace Shardbound.Core.Tests;

public class StableIdTests
{
    [Theory]
    [InlineData("character.cael")]
    [InlineData("ability.cael.shardstep")]
    [InlineData("quest.first_contradiction")]
    public void Accepts_namespaced_ids(string text) => Assert.Equal(text, StableId.Parse(text).Value);

    [Theory]
    [InlineData(null)]
    [InlineData("")]
    [InlineData("cael")]
    [InlineData("Character.Cael")]
    [InlineData("character..cael")]
    [InlineData("character.cael ")]
    [InlineData("character.cael\n")]
    public void Rejects_anything_else(string? text) => Assert.False(StableId.TryParse(text, out _));

    [Fact]
    public void Unassigned_id_cannot_be_used() =>
        Assert.Throws<InvalidOperationException>(() => default(StableId).Value);

    [Fact]
    public void Core_does_not_depend_on_Godot() =>
        Assert.DoesNotContain(
            typeof(StableId).Assembly.GetReferencedAssemblies(),
            a => a.Name!.StartsWith("Godot", StringComparison.OrdinalIgnoreCase));
}
