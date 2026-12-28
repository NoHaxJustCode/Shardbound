"""Imports art-source/environment/town into /Game/Shardbound/Environment/Town and builds its materials.
Run by Play.cmd. The assets it makes are not committed; the FBX and PNG files are the source."""
import os
import unreal

SOURCE = os.path.abspath(os.path.join(unreal.Paths.project_dir(), "..", "art-source", "environment", "town"))
ROOT = "/Game/Shardbound/Environment/Town"
GLOW = {"M_CrystalGlow": (0.1, 2.0, 1.8), "M_LampGlow": (3.0, 1.8, 0.6), "M_Amber": (2.5, 1.2, 0.2), "M_Eye": (0.2, 3.0, 2.5)}
# The sun washes the paving out, so it is toned down to the warm grey of the approved pictures.
TINT = {"M_Cobble": (0.5, 0.45, 0.38)}

tools = unreal.AssetToolsHelpers.get_asset_tools()
library = unreal.EditorAssetLibrary
editing = unreal.MaterialEditingLibrary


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
    if library.does_asset_exist(path):
        return library.load_asset(path)
    made = tools.create_asset(slot, f"{ROOT}/Materials", unreal.Material, unreal.MaterialFactoryNew())
    colour = texture("T_" + slot[2:] + "_D")
    if colour:
        node = editing.create_material_expression(made, unreal.MaterialExpressionTextureSample, -400, 0)
        node.texture = colour
        tint = TINT.get(slot)
        if tint:
            shade = editing.create_material_expression(made, unreal.MaterialExpressionConstant3Vector, -400, -200)
            shade.constant = unreal.LinearColor(*tint, 1.0)
            product = editing.create_material_expression(made, unreal.MaterialExpressionMultiply, -200, 0)
            editing.connect_material_expressions(node, "RGB", product, "A")
            editing.connect_material_expressions(shade, "", product, "B")
            editing.connect_material_property(product, "", unreal.MaterialProperty.MP_BASE_COLOR)
        else:
            editing.connect_material_property(node, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    else:
        node = editing.create_material_expression(made, unreal.MaterialExpressionConstant3Vector, -400, 0)
        flat = (0.08, 0.22, 0.06) if "Leaf" in slot else (0.3, 0.3, 0.32)
        node.constant = unreal.LinearColor(*(GLOW.get(slot, flat)), 1.0)
        out = unreal.MaterialProperty.MP_EMISSIVE_COLOR if slot in GLOW else unreal.MaterialProperty.MP_BASE_COLOR
        editing.connect_material_property(node, "", out)
    # The normal maps are left out: the textures are drawn with their own shading, and every bump in a normal
    # map picked up an ink line, which covered the town in specks.
    rough = editing.create_material_expression(made, unreal.MaterialExpressionConstant, -400, 600)
    # Nothing shines in the drawn look.
    rough.r = 1.0
    editing.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    made.set_editor_property("two_sided", any(part in slot for part in ("Leaf", "Cloth", "Petal")))
    editing.recompile_material(made)
    library.save_loaded_asset(made)
    return made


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
# The drawn ink outlines, a post-process material. The code is from art-source/environment/town/README.md.
with open(os.path.join(SOURCE, "README.md"), encoding="utf-8") as notes:
    code = notes.read().split("```hlsl\n")[1].split("```")[0]

# Flat drawn clouds are painted onto the sky in the same pass. View is the direction the camera looks through the pixel.
LAST = "return lerp(col, float3(0.024, 0.016, 0.012), edge * 0.9);"
assert LAST in code
code = code.replace(LAST, """// Mira draws her own lines, so the ink leaves her alone wherever she is the thing in front.
if (Stencil.r > 0.5 && Mask.r < d + 5.0) return col;
float3 inked = lerp(col, float3(0.024, 0.016, 0.012), edge * 0.9);
float3 v = -normalize(View_);
if (d < 100000.0 || v.z < 0.02) return inked;
float2 p = v.xy / (v.z + 0.22) * float2(1.5, 2.4);
float f = 0.0, a = 0.5;
for (int o = 0; o < 4; o++) {
    float2 c = floor(p), t = frac(p);
    t = t * t * (3.0 - 2.0 * t);
    float4 h = frac(sin(float4(dot(c, float2(127.1, 311.7)), dot(c + float2(1, 0), float2(127.1, 311.7)),
                               dot(c + float2(0, 1), float2(127.1, 311.7)), dot(c + float2(1, 1), float2(127.1, 311.7)))) * 43758.5453);
    f += a * lerp(lerp(h.x, h.y, t.x), lerp(h.z, h.w, t.x), t.y);
    p = p * 2.03 + 17.1;
    a *= 0.5;
}
float horizon = smoothstep(0.03, 0.12, v.z);
float cloud = smoothstep(0.52, 0.53, f) * horizon;
float heart = smoothstep(0.60, 0.61, f) * horizon;
float3 sky = lerp(inked, float3(0.55, 0.62, 0.72), cloud);
return lerp(sky, float3(0.92, 0.88, 0.80), heart);""")
ink = tools.create_asset("M_InkOutline", ROOT, unreal.Material, unreal.MaterialFactoryNew()) \
    if not library.does_asset_exist(f"{ROOT}/M_InkOutline") else library.load_asset(f"{ROOT}/M_InkOutline")
editing.delete_all_material_expressions(ink)
ink.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
ink.set_editor_property("blendable_location", unreal.BlendableLocation.BL_SCENE_COLOR_BEFORE_BLOOM)
custom = editing.create_material_expression(ink, unreal.MaterialExpressionCustom, -300, 0)
inputs = []
for name in ("UV", "Width", "Colour", "Depth", "Normal", "View_", "Stencil", "Mask"):
    entry = unreal.CustomInput()
    entry.set_editor_property("input_name", name)
    inputs.append(entry)
custom.set_editor_property("inputs", inputs)
custom.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
custom.set_editor_property("code", code)
screen = editing.create_material_expression(ink, unreal.MaterialExpressionScreenPosition, -700, 0)
editing.connect_material_expressions(screen, "ViewportUV", custom, "UV")
width = editing.create_material_expression(ink, unreal.MaterialExpressionConstant, -700, 150)
width.r = 1.2
editing.connect_material_expressions(width, "", custom, "Width")
look = editing.create_material_expression(ink, unreal.MaterialExpressionCameraVectorWS, -700, 900)
editing.connect_material_expressions(look, "", custom, "View_")
# The code reads these by number; wiring the nodes in makes the engine bind them.
for row, (name, which) in enumerate((("Colour", unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0),
                                     ("Depth", unreal.SceneTextureId.PPI_SCENE_DEPTH),
                                     ("Normal", unreal.SceneTextureId.PPI_WORLD_NORMAL),
                                     ("Stencil", unreal.SceneTextureId.PPI_CUSTOM_STENCIL),
                                     ("Mask", unreal.SceneTextureId.PPI_CUSTOM_DEPTH))):
    node = editing.create_material_expression(ink, unreal.MaterialExpressionSceneTexture, -700, 300 + 200 * row + 600 * (row > 2))
    node.set_editor_property("scene_texture_id", which)
    editing.connect_material_expressions(node, "Color", custom, name)
editing.connect_material_property(custom, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
editing.recompile_material(ink)
library.save_loaded_asset(ink)
unreal.log("TOWN DONE")
