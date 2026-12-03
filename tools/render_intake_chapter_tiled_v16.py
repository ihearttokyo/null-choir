"""Render V16 Intake art as native camera-sampled bordered tiles.

Versioned recipe derived from the frozen V8 tiler: only the explicit scene pin
and two additional generated flat surface texture pins differ. Surface textures
are 1254px, NOT native8K textures. No reference-scene projection is admitted.

This preserves native8192x4608 image geometry. Each output pixel is copied
exactly once from the core of a scene-linear native-resolution EXR tile; there
is no resize, raster card, resampling, seam blend or source-scene save.
"""
from __future__ import annotations

import argparse
from array import array
import hashlib
import json
import math
import struct
import sys
import time
from pathlib import Path

import bpy


WIDTH = 8192
HEIGHT = 4608
SAMPLES = 16
THREADS = 2
GRID_X = 4
GRID_Y = 4
OVERSCAN_PIXELS = 128
RENDER_SCENE_SHA256 = "a808d3f5c7d96615752500eb891af469f35bb72d01d0b260ce8e00c2a227ae9b"
TEXTURE_PINS = {
    "NC V12 myocardium albedo": ((1254, 1254), "2d4126412fd5ce742567571ea9c0d0c0e05930fce752ef46906866d34e7279cb"),
    "NC V12 membrane albedo": ((1254, 1254), "fc912523c0f2991a1a3ae111b02ee4c9184811263f2a7e0ba19cfa1886bcd23b"),
    "Foundry skin incised tissue": (
        (64, 64),
        "64b7b99d73660c81e6153710ce70eb001be072efa3e4061aca4a861a7f0224b3",
    ),
    "Skin bell image-derived 512 atlas": (
        (512, 512),
        "6ddbfaf63f61210cb22a670424b8b09ac1a8016225dcc956da279688aeac2c44",
    ),
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def pixel_boundary_fraction(pixel: int, dimension: int) -> float:
    """Return the nominal normalized float for an integer pixel boundary.

    Blender derives border pixel extents from normalized floats. Some rational
    fractions (notably 2176/4608) multiply back just below their integer due to
    the RNA float32 round-trip. ``configure_border`` applies the setting and
    nudges the stored float32 value until its actual integer bbox is exact.
    """
    if not 0 <= pixel <= dimension:
        raise ValueError(f"Pixel border {pixel} outside [0,{dimension}]")
    return pixel / dimension


def _next_float32(value: float, toward_positive: bool) -> float:
    """Advance one IEEE-754 binary32 ULP (all border fractions are nonnegative)."""
    bits = struct.unpack("=I", struct.pack("=f", value))[0]
    bits += 1 if toward_positive else -1
    return struct.unpack("=f", struct.pack("=I", bits))[0]


def set_exact_border(scene, property_name: str, pixel: int, dimension: int) -> float:
    """Set an RNA border and compensate its float32 rounding without relaxing."""
    setattr(scene.render, property_name, pixel_boundary_fraction(pixel, dimension))
    for _ in range(32):
        stored = float(getattr(scene.render, property_name))
        mapped = int(stored * dimension)
        if mapped == pixel:
            return stored
        if mapped > pixel and stored == 0.0:
            break
        setattr(scene.render, property_name, _next_float32(stored, mapped < pixel))
    raise RuntimeError(
        f"Cannot represent exact border {property_name}={pixel}/{dimension}; "
        f"stored={getattr(scene.render, property_name)!r}"
    )


def actual_border_pixels(scene, width: int, height: int) -> tuple[int, int, int, int]:
    """Return Blender's integer crop bbox (x0,y0,x1,y1) from border floats."""
    return (
        int(scene.render.border_min_x * width),
        int(scene.render.border_min_y * height),
        int(scene.render.border_max_x * width),
        int(scene.render.border_max_y * height),
    )


def tile_layout(width: int, height: int, grid_x: int, grid_y: int,
                overscan: int) -> list[dict]:
    """Create integer core and clipped raw rectangles over one exact image."""
    if width <= 0 or height <= 0 or grid_x <= 0 or grid_y <= 0 or overscan < 0:
        raise ValueError("Invalid tile layout dimensions/grid/overscan")
    if width % grid_x or height % grid_y:
        raise ValueError("Tile grid must divide the full resolution exactly")
    core_width, core_height = width // grid_x, height // grid_y
    rows = []
    for row in range(grid_y):
        for column in range(grid_x):
            core_x0, core_y0 = column * core_width, row * core_height
            core_x1, core_y1 = core_x0 + core_width, core_y0 + core_height
            raw_x0, raw_y0 = max(0, core_x0 - overscan), max(0, core_y0 - overscan)
            raw_x1, raw_y1 = min(width, core_x1 + overscan), min(height, core_y1 + overscan)
            rows.append({
                "index": row * grid_x + column,
                "row_from_bottom": row,
                "column_from_left": column,
                "core_bbox_xyxy": [core_x0, core_y0, core_x1, core_y1],
                "raw_bbox_xyxy": [raw_x0, raw_y0, raw_x1, raw_y1],
                "core_size": [core_width, core_height],
                "raw_size": [raw_x1 - raw_x0, raw_y1 - raw_y0],
                "overscan_requested_pixels": overscan,
                "overscan_clipped_edges": {
                    "left": core_x0 - raw_x0,
                    "bottom": core_y0 - raw_y0,
                    "right": raw_x1 - core_x1,
                    "top": raw_y1 - core_y1,
                },
            })
    validate_tile_coverage(rows, width, height)
    return rows


def validate_tile_coverage(tiles: list[dict], width: int, height: int) -> dict:
    """Prove core rectangles cover the output once, with no overlaps/gaps."""
    total_area = 0
    for tile in tiles:
        x0, y0, x1, y1 = tile["core_bbox_xyxy"]
        if not (0 <= x0 < x1 <= width and 0 <= y0 < y1 <= height):
            raise RuntimeError(f"Core tile outside output bounds: {tile}")
        total_area += (x1 - x0) * (y1 - y0)
    for i, first in enumerate(tiles):
        ax0, ay0, ax1, ay1 = first["core_bbox_xyxy"]
        for second in tiles[i + 1:]:
            bx0, by0, bx1, by1 = second["core_bbox_xyxy"]
            if max(ax0, bx0) < min(ax1, bx1) and max(ay0, by0) < min(ay1, by1):
                raise RuntimeError(f"Core tiles overlap: {first['index']} and {second['index']}")
    if total_area != width * height:
        raise RuntimeError(f"Core area {total_area} does not equal full image area {width * height}")
    return {
        "full_size": [width, height],
        "tile_count": len(tiles),
        "core_pixel_area_sum": total_area,
        "full_pixel_area": width * height,
        "intersections": 0,
        "every_final_pixel_copied_exactly_once": True,
    }


def configure_border(scene, width: int, height: int,
                     bbox: tuple[int, int, int, int]) -> dict:
    x0, y0, x1, y1 = bbox
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.use_border = True
    scene.render.use_crop_to_border = True
    scene.render.border_min_x = set_exact_border(scene, "border_min_x", x0, width)
    scene.render.border_min_y = set_exact_border(scene, "border_min_y", y0, height)
    scene.render.border_max_x = set_exact_border(scene, "border_max_x", x1, width)
    scene.render.border_max_y = set_exact_border(scene, "border_max_y", y1, height)
    actual = actual_border_pixels(scene, width, height)
    if actual != bbox:
        raise RuntimeError(f"Border float mapping is not exact: requested={bbox}, actual={actual}")
    return {
        "requested_pixel_bbox_xyxy": list(bbox),
        "actual_pixel_bbox_xyxy_from_scene_floats": list(actual),
        "normalized_border_xyxy": [
            scene.render.border_min_x, scene.render.border_min_y,
            scene.render.border_max_x, scene.render.border_max_y,
        ],
    }


def validate_source_scene(scene, scene_path: Path, expected_sha: str) -> list[dict]:
    if not bpy.app.background or bpy.app.version[:3] != (5, 2, 2):
        raise RuntimeError("Blender 5.2.2 background is required")
    if scene_path.is_symlink() or sha256(scene_path) != expected_sha:
        raise RuntimeError("Frozen editable scene is symlinked or digest-mismatched")
    if bpy.data.libraries:
        raise RuntimeError("External linked libraries found in editable master")
    if not scene.camera or scene.camera.type != "CAMERA":
        raise RuntimeError("Editable master has no authored camera")
    if scene.render.use_compositing or scene.compositing_node_group is not None:
        raise RuntimeError("Effective compositor is enabled; refuse altered-output path")
    if not any(obj.type == "MESH" and not obj.hide_render for obj in scene.objects):
        raise RuntimeError("Editable master has no renderable mesh geometry")
    images = []
    for image in bpy.data.images:
        if image.type in ("RENDER_RESULT", "COMPOSITING"):
            continue
        pin = TEXTURE_PINS.get(image.name)
        if (pin is None or not image.packed_file or image.type != "IMAGE"
                or image.source != "FILE" or tuple(image.size) != pin[0]
                or hashlib.sha256(bytes(image.packed_file.data)).hexdigest() != pin[1]):
            raise RuntimeError(f"Unpinned or unpacked image dependency: {image.name}")
        images.append({
            "name": image.name,
            "size": list(image.size),
            "packed_sha256": pin[1],
            "packed_file_bytes": int(image.packed_file.size),
        })
    if {row["name"] for row in images} != set(TEXTURE_PINS):
        raise RuntimeError(f"Packed source texture set differs from four pinned surface textures: {images}")
    return images


def _image_pixels_float(image) -> tuple[array, str]:
    if not image.is_float:
        raise RuntimeError(f"Tile did not load as floating-point EXR: {image.name}")
    if image.channels != 4:
        raise RuntimeError(f"Tile EXR must contain RGBA channels, got {image.channels}: {image.name}")
    if array("f").itemsize != 4:
        raise RuntimeError("Host float array is not 32-bit; refusing non-bitwise tile copy")
    pixels = array("f", [0.0]) * (int(image.size[0]) * int(image.size[1]) * 4)
    image.pixels.foreach_get(pixels)
    return pixels, image.colorspace_settings.name


def render_tile(scene, width: int, height: int, tile: dict,
                raw_path: Path) -> tuple[array, dict]:
    raw_bbox = tuple(tile["raw_bbox_xyxy"])
    border = configure_border(scene, width, height, raw_bbox)
    scene.render.filepath = str(raw_path.resolve())
    bpy.ops.render.render(write_still=True)
    render_result = bpy.data.images.get("Render Result")
    expected_size = tuple(tile["raw_size"])
    render_result_size = list(render_result.size) if render_result else None
    if not raw_path.is_file() or raw_path.stat().st_size <= 0:
        raise RuntimeError(f"Missing/empty native tile EXR: {raw_path}")
    raw_sha256 = sha256(raw_path)
    loaded = bpy.data.images.load(str(raw_path.resolve()), check_existing=False)
    try:
        if tuple(loaded.size) != expected_size:
            raise RuntimeError(
                f"Decoded EXR dimensions differ: {raw_path.name} has {list(loaded.size)}, "
                f"expected {list(expected_size)} from bbox {list(raw_bbox)}"
            )
        pixels, colorspace = _image_pixels_float(loaded)
    finally:
        bpy.data.images.remove(loaded, do_unlink=True)
    record = {
        "tile_index": tile["index"],
        "core_bbox_pixel_xyxy": tile["core_bbox_xyxy"],
        "raw_bbox_pixel_xyxy": list(raw_bbox),
        "requested_raw_size": tile["raw_size"],
        "actual_border": border,
        # In Blender 5.2.2 background write_still may leave the Render Result
        # datablock at (0,0); the saved EXR's decoded dimensions are the
        # authoritative crop artifact and are checked immediately below.
        "render_result_size_diagnostic": render_result_size,
        "decoded_exr_size": list(expected_size),
        "decoded_exr_channels": 4,
        "decoded_exr_float32": True,
        "decoded_exr_colorspace": colorspace,
        "file": raw_path.name,
        "bytes": raw_path.stat().st_size,
        "sha256": raw_sha256,
        "no_resample_or_blend": True,
    }
    return pixels, record


def stitch_tiles(scene, output_dir: Path, width: int, height: int,
                 grid_x: int, grid_y: int, overscan: int,
                 samples: int) -> tuple[object, list[dict], dict]:
    tiles = tile_layout(width, height, grid_x, grid_y, overscan)
    coverage = validate_tile_coverage(tiles, width, height)
    tile_dir = output_dir / "raw-native-exr-tiles"
    tile_dir.mkdir(parents=True, exist_ok=False)
    stitched = array("f", [0.0]) * (width * height * 4)
    tile_records = []
    tile_colorspaces = set()
    total_copied = 0
    for tile in tiles:
        raw_path = tile_dir / f"tile-{tile['index']:02d}-native-exr.exr"
        tile_pixels, record = render_tile(scene, width, height, tile, raw_path)
        tile_colorspaces.add(record["decoded_exr_colorspace"])
        tile_width, tile_height = tile["raw_size"]
        raw_x0, raw_y0, _, _ = tile["raw_bbox_xyxy"]
        core_x0, core_y0, core_x1, core_y1 = tile["core_bbox_xyxy"]
        local_x0, local_y0 = core_x0 - raw_x0, core_y0 - raw_y0
        core_width, core_height = core_x1 - core_x0, core_y1 - core_y0
        for row in range(core_height):
            src_start = ((local_y0 + row) * tile_width + local_x0) * 4
            src_end = src_start + core_width * 4
            dst_start = ((core_y0 + row) * width + core_x0) * 4
            dst_end = dst_start + core_width * 4
            if dst_end > len(stitched) or src_end > len(tile_pixels):
                raise RuntimeError(f"Tile copy exceeds pixel buffer: tile={tile['index']} row={row}")
            stitched[dst_start:dst_end] = tile_pixels[src_start:src_end]
        copied = core_width * core_height
        total_copied += copied
        record["copied_core_pixel_count"] = copied
        record["copied_pixel_rows"] = core_height
        tile_records.append(record)
        del tile_pixels
    if len(tile_colorspaces) != 1:
        raise RuntimeError(f"Tile EXR colorspaces differ across regions: {sorted(tile_colorspaces)}")
    if total_copied != width * height:
        raise RuntimeError(f"Copied {total_copied} core pixels, expected {width * height}")
    image = bpy.data.images.new(
        f"NC tiled native stitched linear {width}x{height}",
        width=width, height=height, alpha=True, float_buffer=True,
    )
    image.colorspace_settings.name = next(iter(tile_colorspaces))
    image.pixels.foreach_set(stitched)
    # The Blender Image now owns the one full-size float buffer. Drop the
    # temporary Python array before encoding either full-size deliverable.
    del stitched
    return image, tile_records, coverage


def write_final_images(scene, image, output_dir: Path,
                       width: int, height: int) -> list[dict]:
    png = output_dir / f"intake-native-{width}x{height}.png"
    exr = output_dir / f"intake-linear-{width}x{height}.exr"
    if png.exists() or exr.exists():
        raise FileExistsError("Refusing to overwrite stitched native outputs")
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.use_border = False
    scene.render.use_crop_to_border = False

    scene.render.image_settings.file_format = "OPEN_EXR"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "16"
    scene.render.image_settings.exr_codec = "ZIP"
    image.save_render(filepath=str(exr.resolve()), scene=scene)

    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "16"
    scene.render.image_settings.compression = 15
    image.save_render(filepath=str(png.resolve()), scene=scene)
    outputs = []
    for path in (png, exr):
        if not path.is_file() or path.stat().st_size <= 0:
            raise RuntimeError(f"Stitched output missing or empty: {path}")
        outputs.append({"file": path.name, "bytes": path.stat().st_size, "sha256": sha256(path)})
    if tuple(image.size) != (width, height):
        raise RuntimeError(f"Stitched in-memory image resized: {tuple(image.size)}")
    return outputs


def build_stitched_output(scene, output_dir: Path, width: int, height: int,
                          grid_x: int, grid_y: int, overscan: int,
                          samples: int, denoising: bool = True) -> tuple[dict, object]:
    if output_dir.exists() or output_dir.is_symlink():
        raise FileExistsError(f"Output must be absent: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=False)
    scene.cycles.samples = samples
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = denoising
    scene.render.threads_mode = "FIXED"
    scene.render.threads = THREADS
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "OPEN_EXR"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "32"
    scene.render.image_settings.exr_codec = "ZIP"
    started = time.monotonic()
    image, tile_records, coverage = stitch_tiles(
        scene, output_dir, width, height, grid_x, grid_y, overscan, samples,
    )
    stitched_images = write_final_images(scene, image, output_dir, width, height)
    receipt = {
        "schema": "null-choir-intake-native-tiled-render-v1",
        "status": "NATIVE_TILES_RENDERED_AND_STITCHED",
        "render_size": [width, height],
        "resolution_percentage": 100,
        "render_engine": scene.render.engine,
        "device": "CPU",
        "threads": THREADS,
        "samples": samples,
        "denoising": denoising,
        "grid": [grid_x, grid_y],
        "core_tile_size": [width // grid_x, height // grid_y],
        "interior_edge_overscan_native_pixels": overscan,
        "tile_count": len(tile_records),
        "tile_records": tile_records,
        "core_coverage_proof": coverage,
        "packed_surface_textures": [],
        "stitched_images": stitched_images,
        "no_resize_or_resample": True,
        "each_final_pixel_copied_exactly_once": True,
        "elapsed_seconds": round(time.monotonic() - started, 3),
        "scope": "Native camera geometry render; source/editable master unchanged.",
    }
    receipt_path = output_dir / "tiled-render-receipt.json"
    with receipt_path.open("x", encoding="utf-8") as stream:
        json.dump(receipt, stream, indent=2)
        stream.write("\n")
    return receipt, image


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", required=True, type=Path)
    parser.add_argument("--scene-sha256", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--samples", type=int, default=SAMPLES, choices=(16,))
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if not bpy.app.background or bpy.app.version[:3] != (5, 2, 2):
        raise RuntimeError("Blender 5.2.2 background is required")
    scene_path = args.scene.expanduser().resolve()
    if (args.scene.is_symlink() or args.scene_sha256 != RENDER_SCENE_SHA256
            or sha256(scene_path) != args.scene_sha256):
        raise RuntimeError("Frozen editable source symlink/digest mismatch")
    bpy.ops.wm.open_mainfile(filepath=str(scene_path), use_scripts=False)
    scene = bpy.context.scene
    packed_surface_textures = validate_source_scene(scene, scene_path, args.scene_sha256)
    original_render_settings = {
        "view_transform": scene.view_settings.view_transform,
        "look": scene.view_settings.look,
        "exposure": float(scene.view_settings.exposure),
        "gamma": float(scene.view_settings.gamma),
        "camera_name": scene.camera.name,
    }
    scene.render.engine = "CYCLES"
    scene.render.resolution_x, scene.render.resolution_y = WIDTH, HEIGHT
    scene.render.resolution_percentage = 100
    scene.render.use_border = False
    scene.render.use_crop_to_border = False
    before = sha256(scene_path)
    receipt, stitched_image = build_stitched_output(
        scene, args.output.expanduser().resolve(), WIDTH, HEIGHT,
        GRID_X, GRID_Y, OVERSCAN_PIXELS, SAMPLES,
    )
    if sha256(scene_path) != RENDER_SCENE_SHA256 or before != RENDER_SCENE_SHA256:
        raise RuntimeError("Frozen editable source digest changed during tiled render")
    receipt.update({
        "scene_file": scene_path.name,
        "scene_sha256": RENDER_SCENE_SHA256,
        "render_recipe_sha256": sha256(Path(__file__).resolve()),
        "blender": bpy.app.version_string,
        "original_render_settings": original_render_settings,
        "packed_surface_textures": packed_surface_textures,
        "source_scene_saved_or_modified": False,
    })
    receipt_path = args.output.expanduser().resolve() / "tiled-render-receipt.json"
    # Complete receipt is atomically replaced only within the new attempt dir.
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    bpy.data.images.remove(stitched_image, do_unlink=True)
    print("PASS native8192x4608 camera-sampled tile render; stitched without resampling")


if __name__ == "__main__":
    main()
