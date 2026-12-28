using System;
using System.Collections.Generic;
using Godot;

namespace Shardbound.Game;

/// <summary>Presentation-only events, dispatched by the engine adapter after gameplay decisions.</summary>
public enum AudioCue
{
    Impact,
    LanceCast,
    CleaveCast,
    Dodge,
    CircleWarning,
    RingWarning,
    Resonance,
    Reward,
}

/// <summary>
/// A scene-owned, non-spatial SFX pool. Missing assets are intentionally silent.
/// No audio is invented, mixed into game rules, or persisted in a save.
/// </summary>
public partial class AudioDirector : Node
{
    private const int GeneralVoiceLimit = 4;
    private const string AssetRoot = "res://assets/audio/sfx/";

    private readonly record struct CueSpec(string File, int Priority, float GainDb, bool Warning = false);

    // Higher priorities may interrupt lower-priority general voices. The warning channel
    // is separate, so a rapid burst of hits cannot displace a danger/safe-area warning.
    private static readonly Dictionary<AudioCue, CueSpec> Specs = new()
    {
        [AudioCue.Impact] = new("impact.wav", 0, -12f),
        [AudioCue.LanceCast] = new("lance_cast.wav", 1, -9f),
        [AudioCue.CleaveCast] = new("cleave_cast.wav", 1, -9f),
        [AudioCue.Dodge] = new("dodge.wav", 1, -11f),
        [AudioCue.CircleWarning] = new("circle_warning.wav", 3, -5f, true),
        [AudioCue.RingWarning] = new("ring_warning.wav", 3, -5f, true),
        [AudioCue.Resonance] = new("resonance.wav", 2, -8f),
        [AudioCue.Reward] = new("reward.wav", 2, -9f),
    };

    private sealed class Voice(AudioStreamPlayer player)
    {
        public AudioStreamPlayer Player { get; } = player;
        public AudioCue? Cue { get; set; }
        public int Priority { get; set; }
        public ulong Order { get; set; }
        public float GainDb { get; set; }
    }

    private readonly Dictionary<AudioCue, AudioStream> _streams = new();
    private readonly List<Voice> _general = new(GeneralVoiceLimit);
    private Voice? _warning;
    private bool _ready;
    private ulong _order;
    private float _sfxVolume = 0.65f;

    public override void _Ready()
    {
        ProcessMode = ProcessModeEnum.Pausable;
        foreach (var (cue, spec) in Specs)
        {
            var path = AssetRoot + spec.File;
            // Expected during the asset-free draft: skip missing resources without loading
            // or synthesizing a fallback. Present-but-corrupt imports still need repair.
            if (ResourceLoader.Exists(path) && ResourceLoader.Load<AudioStream>(path) is { } stream)
                _streams.Add(cue, stream);
        }

        for (var i = 0; i < GeneralVoiceLimit; i++)
            _general.Add(NewVoice($"Sfx{i}"));
        _warning = NewVoice("Warning");
        _ready = true;
    }

    private Voice NewVoice(string name)
    {
        var player = new AudioStreamPlayer { Name = name };
        if (AudioServer.GetBusIndex("SFX") >= 0)
            player.Bus = "SFX";

        AddChild(player);
        return new Voice(player);
    }

    /// <summary>True only when the requested stream was successfully loaded.</summary>
    public bool HasCue(AudioCue cue) => _ready && _streams.ContainsKey(cue);

    /// <summary>
    /// Dispatches one loaded cue. Returns true if playback was requested, not proof that
    /// the listener heard it. Equal/lower priority bursts do not evict active general voices.
    /// </summary>
    public bool TryPlay(AudioCue cue, float attenuationDb = 0f)
    {
        if (!_ready || !CanProcess() || _sfxVolume <= 0f ||
            !float.IsFinite(attenuationDb) || !_streams.TryGetValue(cue, out var stream))
            return false;

        var spec = Specs[cue];
        Voice? voice;
        if (spec.Warning)
        {
            voice = _warning;
            if (voice is null || (voice.Player.Playing && voice.Cue == cue))
                return false;
        }
        else
        {
            voice = FindGeneralVoice(spec.Priority);
            if (voice is null)
                return false;
        }

        voice.Player.Stop();
        voice.Cue = cue;
        voice.Priority = spec.Priority;
        voice.Order = ++_order;
        voice.GainDb = spec.GainDb + Math.Clamp(attenuationDb, -24f, 0f);
        Mix(voice);
        voice.Player.Stream = stream;
        voice.Player.Play();
        return true;
    }

    private Voice? FindGeneralVoice(int priority)
    {
        Voice? candidate = null;
        foreach (var voice in _general)
        {
            if (!voice.Player.Playing)
                return voice;

            if (voice.Priority >= priority)
                continue;
            if (candidate is null || voice.Priority < candidate.Priority ||
                (voice.Priority == candidate.Priority && voice.Order < candidate.Order))
                candidate = voice;
        }

        return candidate;
    }

    /// <summary>Local normalized SFX gain, including active voices. Zero also cancels playback.</summary>
    public void SetSfxVolume(float linear)
    {
        if (!float.IsFinite(linear))
            return;

        _sfxVolume = Math.Clamp(linear, 0f, 1f);
        if (_sfxVolume == 0f)
            StopAll();

        foreach (var voice in _general)
            Mix(voice);
        if (_warning is not null)
            Mix(_warning);
    }

    private void Mix(Voice voice)
    {
        var volumeDb = _sfxVolume > 0f ? 20f * MathF.Log10(_sfxVolume) : -80f;
        voice.Player.VolumeDb = Math.Max(-80f, voice.GainDb + volumeDb);
    }

    /// <summary>Cancel stale tails at the start of a new encounter or before a zone change.</summary>
    public void StopAll()
    {
        foreach (var voice in _general)
            Stop(voice);
        if (_warning is not null)
            Stop(_warning);
    }

    private static void Stop(Voice voice)
    {
        voice.Player.Stop();
        voice.Cue = null;
        voice.Player.Stream = null;
    }

    public override void _ExitTree()
    {
        _ready = false;
        StopAll();
    }
}
