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
    private (bool, bool) _padsShownFor;

    /// <summary>Chapter 2: what the visitor left by the wild gate.</summary>
    private bool SatchelDue => Story.Flags.Contains(PrototypeStory.ChapterOneDone)
        && !Story.Knowledge.Knows(StoryState.Player, PrototypeStory.Recording);

    /// <summary>Chapter 2: the visitor, back in town for it.</summary>
    private bool EnvoyDue => Story.Knowledge.Knows(StoryState.Player, PrototypeStory.Recording)
        && !Story.Flags.Contains(PrototypeStory.ChapterTwoDone);

    private PrototypeStory.Telling Telling => PrototypeStory.For(StoryContext.Origin);

    private string CompanionName => Companion == Kit.Lancer ? "Mira" : "Cael";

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
        if (_padsShownFor != (SatchelDue, EnvoyDue))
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
