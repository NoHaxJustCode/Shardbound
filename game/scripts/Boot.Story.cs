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
    private float _sinceVictory;

    private PrototypeStory.Telling Telling => PrototypeStory.For(StoryContext.Origin);

    private string CompanionName => Companion == Kit.Lancer ? "Mira" : "Cael";

    /// <summary>
    /// Plays the opening unless it has been heard. Only the real game calls this by itself; tests ask for it. An
    /// expedition is never interrupted: the opening then waits for a start in town.
    /// </summary>
    public void BeginStory()
    {
        _telling = true;
        if (Story.Flags.Contains(PrototypeStory.Begun) || _zone == Zone.Wilderness)
            return;

        if (_zone != Zone.Story)
            EnterZone(Zone.Story);
        _notice = "The guardian is awake. Stop it.";
        _dialogue.Open(Telling.Opening);
    }

    /// <summary>
    /// The guardian has fallen and the traveller has not been answered. Someone who already left is not met anew.
    /// </summary>
    private bool MeetingDue => _telling && _zone == Zone.Story && BruteVitals.IsDead && !_player.Vitals.IsDead
        && !Story.Flags.Contains(PrototypeStory.Met) && Story.With(Companion.Id).Former is null;

    private void OpenMeeting()
    {
        _notice = FindTamsin;
        _dialogue.Open(Telling.Meeting);
    }

    private void TickStory(float delta)
    {
        if (!MeetingDue)
        {
            _sinceVictory = 0f;
            return;
        }

        // Once per victory. Leaving the conversation early keeps it for Enter or the next victory.
        var before = _sinceVictory;
        _sinceVictory += delta;
        if (before < MeetingDelay && _sinceVictory >= MeetingDelay && !GetTree().Paused)
            OpenMeeting();
    }
}
