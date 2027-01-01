"""Create a new, isolated Unreal editor-only comparison map for authored cobbles.

Run only after import_pbr_pom.py on an isolated editor checkout. Never modifies
existing maps/meshes/materials; does not start gameplay or change project settings.
Open the new level in the editor and pilot cameras by label; do not press Play
(project's normal game mode builds the world).
"""
from dataclasses import dataclass

ROOT = "/Game/Shardbound/ArtPreview/PBR"
MAP = ROOT + "/Comparison/PBR_Cobble_Compare"
SURFACE_ROOT = ROOT + "/Cobble"
PLANE = "/Engine/BasicShapes/Plane.Plane"


@dataclass(frozen=True)
class Sample:
    name: str
    material: str
    location: tuple[float, float, float]
    scale: tuple[float, float, float] = (2.0, 2.0, 1.0)


# Identical geometry and UV density; compare the two surfaces under the same
# global lights. 100 cm Engine plane, scaled 2x = one 2 m square authored tile.
SAMPLES = (
    Sample("A_Normal_Only", SURFACE_ROOT + "/MI_Cobble_Flat", (0, -115, 0)),
    Sample("B_Parallax", SURFACE_ROOT + "/MI_Cobble_POM", (0, 115, 0)),
)
# Four edge-touching identical 2 m planes let the reviewer inspect both wrap
# axes, using the same asset, material, UV density, orientation, and height.
# This is deliberately separate from the A/B swatches.
REPEAT_SAMPLES = tuple(
    Sample(f"Repeat_{i}_{j}", SURFACE_ROOT + "/MI_Cobble_POM",
           (700 + 200 * i, 700 + 200 * j, 0))
    for i in range(2) for j in range(2)
)
REPEAT_CAMERAS = (
    ("Repeat_Oblique", (400, 800, 280), (0, -35, 0)),
    ("Repeat_Top", (800, 800, 600), (0, -90, 0)),
)
# UE rotation uses roll, pitch, yaw. Cameras look north (+X) at both swatches.
# Orthographic is avoided: perspective is essential to POM.
CAMERAS = (
    ("Compare_HeadOn", (-310, 0, 310), (0, -45, 0)),
    ("Compare_Grazing", (-520, 0, 100), (0, -10.9, 0)),
    ("Compare_Close_Normal", (-170, -115, 105), (0, -31.7, 0)),
    ("Compare_Close_POM", (-170, 115, 105), (0, -31.7, 0)),
)


def create():
    import unreal

    lib = unreal.EditorAssetLibrary
    if lib.does_asset_exist(MAP):
        raise RuntimeError(f"Refusing to replace existing comparison map: {MAP}")
    plane = lib.load_asset(PLANE)
    if not isinstance(plane, unreal.StaticMesh):
        raise RuntimeError("Built-in comparison plane is missing")
    surfaces = {}
    for sample in SAMPLES + REPEAT_SAMPLES:
        mat = lib.load_asset(sample.material)
        if not isinstance(mat, unreal.MaterialInterface):
            raise RuntimeError(f"Missing material: {sample.material}; import PBR assets first.")
        surfaces[sample.name] = mat

    level = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not level.new_level(MAP, False):
        raise RuntimeError(f"Could not create {MAP}")

    def spawn(cls, label, xyz, rpy=(0, 0, 0)):
        actor = actors.spawn_actor_from_class(cls, unreal.Vector(*xyz), unreal.Rotator(roll=rpy[0], pitch=rpy[1], yaw=rpy[2]))
        if not actor:
            raise RuntimeError(f"Actor spawn failed: {label}")
        actor.set_actor_label(label)
        return actor

    for sample in SAMPLES + REPEAT_SAMPLES:
        obj = spawn(unreal.StaticMeshActor, sample.name, sample.location)
        comp = obj.get_component_by_class(unreal.StaticMeshComponent)
        if not comp:
            raise RuntimeError(f"Missing static mesh component for {sample.name}")
        comp.set_static_mesh(plane)
        comp.set_material(0, surfaces[sample.name])
        obj.set_actor_scale3d(unreal.Vector(*sample.scale))
        if comp.get_material(0) != surfaces[sample.name]:
            raise RuntimeError(f"Material assignment failed: {sample.name}")

    # Global directional lighting gives identical incidence/intensity; first
    # key light shows grazing relief, second fills dark faces. Neither is a
    # claim about production lighting.
    for label, rotation, intensity in (
        ("Key_Grazing", (0, -32, -20), 40000.0),
        ("Fill", (0, -65, 160), 6000.0),
    ):
        light = spawn(unreal.DirectionalLight, label, (0, 0, 300), rotation)
        comp = light.get_component_by_class(unreal.DirectionalLightComponent)
        comp.set_editor_property("intensity", intensity)
        comp.set_mobility(unreal.ComponentMobility.MOVABLE)

    for name, xyz, rot in CAMERAS + REPEAT_CAMERAS:
        camera = spawn(unreal.CameraActor, name, xyz, rot)
        comp = camera.get_component_by_class(unreal.CameraComponent)
        comp.set_editor_property("field_of_view", 75.0)

    actors.set_selected_level_actors([])
    if not level.save_current_level():
        raise RuntimeError("Comparison map save failed; inspect isolated checkout")
    unreal.log("PBR_COMPARISON CREATED " + MAP)
    unreal.log("Open map in editor; lock exposure; pilot Compare_HeadOn / Compare_Grazing. "
               "For exact A/B, pilot Compare_Close_Normal and switch material on A_Normal_Only. "
               "Inspect Repeat_Oblique / Repeat_Top for seams. Do not press Play.")


if __name__ == "__main__":
    create()
