"""Imports Mira and the stone guardian with plain placeholder materials, which the chosen art style will replace.
Run by Play.cmd. The assets it makes are not committed; art-source holds the source."""
import os
import unreal

ART = os.path.abspath(os.path.join(unreal.Paths.project_dir(), "..", "art-source"))
ROOT = "/Game/Shardbound"
tools = unreal.AssetToolsHelpers.get_asset_tools()
library = unreal.EditorAssetLibrary
editing = unreal.MaterialEditingLibrary

# The older FBX importer lets a script say which skeleton an animation belongs to.
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")


def import_file(path, folder, options=None, name=None):
    task = unreal.AssetImportTask()
    task.filename = path
    task.destination_path = folder
    if name:
        task.destination_name = name
    task.automated = True
    task.replace_existing = True
    task.save = True
    if options:
        task.options = options
    tools.import_asset_tasks([task])
    return [library.load_asset(p) for p in task.imported_object_paths]


def mesh_options(skeletal):
    options = unreal.FbxImportUI()
    options.import_mesh = True
    options.import_as_skeletal = skeletal
    options.import_materials = False
    options.import_textures = False
    options.import_animations = False
    options.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH if skeletal else unreal.FBXImportType.FBXIT_STATIC_MESH
    if skeletal:
        options.create_physics_asset = False
        options.skeletal_mesh_import_data.set_editor_property("import_morph_targets", True)
    else:
        options.static_mesh_import_data.set_editor_property("combine_meshes", True)
    return options


def animation_options(skeleton):
    options = unreal.FbxImportUI()
    options.import_mesh = False
    options.import_animations = True
    options.import_materials = False
    options.import_textures = False
    options.skeleton = skeleton
    options.mesh_type_to_import = unreal.FBXImportType.FBXIT_ANIMATION
    return options


def plain_material(slot, folder, textures):
    """The texture, or a flat colour, lit normally. One material per slot name, so that each is easy to replace."""
    path = f"{ROOT}/{folder}/Materials/{slot}"
    if library.does_asset_exist(path):
        return library.load_asset(path)
    made = tools.create_asset(slot, f"{ROOT}/{folder}/Materials", unreal.Material, unreal.MaterialFactoryNew())
    made.set_editor_property("two_sided", any(part in slot for part in ("Hair", "Cloth")))
    made.set_editor_property("used_with_skeletal_mesh", True)
    made.set_editor_property("used_with_morph_targets", True)
    colour = textures.get("T_" + slot[2:] + "_D")
    if colour:
        albedo = editing.create_material_expression(made, unreal.MaterialExpressionTextureSample, -400, 0)
        albedo.texture = colour
        editing.connect_material_property(albedo, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    else:
        albedo = editing.create_material_expression(made, unreal.MaterialExpressionConstant3Vector, -400, 0)
        glow = {"M_Eye": (0.2, 2.0, 1.7), "M_Amber": (1.8, 0.9, 0.15)}
        albedo.constant = unreal.LinearColor(*glow.get(slot, (0.25, 0.25, 0.28)), 1.0)
        out = unreal.MaterialProperty.MP_EMISSIVE_COLOR if slot in glow else unreal.MaterialProperty.MP_BASE_COLOR
        editing.connect_material_property(albedo, "", out)
    if colour and "Eyes" in slot:
        made.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
        editing.connect_material_property(albedo, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
    rough = editing.create_material_expression(made, unreal.MaterialExpressionConstant, -400, 300)
    rough.r = 0.9
    editing.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    editing.recompile_material(made)
    library.save_loaded_asset(made)
    return made


def textures_from(source, folder, prefix):
    found = {}
    for name in sorted(os.listdir(source)):
        if name.startswith(prefix) and name.endswith(".png"):
            found[name[:-4]] = import_file(os.path.join(source, name), f"{ROOT}/{folder}/Textures")[0]
    return found


def character(source, folder, mesh_file, animations, textures):
    target = f"{ROOT}/{folder}"
    mesh = [a for a in import_file(os.path.join(source, mesh_file), target, mesh_options(True)) if isinstance(a, unreal.SkeletalMesh)][0]
    # Each entry comes out of the array as a copy, so the array is rebuilt rather than edited in place.
    slots = []
    for entry in mesh.get_editor_property("materials"):
        name = str(entry.get_editor_property("material_slot_name")).split(".")[0]
        entry.set_editor_property("material_interface", plain_material(name if name.startswith("M_") else "M_" + name, folder, textures))
        slots.append(entry)
    mesh.set_editor_property("materials", slots)
    unreal.log(f"CHARACTER materials {[e.get_editor_property('material_interface').get_name() for e in mesh.get_editor_property('materials')]}")
    library.save_loaded_asset(mesh)
    bounds = mesh.get_bounds()
    unreal.log(f"CHARACTER {mesh.get_path_name()} half={bounds.box_extent} slots={[str(s.get_editor_property('material_slot_name')) for s in slots]}")
    skeleton = mesh.get_editor_property("skeleton")
    for name in animations:
        made = import_file(os.path.join(source, name + ".fbx"), f"{target}/Animations", animation_options(skeleton), name)
        unreal.log(f"CHARACTER animation {name}: {[a.get_path_name() for a in made]}")


mira = os.path.join(ART, "characters", "mira")
skins = textures_from(mira, "Characters/Mira", "T_Mira")
character(mira, "Characters/Mira", "SK_Mira.fbx",
          ["A_Mira_Idle", "A_Mira_Walk", "A_Mira_Run", "A_Mira_Lance_Attack"], skins)
spear = [a for a in import_file(os.path.join(mira, "SM_Mira_Spear.fbx"), f"{ROOT}/Characters/Mira", mesh_options(False)) if isinstance(a, unreal.StaticMesh)][0]
for index, entry in enumerate(spear.static_materials):
    spear.set_material(index, plain_material("M_Mira_Spear", "Characters/Mira", skins))
library.save_loaded_asset(spear)

town = os.path.join(ART, "environment", "town")
stone = textures_from(town, "Characters/Guardian", "T_Guardian")
# The guardian's other surfaces share the town's textures.
for name in ("T_Stone_D", "T_StoneTrim_D", "T_Iron_D", "T_Gold_D", "T_ClothRed_D", "T_Leaf_D"):
    if os.path.exists(os.path.join(town, name + ".png")):
        stone[name] = import_file(os.path.join(town, name + ".png"), f"{ROOT}/Characters/Guardian/Textures")[0]
character(town, "Characters/Guardian", "SK_Guardian.fbx", ["A_Guardian_Idle", "A_Guardian_Walk", "A_Guardian_Slam"], stone)

# Skeletons are made as a side effect of the mesh import, so save everything that changed.
library.save_directory(ROOT + "/Characters", True, True)
unreal.log("CHARACTER DONE")
