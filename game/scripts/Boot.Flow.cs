using System.Linq;
using Godot;
using Shardbound.Core;
using Shardbound.Core.Items;
using Shardbound.Core.Party;
using Shardbound.Core.Story;
using Shardbound.Core.World;

namespace Shardbound.Game;

/// <summary>The game from beginning to end: starting over, what to do next, and the ending.</summary>
public partial class Boot
{
    /// <summary>True when there is a saved game, so a title screen can offer to continue.</summary>
    public bool HasSave { get; private set; }

    /// <summary>What to do next, in one sentence.</summary>
    public string Objective => MainRoad.Objective(Story, !_pouch.IsEmpty);

    /// <summary>True in town, once, after the first victory over the Warden. <see cref="EndingShown"/> settles it.</summary>
    public bool EndingDue => _zone == Zone.Town && MainRoad.EndingDue(Story);

    public (string Title, string Text) EndingWords => MainRoad.EndingWords(Story);

    public void EndingShown()
    {
        if (!EndingDue)
            return;

        MainRoad.EndingShown(Story);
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
        // The fighter is already picked, so the opening must not ask again.
        Story.Flags.Add(PrototypeStory.Chosen);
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
    /// Puts changed gear and skills to use. Where it is quiet it happens on the spot; anywhere else it starts the fight over.
    /// </summary>
    public void ApplyBuild()
    {
        if (!Quiet)
        {
            Restart();
            return;
        }

        Outfit(_player, _hero);
        Outfit(_partner, Companion);
    }

    /// <summary>Gives a fighter what their gear and skills add up to, at full health.</summary>
    private void Outfit(Player fighter, Kit kit)
    {
        fighter.Configure(Loadout.Build(kit), Loadout.Inscriptions(kit));
        fighter.Wear(Loadout.Inventory.WornBy(kit.Id));
    }

    private void Reached(string step) => Story.Flags.Add(step);

    /// <summary>Saves from before the road existed say how far they got in other ways.</summary>
    private void FindRoad()
    {
        if (Loadout.Journey.Xp > 0 && !Place.All.Any(place => place.IsQuiet(Story)))
            Reached(MainRoad.TrialWon);
        if (_cleared.Count > 0)
            Reached(MainRoad.CampCleared);
        if (_cleared.Contains(Wilderness.CampCount))
            Reached(MainRoad.LairCleared);
    }
}
