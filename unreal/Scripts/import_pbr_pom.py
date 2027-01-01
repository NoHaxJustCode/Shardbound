"""Opt-in UE 5.9 editor-only PBR/POM material preview importer.

No existing material slots, meshes, maps, project settings or Content outside
/Game/Shardbound/ArtPreview/PBR are modified. Existing output assets are never
overwritten. See docs/technical/unreal-pbr-pom.md for invocation and limitations.
"""
from pathlib import Path
import os
import sys
import unreal

PROJECT = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
sys.path.insert(0, str(PROJECT / "Scripts"))
from pbr_pom_contract import DEFAULT_HEIGHT_RATIO, POM_HLSL, validate_sources

SOURCE = PROJECT.parent / "art-source" / "environment" / "pbr"
ROOT = "/Game/Shardbound/ArtPreview/PBR"
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
LIBRARY = unreal.EditorAssetLibrary
EDIT = unreal.MaterialEditingLibrary

SETTINGS = {
    "D": ("Albedo", unreal.TextureCompressionSettings.TC_DEFAULT, True, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR),
    "N": ("Normal", unreal.TextureCompressionSettings.TC_NORMALMAP, False, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL),
    "ORM": ("ORM", unreal.TextureCompressionSettings.TC_MASKS, False, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS),
    "H": ("Height", unreal.TextureCompressionSettings.TC_GRAYSCALE, False, unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE),
}


def checked(result, message):
    if not result:
        raise RuntimeError(message)
    return result


def save(asset):
    checked(LIBRARY.save_loaded_asset(asset), f"Save failed: {asset.get_path_name()}")


def png_import(surface, kind, path):
    folder = f"{ROOT}/{surface}/Textures"
    target = f"{folder}/{path.stem}"
    if LIBRARY.does_asset_exist(target):
        raise RuntimeError(f"Refusing to overwrite {target}")
    task = unreal.AssetImportTask()
    task.filename = str(path)
    task.destination_path = folder
    task.destination_name = path.stem
    task.automated = True
    task.replace_existing = False
    task.save = False
    TOOLS.import_asset_tasks([task])
    tex = checked(LIBRARY.load_asset(target), f"Import failed: {path}")
    if not isinstance(tex, unreal.Texture2D):
        raise RuntimeError(f"Expected Texture2D: {target}")
    _, compression, srgb, _ = SETTINGS[kind]
    tex.set_editor_property("compression_settings", compression)
    tex.set_editor_property("srgb", srgb)
    tex.set_editor_property("virtual_texture_streaming", False)
    tex.set_editor_property("address_x", unreal.TextureAddress.TA_WRAP)
    tex.set_editor_property("address_y", unreal.TextureAddress.TA_WRAP)
    if kind == "N":
        tex.set_editor_property("flip_green_channel", False)  # source is already DirectX -Y
    save(tex)
    return tex


def expr(material, cls, x, y, **properties):
    out = checked(EDIT.create_material_expression(material, cls, x, y), f"Cannot create {cls}")
    for key, value in properties.items():
        out.set_editor_property(key, value)
    return out


def wire(source, dest, pin, output=""):
    checked(EDIT.connect_material_expressions(source, output, dest, pin),
            f"Cannot wire {source.get_name()} ({output}) to {dest.get_name()} ({pin}); pins: {EDIT.get_material_expression_input_names(dest)}")


def property_wire(source, output, property):
    checked(EDIT.connect_material_property(source, output, property), f"Cannot wire {property}")


def scalar(material, name, value, x, y, min_value=None, max_value=None):
    prop = {"parameter_name": name, "default_value": value}
    if min_value is not None:
        prop.update(slider_min=min_value, slider_max=max_value)
    return expr(material, unreal.MaterialExpressionScalarParameter, x, y, **prop)


def make_material(surface, textures):
    path = f"{ROOT}/{surface}"
    material = checked(TOOLS.create_asset(f"M_{surface}_PBR", path, unreal.Material, unreal.MaterialFactoryNew()),
                       f"Cannot create PBR material for {surface}")
    material.set_editor_property("two_sided", False)
    material.set_editor_property("tangent_space_normal", True)
    # Opaque default-lit material, not an emissive/unlit substitute.
    uv = expr(material, unreal.MaterialExpressionTextureCoordinate, -1500, -280)
    scale = scalar(material, "UVTiling", 1.0, -1500, -100, 0.25, 4.0)
    tiled = expr(material, unreal.MaterialExpressionMultiply, -1240, -280)
    wire(uv, tiled, "A")
    wire(scale, tiled, "B")
    dx = expr(material, unreal.MaterialExpressionDDX, -1000, -450)
    dy = expr(material, unreal.MaterialExpressionDDY, -1000, -300)
    wire(tiled, dx, "")
    wire(tiled, dy, "")
    camera = expr(material, unreal.MaterialExpressionCameraVectorWS, -1500, 100)
    tangent = expr(material, unreal.MaterialExpressionTransform, -1240, 100,
                   transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD,
                   transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_TANGENT)
    wire(camera, tangent, "")
    depth = expr(material, unreal.MaterialExpressionPixelDepth, -1240, 280)
    height = scalar(material, "HeightRatio", DEFAULT_HEIGHT_RATIO, -1240, 430, 0.0, 0.06)
    # Clamp slider value in the HLSL (instance overrides need not obey editor slider).
    ht = expr(material, unreal.MaterialExpressionTextureObjectParameter, -1240, 600,
              parameter_name="Height", texture=textures["H"], sampler_type=SETTINGS["H"][3])
    pom = expr(material, unreal.MaterialExpressionCustom, -730, -50,
               code=POM_HLSL, description="Bounded angle-adaptive POM (white = top)",
               output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT2)
    inputs = (
        ("UV", tiled), ("ViewTS", tangent), ("PixelDepthCm", depth),
        ("HeightRatio", height), ("HeightTex", ht), ("BaseDX", dx), ("BaseDY", dy),
    )
    # Replace the unnamed default CustomInput rather than leaving an unconnected pin.
    definitions = []
    for name, _ in inputs:
        pin = unreal.CustomInput()
        pin.set_editor_property("input_name", name)
        definitions.append(pin)
    pom.set_editor_property("inputs", definitions)
    for name, source in inputs:
        wire(source, pom, name)

    quality = expr(material, unreal.MaterialExpressionQualitySwitch, -400, -90)
    # Low and medium compile the plain UV path (no ray march). High and Epic use POM.
    for pin, source in (("Default", tiled), ("Low", tiled), ("Medium", tiled), ("High", pom), ("Epic", pom)):
        wire(source, quality, pin)
    enable = expr(material, unreal.MaterialExpressionStaticSwitchParameter, -120, -130,
                  parameter_name="UsePOM", default_value=True)
    wire(quality, enable, "True")
    wire(tiled, enable, "False")

    maps = {}
    for index, kind in enumerate(("D", "N", "ORM")):
        param, _, _, sampler = SETTINGS[kind]
        node = expr(material, unreal.MaterialExpressionTextureSampleParameter2D, 200, -150 + index * 320,
                    parameter_name=param, texture=textures[kind], sampler_type=sampler,
                    mip_value_mode=unreal.TextureMipValueMode.TMVM_DERIVATIVE)
        wire(enable, node, "Coordinates")
        wire(dx, node, "DDX(UVs)")
        wire(dy, node, "DDY(UVs)")
        maps[kind] = node
    property_wire(maps["D"], "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    property_wire(maps["N"], "RGB", unreal.MaterialProperty.MP_NORMAL)
    property_wire(maps["ORM"], "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    property_wire(maps["ORM"], "G", unreal.MaterialProperty.MP_ROUGHNESS)
    property_wire(maps["ORM"], "B", unreal.MaterialProperty.MP_METALLIC)
    errors = EDIT.recompile_material(material)
    if errors:
        raise RuntimeError(f"Material compilation errors ({surface}): {errors}")
    save(material)
    return material


def instance(surface, parent, enabled):
    path = f"{ROOT}/{surface}"
    label = "POM" if enabled else "Flat"
    asset = checked(TOOLS.create_asset(f"MI_{surface}_{label}", path, unreal.MaterialInstanceConstant,
                                      unreal.MaterialInstanceConstantFactoryNew()),
                    f"Cannot create {label} material instance")
    EDIT.set_material_instance_parent(asset, parent)
    checked(EDIT.set_material_instance_static_switch_parameter_value(asset, "UsePOM", enabled),
            f"Cannot set UsePOM={enabled}")
    if EDIT.get_material_instance_static_switch_parameter_value(asset, "UsePOM") != enabled:
        raise RuntimeError(f"UsePOM did not survive update: {asset.get_path_name()}")
    save(asset)


def main():
    surface = os.environ.get("SHARDBOUND_PBR_SURFACE", "Cobble")
    files = validate_sources(SOURCE, surface)
    unreal.log(f"PBR SOURCE PREFLIGHT PASSED: {surface}; declared provenance, map SHA-256, PNG headers/framing. Pixel decode and rendering not yet verified.")
    if LIBRARY.does_directory_exist(f"{ROOT}/{surface}"):
        # Preserve even incomplete previous runs; manually inspect or use an isolated checkout.
        raise RuntimeError(f"Preview folder already exists; refusing to overwrite: {ROOT}/{surface}")
    textures = {kind: png_import(surface, kind, path) for kind, path in files.items()}
    material = make_material(surface, textures)
    for enabled in (True, False):
        instance(surface, material, enabled)
    unreal.log(f"PBR/POM PREVIEW DONE: {ROOT}/{surface}; compare MI_{surface}_POM to MI_{surface}_Flat on a 2m UV-tiled mesh.")


if __name__ == "__main__":
    main()
