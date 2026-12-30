"""The open-land look: painted lit surfaces, the two-tone pass, the sky, and the plants and rocks of
art-source/environment/wild-sample. Imported by import_town.py; everything goes under /Game/Shardbound.

Surfaces are lit normally by one sun with the engine's shadows. A pass before the anti-aliasing (M_InkOutline, the
name the game mode already loads) turns that light into two soft tones over the painted colour and adds blue haze.
A second pass (M_Screen, added by ShardboundTown) replaces the film curve, so that painted colours stay as painted.
Unlit things (heroes, sky, glows, effects) go through both passes unchanged."""
import os
import unreal
import wild_shapes

ART = os.path.abspath(os.path.join(unreal.Paths.project_dir(), "..", "art-source", "environment", "wild-sample"))
TOWN_ROOT = "/Game/Shardbound/Environment/Town"
ROOT = "/Game/Shardbound/Environment/Wild"

# The meshes ShardboundWild.cpp places. These come from art-source; the rest are made by wild_shapes.py.
PLANTS = ["grass0", "grass1", "grass2", "tuft0", "tuft1", "tuft2"]
STONES = ["rock0", "rock1", "rock2", "crag0", "crag1", "crag2"]
FOLIAGE = ("tree", "pine", "bush", "far", "flower")

tools = unreal.AssetToolsHelpers.get_asset_tools()
library = unreal.EditorAssetLibrary
editing = unreal.MaterialEditingLibrary


def rgb(text):
    """An sRGB hex colour, as screen values."""
    return "float3(%.4f, %.4f, %.4f)" % tuple(int(text[i:i + 2], 16) / 255 for i in (1, 3, 5))


def material(path, pins, sources, two_sided=False, unlit=False, post=None, world_normal=False):
    """A material from blocks of shader code, made or remade. sources: {input name: (node class, properties, pin)}.
    pins: [(material property, code or constant, output size)]."""
    folder, name = path.rsplit("/", 1)
    made = library.load_asset(path) if library.does_asset_exist(path) else \
        tools.create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())
    editing.delete_all_material_expressions(made)
    if post is not None:
        made.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
        made.set_editor_property("blendable_location", post)
    else:
        made.set_editor_property("two_sided", two_sided)
        made.set_editor_property("used_with_instanced_static_meshes", True)
        made.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT if unlit
                                 else unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
        made.set_editor_property("tangent_space_normal", not world_normal)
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
c *= 1.0 + 0.20 * wash + 0.13 * smoothstep(-0.08, 0.08, dab) - 0.065 + 0.11 * fleck;
""",
    "rock": """float2 s = float2(At.x + At.y, At.z);
float wash = FPaint::v(s / float2(330.0, 210.0)) - 0.5, stroke = FPaint::v(s / float2(38.0, 150.0)) - 0.5;
float band = FPaint::v(float2(At.z / 75.0, FPaint::v(s / 500.0) * 3.0)) - 0.5, grain = FPaint::v(float2(At.x - At.y, At.z) / 14.0) - 0.5;
c *= 1.0 + 0.16 * wash + 0.14 * smoothstep(-0.1, 0.1, stroke) - 0.07 + 0.13 * band + 0.08 * grain;
c = lerp(c, c * float3(0.80, 0.98, 0.70), smoothstep(0.58, 0.72, FPaint::v(s / 120.0 + 3.0)) * 0.7);
""",
    "crag": """float2 s = float2(At.x + At.y, At.z);
float wash = FPaint::v(s / float2(1400.0, 900.0)) - 0.5, stroke = FPaint::v(s / float2(190.0, 900.0)) - 0.5;
float band = FPaint::v(float2(At.z / 420.0, FPaint::v(s / 2600.0) * 1.5)) - 0.5;
c *= 1.0 + 0.14 * wash + 0.16 * smoothstep(-0.07, 0.07, stroke) - 0.08 + 0.10 * smoothstep(-0.1, 0.1, band) - 0.05;
c = lerp(c, c * float3(0.80, 0.98, 0.70), smoothstep(0.55, 0.70, FPaint::v(s / 600.0 + 3.0)) * 0.7);
""",
    "leaf": """c *= 0.90 + 0.20 * Each + 0.10 * (FPaint::v(float2(At.x + At.z, At.y - At.z) / 45.0) - 0.5);
c = lerp(c, c * float3(1.12, 1.03, 0.80), smoothstep(0.7, 1.0, frac(Each * 7.31)) * 0.6);
""",
    # The town's plaster and stone, warmed so that they do not turn grey under the white sun.
    "wall": """c *= float3(1.16, 1.06, 0.90) * (1.0 + 0.12 * (FPaint::v(float2(At.x + At.y, At.z) / 70.0) - 0.5));
""",
    "solid": """c *= 1.0 + 0.12 * (FPaint::v(float2(At.x + At.z, At.y) / 70.0) - 0.5);
""",
}


# Rounded cobbles with earth between, where the ground's vertex alpha says so.
COBBLES = """float2 g = (At.xy + 14.0 * float2(FPaint::v(At.xy / 90.0), FPaint::v(At.xy / 90.0 + 5.0))) / 38.0;
float2 cell = floor(g), part = frac(g);
float near = 8.0, next = 8.0, pick = 0.0;
for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++) {
    float2 o = float2(i, j);
    float2 at = o + 0.15 + 0.7 * float2(FPaint::h(cell + o), FPaint::h(cell + o + 17.3)) - part;
    float d = dot(at, at);
    if (d < near) { next = near; near = d; pick = FPaint::h(cell + o + 41.7); }
    else if (d < next) next = d;
}
float joint = smoothstep(0.04, 0.20, sqrt(next) - sqrt(near));
float3 stone = lerp(float3(0.66, 0.60, 0.50), float3(0.78, 0.71, 0.58), pick) * (1.0 + 0.10 * (0.4 - near));
float far = saturate((length(At.xy) - 2500.0) / 2500.0);
c = lerp(c, lerp(lerp(c * 0.72, stone, joint), stone * 0.95, far), Stone * smoothstep(0.0, 0.5, Stone + pick - 0.7));
"""


def surface(path, paint, two_sided=False, leaf=False, colour=None, keep_normals=False, cobbled=False):
    """A lit surface. Roughness tells the tone pass what kind it is: foliage has a lighter shade.
    colour: a source for the paint in place of the vertex colour, as linear values."""
    sources = {"Paint": colour or (unreal.MaterialExpressionVertexColor, {}, ""), "At": AT,
               "Each": (unreal.MaterialExpressionPerInstanceRandom, {}, ""),
               "N": (unreal.MaterialExpressionVertexNormalWS, {}, ""),
               "Side": (unreal.MaterialExpressionTwoSidedSign, {}, "")}
    body = NOISE + PAINTED[paint]
    if cobbled:
        sources["Stone"] = (unreal.MaterialExpressionVertexColor, {}, "A")
        body += COBBLES
    if colour:
        body = body.replace("float3 c = max(Paint, 0.0);", "float3 c = pow(max(Paint, 0.0), 1.0 / 2.2);")
    pins = [(unreal.MaterialProperty.MP_BASE_COLOR, body + "return pow(saturate(c), 2.2);", 3),
            (unreal.MaterialProperty.MP_ROUGHNESS, 0.6 if leaf else 1.0, 1),
            (unreal.MaterialProperty.MP_SPECULAR, 0.0, 1)]
    if keep_normals:
        # Keep the bent normals on the far side too, so that no blade or leaf turns black from behind.
        pins.append((unreal.MaterialProperty.MP_NORMAL, "return N * Side;", 3))
    return material(path, pins, sources, two_sided, world_normal=keep_normals)


def glow(path, colour):
    return material(path, [(unreal.MaterialProperty.MP_EMISSIVE_COLOR, f"return pow({colour}, 2.2);", 3)], {}, unlit=True)


def sky_material():
    """Deep blue above, pale at the horizon, and heaped flat-bottomed clouds all round."""
    code = f"""float3 d = -normalize(Eye);
float h = saturate(d.z / 0.30);
float3 sky = lerp({rgb('#d4eaf4')}, {rgb('#7ab6ea')}, smoothstep(0.0, 0.6, h));
sky = lerp(sky, {rgb('#4a90d8')}, smoothstep(0.55, 1.0, h));
float az = atan2(d.y, d.x), el = asin(clamp(d.z, -1.0, 1.0));
float2 wob = 0.006 * float2(sin(el * 95.0 + sin(az * 37.0) * 2.0), sin(az * 80.0 + sin(el * 55.0) * 2.0));
float cover = 0.0, top = 0.0;
const float CELLS = 9.0;
float home = floor((az / 6.2831853 + 0.5) * CELLS);
for (int k = -1; k <= 1; k++) {{
    float cell = fmod(home + k + CELLS, CELLS);
    float4 r4 = frac(sin(float4(cell + 1.3, cell + 7.9, cell + 4.1, cell + 2.6) * float4(91.3, 47.7, 63.1, 28.9)) * 43758.5453);
    float mid = ((cell + 0.5 + 0.35 * (r4.x - 0.5)) / CELLS - 0.5) * 6.2831853;
    float up = 0.10 + 0.24 * r4.y, size = 0.040 + 0.035 * r4.z;
    float da = az - mid; da -= 6.2831853 * floor(da / 6.2831853 + 0.5);
    float2 p = float2(da * cos(el), el - up) + wob;
    for (int j = -3; j <= 3; j++) {{
        float n = frac(sin((cell * 7.0 + j + 5.0) * 12.9898) * 43758.5453);
        float2 at = float2(j * size * 0.62, size * 0.45 * n * (1.0 - abs(j) / 3.6));
        float rad = size * (1.0 - abs(j) * 0.17);
        float e = min(rad - length(p - at), p.y + size * 0.30);
        cover = max(cover, smoothstep(-0.003, 0.004, e));
        top = max(top, smoothstep(-0.012, 0.018, rad * 0.8 - length(p - at - float2(-rad * 0.15, rad * 0.3))));
    }}
}}
return pow(lerp(sky, lerp({rgb('#c3d6f0')}, {rgb('#fbfbf6')}, top), cover), 2.2);"""
    return material(f"{ROOT}/Materials/M_Sky", [(unreal.MaterialProperty.MP_EMISSIVE_COLOR, code, 3)],
                    {"Eye": (unreal.MaterialExpressionCameraVectorWS, {}, "")}, True, unlit=True)


def scene(which):
    return (unreal.MaterialExpressionSceneTexture, {"scene_texture_id": getattr(unreal.SceneTextureId, which)}, "Color")


def tone_passes():
    """Before the anti-aliasing: two soft tones and haze. In place of the film curve: nothing but sRGB."""
    tone = f"""float3 s = max(Colour.rgb, 0.0) * View.OneOverPreExposure;
float dist = Depth.r / max(dot(-normalize(Eye), View.ViewForward), 0.2);
if (Depth.r > 200000.0) return Colour.rgb;
float3 col;
if (dot(Base.rgb, 1.0) < 0.002) col = pow(s, 1.0 / 2.2);                 // unlit: heroes, their line, glows
else {{
    // One sun of strength pi: the light left on the painted colour is the cosine to the sun, or 0 in shadow.
    // Lamps add to it, and so make their own warm pool.
    float light = dot(s, 1.0 / 3.0) / max(dot(Base.rgb, 1.0 / 3.0), 0.001);
    bool leaf = Rough.r < 0.8;
    float lit = smoothstep(leaf ? 0.05 : 0.10, leaf ? 0.30 : 0.34, light);
    col = pow(Base.rgb, 1.0 / 2.2) * lerp(leaf ? {rgb('#a9bccb')} : {rgb('#8c97b6')}, {rgb('#fff2d6')}, lit);
}}
float haze = pow(saturate((dist - 2200.0) / 35800.0), 0.8) * 0.80;
col = lerp(col, {rgb('#b6d3ea')}, haze);
return pow(max(col, 0.0), 2.2) * View.PreExposure;"""
    material(f"{TOWN_ROOT}/M_InkOutline", [(unreal.MaterialProperty.MP_EMISSIVE_COLOR, tone, 3)],
             {"Colour": scene("PPI_POST_PROCESS_INPUT0"), "Base": scene("PPI_BASE_COLOR"),
              "Depth": scene("PPI_SCENE_DEPTH"), "Rough": scene("PPI_ROUGHNESS"),
              "Eye": (unreal.MaterialExpressionCameraVectorWS, {}, "")},
             post=unreal.BlendableLocation.BL_SCENE_COLOR_BEFORE_DOF)
    material(f"{ROOT}/Materials/M_Screen", [(unreal.MaterialProperty.MP_EMISSIVE_COLOR,
             "return pow(max(Colour.rgb * View.OneOverPreExposure, 0.0), 1.0 / 2.2);", 3)],
             {"Colour": scene("PPI_POST_PROCESS_INPUT0")}, post=unreal.BlendableLocation.BL_REPLACING_TONEMAPPER)


def import_mesh(name, source=None):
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
    task = unreal.AssetImportTask()
    task.filename = source or os.path.join(ART, f"SM_Wild_{'P_' if name != 'Mount' else ''}{name}.fbx")
    task.destination_path = f"{ROOT}/Meshes"
    task.destination_name = f"SM_Wild_{name}"
    task.automated = task.replace_existing = task.save = True
    task.options = options
    tools.import_asset_tasks([task])
    return library.load_asset(f"{ROOT}/Meshes/SM_Wild_{name}")


def water_material(path):
    """Flowing bands of two blues, paler by the banks where the ground's vertex alpha says so."""
    code = NOISE + """float2 q = At.xy / float2(260.0, 90.0) + float2(-T * 0.35, 0.0);
float wide = FPaint::v(q), thin = FPaint::v(At.xy / float2(90.0, 24.0) + float2(-T * 0.9, 7.0));
c = lerp(float3(0.20, 0.52, 0.70), float3(0.33, 0.70, 0.80), smoothstep(0.35, 0.65, wide));
c = lerp(c, float3(0.86, 0.96, 0.97), smoothstep(0.76, 0.82, thin) * 0.55);
c = lerp(c, float3(0.90, 0.97, 0.96), smoothstep(0.35, 0.75, Edge + 0.3 * (thin - 0.5)));
return pow(saturate(c), 2.2);"""
    sources = {"Paint": (unreal.MaterialExpressionVertexColor, {}, ""), "At": AT,
               "T": (unreal.MaterialExpressionTime, {}, ""), "Edge": (unreal.MaterialExpressionVertexColor, {}, "A")}
    return material(path, [(unreal.MaterialProperty.MP_BASE_COLOR, code, 3), (unreal.MaterialProperty.MP_ROUGHNESS, 1.0, 1),
                           (unreal.MaterialProperty.MP_SPECULAR, 0.0, 1)], sources, True)


def build():
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
    folder = f"{ROOT}/Materials"
    paints = {"leaf": surface(f"{folder}/M_Leaf", "leaf", True, leaf=True, keep_normals=True),
              "rock": surface(f"{folder}/M_Rock", "rock"),
              # The mountain sheets face away in Unreal, so they are drawn from both sides.
              "mount": surface(f"{folder}/M_Mount", "solid", True)}
    # ShardboundWild paints the ground's mesh and gives it this.
    surface(f"{folder}/M_Ground", "ground", cobbled=True)
    paints["crag"] = surface(f"{folder}/M_Crag", "crag")
    paints["prop"] = surface(f"{folder}/M_Prop", "solid", True)
    paints["crystal"] = material(f"{folder}/M_Crystal",
                                 [(unreal.MaterialProperty.MP_EMISSIVE_COLOR, "return max(Paint, 0.0) * 1.3;", 3)],
                                 {"Paint": (unreal.MaterialExpressionVertexColor, {}, "")}, True, unlit=True)
    water_material(f"{folder}/M_Water")
    made = wild_shapes.write(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "WildShapes"))
    wanted = [(name, None) for name in PLANTS + STONES + ["Mount"]] + list(made.items())
    for name, source in wanted:
        mesh = import_mesh(name, source)
        kind = ("mount" if name == "Mount" else "leaf" if name in PLANTS or name.startswith(FOLIAGE)
                else "crag" if name.startswith("crag") else "rock" if name in STONES or name == "tower" else "crystal" if name == "shard" else "prop")
        for index in range(len(mesh.static_materials)):
            mesh.set_material(index, paints[kind])
        library.save_loaded_asset(mesh)
    sky_material()
    tone_passes()
    unreal.log("WILD DONE")
