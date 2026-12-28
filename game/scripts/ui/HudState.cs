using System.Collections.Generic;

namespace Shardbound.Game;

/// <summary>One fighter on a party card.</summary>
public sealed record HudFighter(
    string Name, bool Lance, bool Controlled, float Health, float MaxHealth, float Resource, float MaxResource, bool Echo);

public enum HudReady { Ready, Cooling, NoResource, Unavailable }

/// <summary>One action on the bar. <paramref name="Left"/> is seconds of cooldown remaining.</summary>
public sealed record HudAction(string Key, string Name, HudReady State, float Left, float Cooldown);

public sealed record HudEnemy(string Name, float Health, float MaxHealth, int Phase);

/// <summary>Everything the HUD shows, taken from the live game each frame.</summary>
public sealed record HudState(
    IReadOnlyList<HudFighter> Party,
    HudEnemy? Enemy,
    string Place,
    string Clock,
    string Goal,
    bool GoalDone,
    int Unbanked,
    HudAction Skill,
    HudAction Dodge,
    HudAction? Swap,
    IReadOnlyList<string> LockedKeys,
    string Prompt,
    string Notice,
    string Problem,
    bool LargeText,
    bool FightOver);
