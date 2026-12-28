using System.Collections.Generic;
using System.Linq;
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

    /// <summary>How long after a rush begins its hits can still land.</summary>
    private const float RushSeconds = 0.2f;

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
        ["lance_cast"] = -11f,
        ["cleave_cast"] = -11f,
        ["rush"] = -11f,
        ["guard"] = -9f,
        ["block"] = -7f,
        ["mark_cast"] = -11f,
        ["big_mark"] = -9f,
        ["blast"] = -8f,
        ["big_blast"] = -5f,
        ["dodge"] = -13f,
        ["circle_warning"] = -4f,
        ["ring_warning"] = -4f,
        ["small_warning"] = -9f,
        ["slam"] = -6f,
        ["small_slam"] = -11f,
        ["small_down"] = -9f,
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
    private static readonly HashSet<string> Varied = new() { "lance_hit", "sword_hit", "hero_hurt", "lance_cast", "cleave_cast", "rush", "dodge", "slam", "small_slam", "small_down", "blast", "block" };

    private static readonly HashSet<string> Thrown = new() { "lance_hit" };

    private sealed class Fighter(Player player)
    {
        public Player Player { get; } = player;
        public Actor? Actor { get; set; }
        public float Health { get; set; }
        public float Shield { get; set; }
        public float[] Cooldowns { get; set; } = [];
        public float RushLeft { get; set; }
        public float Basic { get; set; }
        public float Dodge { get; set; }
    }

    /// <summary>What an enemy was like after the last step.</summary>
    private sealed record Foe(Actor Actor, float Health, int Resonances, int Phase, int BossPhase);

    private readonly Boot _boot;
    private readonly Dictionary<string, AudioStreamPlayer> _players = new();
    private readonly Dictionary<string, int> _played = new();
    private readonly Dictionary<string, AudioStreamPlayer> _tracks = new();
    private readonly HashSet<string> _started = new();
    private readonly Fighter[] _heroes;
    private readonly Brute _brute;
    private readonly Dictionary<Brute, Foe> _foes = new();
    private readonly HashSet<string> _heard = new();
    private readonly HashSet<Blast> _landed = new();
    private bool _wounded;
    private bool _blows;
    private int _zone;
    private int _level;
    private bool _swapped;
    private bool _over;
    private float _calmIn;
    private readonly HashSet<string> _strikes = new();
    private readonly HashSet<string> _rushes = new();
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
        _strikes.Clear();
        _rushes.Clear();
        ListenToEnemies();
        foreach (var hero in _heroes)
            Listen(hero, (float)delta);
        PlayHits(ListenToBlasts());
        ListenToSession((float)delta, restarted);
        ChooseTrack((float)delta);
        Fade((float)delta);
    }

    /// <summary>A cooldown that has gone up means the action was really carried out, by hand or by the AI.</summary>
    private void Listen(Fighter hero, float delta)
    {
        var actor = hero.Player.Vitals.Actor;
        var kit = hero.Player.Kit;
        var cooldowns = kit.Abilities.Select(ability => actor.CooldownRemaining(ability.Action.Id)).ToArray();
        var basic = actor.CooldownRemaining(kit.Basic.Id);
        var dodge = actor.CooldownRemaining(Player.Dodge.Id);
        hero.RushLeft -= delta;
        // A new actor is a restart, not an event.
        if (hero.Actor != actor)
            hero.RushLeft = 0f;
        else
        {
            var offset = hero.Player.Controlled ? 0f : PartnerDb;
            var weapon = WeaponHit(kit);
            if (basic > hero.Basic)
                _strikes.Add(weapon);
            for (var i = 0; i < cooldowns.Length; i++)
            {
                if (cooldowns[i] <= hero.Cooldowns[i])
                    continue;

                Play(CastCue(kit.Abilities[i]), offset);
                if (kit.Abilities[i].Shape == SkillShape.Around)
                    _strikes.Add(weapon);
                else if (kit.Abilities[i].Shape == SkillShape.Dash)
                    hero.RushLeft = RushSeconds;
            }

            if (hero.RushLeft > 0f)
                _rushes.Add(weapon);
            if (dodge > hero.Dodge)
                Play("dodge", offset);
            if (actor.Health < hero.Health)
                Play("hero_hurt", offset);
            else if (actor.Shield < hero.Shield && _blows)
                Play("block", offset);
        }

        (hero.Actor, hero.Health, hero.Shield, hero.Cooldowns, hero.Basic, hero.Dodge) =
            (actor, actor.Health, actor.Shield, cooldowns, basic, dodge);
    }

    private static string WeaponHit(Kit kit) => kit.Shape == SkillShape.Line ? "lance_hit" : "sword_hit";

    private static string CastCue(Ability ability) => ability.Shape switch
    {
        SkillShape.Line => "lance_cast",
        SkillShape.Around => "cleave_cast",
        SkillShape.Dash => "rush",
        SkillShape.Self => "guard",
        _ => Heavy(ability) ? "big_mark" : "mark_cast",
    };

    /// <summary>The ultimates strike a wider circle.</summary>
    private static bool Heavy(Ability ability) => ability.Radius >= 150f;

    /// <summary>Marked circles that went off in this step. The burst covers the hits it makes.</summary>
    private bool ListenToBlasts()
    {
        var landed = false;
        var blasts = GetTree().GetNodesInGroup("projectiles").OfType<Blast>().ToList();
        _landed.RemoveWhere(blast => !blasts.Contains(blast));
        foreach (var blast in blasts.Where(blast => blast.Landed && _landed.Add(blast)))
        {
            Play(Heavy(blast.Ability) ? "big_blast" : "blast");
            landed = true;
        }

        return landed;
    }

    /// <summary>Hears the guardian and its pack. Each sound plays once per step, however many it is true for.</summary>
    private void ListenToEnemies()
    {
        var enemies = GetTree().GetNodesInGroup("enemies").OfType<Brute>().ToList();
        foreach (var gone in _foes.Keys.Where(foe => !enemies.Contains(foe)).ToList())
            _foes.Remove(gone);

        _heard.Clear();
        _wounded = _blows = false;
        foreach (var brute in enemies)
        {
            var vitals = brute.GetNode<Vitals>("Vitals");
            var now = new Foe(vitals.Actor, vitals.Actor.Health, vitals.Resonances, brute.Phase, brute.BossPhase);
            // A new actor is a restart, not an event.
            if (_foes.TryGetValue(brute, out var before) && before.Actor == now.Actor)
                Compare(brute, before, now);
            _foes[brute] = now;
        }

        foreach (var cue in _heard)
            Play(cue);
    }

    private void Compare(Brute brute, Foe before, Foe now)
    {
        if (now.Health < before.Health)
        {
            _wounded = true;
            if (now.Actor.IsDead)
                _heard.Add(brute.Lesser ? "small_down" : "enemy_down");
        }

        if (now.Resonances > before.Resonances)
            _heard.Add("resonance");
        if (now.BossPhase > before.BossPhase)
            _heard.Add("boss_phase");
        if (now.Phase == before.Phase)
            return;

        if (brute.Harmless)
            return;

        if (now.Phase == (int)EnemyPhase.Windup)
            _heard.Add(brute.Lesser ? "small_warning" : brute.Inverted ? "ring_warning" : "circle_warning");
        else if (before.Phase == (int)EnemyPhase.Windup && now.Phase == (int)EnemyPhase.Recover)
        {
            _heard.Add(brute.Lesser ? "small_slam" : "slam");
            _blows = true;
        }
    }

    /// <summary>The weapon that wounded an enemy in this step.</summary>
    private void PlayHits(bool burst)
    {
        if (!_wounded)
            return;

        if (_strikes.Count == 0 && burst)
            return;

        // With neither a swing nor a rush in this step, it was a lance in flight.
        foreach (var hit in _strikes.Count > 0 ? _strikes : _rushes.Count > 0 ? _rushes : Thrown)
            Play(hit);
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
        var fighting = _brute.ProcessMode != ProcessModeEnum.Disabled && !PartyDown
            && _foes.Values.Any(foe => !foe.Actor.IsDead && foe.Phase != (int)EnemyPhase.Idle);
        _calmIn = fighting ? CalmAfter : Mathf.Max(0f, _calmIn - delta);

        if (_over)
            _calmIn = 0f;

        var wanted = ((Zone)_zone, _over) switch
        {
            (Zone.Town, _) => "town",
            (_, true) => "wilds",
            (Zone.Boss, _) => "boss",
            _ when _brute.IsBoss && _calmIn > 0f => "boss",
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
