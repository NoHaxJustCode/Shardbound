"""Original tileable village cobble material, authored in Blender Python.

Run with Blender --background --factory-startup --python this_file.py -- ...
The numerical surface-field functions are importable without bpy for unit tests.
Texture generation is deterministic and needs only Blender's bundled NumPy.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import struct
import sys
import zlib

import numpy as np

SEED = 2917
TILE_METRES = 2.0
RELIEF_METRES = 0.035
CELLS = 6  # even: staggered rows align across the wrap
NAMES = ("Cobble_D.png", "Cobble_N.png", "Cobble_ORM.png", "Cobble_H.png")
# Perceptual, sRGB palette. Broad hues evoke warm, hand-painted village stone.
# Shading and AO are deliberately absent from base colour.
PALETTE = np.array([
    [0.56, 0.53, 0.47], [0.63, 0.60, 0.53], [0.46, 0.49, 0.49],
    [0.65, 0.57, 0.47], [0.54, 0.56, 0.56], [0.72, 0.66, 0.55],
    [0.58, 0.57, 0.53], [0.47, 0.46, 0.42],
], dtype=np.float32)


def smooth(lo, hi, value):
    t = np.clip((value - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def periodic_noise(u, v, table):
    """Bicubic-style smooth interpolation on a periodic discrete lattice."""
    k = table.shape[0]
    x, y = u * k, v * k
    ix, iy = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32)
    fx, fy = x - ix, y - iy
    fx, fy = fx * fx * (3.0 - 2.0 * fx), fy * fy * (3.0 - 2.0 * fy)
    a = table[iy % k, ix % k]
    b = table[iy % k, (ix + 1) % k]
    c = table[(iy + 1) % k, ix % k]
    d = table[(iy + 1) % k, (ix + 1) % k]
    return ((a + (b - a) * fx) * (1 - fy) + (c + (d - c) * fx) * fy).astype(np.float32)


def make_parameters(seed):
    random = np.random.default_rng(seed)
    # Independent grids per feature; periodic indexing prevents tile seams.
    noise = {k: random.random((k, k), dtype=np.float32)
             for k in (7, 11, 17, 29, 43, 79, 137, 257)}
    return {
        'noise': noise,
        'jitter': random.uniform(-0.27, 0.27, (CELLS, CELLS, 2)).astype(np.float32),
        'hue': random.integers(0, len(PALETTE), (CELLS, CELLS)),
        'raise': random.uniform(-0.10, 0.11, (CELLS, CELLS)).astype(np.float32),
        'tint': random.uniform(-0.035, 0.035, (CELLS, CELLS)).astype(np.float32),
    }


def stone_cells(u, v, jitter):
    """Periodic jittered, staggered Voronoi; return closest cell and true edge distance.

    The closest competing centre is not always the closest bisector. Evaluate
    every local candidate's perpendicular bisector after finding the nearest.
    Distances are expressed in tile UV units, not pixels.
    """
    x, y = u * CELLS, v * CELLS
    ix, iy = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32)
    shape = np.broadcast_shapes(x.shape, y.shape)
    best = np.full(shape, np.inf, np.float32)
    best_x = np.zeros(shape, np.float32)
    best_y = np.zeros(shape, np.float32)
    best_i = np.zeros(shape, np.int32)
    best_j = np.zeros(shape, np.int32)

    def candidate(dx, dy):
        i, j = ix + dx, iy + dy
        pair = jitter[j % CELLS, i % CELLS]
        # The stagger offset repeats because CELLS is even.
        sx = (i + 0.5 + 0.5 * (j % 2) + pair[..., 0] - x).astype(np.float32)
        sy = (j + 0.5 + pair[..., 1] - y).astype(np.float32)
        return i, j, sx, sy, sx * sx + sy * sy

    # Two-cell halo rigorously covers the chosen bounded stagger/jitter.
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            i, j, sx, sy, distance = candidate(dx, dy)
            nearer = distance < best
            best = np.where(nearer, distance, best)
            best_x = np.where(nearer, sx, best_x)
            best_y = np.where(nearer, sy, best_y)
            best_i = np.where(nearer, i % CELLS, best_i)
            best_j = np.where(nearer, j % CELLS, best_j)

    edge = np.full(shape, np.inf, np.float32)
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            _, _, sx, sy, distance = candidate(dx, dy)
            separation = np.hypot(sx - best_x, sy - best_y)
            bisector = np.full(shape, np.inf, np.float32)
            np.divide(distance - best, 2 * separation, out=bisector, where=separation > 1e-6)
            np.minimum(edge, bisector, out=edge)
    return best_i, best_j, np.maximum(edge / CELLS, 0)


def surface_fields(u, v, parameters):
    """Sample continuous periodic PBR fields, with height in normalized 0..1."""
    tables = parameters['noise']
    # Warped stone edges and coherent mid-sized chips create irregular hand-set
    # cobbles rather than a perfectly straight computer-generated grid.
    n7, n11 = periodic_noise(u, v, tables[7]), periodic_noise(u, v, tables[11])
    n17, n29 = periodic_noise(u, v, tables[17]), periodic_noise(u, v, tables[29])
    n43, n79 = periodic_noise(u, v, tables[43]), periodic_noise(u, v, tables[79])
    n137, n257 = periodic_noise(u, v, tables[137]), periodic_noise(u, v, tables[257])
    warped_u = u + 0.019 * (n11 - 0.5) + 0.009 * (n43 - 0.5)
    warped_v = v + 0.017 * (n17 - 0.5) + 0.008 * (n29 - 0.5)
    i, j, edge = stone_cells(warped_u, warped_v, parameters['jitter'])

    # Approximately 1 cm mortar setback per side and ~3 cm soft shoulders.
    # More pronounced pitting is sparse, while fine grain stays restrained.
    chipped = smooth(0.67, 0.94, n79) * 0.004
    edge = edge - chipped
    coverage = smooth(0.004, 0.009, edge)
    shoulder = smooth(0.004, 0.025, edge)
    crown = smooth(0.023, 0.065, edge)
    broad = 0.58 * n17 + 0.29 * n43 + 0.13 * n79
    pits = smooth(0.67, 0.95, n137) * smooth(0.48, 0.83, n79)
    stone_top = (0.67 + parameters['raise'][j, i] + 0.075 * crown
                 + 0.125 * (broad - 0.5) + 0.017 * (n137 - 0.5)
                 + 0.008 * (n257 - 0.5) - 0.052 * pits)
    mortar = 0.055 + 0.055 * n79 + 0.018 * n257
    height = np.clip(mortar * (1 - shoulder) + stone_top * shoulder, 0, 1).astype(np.float32)

    # Base colour is an unlit reflectance approximation. Distinct stone
    # pigmentation, mineral speckles, clay mortar and occasional moss; never
    # encode highlights, view shadows or the AO channel into albedo.
    palette = PALETTE[parameters['hue'][j, i]]
    colour_delta = (parameters['tint'][j, i] + 0.087 * (broad - 0.5)
                    + 0.034 * (n137 - 0.5) + 0.012 * (n257 - 0.5))
    stone = palette + colour_delta[..., None]
    dirt = np.array([0.39, 0.34, 0.27], np.float32) + (0.09 * (n43 - 0.5))[..., None]
    colour = dirt * (1 - coverage[..., None]) + stone * coverage[..., None]
    moss = smooth(0.64, 0.94, 0.64 * n7 + 0.36 * n29) * (1 - smooth(0.010, 0.036, edge))
    moss *= 0.52
    moss_colour = np.array([0.37, 0.43, 0.23], np.float32)
    colour = np.clip(colour * (1 - moss[..., None]) + moss_colour * moss[..., None], 0, 1)

    # AO encodes local recesses only, not fixed directional lighting. Rough
    # diffuse mortar, slightly smoother stone tops, varied mineral wear.
    ao = np.clip(0.42 + 0.56 * shoulder - 0.07 * pits, 0, 1)
    stone_roughness = np.clip(0.69 + 0.15 * (n29 - 0.5) + 0.09 * pits, 0.53, 0.84)
    roughness = np.clip(0.91 * (1 - coverage) + stone_roughness * coverage + moss * 0.03, 0, 1)
    return colour, height, ao, roughness


def tangent_normal(height):
    """DirectX (image row / tangent Y-down positive); wrap derivatives at edges."""
    step_metres = TILE_METRES / height.shape[0]
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * (RELIEF_METRES / (2 * step_metres))
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * (RELIEF_METRES / (2 * step_metres))
    # A height increase toward +X/+Y creates a slope facing -X/-Y.
    magnitude = np.sqrt(dx * dx + dy * dy + 1)
    vector = np.stack((-dx / magnitude, -dy / magnitude, 1 / magnitude), axis=-1)
    return to_u8(vector * 0.5 + 0.5)


def to_u8(value):
    return np.rint(np.clip(value, 0, 1) * 255).astype(np.uint8)


def make_maps(size, seed=SEED):
    if size < 64 or size & (size - 1):
        raise ValueError("size must be a power of two >=64")
    parameters = make_parameters(seed)
    axis = (np.arange(size, dtype=np.float32) + 0.5) / size
    colour = np.empty((size, size, 3), np.uint8)
    orm = np.zeros_like(colour)
    height = np.empty((size, size), np.float32)
    # Limit peak memory even at full 4K.
    for row in range(0, size, 96):
        end = min(row + 96, size)
        d, h, ao, rough = surface_fields(axis[None, :], axis[row:end, None], parameters)
        colour[row:end] = to_u8(d)
        height[row:end] = h
        orm[row:end, :, 0] = to_u8(ao)
        orm[row:end, :, 1] = to_u8(rough)
        # B=0: dielectric, not metal.
    normal = tangent_normal(height)
    return colour, normal, orm, np.rint(height * 65535).astype(np.uint16)


def png_bytes(image, srgb=False):
    """Write precise, lossless channel values without Blender display transforms.

    This intentionally writes RGB8 or grayscale16 with PNG row order top-down.
    Only base colour gets the sRGB colour-space tag; the data maps are raw.
    """
    if image.dtype == np.uint8 and image.ndim == 3 and image.shape[2] == 3:
        bit, colour_type = 8, 2
        raw = image
    elif image.dtype == np.uint16 and image.ndim == 2 and not srgb:
        bit, colour_type = 16, 0
        raw = image.astype('>u2')
    else:
        raise ValueError("Expected RGB8 or linear grayscale16")
    h, w = image.shape[:2]

    def chunk(name, payload):
        return (struct.pack('!I', len(payload)) + name + payload
                + struct.pack('!I', zlib.crc32(name + payload) & 0xffffffff))

    # Use no scanline filter, preserving exact values; zlib compresses losslessly.
    scanlines = b''.join(b'\x00' + row.tobytes() for row in raw)
    marker = chunk(b'sRGB', b'\x00') if srgb else b''
    return (b'\x89PNG\r\n\x1a\n'
            + chunk(b'IHDR', struct.pack('!IIBBBBB', w, h, bit, colour_type, 0, 0, 0))
            + marker + chunk(b'IDAT', zlib.compress(scanlines, 6))
            + chunk(b'IEND', b''))


def build_preview(bpy, directory, output, height):
    """Optional original Blender look-dev scene: flat normal swatch + true relief swatch.

    Blender uses a Y-up tangent normal; invert DirectX G here only. The
    relief mesh intentionally omits the normal map to avoid counting height twice.
    This is material look-dev, not a claim of Unreal POM visual verification.
    """
    from mathutils import Vector

    for ob in list(bpy.context.scene.objects):
        bpy.data.objects.remove(ob, do_unlink=True)

    def material(name, use_normal):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        bsdf = nodes.get('Principled BSDF')
        bsdf.inputs['Metallic'].default_value = 0.0
        def texture(filename, data):
            node = nodes.new('ShaderNodeTexImage')
            node.image = bpy.data.images.load(str(directory / filename), check_existing=True)
            node.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'
            node.extension = 'REPEAT'
            return node
        diffuse = texture(NAMES[0], False)
        links.new(diffuse.outputs['Color'], bsdf.inputs['Base Color'])
        packed = texture(NAMES[2], True)
        channels = nodes.new('ShaderNodeSeparateColor')
        links.new(packed.outputs['Color'], channels.inputs[0])
        links.new(channels.outputs['Green'], bsdf.inputs['Roughness'])
        links.new(channels.outputs['Blue'], bsdf.inputs['Metallic'])
        if use_normal:
            norm = texture(NAMES[1], True)
            sep = nodes.new('ShaderNodeSeparateColor')
            links.new(norm.outputs['Color'], sep.inputs[0])
            inv = nodes.new('ShaderNodeMath')
            inv.operation = 'SUBTRACT'
            inv.inputs[0].default_value = 1.0
            links.new(sep.outputs['Green'], inv.inputs[1])
            combined = nodes.new('ShaderNodeCombineColor')
            links.new(sep.outputs['Red'], combined.inputs['Red'])
            links.new(inv.outputs[0], combined.inputs['Green'])
            links.new(sep.outputs['Blue'], combined.inputs['Blue'])
            nor = nodes.new('ShaderNodeNormalMap')
            links.new(combined.outputs[0], nor.inputs['Color'])
            links.new(nor.outputs[0], bsdf.inputs['Normal'])
        return mat

    flat, relief = material("Cobble Flat DX Normal (Blender G flipped)", True), material("Cobble Actual Relief", False)
    bpy.ops.mesh.primitive_plane_add(size=TILE_METRES, location=(-1.07, 0, 0))
    ob = bpy.context.object
    ob.name = 'Flat normal-only swatch'
    ob.data.materials.append(flat)
    # Dense physically displaced comparison plane. UV seams are sampled
    # periodically and the UE normal/parallax setup should approximate this.
    n = 256
    coords = np.arange(n + 1, dtype=np.float64) / n
    x, y = np.meshgrid(coords, coords)
    size = height.shape[0]
    # Texture PNG row zero corresponds to V=1 in Blender.
    xx = np.floor(x * size).astype(int) % size
    yy = np.floor((1 - y) * size).astype(int) % size
    z = height[yy, xx].astype(np.float32) * (RELIEF_METRES / 65535)
    vertices = list(zip((TILE_METRES * (x - 0.5) + 1.07).ravel(),
                        (TILE_METRES * (y - 0.5)).ravel(), z.ravel()))
    faces = [(j * (n + 1) + i, j * (n + 1) + i + 1,
              (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i)
             for j in range(n) for i in range(n)]
    mesh = bpy.data.meshes.new('Displaced cobble preview')
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new('Physical relief swatch', mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(relief)
    layer = mesh.uv_layers.new()
    for poly in mesh.polygons:
        poly.use_smooth = True
        for index in poly.loop_indices:
            v = mesh.loops[index].vertex_index
            layer.data[index].uv = (float(x.ravel()[v]), float(y.ravel()[v]))

    scene = bpy.context.scene
    bpy.ops.object.camera_add(location=(3.0, -4.4, 2.1))
    camera = bpy.context.object
    camera.rotation_euler = (Vector((0, 0, 0)) - camera.location).to_track_quat('-Z', 'Y').to_euler()
    camera.data.lens = 45
    scene.camera = camera
    bpy.ops.object.light_add(type='AREA', location=(-3, -1, 3))
    light = bpy.context.object
    light.rotation_euler = (Vector((0, 0, 0)) - light.location).to_track_quat('-Z', 'Y').to_euler()
    light.data.energy, light.data.shape, light.data.size = 1100, 'DISK', 2.0
    scene.world.color = (0.27, 0.31, 0.40)
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
    scene.render.resolution_x, scene.render.resolution_y = 2560, 1440
    scene.render.resolution_percentage = 100
    scene.display_settings.display_device = 'sRGB'
    scene.view_settings.view_transform = 'AgX'
    # Pack image resources for a self-contained local look-dev scene.
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(output))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--size', type=int, choices=(256, 512, 1024, 2048, 4096), default=2048)
    parser.add_argument('--seed', type=int, default=SEED)
    parser.add_argument('--overwrite', action='store_true')
    parser.add_argument('--preview-blend', type=Path)
    args = parser.parse_args(argv)
    # Authored art is produced only by the Blender runner; pure numerical tests
    # may import the functions above without creating any art assets.
    import bpy
    out = args.out.resolve()
    manifest_path = out / 'Cobble.meta.json'
    outputs = [out / name for name in NAMES] + [manifest_path]
    if args.preview_blend:
        preview = args.preview_blend.resolve()
        if preview.suffix.lower() != '.blend' or preview in outputs:
            parser.error("--preview-blend must be a separate .blend filepath")
        outputs.append(preview)
    if not args.overwrite:
        for output in outputs:
            if output.exists():
                parser.error(f"refusing to overwrite {output}; use an isolated directory or explicitly --overwrite")
    out.mkdir(parents=True, exist_ok=True)
    maps = make_maps(args.size, args.seed)
    hashes = {}
    for index, (name, image) in enumerate(zip(NAMES, maps)):
        payload = png_bytes(image, srgb=index == 0)
        with (out / name).open('wb' if args.overwrite else 'xb') as stream:
            stream.write(payload)
        hashes[name] = sha256(payload).hexdigest()
    data = {'format_version': 1, 'generator': 'make_cobble.py', 'blender': bpy.app.version_string,
            'seed': args.seed, 'resolution': args.size, 'tile_metres': TILE_METRES,
            'height_range_metres': RELIEF_METRES, 'normal': 'DirectX green down',
            'height': 'linear uint16; white high', 'ORM': 'linear R AO / G roughness / B metallic=0',
            'provenance': 'Original procedural surface authored for Shardbound; no external assets.',
            'sha256': hashes}
    with manifest_path.open('w' if args.overwrite else 'x', encoding='utf-8') as stream:
        json.dump(data, stream, indent=2, sort_keys=True)
        stream.write('\n')
    if args.preview_blend:
        preview.parent.mkdir(parents=True, exist_ok=True)
        build_preview(bpy, out, preview, maps[3])
    print(json.dumps(data, sort_keys=True))


if __name__ == '__main__':
    main(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
