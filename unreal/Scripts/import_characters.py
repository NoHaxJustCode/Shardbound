"""Imports Mira, with her drawn look (art-source/characters/mira/README.md), and the stone guardian with plain
placeholder materials.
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


def mesh_options(skeletal, as_exported=False):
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
    if as_exported:
        # Her normals are bent on purpose, and her vertex colours carry the thickness of the outline.
        data = options.skeletal_mesh_import_data if skeletal else options.static_mesh_import_data
        data.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        data.set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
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
    # No shine: the two-tone pass reads the light left on the painted colour.
    shine = editing.create_material_expression(made, unreal.MaterialExpressionConstant, -400, 420)
    shine.r = 0.0
    editing.connect_material_property(shine, "", unreal.MaterialProperty.MP_SPECULAR)
    editing.recompile_material(made)
    library.save_loaded_asset(made)
    return made


def linear(colour):
    return tuple((v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in (int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)))


# What shade does to each of her surfaces: where it begins, its tint, and whether it darkens to the tint rather
# than multiplying (skin, whose painted shadows must not darken twice).
SHADE = {"Face": (-0.12, "#c98f88", True), "Body": (0.05, "#c98f88", True), "Hair": (0.02, "#7d86a8", False),
         "Cloth": (-0.06, "#8f88ab", False), "Gear": (0.10, "#857fa3", False), "Spear": (0.10, "#857fa3", False),
         "Sword": (0.10, "#857fa3", False)}


def fresh(name, folder):
    """An empty material, made or cleared."""
    path = f"{ROOT}/{folder}/Materials/{name}"
    made = library.load_asset(path) if library.does_asset_exist(path) else \
        tools.create_asset(name, f"{ROOT}/{folder}/Materials", unreal.Material, unreal.MaterialFactoryNew())
    editing.delete_all_material_expressions(made)
    made.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    made.set_editor_property("used_with_skeletal_mesh", True)
    made.set_editor_property("used_with_morph_targets", True)
    return made


def node(made, kind, row, **values):
    created = editing.create_material_expression(made, kind, -700, 140 * row)
    for key, value in values.items():
        created.set_editor_property(key, value)
    return created


def custom_node(made, code, sources, output):
    """A block of shader code fed by the given (input name, node, output name) triples."""
    custom = editing.create_material_expression(made, unreal.MaterialExpressionCustom, -300, 0)
    inputs = []
    for name, _, _ in sources:
        entry = unreal.CustomInput()
        entry.set_editor_property("input_name", name)
        inputs.append(entry)
    custom.set_editor_property("inputs", inputs)
    custom.set_editor_property("output_type", output)
    custom.set_editor_property("code", code)
    for name, source, pin in sources:
        editing.connect_material_expressions(source, pin, custom, name)
    return custom


def drawn_material(slot, folder, textures):
    """Flat colour with one soft-edged shadow, unlit so that no other light touches it."""
    part = slot.split("_")[-1]
    made = fresh(slot, folder)
    made.set_editor_property("two_sided", part in ("Hair", "Cloth"))
    albedo = node(made, unreal.MaterialExpressionTextureSample, 0, texture=textures["T_" + slot[2:] + "_D"])
    sources = [("D", albedo, "RGB"),
               ("Brightness", node(made, unreal.MaterialExpressionScalarParameter, 1, parameter_name="Brightness", default_value=1.0), "")]
    lines = "float3 c = D;\n"
    if part == "Eyes":
        made.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
        editing.connect_material_property(albedo, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
    else:
        edge, tint, darkest = SHADE[part]
        sources += [("N", node(made, unreal.MaterialExpressionVertexNormalWS, 2), ""),
                    # Towards the sun. The game sets it, and fades InShadow up when a building is in the way.
                    ("Sun", node(made, unreal.MaterialExpressionVectorParameter, 3, parameter_name="SunDirection",
                                 default_value=unreal.LinearColor(-0.644, -0.372, 0.669, 0.0)), ""),
                    ("InShadow", node(made, unreal.MaterialExpressionScalarParameter, 4, parameter_name="InShadow", default_value=0.0), "")]
        shaded = "min(D, T)" if darkest else "D * T"
        lines += f"float3 T = float3({', '.join(f'{v:.4f}' for v in linear(tint))});\n"
        lines += f"float e = lerp({edge}, 1.05, InShadow);\nc = lerp({shaded}, c, smoothstep(e - 0.04, e + 0.04, dot(N, Sun.rgb)));\n"
        if part in ("Gear", "Spear", "Sword"):
            orm = textures["T_" + slot[2:] + "_ORM"]
            orm.set_editor_property("srgb", False)
            orm.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
            sources += [("Orm", node(made, unreal.MaterialExpressionTextureSample, 5, texture=orm,
                                     sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS), "RGB"),
                        ("View", node(made, unreal.MaterialExpressionCameraVectorWS, 6), "")]
            lines += "if (Orm.b > 0.5 && Orm.g < 0.275 && dot(N, normalize(View + Sun.rgb)) > 0.955) c *= float3(1.9, 1.85, 1.75);\n"
    # The scene has no film curve (wild_land.py's screen pass), so the painted colour is what shows.
    lines += "return max(c, 0.0) * Brightness;"
    custom = custom_node(made, lines, sources, unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    editing.connect_material_property(custom, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    editing.recompile_material(made)
    library.save_loaded_asset(made)
    return made


def outline_material(folder):
    """A second skin pushed out along the normals, of which only the far side shows: the ink line round her."""
    made = fresh("M_Mira_Line", folder)
    made.set_editor_property("two_sided", True)
    made.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    ink = node(made, unreal.MaterialExpressionConstant3Vector, 0, constant=unreal.LinearColor(*linear("#15131a"), 1.0))
    editing.connect_material_property(ink, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    sign = node(made, unreal.MaterialExpressionTwoSidedSign, 1)
    mask = custom_node(made, "return Sign < 0.0 ? 1.0 : 0.0;", [("Sign", sign, "")], unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    editing.connect_material_property(mask, "", unreal.MaterialProperty.MP_OPACITY_MASK)
    # 0.12 cm thick for each metre from the camera, thinner where the vertex colour says so.
    push = custom_node(made, "return N * clamp(length(Eye - At) * 0.0012, 0.1, 0.8) * Paint;",
                       [("N", node(made, unreal.MaterialExpressionVertexNormalWS, 2), ""),
                        ("Eye", node(made, unreal.MaterialExpressionCameraPositionWS, 3), ""),
                        ("At", node(made, unreal.MaterialExpressionWorldPosition, 4), ""),
                        ("Paint", node(made, unreal.MaterialExpressionVertexColor, 5), "R")],
                       unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    editing.connect_material_property(push, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    editing.recompile_material(made)
    library.save_loaded_asset(made)
    return made


def textures_from(source, folder, prefix):
    found = {}
    for name in sorted(os.listdir(source)):
        if name.startswith(prefix) and name.endswith(".png"):
            found[name[:-4]] = import_file(os.path.join(source, name), f"{ROOT}/{folder}/Textures")[0]
    return found


def keep_sharp(pictures):
    for name, picture in pictures.items():
        # The clothes are painted at 4096; they keep that size, with mipmaps.
        unreal.log(f"CHARACTER texture {name} {picture.blueprint_get_size_x()} mips={picture.get_editor_property('mip_gen_settings')}")
        picture.set_editor_property("never_stream", True)
        library.save_loaded_asset(picture)


def character(source, folder, mesh_file, animations, textures, drawn=False):
    target = f"{ROOT}/{folder}"
    mesh = [a for a in import_file(os.path.join(source, mesh_file), target, mesh_options(True, drawn)) if isinstance(a, unreal.SkeletalMesh)][0]
    # Each entry comes out of the array as a copy, so the array is rebuilt rather than edited in place.
    slots = []
    for entry in mesh.get_editor_property("materials"):
        name = str(entry.get_editor_property("material_slot_name")).split(".")[0]
        entry.set_editor_property("material_interface", (drawn_material if drawn else plain_material)(name if name.startswith("M_") else "M_" + name, folder, textures))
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
keep_sharp(skins)
character(mira, "Characters/Mira", "SK_Mira.fbx",
          ["A_Mira_Idle", "A_Mira_Walk", "A_Mira_Run", "A_Mira_Lance_Attack"], skins, drawn=True)
outline_material("Characters/Mira")
spear = [a for a in import_file(os.path.join(mira, "SM_Mira_Spear.fbx"), f"{ROOT}/Characters/Mira", mesh_options(False, True)) if isinstance(a, unreal.StaticMesh)][0]
for index, entry in enumerate(spear.static_materials):
    spear.set_material(index, drawn_material("M_Mira_Spear", "Characters/Mira", skins))
library.save_loaded_asset(spear)

# Cael has his own skeleton. His outline is Mira's material.
cael = os.path.join(ART, "characters", "cael")
his = textures_from(cael, "Characters/Cael", "T_Cael")
keep_sharp(his)
character(cael, "Characters/Cael", "SK_Cael.fbx",
          ["A_Cael_Idle", "A_Cael_Walk", "A_Cael_Run", "A_Cael_Slash_Attack"], his, drawn=True)
sword = [a for a in import_file(os.path.join(cael, "SM_Cael_Sword.fbx"), f"{ROOT}/Characters/Cael", mesh_options(False, True)) if isinstance(a, unreal.StaticMesh)][0]
for index, entry in enumerate(sword.static_materials):
    sword.set_material(index, drawn_material("M_Cael_Sword", "Characters/Cael", his))
library.save_loaded_asset(sword)

town = os.path.join(ART, "environment", "town")
stone = textures_from(town, "Characters/Guardian", "T_Guardian")
# The guardian's other surfaces share the town's textures.
for name in ("T_Stone_D", "T_StoneTrim_D", "T_Iron_D", "T_Gold_D", "T_ClothRed_D", "T_Leaf_D"):
    if os.path.exists(os.path.join(town, name + ".png")):
        stone[name] = import_file(os.path.join(town, name + ".png"), f"{ROOT}/Characters/Guardian/Textures")[0]
character(town, "Characters/Guardian", "SK_Guardian.fbx", ["A_Guardian_Idle", "A_Guardian_Walk", "A_Guardian_Slam"], stone)

# Loot weapons and mantles (tools/art3d/gear): a material is only its colour, M_W_rrggbb shaded, M_G_rrggbb glowing.
def gear_material(slot):
    path = f"{ROOT}/Gear/Materials/{slot}"
    if library.does_asset_exist(path):
        return library.load_asset(path)
    made = fresh(slot, "Gear")
    made.set_editor_property("two_sided", True)
    colour = node(made, unreal.MaterialExpressionConstant3Vector, 0, constant=unreal.LinearColor(*linear("#" + slot[4:]), 1.0))
    sources = [("D", colour, ""),
               ("Brightness", node(made, unreal.MaterialExpressionScalarParameter, 1, parameter_name="Brightness", default_value=1.0), "")]
    if slot.startswith("M_G_"):
        code = "return D * 1.35 * Brightness;"
    else:
        sources += [("N", node(made, unreal.MaterialExpressionVertexNormalWS, 2), ""),
                    ("Sun", node(made, unreal.MaterialExpressionVectorParameter, 3, parameter_name="SunDirection",
                                 default_value=unreal.LinearColor(-0.644, -0.372, 0.669, 0.0)), ""),
                    ("InShadow", node(made, unreal.MaterialExpressionScalarParameter, 4, parameter_name="InShadow", default_value=0.0), "")]
        tint = ", ".join(f"{v:.4f}" for v in linear(SHADE["Gear"][1]))
        code = f"float e = lerp(0.1, 1.05, InShadow);\nreturn lerp(D * float3({tint}), D, smoothstep(e - 0.04, e + 0.04, dot(N, Sun.rgb))) * Brightness;"
    custom = custom_node(made, code, sources, unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    editing.connect_material_property(custom, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    editing.recompile_material(made)
    library.save_loaded_asset(made)
    return made


gear = os.path.join(ART, "gear")
for file in sorted(os.listdir(gear)):
    if not file.endswith(".fbx"):
        continue
    mesh = [a for a in import_file(os.path.join(gear, file), f"{ROOT}/Gear", mesh_options(False, True)) if isinstance(a, unreal.StaticMesh)][0]
    for index, entry in enumerate(mesh.static_materials):
        mesh.set_material(index, gear_material(str(entry.get_editor_property("material_slot_name")).split(".")[0]))
    library.save_loaded_asset(mesh)
library.save_directory(ROOT + "/Gear", True, True)
unreal.log("GEAR IMPORTED")

# The drawn effects: each shape's own colour, unlit, as ShardboundEffects.cpp paints it.
effect = fresh("M_FX", "Effects")
paint = node(effect, unreal.MaterialExpressionVertexColor, 0)
glow = custom_node(effect, "return min(pow(abs(C), 2.2), 1.0);", [("C", paint, "")], unreal.CustomMaterialOutputType.CMOT_FLOAT3)
editing.connect_material_property(glow, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
editing.recompile_material(effect)
library.save_loaded_asset(effect)

# Skeletons are made as a side effect of the mesh import, so save everything that changed.
library.save_directory(ROOT + "/Characters", True, True)
# Play.cmd looks for this to know that the figures were imported for the current look.
fresh("M_Look_SoftTone", "Characters")
# And for this, that they are the ones with the detailed clothes and faces.
fresh("M_Look_Detail", "Characters")
library.save_directory(ROOT + "/Characters/Materials", False, True)
unreal.log("CHARACTER DONE")
