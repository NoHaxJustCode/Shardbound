using System.Linq;
using Godot;
using Shardbound.Core.World;

namespace Shardbound.Game;

/// <summary>What side stories ask of the world: something to pick up, someone to walk with, a fight.</summary>
public partial class Boot
{
    private const float MeetReach = 110f;
    private const float WalkSpeed = 230f;

    private StoryFight? _fight;
    private Walk? _walk;
    private Node2D? _walker;
    private bool _following;

    private bool StoryFightOn => _fight is not null && !Story.Flags.Contains(_fight.Won);

    private Foe PlaceFoe => _fight?.Foe ?? _place.Foe;

    // Read by the engine smoke tests.
    public Vector2 WalkerAt => _walk is null ? Vector2.Zero : _walker!.Position;
    public bool Following => _following;

    /// <summary>
    /// A pad that is there until it is used once, and then sets the flag. Call it while pads are being built.
    /// </summary>
    public void AddFind(string spot, string label, string flag)
    {
        if (Story.Flags.Contains(flag))
            return;

        AddPad(FindPad + flag, Spot(spot), $"{label} (F)");
        _findNames[FindPad + flag] = label;
    }

    private const string FindPad = "find:";
    private readonly System.Collections.Generic.Dictionary<string, string> _findNames = new();

    private void PickUp(string pad)
    {
        Story.Flags.Add(pad[FindPad.Length..]);
        _notice = $"You take it: {_findNames[pad]}.";
        BuildPads();
        Save();
    }

    /// <summary>
    /// Starts a story's fight where the party stands. False if it is already won, or this is not its place, or
    /// the place is not quiet. Falling, or leaving, calls it off; the story can offer it again.
    /// </summary>
    public bool StartFight(string id)
    {
        var fight = StoryFight.Find(id);
        if (PlaceId != fight.Place || !Quiet || FightOver || Story.Flags.Contains(fight.Won))
            return false;

        ClearProjectiles();
        _fight = fight;
        _encounter++;
        PlaceEnemy();
        foreach (var enemy in _pack.Append(_brute).Where(enemy => enemy.Aggressive))
            enemy.Alert();
        return true;
    }

    /// <summary>Asks someone to walk with the party. They wait at their spot until the party comes by.</summary>
    public void StartWalk(string id)
    {
        Story.Flags.Add(Walk.All.First(walk => walk.Id == id).Asked);
        Save();
    }

    /// <summary>Whichever of two open points is further from the party, so that a fight never starts on top of them.</summary>
    private Vector2 FightStart()
    {
        var hero = (ControllingPartner ? _partner : _player).Position;
        var (one, two) = (At(Place.Guard), new Vector2(960, 700));
        return one.DistanceTo(hero) >= two.DistanceTo(hero) ? one : two;
    }

    private void TickWalk(float delta)
    {
        var due = Walk.All.FirstOrDefault(walk => walk.Place == PlaceId && walk.IsOn(Story));
        if (due != _walk)
        {
            _walker?.QueueFree();
            _walker = due is null ? null : NewWalker(due);
            (_walk, _following) = (due, false);
        }

        if (_walk is null || _walker is null)
            return;

        var hero = ControllingPartner ? _partner : _player;
        _walker.ZIndex = (int)_walker.Position.Y;
        if (hero.Vitals.IsDead)
            return;

        var gap = hero.Position - _walker.Position;
        _following |= gap.Length() < MeetReach;
        if (!_following)
            return;

        // Nobody is asked to keep up with a dash: they catch up, along the party's own way round walls.
        if (gap.Length() > 70f)
        {
            var map = GetWorld2D().NavigationMap;
            var way = NavigationServer2D.MapGetPath(map, _walker.Position, hero.Position, true);
            var next = way.FirstOrDefault(point => point.DistanceTo(_walker.Position) > 4f, hero.Position);
            _walker.Position = _walker.Position.MoveToward(next, WalkSpeed * delta);
        }

        if (_walker.Position.DistanceTo(Spot(_walk.To)) > MeetReach)
            return;

        Story.Flags.Add(_walk.Done);
        _notice = $"{_walk.Who} is where they wanted to be.";
        BuildPads();
        Save();
    }

    private Node2D NewWalker(Walk walk)
    {
        var walker = new Node2D { Position = Spot(walk.From) };
        walker.AddChild(new Polygon2D
        {
            Color = new Color(0.95f, 0.85f, 0.6f),
            Polygon = new Vector2[] { new(0, -34), new(9, -22), new(12, 0), new(-12, 0), new(-9, -22) },
        });
        walker.AddChild(new Label { Text = walk.Who, Position = new Vector2(-40, 6), ZIndex = 3000 });
        AddChild(walker);
        return walker;
    }
}
