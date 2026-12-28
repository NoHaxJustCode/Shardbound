using Godot;
using Shardbound.Core;
using Shardbound.Core.Items;
using Shardbound.Core.Party;
using Shardbound.Core.Story;
using Shardbound.Core.World;

namespace Shardbound.Game;

/// <summary>The game from beginning to end: starting over, finding a partner, what to do next, and the ending.</summary>
public partial class Boot
{
    /// <summary>True when there is a saved game, so a title screen can offer to continue.</summary>
    public bool HasSave { get; private set; }

    /// <summary>What to do next, in one sentence.</summary>
    public string Objective => MainRoad.Objective(Story, !_pouch.IsEmpty);

    /// <summary>True in town, once, after the first victory over the Warden. <see cref="EndingShown"/> settles it.</summary>
    public bool EndingDue => _zone == Zone.Town && MainRoad.EndingDue(Story);

    public void EndingShown()
    {
        if (!EndingDue)
            return;

        Reached(MainRoad.EndingSeen);
        Save();
    }

    /// <summary>
    /// Starts over with nothing earned, alone, at the trial. This replaces the saved game (the one before it stays
    /// as the backup until the next save), so ask first when <see cref="HasSave"/> is true.
    /// </summary>
    public void StartNewGame(bool blade)
    {
        var seed = Time.GetTicksUsec() ^ (ulong)System.DateTime.UtcNow.Ticks;
        _rewards = new Rewards(seed);
        _rolls = new SeededRandom(seed + 1);
        _worldSeed = seed + 2;
        _realm = new Realm(_worldSeed);
        Loadout = new Loadout();
        Story = new StoryState();
        _pouch = new Pouch();
        _cleared.Clear();
        _encounter = 0;
        _miniboss = false;
        _spoils = "";
        _boardNews = "";
        _checkpoint = Checkpoint.Town;
        _hero = blade ? Kit.Blade : Kit.Lancer;
        _party = new PartyState(_hero.Id, Roster);
        // Also writes the save.
        EnterZone(Zone.Story, _playerStart);
    }

    /// <summary>
    /// Puts changed gear and skills to use. In town it happens on the spot; anywhere else it starts the fight over.
    /// </summary>
    public void ApplyBuild()
    {
        if (_zone != Zone.Town)
        {
            Restart();
            return;
        }

        _player.Configure(Loadout.Build(_hero), Loadout.Inscriptions(_hero));
        _partner.Configure(Loadout.Build(Companion), Loadout.Inscriptions(Companion));
    }

    private void Reached(string step) => Story.Flags.Add(step);

    /// <summary>Saves from before the road existed say how far they got in other ways.</summary>
    private void FindRoad()
    {
        if (Loadout.Journey.Xp > 0)
            Reached(MainRoad.TrialWon);
        if (_cleared.Count > 0)
            Reached(MainRoad.CampCleared);
        if (_cleared.Contains(Wilderness.CampCount))
            Reached(MainRoad.LairCleared);
    }

    /// <summary>Someone in town who would travel with you. Those who left over the story are met elsewhere.</summary>
    private void AddCompanionPad()
    {
        if (_zone == Zone.Town && !HasPartner && Story.With(Companion.Id).Former is null)
            AddPad("companion", new Vector2(1600, 1000), $"{Companion.Name} (F)");
    }

    private void RecruitCompanion()
    {
        if (HasPartner || Story.With(Companion.Id).Former is not null)
            return;

        _party.Recruit(Companion.Id);
        _partner.Configure(Loadout.Build(Companion), Loadout.Inscriptions(Companion));
        _partner.Position = _player.Position + new Vector2(-70, 0);
        _partner.ResetPhysicsInterpolation();
        ShowPartner();
        ApplyControl();
        BuildPads();
        _notice = $"{Companion.Name} joins you.";
        Save();
    }
}
