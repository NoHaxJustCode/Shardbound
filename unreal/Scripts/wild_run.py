"""Runs inside the game window on the sample level: waits for it to settle, times 30 s of frames, saves the picture
and quits. Results go to unreal/Saved/wild_result.json and unreal/Saved/wild_shot.png.

  UnrealEditor.exe <full>/unreal/Shardbound.uproject /Game/WildSample/L_WildSample -game -windowed -ResX=1920 -ResY=1080
      -ExecCmds="r.AntiAliasingMethod 4,r.ScreenPercentage 100,r.Shadow.Virtual.Enable 0,r.DynamicGlobalIlluminationMethod 0,
                 r.ReflectionMethod 0,r.TextureStreaming 0,r.VSync 0,t.MaxFPS 0,py <full>/unreal/Scripts/wild_run.py"

WILD_TURN=12 turns the view a full circle while timing. Extra console commands for one run can be given in the WILD_CMDS environment variable, separated by ";"."""
import json
import os
import time
import unreal

SAVED = os.path.abspath(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()))
SHOT = os.path.join(SAVED, "wild_shot.png").replace("\\", "/")
WARM, TIMED = 20.0, 30.0
TURN = float(os.environ.get("WILD_TURN", "0"))      # degrees a second while timing
state = {"start": None, "last": None, "frames": [], "step": 0}


def command(text):
    # The viewport's commands, screenshots among them, need to be said to the running world.
    world = unreal.find_object(None, "/Game/WildSample/L_WildSample.L_WildSample")
    unreal.SystemLibrary.execute_console_command(world, text)


def cameras():
    world = unreal.find_object(None, "/Game/WildSample/L_WildSample.L_WildSample")
    return unreal.GameplayStatics.get_all_actors_of_class(world, unreal.CameraActor)


def tick(delta):
    now = time.perf_counter()
    if state["start"] is None:
        state["start"] = now
        for text in os.environ.get("WILD_CMDS", "").split(";"):
            if text:
                command(text)
    age = now - state["start"]
    if state["step"] == 0 and age > WARM:
        state["step"], state["last"] = 1, now
        command("csvprofile start")
        return
    if state["step"] == 1:
        if TURN:
            # One steady circle while timing; the picture is taken back at the start.
            for camera in cameras():
                rotation = camera.get_actor_rotation()
                rotation.yaw += TURN * (now - state["last"])
                camera.set_actor_rotation(rotation, False)
        state["frames"].append((now - state["last"]) * 1000.0)
        state["last"] = now
        if age > WARM + TIMED:
            command("csvprofile stop")
            frames = sorted(state["frames"])
            mean = sum(frames) / len(frames)
            with open(os.path.join(SAVED, "wild_result.json"), "w") as file:
                json.dump({"frames": len(frames), "avg_ms": mean, "avg_fps": 1000.0 / mean,
                           "p50_ms": frames[len(frames) // 2], "p99_ms": frames[int(len(frames) * 0.99)]}, file)
            state["step"], state["at"] = 2, age
    elif state["step"] == 2 and age > state["at"] + 2.0:
        command(f'HighResShot 1920x1080 filename="{SHOT}"')
        state["step"], state["at"] = 3, age
    elif state["step"] == 3 and age > state["at"] + 6.0:
        unreal.unregister_slate_post_tick_callback(state["handle"])
        command("quit")


state["handle"] = unreal.register_slate_post_tick_callback(tick)
