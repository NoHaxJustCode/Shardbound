"""Imports the sounds and music in art-source/audio, which are made by tools/audio, into /Game/Shardbound/Audio."""
import glob
import os

import unreal

ROOT = "/Game/Shardbound/Audio"
REPO = os.path.abspath(os.path.join(unreal.Paths.project_dir(), ".."))
AUDIO = os.path.join(REPO, "art-source", "audio")

files = glob.glob(os.path.join(AUDIO, "sfx", "*.wav"))
files += [os.path.join(AUDIO, "music", name + ".ogg") for name in ("town", "combat")]
files += glob.glob(os.path.join(REPO, "tools", "audio", "recordings", "footstep_concrete_*.mp3"))

tasks = []
for path in files:
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", path)
    task.set_editor_property("destination_path", ROOT)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", False)
    tasks.append(task)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)

for name in ("town", "combat"):
    unreal.EditorAssetLibrary.load_asset(f"{ROOT}/{name}").set_editor_property("looping", True)
unreal.EditorAssetLibrary.save_directory(ROOT, only_if_is_dirty=False)

missing = [p for p in files
           if not unreal.EditorAssetLibrary.does_asset_exist(f"{ROOT}/{os.path.splitext(os.path.basename(p))[0]}")]
unreal.log(f"CHARACTER AUDIO {len(files) - len(missing)} of {len(files)} imported, missing {missing}")
