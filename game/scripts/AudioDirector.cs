using System.Collections.Generic;
using Godot;
using Shardbound.Core.Combat;
using Shardbound.Core.Party;
using Shardbound.Core.World;

namespace Shardbound.Game;

/// <summary>
/// Plays all sound. It watches the fight and the zone from outside and never changes them, so rules, AI and
/// saves know nothing about audio. A sound file that is missing is simply silent.
/// The files are made by tools/audio/make_audio.py.
/// </summary>
public partial class AudioDirector : Node
{
    private const string Folder = "res://assets/audio/";
    private const float FadeSeconds = 1.2f;

    /// <summary>Fight music carries on this long after the enemy loses interest, so it does not flicker.</summary>
    private const float CalmAfter = 2.5f;

    private const float PartnerDb = -5f;
    private const float SilentDb = -60f;

    /// <summary>How far the music steps back while a victory or defeat phrase plays, and for how long.</summary>
    private const float DuckDb = -16f;
    private const float DuckSeconds = 3f;

    // Loudness in the mix. Warnings sit on top because the player has to act on them.
    private static readonly Dictionary<string, float> Cues = new()
    {
        ["lance_hit"] = -8f,
        ["sword_hit"] = -8f,
        ["hero_hurt"] = -5f,
        ["lance_cast"] = -9f,
        ["cleave_cast"] = -8f,
        ["dodge"] = -9f,
        ["circle_warning"] = -4f,
        ["ring_warning"] = -4f,
        ["slam"] = -6f,
        ["resonance"] = -5f,
        ["enemy_down"] = -5f,
        ["boss_phase"] = -4f,
        ["swap"] = -14f,
        ["gate"] = -11f,
        ["victory"] = -4f,
        ["defeat"] = -4f,
        ["level_up"] = -6f,
    };

    // Repeated often enough that an identical sound each time would grate.
    private static readonly HashSet<string> Varied = new() { "lance_hit", "sword_hit", "hero_hurt", "lance_cast", "cleave_cast", "dodge", "slam" };

    private static readonly HashSet<string> Thrown = new() { "lance_hit" };

    private sealed class Fighter(Player player)
    {
        public Player Player { get; } = player;
        public Actor? Actor { get; set; }
        public float Health { get; set; }
        public float Skill { get; set; }
        public float Basic { get; set; }
        public float Dodge { get; set; }
    }

    private readonly Boot _boot;
    private readonly Dictionary<string, AudioStreamPlayer> _players = new();
    private readonly Dictionary<string, int> _played = new();
    private readonly Dictionary<string, AudioStreamPlayer> _tracks = new();
    private readonly HashSet<string> _started = new();
    private readonly Fighter[] _heroes;
    private readonly Brute _brute;
    private readonly Vitals _enemy;
    private Actor? _enemyActor;
    private float _enemyHealth;
    private int _resonances;
    private int _enemyPhase;
    private int _bossPhase;
    private int _zone;
    private int _level;
    private bool _swapped;
    private bool _over;
    private float _calmIn;
    private readonly HashSet<string> _swings = new();
    private float _levelUpIn;
    private float _duckIn;
    private bool _listening;

    public AudioDirector(Boot boot)
    {
        _boot = boot;
        Name = "Audio";
        // Music plays on in the pause menu, where the volume is set.
        ProcessMode = ProcessModeEnum.Always;
        // After everyone else has moved and struck in this step.
        ProcessPhysicsPriority = 100;
        _heroes = new[] { new Fighter(boot.GetNode<Player>("Player")), new Fighter(boot.GetNode<Player>("Partner")) };
        _brute = boot.GetNode<Brute>("Brute");
        _enemy = _brute.GetNode<Vitals>("Vitals");
    }

    // Read by the engine smoke tests.
    public string Track { get; private set; } = "";
    public int Played(string cue) => _played.GetValueOrDefault(cue);
    public int LoadedCount => _players.Count + _tracks.Count;
    public float TrackDb(string track) => _tracks[track].VolumeDb;
    public bool TrackPlaying(string track) => _tracks[track].Playing;

    public override void _Ready()
    {
        AddBus("Music");
        AddBus("SFX");
        foreach (var (cue, volume) in Cues)
        {
            if (LoadCue(cue) is not { } stream)
                continue;

            // One player each, so a burst of hits can never cut off a warning.
            _players[cue] = new AudioStreamPlayer
            {
                Stream = stream, Bus = "SFX", VolumeDb = volume, MaxPolyphony = 3, ProcessMode = ProcessModeEnum.Pausable,
            };
            AddChild(_players[cue]);
        }

        foreach (var track in new[] { "town", "wilds", "combat", "boss" })
        {
            if (Load($"music/{track}.ogg") is not AudioStreamOggVorbis music)
                continue;

            music.Loop = true;
            _tracks[track] = new AudioStreamPlayer { Stream = music, Bus = "Music", VolumeDb = SilentDb };
            AddChild(_tracks[track]);
        }

    }

    /// <summary>Lets go of anything still sounding, or the engine reports it as leaked when the game closes.</summary>
    public override void _ExitTree()
    {
        foreach (var player in _players.Values)
            player.Stop();
        foreach (var player in _tracks.Values)
            player.Stop();
    }

    /// <summary>One file, or several takes named cue_0, cue_1 and so on, which then never play twice in a row.</summary>
    private static AudioStream? LoadCue(string cue)
    {
        if (Load($"sfx/{cue}.wav") is { } single)
            return single;

        var takes = new AudioStreamRandomizer { PlaybackMode = AudioStreamRandomizer.PlaybackModeEnum.RandomNoRepeats };
        while (Load($"sfx/{cue}_{takes.StreamsCount}.wav") is { } take)
            takes.AddStream(-1, take);
        return takes.StreamsCount > 0 ? takes : null;
    }

    private static AudioStream? Load(string file) =>
        ResourceLoader.Exists(Folder + file) ? ResourceLoader.Load<AudioStream>(Folder + file) : null;

    private static void AddBus(string name)
    {
        if (AudioServer.GetBusIndex(name) >= 0)
            return;

        AudioServer.AddBus();
        AudioServer.SetBusName(AudioServer.BusCount - 1, name);
        AudioServer.SetBusSend(AudioServer.BusCount - 1, "Master");
    }

    private void ApplyVolume()
    {
        SetBus("Music", _boot.Settings.MusicVolume);
        SetBus("SFX", _boot.Settings.SfxVolume);
    }

    private static void SetBus(string name, float volume)
    {
        var bus = AudioServer.GetBusIndex(name);
        AudioServer.SetBusMute(bus, volume <= 0f);
        // Squared, so that the middle of the range sounds about half as loud.
        AudioServer.SetBusVolumeDb(bus, volume <= 0f ? SilentDb : Mathf.LinearToDb(volume * volume));
    }

    private void Play(string cue, float offsetDb = 0f)
    {
        _played[cue] = Played(cue) + 1;
        if (!_players.TryGetValue(cue, out var player))
            return;

        player.VolumeDb = Cues[cue] + offsetDb;
        // The engine's own randomness: the game's seeded dice must not be used up by sound.
        player.PitchScale = Varied.Contains(cue) ? (float)GD.RandRange(0.97, 1.03) : 1f;
        player.Play();
    }

    public override void _PhysicsProcess(double delta)
    {
        ApplyVolume();
        // Effects are held while the game is paused, so the timers around them must wait as well.
        if (GetTree().Paused)
            return;

        if (!_listening)
        {
            // Loading a save moves the party and raises its level before the first step. None of that is news.
            _listening = true;
            (_zone, _swapped, _over, _level) = (_boot.CurrentZone, _boot.ControllingPartner, _boot.FightOver, _boot.Level);
        }

        // A restart hands control back to the protagonist, which is not a swap.
        var restarted = _heroes[0].Actor != _heroes[0].Player.Vitals.Actor;
        _swings.Clear();
        foreach (var hero in _heroes)
            Listen(hero);
        ListenToEnemy();
        ListenToSession((float)delta, restarted);
        ChooseTrack((float)delta);
        Fade((float)delta);
    }

    /// <summary>A cooldown that has gone up means the action was really carried out, by hand or by the AI.</summary>
    private void Listen(Fighter hero)
    {
        var actor = hero.Player.Vitals.Actor;
        var skill = actor.CooldownRemaining(hero.Player.Kit.Skill.Id);
        var basic = actor.CooldownRemaining(hero.Player.Kit.Basic.Id);
        var dodge = actor.CooldownRemaining(Player.Dodge.Id);
        // A new actor is a restart, not an event.
        if (hero.Actor == actor)
        {
            var offset = hero.Player.Controlled ? 0f : PartnerDb;
            // Everything but a thrown lance lands in the step it is used.
            var sword = hero.Player.Kit.Shape != SkillShape.Line;
            if (basic > hero.Basic || (sword && skill > hero.Skill))
                _swings.Add(sword ? "sword_hit" : "lance_hit");
            if (skill > hero.Skill)
                Play(hero.Player.Kit.Shape == SkillShape.Line ? "lance_cast" : "cleave_cast", offset);
            if (dodge > hero.Dodge)
                Play("dodge", offset);
            if (actor.Health < hero.Health)
                Play("hero_hurt", offset);
        }

        (hero.Actor, hero.Health, hero.Skill, hero.Basic, hero.Dodge) = (actor, actor.Health, skill, basic, dodge);
    }

    private void ListenToEnemy()
    {
        var actor = _enemy.Actor;
        var phase = _brute.Phase;
        if (_enemyActor == actor)
        {
            if (actor.Health < _enemyHealth)
            {
                // With no swing in this step, it was a lance in flight.
                foreach (var hit in _swings.Count > 0 ? _swings : Thrown)
                    Play(hit);
                if (actor.IsDead)
                    Play("enemy_down");
            }

            if (_enemy.Resonances > _resonances)
                Play("resonance");
            if (phase != _enemyPhase && phase == (int)EnemyPhase.Windup)
                Play(_brute.Inverted ? "ring_warning" : "circle_warning");
            if (phase != _enemyPhase && _enemyPhase == (int)EnemyPhase.Windup && phase == (int)EnemyPhase.Recover)
                Play("slam");
            if (_brute.BossPhase > _bossPhase)
                Play("boss_phase");
        }

        (_enemyActor, _enemyHealth, _resonances) = (actor, actor.Health, _enemy.Resonances);
        (_enemyPhase, _bossPhase) = (phase, _brute.BossPhase);
    }

    private bool PartyDown => _heroes[0].Player.Vitals.IsDead && (!_boot.HasPartner || _heroes[1].Player.Vitals.IsDead);

    private void ListenToSession(float delta, bool restarted)
    {
        if (_boot.CurrentZone != _zone)
            Play("gate");
        else if (_boot.ControllingPartner != _swapped && !restarted && !PartyDown)
            Play("swap");

        if (_boot.FightOver && !_over)
        {
            Play(PartyDown ? "defeat" : "victory");
            _duckIn = DuckSeconds;
        }

        // Comes in over the last held chord of the victory phrase, which is in the same key.
        if (_boot.Level > _level)
            _levelUpIn = 1.6f;
        if (_levelUpIn > 0f && (_levelUpIn -= delta) <= 0f)
            Play("level_up");

        (_zone, _swapped, _over, _level) = (_boot.CurrentZone, _boot.ControllingPartner, _boot.FightOver, _boot.Level);
    }

    private void ChooseTrack(float delta)
    {
        var fighting = _brute.ProcessMode != ProcessModeEnum.Disabled && !_enemy.IsDead && !PartyDown
            && _brute.Phase != (int)EnemyPhase.Idle;
        _calmIn = fighting ? CalmAfter : Mathf.Max(0f, _calmIn - delta);

        if (_over)
            _calmIn = 0f;

        var wanted = ((Zone)_zone, _over) switch
        {
            (Zone.Town, _) => "town",
            (_, true) => "wilds",
            (Zone.Boss, _) => "boss",
            _ => _calmIn > 0f ? "combat" : "wilds",
        };
        if (wanted == Track)
            return;

        Track = wanted;
        if (!_tracks.TryGetValue(wanted, out var next))
            return;

        // Fight music starts from the top, unless it is still fading out. Calm tracks pick up where they were.
        next.StreamPaused = false;
        if (_started.Add(wanted) || (wanted is "combat" or "boss" && next.VolumeDb <= SilentDb))
            next.Play();
    }

    private void Fade(float delta)
    {
        _duckIn = Mathf.Max(0f, _duckIn - delta);
        foreach (var (name, player) in _tracks)
        {
            var goal = name != Track ? SilentDb : _duckIn > 0f ? DuckDb : 0f;
            // Fights come in fast; everything else eases over.
            var rate = -SilentDb / (name == Track && Track is "combat" or "boss" ? 0.3f : FadeSeconds);
            player.VolumeDb = Mathf.MoveToward(player.VolumeDb, goal, rate * delta);
            if (name != Track && player.VolumeDb <= SilentDb && _started.Contains(name))
                player.StreamPaused = true;
        }
    }
}
