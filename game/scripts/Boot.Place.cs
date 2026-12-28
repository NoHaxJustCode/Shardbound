using Godot;
using Shardbound.Core.World;

namespace Shardbound.Game;

/// <summary>Story places: one fight each, once, and quiet afterwards.</summary>
public partial class Boot
{
    private Place _place = Place.All[0];
    private readonly Node2D _glow = new() { Name = "Glow" };

    /// <summary>The story place the party is in, or nothing.</summary>
    public string PlaceId => _zone == Zone.Place ? _place.Id : "";

    /// <summary>Goes to a story place. Not from an expedition, whose finds would escape their risk.</summary>
    public void EnterPlace(string id)
    {
        if (_zone == Zone.Wilderness)
            return;

        _place = Place.Find(id);
        EnterZone(Zone.Place);
    }

    /// <summary>One of two spots kept free for people to stand on.</summary>
    public Vector2 PlaceSpot(string id, int index)
    {
        Place.Find(id);
        return At(Place.Spots[index]);
    }

    /// <summary>A named point of a place, such as "dominion.bakery".</summary>
    public Vector2 Spot(string name) => At(Place.Spot(name));

    private static Vector2 At((float X, float Y) point) => new(point.X, point.Y);

    /// <summary>Somewhere with no fight to start over.</summary>
    private bool Quiet => _zone == Zone.Town || (_zone == Zone.Place && _fight is null && _place.IsQuiet(Story));

    private void BuildPlace()
    {
        foreach (var block in _place.Blocks)
            AddRock(new Vector2(block.X, block.Y), new Vector2(block.Width, block.Height), new Color(0.4f, 0.38f, 0.42f), block.Look);
    }

    /// <summary>After the win everyone gets up and stays where they are.</summary>
    private void SettlePlace()
    {
        ClearProjectiles();
        _outcome.Visible = false;
        _fight = null;
        PlaceEnemy();
        ApplyBuild();
        _notice = "It is quiet here now.";
    }

    private void SetUpGlow()
    {
        var gradient = new Gradient { Colors = new[] { Colors.White, Colors.Transparent }, Offsets = new[] { 0f, 1f } };
        var light = new GradientTexture2D
        {
            Gradient = gradient, Width = 128, Height = 128, Fill = GradientTexture2D.FillEnum.Radial,
            FillFrom = new Vector2(0.5f, 0.5f), FillTo = new Vector2(1f, 0.5f),
        };
        _glow.Material = new CanvasItemMaterial { BlendMode = CanvasItemMaterial.BlendModeEnum.Add };
        _glow.Draw += () =>
        {
            foreach (var at in Lamps())
                _glow.DrawTextureRect(light, new Rect2(at - new Vector2(190, 190), new Vector2(380, 380)), false, LampColor());
        };
        AddChild(_glow);
        // On the floor, under the pads and everyone's feet.
        MoveChild(_glow, _padLayer.GetIndex());
    }

    private Vector2[] Lamps() => PlaceId switch
    {
        "dominion" => new Vector2[] { new(620, 960), new(1720, 1020), new(400, 420), new(1520, 420), new(960, 230) },
        "legion" => new Vector2[] { new(960, 640), new(260, 900) },
        "court" => new Vector2[] { new(420, 440), new(1500, 440) },
        "freebound" => new Vector2[] { new(300, 370), new(660, 330), new(1260, 330), new(1620, 370) },
        "unwritten" => new Vector2[] { new(960, 230), new(340, 380), new(1580, 380), new(520, 820), new(1400, 820) },
        _ => System.Array.Empty<Vector2>(),
    };

    private Color LampColor() => PlaceId switch
    {
        "court" => new Color(0.35f, 0.3f, 0.75f, 0.55f),
        "legion" => new Color(0.9f, 0.35f, 0.12f, 0.6f),
        _ => new Color(0.95f, 0.65f, 0.25f, 0.55f),
    };

    private Color PlaceFloor() => PlaceId switch
    {
        "dominion" => new Color(0.72f, 0.74f, 1.0f),
        "covenant" => new Color(0.78f, 1.12f, 0.8f),
        "legion" => new Color(1.2f, 0.98f, 0.78f),
        "court" => new Color(0.68f, 0.64f, 0.92f),
        "unwritten" => new Color(1.0f, 0.72f, 0.82f),
        _ => new Color(1.15f, 1.0f, 0.86f),
    };
}
