using Godot;
using Shardbound.Core.Story;
using Shardbound.Core.World;

namespace Shardbound.Game;

/// <summary>The title and ending screens, and the way to the next place in the wild.</summary>
public partial class Boot
{
    private TitlePanel _title = null!;
    private bool _withTitle;

    public bool SettingsOpen => _settingsPanel.Visible;
    public bool TitleOpen => _title.Visible;

    // Read by the engine smoke tests.
    public string TitleText => _title.Text;
    public string TitleClipped => _title.Clipped;

    /// <summary>Only the real game calls this by itself; tests ask for it.</summary>
    public void ShowTitle()
    {
        _withTitle = true;
        _title.OpenMenu();
    }

    /// <summary>Leaves play for the title. Continue picks it up again from where it was.</summary>
    public void BackToTitle()
    {
        if (HasSave)
            Save();
        _title.Underway = true;
        ShowTitle();
    }

    public void OpenSettings() => _settingsPanel.Open();

    /// <summary>The saved game in a few words.</summary>
    public string SaveSummary => $"{_hero.Name}, level {Level}, day {_realm.Day + 1}";

    public string EndingSummary =>
        $"Level {Level}   ·   Day {_realm.Day + 1}   ·   {(HasPartner ? $"with {Companion.Name}" : "alone")}";

    public void Quit()
    {
        if (HasSave)
            Save();
        GetTree().Quit();
    }

    private void TickTitle()
    {
        if (_withTitle && EndingDue && !GetTree().Paused)
            _title.OpenEnding();
    }

    /// <summary>Where to go next in the wild, or nothing once it is in view or there is nowhere left.</summary>
    private HudPointer? Pointer(Player hero)
    {
        if (_zone != Zone.Wilderness || _brute.Phase != 0 || hero.Vitals.IsDead)
            return null;

        // In the objective's order: finds at risk, then the mystery, then the camps.
        var lead = MainRoad.FollowsLead(Story);
        var (name, goal) = !_pouch.IsEmpty ? ("Outpost", Center(Wilderness.Outpost))
            : lead && _pads.TryGetValue("satchel", out var satchel) ? ("Satchel", satchel)
            : lead || _camp < 0 ? ("Town", Center(Wilderness.Gate))
            : _camp == Wilderness.CampCount ? ("Elder guardian", _brute.GlobalPosition)
            : ("Next camp", _brute.GlobalPosition);
        var way = goal - hero.GlobalPosition;
        return way.Length() < 260f ? null : new HudPointer(name, way.Angle());
    }
}
