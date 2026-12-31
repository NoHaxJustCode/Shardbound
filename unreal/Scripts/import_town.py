"""Imports art-source/environment/town into /Game/Shardbound/Environment/Town and builds its materials.
Run by Play.cmd. The assets it makes are not committed; the FBX and PNG files are the source."""
import os
import sys
import unreal

sys.path.insert(0, os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Scripts"))
import wild_land

SOURCE = os.path.abspath(os.path.join(unreal.Paths.project_dir(), "..", "art-source", "environment", "town"))
ROOT = "/Game/Shardbound/Environment/Town"
GLOW = {"M_CrystalGlow": (0.1, 2.0, 1.8), "M_LampGlow": (3.0, 1.8, 0.6), "M_Amber": (2.5, 1.2, 0.2), "M_Eye": (0.2, 3.0, 2.5)}

tools = unreal.AssetToolsHelpers.get_asset_tools()
library = unreal.EditorAssetLibrary
made = {}


def import_file(name, folder):
    task = unreal.AssetImportTask()
    task.filename = os.path.join(SOURCE, name)
    task.destination_path = folder
    task.automated = True
    task.replace_existing = True
    task.save = True
    tools.import_asset_tasks([task])
    return task.imported_object_paths


def texture(name):
    path = f"{ROOT}/Textures/{name}"
    return library.load_asset(path) if library.does_asset_exist(path) else None


def material(slot):
    """One material per slot name, shared by every mesh that uses the name."""
    path = f"{ROOT}/Materials/{slot}"
    if slot in made:
        return made[slot]
    if slot in GLOW:
        made[slot] = wild_land.glow(path, "float3(%.3f, %.3f, %.3f)" % tuple(min(v, 1.0) for v in GLOW[slot]))
        return made[slot]
    picture = texture("T_" + slot[2:] + "_D")
    if picture:
        colour = (unreal.MaterialExpressionTextureSample, {"texture": picture}, "RGB")
    else:
        flat = (0.08, 0.22, 0.06) if "Leaf" in slot else (0.3, 0.3, 0.32)
        colour = (unreal.MaterialExpressionConstant3Vector, {"constant": unreal.LinearColor(*flat, 1.0)}, "")
    two_sided = any(part in slot for part in ("Leaf", "Cloth", "Petal"))
    paint = "wall" if slot in ("M_Plaster", "M_Stone", "M_StoneTrim") else "solid"
    made[slot] = wild_land.surface(path, paint, two_sided, colour=colour)
    return made[slot]


names = sorted(os.listdir(SOURCE))
for name in names:
    if name.endswith(".png"):
        import_file(name, f"{ROOT}/Textures")

# The guardian is skeletal and not placed yet, so only the static meshes come in.
for name in names:
    if name.startswith("SM_") and name.endswith(".fbx"):
        asset = name[:-4]
        import_file(name, f"{ROOT}/Meshes/{asset}")
        for path in library.list_assets(f"{ROOT}/Meshes/{asset}"):
            mesh = library.load_asset(path)
            if isinstance(mesh, unreal.StaticMesh):
                slots = mesh.static_materials
                for index, entry in enumerate(slots):
                    slot = str(entry.material_slot_name).split(".")[0]
                    mesh.set_material(index, material(slot if slot.startswith("M_") else "M_" + slot))
                library.save_loaded_asset(mesh)
                box = mesh.get_bounding_box()
                unreal.log(f"TOWN {path} min=({box.min.x:.0f},{box.min.y:.0f},{box.min.z:.0f}) max=({box.max.x:.0f},{box.max.y:.0f},{box.max.z:.0f}) "
                           f"slots={[str(s.material_slot_name) for s in slots]}")
# The plants, rocks and mountains, the sky, and the tone pass that took the ink outlines' place.
wild_land.build()
unreal.log("TOWN DONE")
