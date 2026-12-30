"""Throwaway look sample: builds the open-land scene of art-source/environment/wild-sample in an unsaved level and
saves a picture of it to art-source/environment/wild-sample/unreal-shot.png. Not part of the game.

Run it from the unreal folder, after Scripts/import_characters.py has made the heroes:
  UnrealEditor.exe <full path>/Shardbound.uproject -ExecCmds="py wild_sample.py"
The editor closes itself. The system Python with Pillow is then used to halve the picture:
  python -c "from PIL import Image; p='art-source/environment/wild-sample/unreal-shot.png'; Image.open(p).convert('RGB').resize((1920,1080), Image.LANCZOS).save(p)"
"""
import math
import os
import traceback
import unreal

PROJECT = os.path.abspath(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
SOURCE = os.path.abspath(os.path.join(PROJECT, "..", "art-source", "environment", "wild-sample"))
ROOT = "/Game/WildSample"
MESHES = ["Land", "River", "Ridge", "Far", "Wood", "Leaf", "Bush", "Boulder", "Grass", "Flowers", "Cap"]

CAMERA, TARGET, FOV = unreal.Vector(320, 90, 230), unreal.Vector(-600, -50, 115), 67.0
SUN = unreal.Vector(0.3, -0.6, 0.7).normal()
SIZE = (3840, 2160)          # twice the delivered size, for smooth edges
SHADOW_SIZE, SHADOW_WIDTH = 8192, 16000.0

tools = unreal.AssetToolsHelpers.get_asset_tools()
library = unreal.EditorAssetLibrary
editing = unreal.MaterialEditingLibrary
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def vec(v):
    return f"float3({v.x:.6f}, {v.y:.6f}, {v.z:.6f})"


def rgb(text):
    """An sRGB hex colour. Every material here writes screen values directly, so no conversion."""
    return "float3(%.4f, %.4f, %.4f)" % tuple(int(text[i:i + 2], 16) / 255 for i in (1, 3, 5))


def import_mesh(name):
    options = unreal.FbxImportUI()
    options.import_mesh, options.import_as_skeletal = True, False
    options.import_materials = options.import_textures = options.import_animations = False
    options.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    data = options.static_mesh_import_data
    data.set_editor_property("combine_meshes", True)
    data.set_editor_property("build_nanite", False)
    data.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    data.set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
    task = unreal.AssetImportTask()
    task.filename = os.path.join(SOURCE, f"SM_Wild_{name}.fbx")
    task.destination_path = f"{ROOT}/{name}"
    task.automated = task.replace_existing = task.save = True
    task.options = options
    tools.import_asset_tasks([task])
    return [m for m in (library.load_asset(p) for p in task.imported_object_paths) if isinstance(m, unreal.StaticMesh)][0]


def material(name, code, sources, two_sided=False):
    """An unlit material made of one block of shader code. sources: (input name, node class, properties, pin)."""
    path = f"{ROOT}/Materials/{name}"
    made = library.load_asset(path) if library.does_asset_exist(path) else \
        tools.create_asset(name, f"{ROOT}/Materials", unreal.Material, unreal.MaterialFactoryNew())
    editing.delete_all_material_expressions(made)
    made.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    made.set_editor_property("two_sided", two_sided)
    custom = editing.create_material_expression(made, unreal.MaterialExpressionCustom, -300, 0)
    inputs = []
    for label, _, _, _ in sources:
        entry = unreal.CustomInput()
        entry.set_editor_property("input_name", label)
        inputs.append(entry)
    custom.set_editor_property("inputs", inputs)
    custom.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    custom.set_editor_property("code", code)
    for row, (label, kind, values, pin) in enumerate(sources):
        source = editing.create_material_expression(made, kind, -800, 200 * row)
        for key, value in values.items():
            source.set_editor_property(key, value)
        editing.connect_material_expressions(source, pin, custom, label)
    editing.connect_material_property(custom, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    editing.recompile_material(made)
    library.save_loaded_asset(made)
    return made


AT = ("At", unreal.MaterialExpressionWorldPosition, {}, "")


def land_material(name, shadow_map, light, two_sided=False, haze_floor=0.0, edge=0.22, leaf=False, ground=False):
    """Vertex colour, two soft tones, a shadow from our own map of the sun's view, and blue haze."""
    origin, forward, right, up = light
    code = f"""float3 c = C;
float3 n = normalize(N);
float3 rel = At - {vec(origin)};
float2 uv = float2(dot(rel, {vec(right)}), -dot(rel, {vec(up)})) / {SHADOW_WIDTH:.1f} + 0.5;
float z = dot(rel, {vec(forward)});
float open = 1.0;
if (all(uv > 0.0) && all(uv < 1.0)) {{
    open = 0.0;
    for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++)
        open += z - 14.0 < Map.SampleLevel(MapSampler, uv + float2(i, j) * {1.3 / SHADOW_SIZE:.8f}, 0).r ? 1.0 / 9.0 : 0.0;
}}
"""
    if ground:
        # Broad, soft patches of lighter and darker green, so that the fields are not one flat colour.
        code += """float2 p = At.xy / 900.0;
float patch = sin(p.x * 1.7 + sin(p.y * 1.3)) * sin(p.y * 2.1 + sin(p.x * 0.9));
c *= 1.0 + 0.07 * smoothstep(-0.15, 0.15, patch) - 0.035;
"""
    code += f"""float lit = smoothstep({edge - 0.12:.3f}, {edge + 0.12:.3f}, dot(n, {vec(SUN)})) * open;
float3 col = c * lerp({rgb('#8a9fc0' if leaf else '#7187a6')}, {rgb('#fff6de')}, lit);
float d = length(At - {vec(CAMERA)});
float haze = max(pow(saturate((d - 1800.0) / 31200.0), 0.85) * 0.92, {haze_floor:.3f});
return lerp(col, {rgb('#b6d3ea')}, haze);"""
    return material(name, code, [
        ("C", unreal.MaterialExpressionVertexColor, {}, ""),
        ("N", unreal.MaterialExpressionVertexNormalWS, {}, ""), AT,
        ("Map", unreal.MaterialExpressionTextureObjectParameter,
         {"texture": library.load_asset("/Engine/EngineResources/DefaultTexture"), "parameter_name": "ShadowMap"}, "")], two_sided)


def sky_material():
    # The clouds are laid out where the mock-up has them, in its 1600 x 900 picture, and fixed to the sky.
    f = (TARGET - CAMERA).normal()
    r = unreal.Vector(0, 0, 1).cross(f).normal()
    u = f.cross(r).normal()
    k = 800.0 / math.tan(math.radians(FOV / 2))
    puffs = [(40, 150, 55), (110, 128, 62), (180, 120, 72), (255, 150, 50), (300, 160, 30), (-10, 160, 45),
             (668, 112, 30), (715, 95, 40), (770, 100, 45), (828, 105, 38), (862, 115, 22),
             (1165, 140, 36), (1225, 118, 52), (1300, 105, 64), (1370, 100, 70), (1440, 122, 55), (1510, 135, 40), (1548, 145, 25)]
    bases = [(0, 325, 168), (640, 875, 122), (1135, 1570, 155)]     # left, right, flat underside
    code = f"""float3 d = normalize(At - {vec(CAMERA)});
float h = saturate(d.z / 0.30);
float3 sky = lerp({rgb('#cfe6f2')}, {rgb('#6aa8e6')}, smoothstep(0.0, 0.5, h));
sky = lerp(sky, {rgb('#2f72c6')}, smoothstep(0.45, 1.0, h));
float ahead = dot(d, {vec(f)});
if (ahead <= 0.1) return sky;
float2 p = float2(800.0 + dot(d, {vec(r)}) / ahead * {k:.2f}, 450.0 - dot(d, {vec(u)}) / ahead * {k:.2f});
float2 q = p + 9.0 * float2(sin(p.y * 0.11 + sin(p.x * 0.047) * 2.0), sin(p.x * 0.093 + sin(p.y * 0.061) * 2.0))
             + 4.0 * float2(sin(p.y * 0.29), sin(p.x * 0.23));
float cover = 0.0, top = 0.0;
"""
    for x, y, radius in puffs:
        base = next(b for a, z, b in bases if a - 60 <= x <= z + 60)
        code += (f"{{ float e = min({radius}.0 - length(q - float2({x}, {y})), {base}.0 - q.y);"
                 f" float a = smoothstep(-1.0, 1.5, e); cover = max(cover, a);"
                 f" top = max(top, smoothstep(-8.0, 14.0, {radius * 0.8:.1f} - length(q - float2({x - radius * 0.15:.1f}, {y - radius * 0.3:.1f})))); }}\n")
    code += f"return lerp(sky, lerp({rgb('#c3d6f0')}, {rgb('#fbfbf6')}, top), cover);"
    return material("M_Sky", code, [AT], True)


def heroes():
    """Mira and Cael as the game draws them: their own materials, outline and weapon, standing in the idle pose."""
    line = library.load_asset("/Game/Shardbound/Characters/Mira/Materials/M_Mira_Line")
    made = []
    for name, weapon, where, yaw in (("Mira", "Spear", unreal.Vector(-155, 55, 0), 172), ("Cael", "Sword", unreal.Vector(-130, -75, 0), 188)):
        home = f"/Game/Shardbound/Characters/{name}"
        idle = library.load_asset(f"{home}/Animations/A_{name}_Idle")
        actor = actors.spawn_actor_from_object(idle, where, unreal.Rotator(roll=0, pitch=0, yaw=yaw))
        body = actor.skeletal_mesh_component
        body.set_update_animation_in_editor(True)
        body.set_editor_property("visibility_based_anim_tick_option",
                                 unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
        body.override_animation_data(idle, True, True, 0.4, 0.05)
        held = actors.spawn_actor_from_class(unreal.StaticMeshActor, where)
        part = held.static_mesh_component
        part.set_mobility(unreal.ComponentMobility.MOVABLE)
        part.set_static_mesh(library.load_asset(f"{home}/SM_{name}_{weapon}"))
        held.attach_to_component(body, "weapon_r", unreal.AttachmentRule.SNAP_TO_TARGET,
                                 unreal.AttachmentRule.SNAP_TO_TARGET, unreal.AttachmentRule.KEEP_RELATIVE, False)
        for component in (body, part):
            component.set_overlay_material(line)
            for index in range(component.get_num_materials()):
                skin = component.create_dynamic_material_instance(index)
                skin.set_vector_parameter_value("SunDirection", unreal.LinearColor(SUN.x, SUN.y, SUN.z, 0))
                skin.set_scalar_parameter_value("Brightness", 1.0)
        made += [actor, held]
    return made


def hero_colours_for_the_screen():
    """The game's hero materials undo the screen's film curve. This picture has no film curve, so undo that."""
    for folder, name in (("Mira", "Mira"), ("Cael", "Cael")):
        for path in library.list_assets(f"/Game/Shardbound/Characters/{folder}/Materials"):
            made = library.load_asset(path)
            if not isinstance(made, unreal.Material):
                continue
            custom = editing.get_material_property_input_node(made, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
            if isinstance(custom, unreal.MaterialExpressionCustom):
                code = custom.get_editor_property("code")
                if "float3 y = min(c, 0.93);" in code:
                    start = code.index("float3 y = min(c, 0.93);")
                    custom.set_editor_property("code", code[:start] + "return pow(max(c, 0.0), 1.0 / 2.2) * Brightness;")
                    editing.recompile_material(made)
            elif made.get_name() == "M_Mira_Line" and custom:
                custom.set_editor_property("constant", unreal.LinearColor(0.082, 0.075, 0.102, 1))
                editing.recompile_material(made)


def target(size, form):
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    return unreal.RenderingLibrary.create_render_target2d(world, size[0], size[1], form)


def capture(where, rotation, into, source):
    actor = actors.spawn_actor_from_class(unreal.SceneCapture2D, where, rotation)
    lens = actor.capture_component2d
    lens.set_editor_property("texture_target", into)
    lens.set_editor_property("capture_source", source)
    lens.set_editor_property("capture_every_frame", False)
    lens.set_editor_property("capture_on_movement", False)
    lens.set_editor_property("always_persist_rendering_state", True)
    return actor, lens


def build():
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
    unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
    meshes = {name: import_mesh(name) for name in MESHES}

    shadow_map = target((SHADOW_SIZE, SHADOW_SIZE), unreal.TextureRenderTargetFormat.RTF_R32F)
    centre = unreal.Vector(-5000, -300, 0)
    origin = centre + SUN * 30000.0
    aim = unreal.MathLibrary.find_look_at_rotation(origin, centre)
    light = (origin, unreal.MathLibrary.get_forward_vector(aim), unreal.MathLibrary.get_right_vector(aim),
             unreal.MathLibrary.get_up_vector(aim))

    settings = {"Land": dict(ground=True), "River": dict(edge=0.0), "Leaf": dict(two_sided=True, leaf=True, edge=0.15),
                "Grass": dict(two_sided=True, leaf=True), "Flowers": dict(two_sided=True, leaf=True),
                "Bush": dict(two_sided=True, leaf=True), "Ridge": dict(haze_floor=0.68, two_sided=True), "Far": dict(two_sided=True, leaf=True)}
    placed = {}
    for name, mesh in meshes.items():
        paint = land_material(f"M_Wild_{name}", shadow_map, light, **settings.get(name, {}))
        if name == "Cap":
            paint = material("M_Wild_Cap", "return float3(0.62, 0.98, 1.0);", [])
        actor = actors.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0))
        actor.static_mesh_component.set_static_mesh(mesh)
        for index in range(len(mesh.static_materials)):
            actor.static_mesh_component.set_material(index, paint)
            if name != "Cap":
                skin = actor.static_mesh_component.create_dynamic_material_instance(index)
                skin.set_texture_parameter_value("ShadowMap", shadow_map)
        placed[name] = actor
        box = mesh.get_bounding_box()
        unreal.log(f"WILD {name} min=({box.min.x:.0f},{box.min.y:.0f},{box.min.z:.0f}) max=({box.max.x:.0f},{box.max.y:.0f},{box.max.z:.0f})")

    sky = actors.spawn_actor_from_class(unreal.StaticMeshActor, CAMERA)
    sky.static_mesh_component.set_static_mesh(library.load_asset("/Engine/BasicShapes/Sphere"))
    sky.static_mesh_component.set_material(0, sky_material())
    sky.set_actor_scale3d(unreal.Vector(9000, 9000, 9000))

    hero_colours_for_the_screen()
    heroes()

    sun_eye, lens = capture(origin, aim, shadow_map, unreal.SceneCaptureSource.SCS_SCENE_DEPTH)
    lens.set_editor_property("projection_type", unreal.CameraProjectionMode.ORTHOGRAPHIC)
    lens.set_editor_property("ortho_width", SHADOW_WIDTH)
    lens.hide_actor_components(sky)
    lens.hide_actor_components(placed["Ridge"])
    lens.hide_actor_components(placed["Far"])

    picture = target(SIZE, unreal.TextureRenderTargetFormat.RTF_RGBA8)
    _, eye = capture(CAMERA, unreal.MathLibrary.find_look_at_rotation(CAMERA, TARGET), picture,
                     unreal.SceneCaptureSource.SCS_SCENE_COLOR_HDR)
    eye.set_editor_property("fov_angle", FOV)
    return lens, eye, picture


state = {"tick": 0}


def tick(delta):
    try:
        state["tick"] += 1
        n = state["tick"]
        if n == 1:
            state["built"] = build()
            return
        if n in (60, 90, 120, 150):
            unreal.AutomationLibrary.finish_loading_before_screenshot()
            lens, eye, picture = state["built"]
            lens.capture_scene()
            eye.capture_scene()
        if n == 180:
            unreal.RenderingLibrary.export_render_target(None, state["built"][2], SOURCE, "unreal-shot.png")
            unreal.log("WILD DONE")
        if n < 200:
            return
    except Exception:
        unreal.log_error("WILD FAILED " + traceback.format_exc())
    unreal.unregister_slate_post_tick_callback(state["handle"])
    unreal.SystemLibrary.quit_editor()


state["handle"] = unreal.register_slate_post_tick_callback(tick)
