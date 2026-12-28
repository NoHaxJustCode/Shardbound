using System.Text.RegularExpressions;

namespace Shardbound.Core;

/// <summary>
/// Namespaced content identifier such as <c>character.cael</c> or <c>ability.cael.shardstep</c>.
/// See docs/technical/content-contracts.md.
/// </summary>
public readonly partial record struct StableId
{
    private readonly string? _value;

    private StableId(string value) => _value = value;

    public string Value => _value ?? throw new InvalidOperationException("StableId was never assigned.");

    public static bool TryParse(string? text, out StableId id)
    {
        var valid = text is not null && Pattern().IsMatch(text);
        id = valid ? new StableId(text!) : default;
        return valid;
    }

    public static StableId Parse(string text) =>
        TryParse(text, out var id) ? id : throw new FormatException($"Invalid stable ID: '{text}'.");

    public override string ToString() => Value;

    // At least two lowercase segments separated by dots. \z rejects a trailing newline.
    [GeneratedRegex(@"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+\z")]
    private static partial Regex Pattern();
}
