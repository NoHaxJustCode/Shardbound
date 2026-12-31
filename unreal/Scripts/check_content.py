"""Fails when an asset the game loads by path was not imported from art-source. Run by Package.cmd.

The game loads these with LOAD_Quiet and falls back to plain shapes and silence, so a missed import
would otherwise ship unnoticed."""
import ast
import importlib.util
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[2]


def wild(repo):
    """The open land's assets, when this checkout has wild_land.py. Its mesh names come from the two importers."""
    land = repo / "unreal" / "Scripts" / "wild_land.py"
    if not land.is_file():
        return []
    # wild_land.py needs the editor, so its lists are read rather than imported.
    lists = {node.targets[0].id: ast.literal_eval(node.value) for node in ast.parse(land.read_text("utf-8")).body
             if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") in ("PLANTS", "STONES")}
    spec = importlib.util.spec_from_file_location("wild_shapes", land.with_name("wild_shapes.py"))
    shapes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(shapes)
    meshes = lists["PLANTS"] + lists["STONES"] + ["Mount"] + list(shapes.all_shapes())
    materials = ("Screen", "Sky", "Ground", "Leaf", "Rock", "Mount", "Crag", "Prop", "Crystal", "Water")
    names = [f"Environment/Wild/Materials/M_{m}" for m in materials]
    return names + [f"Environment/Wild/Meshes/SM_Wild_{m}" for m in meshes]


def expected(repo):
    """Asset paths under unreal/Content/Shardbound, without the .uasset ending."""
    art = repo / "art-source"
    town = art / "environment" / "town"
    names = ["Environment/Town/M_InkOutline", "Effects/Materials/M_FX",
             "Characters/Mira/Materials/M_Mira_Line"]
    names += [f"Environment/Town/Meshes/{f.stem}/{f.stem}" for f in town.glob("SM_*.fbx")]
    for folder, source in (("Mira", art / "characters" / "mira"),
                           ("Cael", art / "characters" / "cael"),
                           ("Guardian", town)):
        names.append(f"Characters/{folder}/SK_{folder}")
        names += [f"Characters/{folder}/Animations/{f.stem}" for f in source.glob(f"A_{folder}_*.fbx")]
    names += ["Characters/Mira/SM_Mira_Spear", "Characters/Cael/SM_Cael_Sword"]
    sounds = list((art / "audio" / "sfx").glob("*.wav"))
    sounds += [art / "audio" / "music" / f"{n}.ogg" for n in ("town", "combat")]
    sounds += (repo / "tools" / "audio" / "recordings").glob("footstep_concrete_*.mp3")
    names += [f"Audio/{f.stem}" for f in sounds]
    names += [f"Gear/{f.stem}" for f in (art / "gear").glob("*.fbx")]
    names += wild(repo)
    return sorted(names)


def missing(repo):
    content = repo / "unreal" / "Content" / "Shardbound"
    return [n for n in expected(repo) if not (content / f"{n}.uasset").is_file()]


def main():
    gone = missing(REPO)
    for name in gone:
        print(f"MISSING: {name}", file=sys.stderr)
    total = len(expected(REPO))
    print(f"Imported content: {total - len(gone)} of {total}")
    return int(bool(gone))


if __name__ == "__main__":
    sys.exit(main())
