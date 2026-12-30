"""Runs inside the game: checks that the meadow can be walked, saves gameplay-camera pictures to
art-source/environment/wild-sample/ingame-*.png and times frames, then quits. Results: unreal/Saved/game_views.json.

  UnrealEditor.exe <full>/unreal/Shardbound.uproject -game -windowed -ResX=1920 -ResY=1080
      -ExecCmds="r.VSync 0,t.MaxFPS 0,py <full>/unreal/Scripts/game_views.py"
"""
import json
import os
import time
import traceback
import unreal

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.abspath(os.path.join(PROJECT, "..", "art-source", "environment", "wild-sample")).replace("\\", "/")
RESULT = os.path.join(PROJECT, "Saved", "game_views.json")

# name, hero (x, y), view (pitch, yaw)
VIEWS = [("start", (0, 0), (-10, 0)), ("square", (-900, -900), (-8, 38)), ("house", (150, -600), (-4, -8)),
         ("gap-south", (-1900, 0), (-6, 178)), ("meadow", (-5200, -2200), (-6, 24)),
         ("bridge", (380, 3000), (-9, 76)), ("skyline", (-600, -150), (5, 14))]
# Straight walks that must get through, and one that the fence must stop: (name, from, to, gets through)
WALKS = [("out of the back of the square", (-1500, 0), (-5000, 0), True), ("out of the side of the square", (600, 300), (600, 4200), True),
         ("the fence holds", (-6500, 0), (-9500, 0), False)]
# name, hero, seconds, degrees a second
TIMES = [("start, still", (0, 0), (-10, 0), 0), ("start, turning", (0, 0), (-10, 0), 24), ("meadow, turning", (-4200, 900), (-8, 0), 24)]

state = {"step": 0, "since": None, "result": {"walks": {}, "times": {}}}


def world():
    return unreal.find_object(None, "/Engine/Maps/Entry.Entry")


def command(text):
    unreal.SystemLibrary.execute_console_command(world(), text)


def place(spot, view):
    player = unreal.GameplayStatics.get_player_controller(world(), 0)
    hero = player.get_controlled_pawn()
    hero.set_actor_location(unreal.Vector(spot[0], spot[1], 92.0), False, True)
    player.set_control_rotation(unreal.Rotator(roll=0, pitch=view[0], yaw=view[1]))
    return player, hero


def script():
    """One line at a time; each yield is the number of seconds to wait."""
    result = state["result"]
    yield 12.0
    command("ShowHUD")      # the pictures are of the world, without the HUD and its opening choice
    for name, start, end, through in WALKS:
        _, hero = place(start, (0, 0))
        yield 0.3
        hero.set_actor_location(unreal.Vector(end[0], end[1], 92.0), True, False)
        at = hero.get_actor_location()
        reached = ((at.x - end[0]) ** 2 + (at.y - end[1]) ** 2) ** 0.5 < 50
        result["walks"][name] = {"ok": reached == through, "stopped_at": [round(at.x), round(at.y)]}
    for name, spot, view in VIEWS:
        place(spot, view)
        yield 4.0
        command(f'HighResShot 1920x1080 filename="{OUT}/ingame-{name}.png"')
        yield 3.0
    for name, spot, view, turn in TIMES:
        player, _ = place(spot, view)
        yield 4.0
        frames, begun = [], time.perf_counter()
        last = begun
        while last - begun < 20.0:
            yield 0.0
            now = time.perf_counter()
            frames.append((now - last) * 1000.0)
            last = now
            if turn:
                player.set_control_rotation(unreal.Rotator(roll=0, pitch=view[0], yaw=view[1] + turn * (now - begun)))
        frames.sort()
        mean = sum(frames) / len(frames)
        result["times"][name] = {"avg_fps": round(1000.0 / mean), "avg_ms": round(mean, 2),
                                 "p99_ms": round(frames[int(len(frames) * 0.99)], 2), "worst_ms": round(frames[-1], 1),
                                 "frames_over_16ms": sum(f > 16.7 for f in frames)}


def tick(delta):
    now = time.perf_counter()
    if state["since"] is not None and now < state["since"]:
        return
    try:
        state["since"] = now + next(state["run"])
        return
    except StopIteration:
        pass
    except Exception:
        state["result"]["error"] = traceback.format_exc()
    unreal.unregister_slate_post_tick_callback(state["handle"])
    with open(RESULT, "w") as file:
        json.dump(state["result"], file, indent=1)
    command("quit")


state["run"] = script()
state["handle"] = unreal.register_slate_post_tick_callback(tick)
