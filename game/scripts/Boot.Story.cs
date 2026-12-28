using System.Collections.Generic;
using System.Linq;
using Godot;
using Shardbound.Core.Party;
using Shardbound.Core.Story;
using Shardbound.Core.World;

namespace Shardbound.Game;

/// <summary>The opening: the bell, the guardian, and the traveller who heard it too.</summary>
public partial class Boot
{
    /// <summary>How long a victory is shown before the traveller speaks.</summary>
    private const float MeetingDelay = 1.5f;

    private const string FindTamsin = "Take the gateway to town and find Tamsin, the records keeper.";

    private bool _telling;
    /// <summary>The game whose opening has been shown. A new game has a new story, so it gets its own.</summary>
    private StoryState? _openingShownFor;
    private float _sinceVictory;
    private string _padsShownFor = "";

    /// <summary>Chapter 2: what the visitor left by the wild gate.</summary>
    private bool SatchelDue => Story.Flags.Contains(PrototypeStory.ChapterOneDone)
        && !Story.Knowledge.Knows(StoryState.Player, PrototypeStory.Recording);

    /// <summary>Chapter 2: the visitor, back in town for it.</summary>
    private bool EnvoyDue => Story.Knowledge.Knows(StoryState.Player, PrototypeStory.Recording)
        && !Story.Flags.Contains(PrototypeStory.ChapterTwoDone);

    /// <summary>Everything the pads depend on, so that they are rebuilt when a conversation changes any of it.</summary>
    private string PadsWanted
    {
        get
        {
            var talks = StoryPads().Select(p => p.Name + p.Talk.Id);
            return $"{SatchelDue} {EnvoyDue} {BrokenStories.Open(Story)} {LastChapters.DoorOpen(Story)} {string.Join(' ', talks)}";
        }
    }

    private const string SidePad = "side:";

    /// <summary>The people and finds of chapters 3 to 6, and of side stories, that are here now.</summary>
    private IEnumerable<(string Name, Vector2 At, string Label, Conversation Talk)> StoryPads()
    {
        var origin = StoryContext.Origin;
        if (_zone == Zone.Town && LastChapters.CouncilOpen(Story))
            yield return ("council", new Vector2(960, 200), "The five factions", LastChapters.CouncilNow(Story, origin));
        if (_zone != Zone.Place || !BrokenStories.Open(Story))
            yield break;

        var first = PlaceSpot(PlaceId, 0);
        var second = PlaceSpot(PlaceId, 1);
        if (PlaceId == LastChapters.Place)
        {
            if (LastChapters.Ended(Story))
                yield break;
            yield return ("contact", first, "The queue", LastChapters.QueueNow(Story, origin));
            if (LastChapters.IlseNow(Story, origin) is { } ilse)
                yield return ("find", second, "Ilse", ilse);
            yield break;
        }

        // Side stories wait for the street to be quiet, as some of their spots are within a sentry's sight.
        if (Story.Flags.Contains($"place.{PlaceId}.won"))
        {
            foreach (var (spot, label, talk) in SideStories.At(Story, PlaceId))
                yield return (SidePad + spot, Spot(spot), label, talk);
        }

        var tale = BrokenStories.Of(PlaceId);
        yield return ("contact", first, tale.Contact, tale.ContactNow(Story));
        if (tale.SecondNow(Story, origin) is { } next)
            yield return ("find", second, tale.Found(Story) ? tale.Leader : next.Start.Speaker, next);
    }

    /// <summary>The travel gate: five factions, in any order.</summary>
    private (string, IReadOnlyList<(string, System.Action)>) TravelPage()
    {
        var lines = new List<string> { "TRAVEL GATE", "The gate knows five roads. You can take them in any order, and come back whenever you like." };
        var actions = new List<(string, System.Action)>();
        foreach (var tale in BrokenStories.Tales)
        {
            var state = tale.Done(Story) ? "done" : Story.Flags.Contains(tale.Asked) ? "under way" : $"{tale.Contact} is asking for help";
            actions.Add(($"{tale.Name}: {state}", () => Travel(tale.Id)));
        }

        return (string.Join('\n', lines), actions);
    }

    private void Travel(string place)
    {
        _dialogue.Leave();
        EnterPlace(place);
    }

    private PrototypeStory.Telling Telling => PrototypeStory.For(StoryContext.Origin);

    private string CompanionName => Companion == Kit.Lancer ? "Mira" : "Cael";

    // For the engine smoke tests: as if chapters 1 and 2 had been played, with the crystal handed over.
    public void SkipStoryTo(int chapter)
    {
        if (chapter < 3)
            return;
        Story.Flags.UnionWith(new[]
        {
            PrototypeStory.Begun, PrototypeStory.Met, PrototypeStory.ChapterOneDone, PrototypeStory.EnvoyAnswered,
            PrototypeStory.CrystalGiven, PrototypeStory.ChapterTwoDone,
        });
        foreach (var fact in new[] { PrototypeStory.Testimony, PrototypeStory.Record, PrototypeStory.TornPage, PrototypeStory.Recording })
            Story.Knowledge.Learn(StoryState.Player, fact);
    }

    public string EndingTitle => EndingWords.Title;

    /// <summary>Only the real game calls this by itself; tests ask for it.</summary>
    public void BeginStory() => _telling = true;

    /// <summary>
    /// The guardian has fallen and the traveller has not been answered. A partner, or someone who already left,
    /// is not met anew.
    /// </summary>
    private bool MeetingDue => _telling && _zone == Zone.Story && BruteVitals.IsDead && !_player.Vitals.IsDead
        && !HasPartner && Story.Flags.Contains(PrototypeStory.Begun) && !Story.Flags.Contains(PrototypeStory.Met)
        && Story.With(Companion.Id).Former is null;

    private void OpenMeeting()
    {
        _sinceVictory = MeetingDelay;
        _notice = FindTamsin;
        _dialogue.Open(Telling.Meeting);
    }

    /// <summary>Runs only while no screen is open, as those pause the game.</summary>
    private void TickStory(float delta)
    {
        // The last words are shown in town.
        if (_zone == Zone.Place && LastChapters.Ended(Story) && !Story.Flags.Contains(MainRoad.StoryEndSeen))
        {
            EnterZone(Zone.Town);
            return;
        }

        if (_padsShownFor != PadsWanted)
        {
            if (EnvoyDue)
                _notice = "The gate stays lit behind you. Somebody in town will have noticed.";
            BuildPads();
        }

        if (!_telling)
            return;

        if (!Story.Flags.Contains(PrototypeStory.Begun))
        {
            TellOpening();
            return;
        }

        if (!MeetingDue)
        {
            _sinceVictory = 0f;
            return;
        }

        // Once per victory. Leaving the conversation early keeps it for Enter, or for town.
        var before = _sinceVictory;
        _sinceVictory += delta;
        if (before < MeetingDelay && _sinceVictory >= MeetingDelay)
            OpenMeeting();
    }

    /// <summary>
    /// Asks a new player who they are, then plays the opening once. An expedition or the boss is never
    /// interrupted: the opening waits for town.
    /// </summary>
    private void TellOpening()
    {
        if (_openingShownFor == Story)
        {
            // It has just been closed. Quitting halfway through plays it again next time.
            Story.Flags.Add(PrototypeStory.Begun);
            Save();
            return;
        }

        if (_zone == Zone.Town)
            EnterZone(Zone.Story);
        if (_zone != Zone.Story)
            return;

        if (Xp == 0 && !Story.Flags.Contains(PrototypeStory.Chosen))
        {
            _dialogue.Open(PrototypeStory.Choose);
            return;
        }

        const string task = "The guardian is awake. Stop it.";
        _notice = _notice.Length == 0 ? task : $"{_notice}\n{task}";
        _openingShownFor = Story;
        _dialogue.Open(Telling.Opening);
    }
}
