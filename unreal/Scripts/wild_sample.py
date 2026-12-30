"""Throwaway look sample: builds the open-land scene of art-source/environment/wild-sample and saves it as
/Game/WildSample/L_WildSample, for wild_run.py to photograph and time in a game window. Not part of the game.

From the repository folder (all three in order; the editor and the game close themselves):
  UnrealEditor-Cmd.exe <full>/unreal/Shardbound.uproject -run=pythonscript -script=<full>/unreal/Scripts/import_characters.py -AllowCommandletRendering
  UnrealEditor.exe <full>/unreal/Shardbound.uproject -ExecCmds="py <full>/unreal/Scripts/wild_sample.py"
  then see wild_run.py.

The look: surfaces are lit normally by one sun with the engine's shadows, and a pass before the anti-aliasing turns
that light into two soft tones over the painted colour and adds the blue haze. The heroes and the sky are unlit."""
import json
import math
import os
import traceback
import unreal

PROJECT = os.path.abspath(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
ART = os.path.abspath(os.path.join(PROJECT, "..", "art-source", "environment"))
SOURCE, TOWN = os.path.join(ART, "wild-sample"), os.path.join(ART, "town")
ROOT = "/Game/WildSample"

CAMERA, TARGET, FOV = unreal.Vector(320, 90, 230), unreal.Vector(-600, -50, 115), 67.0
SUN = unreal.Vector(0.3, -0.6, 0.7).normal()

FOLIAGE = ("grass", "tuft", "flower", "tree", "pine", "bush", "bird")      # two-sided
NO_SHADOW = ("grass", "tuft", "flower", "bird")

tools = unreal.AssetToolsHelpers.get_asset_tools()
library = unreal.EditorAssetLibrary
editing = unreal.MaterialEditingLibrary
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def vec(v):
    return f"float3({v.x:.6f}, {v.y:.6f}, {v.z:.6f})"


def rgb(text):
    """An sRGB hex colour, as screen values."""
    return "float3(%.4f, %.4f, %.4f)" % tuple(int(text[i:i + 2], 16) / 255 for i in (1, 3, 5))


# ---------------------------------------------------------------- importing

def import_file(path, folder, options=None):
    task = unreal.AssetImportTask()
    task.filename = path
    task.destination_path = folder
    task.automated = task.replace_existing = task.save = True
    if options:
        task.options = options
    tools.import_asset_tasks([task])
    return [library.load_asset(p) for p in task.imported_object_paths]


def import_mesh(path, folder):
    options = unreal.FbxImportUI()
    options.import_mesh, options.import_as_skeletal = True, False
    options.import_materials = options.import_textures = options.import_animations = False
    options.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    data = options.static_mesh_import_data
    data.set_editor_property("combine_meshes", True)
    data.set_editor_property("build_nanite", False)
    data.set_editor_property("auto_generate_collision", False)
    data.set_editor_property("generate_lightmap_u_vs", False)
    data.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    data.set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
    return [m for m in import_file(path, folder, options) if isinstance(m, unreal.StaticMesh)][0]


# ---------------------------------------------------------------- materials

def material(name, pins, sources, two_sided=False, unlit=False, post=None, world_normal=False):
    """A material from blocks of shader code. sources: {input name: (node class, properties, output pin)}.
    pins: [(material property, code or constant, output size)]."""
    made = tools.create_asset(name, f"{ROOT}/Materials", unreal.Material, unreal.MaterialFactoryNew())
    if post is not None:
        made.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
        made.set_editor_property("blendable_location", post)
    else:
        made.set_editor_property("two_sided", two_sided)
        made.set_editor_property("used_with_instanced_static_meshes", True)
        if unlit:
            made.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
        if world_normal:
            made.set_editor_property("tangent_space_normal", False)
    nodes = {}
    for row, (label, (kind, values, pin)) in enumerate(sources.items()):
        node = editing.create_material_expression(made, kind, -900, 180 * row)
        for key, value in values.items():
            node.set_editor_property(key, value)
        nodes[label] = (node, pin)
    for row, (where, code, size) in enumerate(pins):
        if isinstance(code, float):
            node = editing.create_material_expression(made, unreal.MaterialExpressionConstant, -200, 900 + 80 * row)
            node.set_editor_property("r", code)
        else:
            node = editing.create_material_expression(made, unreal.MaterialExpressionCustom, -350, 300 * row)
            used = [label for label in nodes if label in code.replace("View.", "")]
            inputs = []
            for label in used:
                entry = unreal.CustomInput()
                entry.set_editor_property("input_name", label)
                inputs.append(entry)
            node.set_editor_property("inputs", inputs)
            node.set_editor_property("output_type", getattr(unreal.CustomMaterialOutputType, f"CMOT_FLOAT{size}"))
            node.set_editor_property("code", code)
            for label in used:
                editing.connect_material_expressions(nodes[label][0], nodes[label][1], node, label)
        editing.connect_material_property(node, "", where)
    editing.recompile_material(made)
    library.save_loaded_asset(made)
    return made


AT = (unreal.MaterialExpressionWorldPosition, {}, "")

NOISE = """struct FPaint {
    static float h(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }
    static float v(float2 p) {
        float2 i = floor(p), f = frac(p); f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(h(i), h(i + float2(1, 0)), f.x), lerp(h(i + float2(0, 1)), h(i + float2(1, 1)), f.x), f.y);
    }
};
float3 c = max(Paint, 0.0);
"""

# Broad washes and smaller dabs of colour, so that nothing is one flat tone. All in screen values.
PAINTED = {
    "ground": """float2 q = At.xy + 90.0 * float2(FPaint::v(At.xy / 260.0), FPaint::v(At.xy / 260.0 + 31.0));
float wash = FPaint::v(q / 620.0) - 0.5, dab = FPaint::v(q / 95.0) - 0.5, fleck = FPaint::v(q / 19.0) - 0.5;
c *= 1.0 + 0.20 * wash + 0.13 * smoothstep(-0.08, 0.08, dab) - 0.065 + 0.09 * fleck;
c = lerp(c, c * float3(1.10, 1.02, 0.78), smoothstep(0.52, 0.72, FPaint::v(q / 410.0 + 7.0)));
""",
    "rock": """float2 s = float2(At.x + At.y, At.z);
float wash = FPaint::v(s / float2(330.0, 210.0)) - 0.5, stroke = FPaint::v(s / float2(38.0, 150.0)) - 0.5;
float band = FPaint::v(float2(At.z / 75.0, FPaint::v(s / 500.0) * 3.0)) - 0.5, grain = FPaint::v(float2(At.x - At.y, At.z) / 14.0) - 0.5;
c *= 1.0 + 0.18 * wash + 0.16 * smoothstep(-0.1, 0.1, stroke) - 0.08 + 0.17 * band + 0.08 * grain;
c = lerp(c, c * float3(0.80, 0.98, 0.70), smoothstep(0.58, 0.72, FPaint::v(s / 120.0 + 3.0)) * 0.7);
""",
    "leaf": """c *= 0.90 + 0.20 * Each + 0.10 * (FPaint::v(float2(At.x + At.z, At.y - At.z) / 45.0) - 0.5);
c = lerp(c, c * float3(1.12, 1.03, 0.80), smoothstep(0.7, 1.0, frac(Each * 7.31)) * 0.6);
""",
    "solid": """c *= 1.0 + 0.12 * (FPaint::v(float2(At.x + At.z, At.y) / 70.0) - 0.5);
""",
}


def surface(name, paint, two_sided=False, leaf=False, colour=None, keep_normals=False):
    """A lit surface. Roughness tells the tone pass what kind it is: foliage has a lighter shade."""
    sources = {"Paint": colour or (unreal.MaterialExpressionVertexColor, {}, ""), "At": AT,
               "Each": (unreal.MaterialExpressionPerInstanceRandom, {}, ""),
               "N": (unreal.MaterialExpressionVertexNormalWS, {}, ""),
               "Side": (unreal.MaterialExpressionTwoSidedSign, {}, "")}
    body = NOISE + PAINTED[paint]
    if colour:
        body = body.replace("float3 c = max(Paint, 0.0);", "float3 c = pow(max(Paint, 0.0), 1.0 / 2.2);")
    pins = [(unreal.MaterialProperty.MP_BASE_COLOR, body + "return pow(saturate(c), 2.2);", 3),
            (unreal.MaterialProperty.MP_ROUGHNESS, 0.6 if leaf else 1.0, 1),
            (unreal.MaterialProperty.MP_SPECULAR, 0.0, 1)]
    if keep_normals:
        # Keep the bent normals on the far side too, so that no blade or leaf turns black from behind.
        pins.append((unreal.MaterialProperty.MP_NORMAL, "return N * Side;", 3))
    return material(name, pins, sources, two_sided, world_normal=keep_normals)


def glow(name, colour):
    return material(name, [(unreal.MaterialProperty.MP_EMISSIVE_COLOR, f"return pow({colour}, 2.2);", 3)], {}, unlit=True)


def sky_material():
    # The clouds are laid out where the mock-up has them, in its 1600 x 900 picture, and fixed to the sky.
    f = (TARGET - CAMERA).normal()
    r = unreal.Vector(0, 0, 1).cross(f).normal()
    u = f.cross(r).normal()
    k = 800.0 / math.tan(math.radians(FOV / 2))
    puffs = [(120, 150, 40), (165, 128, 55), (215, 125, 48), (262, 158, 40), (300, 170, 24),
             (668, 108, 28), (715, 92, 38), (770, 97, 42), (828, 104, 36), (862, 115, 20),
             (1150, 140, 30), (1205, 112, 48), (1290, 95, 62), (1365, 95, 66), (1440, 118, 52), (1515, 140, 40), (1560, 165, 28)]
    bases = [(60, 340, 178), (640, 885, 122), (1110, 1600, 160)]     # left, right, flat underside
    code = f"""float3 d = normalize(At - {vec(CAMERA)});
float h = saturate(d.z / 0.30);
float3 sky = lerp({rgb('#cfe6f2')}, {rgb('#6aa8e6')}, smoothstep(0.0, 0.5, h));
sky = lerp(sky, {rgb('#2f72c6')}, smoothstep(0.45, 1.0, h));
float ahead = dot(d, {vec(f)});
float cover = 0.0, top = 0.0;
if (ahead > 0.1) {{
float2 p = float2(800.0 + dot(d, {vec(r)}) / ahead * {k:.2f}, 450.0 - dot(d, {vec(u)}) / ahead * {k:.2f});
float2 q = p + 6.0 * float2(sin(p.y * 0.11 + sin(p.x * 0.047) * 2.0), sin(p.x * 0.093 + sin(p.y * 0.061) * 2.0))
             + 2.0 * float2(sin(p.y * 0.29), sin(p.x * 0.23));
"""
    for x, y, radius in puffs:
        base = next(b for a, z, b in bases if a - 60 <= x <= z + 60)
        code += (f"{{ float e = min({radius}.0 - length(q - float2({x}, {y})), {base}.0 - q.y);"
                 f" cover = max(cover, smoothstep(-2.0, 4.0, e));"
                 f" top = max(top, smoothstep(-8.0, 14.0, {radius * 0.8:.1f} - length(q - float2({x - radius * 0.15:.1f}, {y - radius * 0.3:.1f})))); }}\n")
    code += f"}}\nreturn pow(lerp(sky, lerp({rgb('#c3d6f0')}, {rgb('#fbfbf6')}, top), cover), 2.2);"
    return material("M_Sky", [(unreal.MaterialProperty.MP_EMISSIVE_COLOR, code, 3)], {"At": AT}, True, unlit=True)


def scene(which):
    return (unreal.MaterialExpressionSceneTexture, {"scene_texture_id": getattr(unreal.SceneTextureId, which)}, "Color")


def tone_passes():
    """Before the anti-aliasing: two soft tones and haze. In place of the film curve: nothing but sRGB."""
    tone = f"""float3 s = max(Colour.rgb, 0.0) * View.OneOverPreExposure;
float dist = Depth.r / max(dot(-normalize(Eye), View.ViewForward), 0.2);
if (Depth.r > 200000.0) return Colour.rgb;
float3 col;
if (dot(Base.rgb, 1.0) < 0.002) col = pow(s, 1.0 / 2.2);                 // unlit: heroes, their line, crystals
else {{
    // One sun of strength pi: the light left on the painted colour is the cosine to the sun, or 0 in shadow.
    float light = dot(s, 1.0 / 3.0) / max(dot(Base.rgb, 1.0 / 3.0), 0.001);
    bool leaf = Rough.r < 0.8;
    float lit = smoothstep(leaf ? 0.05 : 0.10, leaf ? 0.30 : 0.34, light);
    col = pow(Base.rgb, 1.0 / 2.2) * lerp(leaf ? {rgb('#8a9fc0')} : {rgb('#7187a6')}, {rgb('#fff6de')}, lit);
}}
float haze = pow(saturate((dist - 2200.0) / 35800.0), 0.8) * 0.80;
col = lerp(col, {rgb('#b6d3ea')}, haze);
return pow(max(col, 0.0), 2.2) * View.PreExposure;"""
    first = material("M_Tone", [(unreal.MaterialProperty.MP_EMISSIVE_COLOR, tone, 3)],
                     {"Colour": scene("PPI_POST_PROCESS_INPUT0"), "Base": scene("PPI_BASE_COLOR"),
                      "Depth": scene("PPI_SCENE_DEPTH"), "Rough": scene("PPI_ROUGHNESS"),
                      "Eye": (unreal.MaterialExpressionCameraVectorWS, {}, "")},
                     post=unreal.BlendableLocation.BL_SCENE_COLOR_BEFORE_DOF)
    last = material("M_Screen", [(unreal.MaterialProperty.MP_EMISSIVE_COLOR,
                                  "return pow(max(Colour.rgb * View.OneOverPreExposure, 0.0), 1.0 / 2.2);", 3)],
                    {"Colour": scene("PPI_POST_PROCESS_INPUT0")}, post=unreal.BlendableLocation.BL_REPLACING_TONEMAPPER)
    return first, last


# ---------------------------------------------------------------- the heroes

def heroes_for_this_scene():
    """The game's hero materials undo the screen's film curve, which this scene does not have; undo that.
    Their textures are also kept at full size, so that fine painted lines do not smear."""
    for name in ("Mira", "Cael"):
        for path in library.list_assets(f"/Game/Shardbound/Characters/{name}/Textures"):
            texture = library.load_asset(path)
            texture.set_editor_property("never_stream", True)
            library.save_loaded_asset(texture)
        for path in library.list_assets(f"/Game/Shardbound/Characters/{name}/Materials"):
            made = library.load_asset(path)
            if not isinstance(made, unreal.Material):
                continue
            made.set_editor_property("used_with_skeletal_mesh", True)
            custom = editing.get_material_property_input_node(made, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
            if isinstance(custom, unreal.MaterialExpressionCustom):
                code = custom.get_editor_property("code")
                if "float3 y = min(c, 0.93);" in code:
                    code = code[:code.index("float3 y = min(c, 0.93);")] + "return max(c, 0.0);"
                    custom.set_editor_property("code", code.replace("Sun.rgb", vec(SUN)))
                    editing.recompile_material(made)
                    library.save_loaded_asset(made)


def heroes():
    line = library.load_asset("/Game/Shardbound/Characters/Mira/Materials/M_Mira_Line")
    for name, weapon, where, yaw in (("Mira", "Spear", unreal.Vector(-155, 55, 0), 172), ("Cael", "Sword", unreal.Vector(-130, -75, 0), 188)):
        home = f"/Game/Shardbound/Characters/{name}"
        idle = library.load_asset(f"{home}/Animations/A_{name}_Idle")
        actor = actors.spawn_actor_from_object(idle, where, unreal.Rotator(roll=0, pitch=0, yaw=yaw))
        body = actor.skeletal_mesh_component
        body.set_editor_property("forced_lod_model", 1)
        held = actors.spawn_actor_from_class(unreal.StaticMeshActor, where)
        part = held.static_mesh_component
        part.set_mobility(unreal.ComponentMobility.MOVABLE)
        part.set_static_mesh(library.load_asset(f"{home}/SM_{name}_{weapon}"))
        held.attach_to_component(body, "weapon_r", unreal.AttachmentRule.SNAP_TO_TARGET,
                                 unreal.AttachmentRule.SNAP_TO_TARGET, unreal.AttachmentRule.KEEP_RELATIVE, False)
        body.set_overlay_material(line)
        part.set_overlay_material(line)


# ---------------------------------------------------------------- the land

def role(name):
    if name in ("Cap", "Shard"):
        return "glow"
    if name == "Land":
        return "ground"
    if name == "Mount":
        return "solid"
    if name.startswith(("rock", "crag")):
        return "rock"
    if name.startswith(FOLIAGE):
        return "leaf"
    return "solid"


def town_paints(mesh, made):
    """The town's own painted textures on lit surfaces."""
    for index, entry in enumerate(mesh.static_materials):
        slot = str(entry.material_slot_name).split(".")[0]
        slot = slot if slot.startswith("M_") else "M_" + slot
        if slot not in made:
            picture = os.path.join(TOWN, f"T_{slot[2:]}_D.png")
            if "Glow" in slot:
                made[slot] = glow(f"M_Town_{slot[2:]}", rgb("#ffd27a"))
            else:
                if os.path.exists(picture):
                    texture = import_file(picture, f"{ROOT}/Town/Textures")[0]
                    colour = (unreal.MaterialExpressionTextureSample, {"texture": texture}, "RGB")
                else:
                    colour = (unreal.MaterialExpressionConstant3Vector, {"constant": unreal.LinearColor(0.1, 0.16, 0.05, 1)}, "")
                made[slot] = surface(f"M_Town_{slot[2:]}", "solid", "Cloth" in slot or "Leaf" in slot, colour=colour)
        mesh.set_material(index, made[slot])
    library.save_loaded_asset(mesh)


def instanced(mesh, label, rows, shadow):
    actor = actors.spawn_actor_from_class(unreal.Actor, unreal.Vector(0, 0, 0))
    actor.set_actor_label(label)
    subobjects = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    root = subobjects.k2_gather_subobject_data_for_instance(actor)[0]
    handle, why = subobjects.add_new_subobject(unreal.AddNewSubobjectParams(
        parent_handle=root, new_class=unreal.HierarchicalInstancedStaticMeshComponent))
    data = subobjects.k2_find_subobject_data_from_handle(handle)
    part = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(data)
    part.set_static_mesh(mesh)
    part.set_editor_property("cast_shadow", shadow)
    part.add_instances([unreal.Transform(unreal.Vector(x, y, z), unreal.Rotator(roll=0, pitch=0, yaw=yaw),
                                         unreal.Vector(s, s, sz)) for x, y, z, yaw, s, sz in rows], False, True)
    return part


def placed(mesh, shadow):
    actor = actors.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0))
    actor.static_mesh_component.set_static_mesh(mesh)
    actor.static_mesh_component.set_editor_property("cast_shadow", shadow)
    return actor


def build():
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
    # Pictures too, so that each is there as soon as it is asked for.
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.PNG false")
    unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
    if library.does_directory_exist(ROOT):
        library.delete_directory(ROOT)
    with open(os.path.join(SOURCE, "placement.json")) as file:
        placement = json.load(file)

    looks = {}

    def look(name):
        kind = role(name)
        foliage = name.startswith(FOLIAGE)
        two_sided = foliage or name == "Mount"
        key = (kind, two_sided, foliage)
        if key not in looks:
            label = f"M_{kind}{'_two' if two_sided else ''}"
            looks[key] = glow(label, rgb("#9ffaff")) if kind == "glow" else \
                surface(label, kind, two_sided, leaf=kind == "leaf", keep_normals=foliage)
        return looks[key]

    town = {}
    for key, rows in placement.items():
        if key.startswith("town:"):
            mesh = import_mesh(os.path.join(TOWN, f"SM_{key[5:]}.fbx"), f"{ROOT}/Town/{key[5:]}")
            town_paints(mesh, town)
            instanced(mesh, key[5:], rows, True)
        else:
            mesh = import_mesh(os.path.join(SOURCE, f"SM_Wild_P_{key}.fbx"), f"{ROOT}/{key}")
            for index in range(len(mesh.static_materials)):
                mesh.set_material(index, look(key))
            library.save_loaded_asset(mesh)
            instanced(mesh, key, rows, not key.startswith(NO_SHADOW))

    for file in sorted(os.listdir(SOURCE)):
        if file.startswith("SM_Wild_") and not file.startswith("SM_Wild_P_") and file.endswith(".fbx"):
            name = file[8:-4]
            mesh = import_mesh(os.path.join(SOURCE, file), f"{ROOT}/{name}")
            for index in range(len(mesh.static_materials)):
                mesh.set_material(index, look(name))
            library.save_loaded_asset(mesh)
            placed(mesh, name not in ("Mount", "River", "Cap", "Shard"))
            box = mesh.get_bounding_box()
            unreal.log(f"WILD {name} min=({box.min.x:.0f},{box.min.y:.0f},{box.min.z:.0f}) max=({box.max.x:.0f},{box.max.y:.0f},{box.max.z:.0f})")

    sky = placed(library.load_asset("/Engine/BasicShapes/Sphere"), False)
    sky.set_actor_location(CAMERA, False, False)
    sky.static_mesh_component.set_material(0, sky_material())
    sky.set_actor_scale3d(unreal.Vector(9000, 9000, 9000))

    sun = actors.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 1000),
                                        unreal.MathLibrary.find_look_at_rotation(SUN * 1000.0, unreal.Vector(0, 0, 0)))
    light = sun.get_component_by_class(unreal.DirectionalLightComponent)
    light.set_mobility(unreal.ComponentMobility.MOVABLE)
    light.set_intensity(math.pi)
    for key, value in (("dynamic_shadow_distance_movable_light", 20000.0), ("dynamic_shadow_cascades", 4),
                       ("cascade_distribution_exponent", 3.0)):
        light.set_editor_property(key, value)

    heroes_for_this_scene()
    heroes()

    tone, screen = tone_passes()
    volume = actors.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
    volume.set_editor_property("unbound", True)
    settings = volume.get_editor_property("settings")
    for key, value in (("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL),
                       ("auto_exposure_apply_physical_camera_exposure", False), ("auto_exposure_bias", 0.0),
                       ("motion_blur_amount", 0.0), ("bloom_intensity", 0.0), ("ambient_occlusion_intensity", 0.0)):
        settings.set_editor_property("override_" + key, True)
        settings.set_editor_property(key, value)
    settings.set_editor_property("weighted_blendables", unreal.WeightedBlendables(
        array=[unreal.WeightedBlendable(1.0, tone), unreal.WeightedBlendable(1.0, screen)]))
    volume.set_editor_property("settings", settings)

    camera = actors.spawn_actor_from_class(unreal.CameraActor, CAMERA, unreal.MathLibrary.find_look_at_rotation(CAMERA, TARGET))
    camera.set_editor_property("auto_activate_for_player", unreal.AutoReceiveInput.PLAYER0)
    camera.camera_component.set_editor_property("field_of_view", FOV)
    camera.camera_component.set_editor_property("constrain_aspect_ratio", False)
    # The game mode's own pawn starts behind the camera, out of sight.
    actors.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(2500, 90, 600))
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    world.get_world_settings().set_editor_property("default_game_mode", unreal.GameModeBase)
    assert unreal.EditorLoadingAndSavingUtils.save_map(world, f"{ROOT}/L_WildSample")
    unreal.log(f"WILD instances {sum(len(v) for v in placement.values())}")
    unreal.log("WILD BUILT")


state = {"tick": 0}


def tick(delta):
    state["tick"] += 1
    if state["tick"] != 5:
        return
    unreal.unregister_slate_post_tick_callback(state["handle"])
    try:
        build()
    except Exception:
        unreal.log_error("WILD FAILED " + traceback.format_exc())
    unreal.SystemLibrary.quit_editor()


state["handle"] = unreal.register_slate_post_tick_callback(tick)
