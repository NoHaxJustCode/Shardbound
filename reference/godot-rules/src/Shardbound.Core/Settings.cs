using System.Text.Json;

namespace Shardbound.Core;

/// <summary>Player preferences, kept apart from the save. Keys are stored as their engine names.</summary>
public sealed class Settings
{
    public static readonly IReadOnlyDictionary<string, string> Defaults = new Dictionary<string, string>
    {
        ["ability_q"] = "Q",
        ["ability_w"] = "W",
        ["ability_e"] = "E",
        ["ability_r"] = "R",
        ["dodge"] = "Space",
        ["stop"] = "S",
    };

    /// <summary>Keys the game already uses for something else.</summary>
    public static readonly IReadOnlySet<string> Reserved = new HashSet<string>
    {
        "Escape", "Enter", "Kp Enter", "Tab", "F", "I", "J", "T", "F1", "F2", "F3",
    };

    /// <summary>Keys for a new action whose usual key the player already uses. More of them than there are actions.</summary>
    private static readonly string[] Spare = { "Q", "W", "E", "R", "A", "D", "G", "Z", "X", "C" };

    public Dictionary<string, string> Keys { get; set; } = new(Defaults);
    public bool LargeText { get; set; }
    public bool StrongTelegraphs { get; set; }

    public const float DefaultMusicVolume = 0.6f;
    public const float DefaultSfxVolume = 0.8f;

    private float _musicVolume = DefaultMusicVolume;
    private float _sfxVolume = DefaultSfxVolume;

    /// <summary>From 0 (silent) to 1. Values outside that are brought back in.</summary>
    public float MusicVolume
    {
        get => _musicVolume;
        set => _musicVolume = float.IsFinite(value) ? Math.Clamp(value, 0f, 1f) : DefaultMusicVolume;
    }

    /// <summary>From 0 (silent) to 1. Covers every sound that is not music.</summary>
    public float SfxVolume
    {
        get => _sfxVolume;
        set => _sfxVolume = float.IsFinite(value) ? Math.Clamp(value, 0f, 1f) : DefaultSfxVolume;
    }

    /// <summary>Refuses reserved keys and keys already bound to another action.</summary>
    public bool Bind(string action, string key)
    {
        if (!Defaults.ContainsKey(action) || string.IsNullOrEmpty(key) || Reserved.Contains(key)
            || Keys.Any(pair => pair.Key != action && pair.Value == key))
            return false;

        Keys[action] = key;
        return true;
    }

    public void Restore()
    {
        Keys = new(Defaults);
        LargeText = false;
        StrongTelegraphs = false;
        MusicVolume = DefaultMusicVolume;
        SfxVolume = DefaultSfxVolume;
    }

    public string Write() => JsonSerializer.Serialize(this);

    /// <summary>A damaged or impossible file gives the defaults: unlike a save, nothing earned is at stake.</summary>
    public static Settings Read(string json)
    {
        try
        {
            var saved = JsonSerializer.Deserialize<Settings>(json);
            var settings = new Settings();
            if (saved?.Keys is null)
                return settings;

            settings.LargeText = saved.LargeText;
            settings.StrongTelegraphs = saved.StrongTelegraphs;
            settings.MusicVolume = saved.MusicVolume;
            settings.SfxVolume = saved.SfxVolume;
            var keys = Defaults.Keys.Where(saved.Keys.ContainsKey).ToDictionary(a => a, a => saved.Keys[a] ?? Defaults[a]);
            // An older file knows fewer actions. What the player chose stays, and a new action takes a free key.
            foreach (var action in Defaults.Keys.Where(a => !keys.ContainsKey(a)).ToList())
                keys[action] = Spare.Prepend(Defaults[action]).First(key => !keys.ContainsValue(key));
            if (keys.Values.Distinct().Count() == keys.Count && !keys.Values.Any(Reserved.Contains))
                settings.Keys = keys;
            return settings;
        }
        catch (JsonException)
        {
            return new Settings();
        }
    }
}
