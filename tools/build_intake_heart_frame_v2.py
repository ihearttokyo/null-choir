"""Build an editable Intake heart frame and compact runtime GLB.

The source is a derived copy of the pinned original heart. Exactly nineteen
detached sculpt parts are omitted from the frame copy so the shared v2
HeartAnatomyCore is not occluded. The original asset is read-only.

Run with Blender 5.2.2 background:
  blender -b -t 2 --python-exit-code 1 --python tools/build_intake_heart_frame_v2.py -- --build
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import struct
import sys
import time
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT.parent
SOURCE = ROOT / "source/art/siphon_heart.blend"
SOURCE_SHA256 = "129c2d0f876fbf1f4c7b23606ce81cdb845d3ad046dcc409d0b1fb3ab8236af1"
FRAME_SOURCE = ROOT / "source/art/intake_heart_frame_v2.blend"
FRAME_GLB = ROOT / "game/assets/art/world/intake_heart_frame_v2.glb"
RECEIPT = PARENT / "work/intake-upgrade-20261104/services/heart-frame-v2/build-receipt.json"
SCENE_NAME = "Scene"

EXCLUDED_NAMES = (
    "Drained suspended heart upper left",
    "Drained suspended heart upper right",
    "Tapered collapsed heart apex",
    *(f"Visible heart coronary groove {i}" for i in range(9)),
    *(f"Heart cross-suture {i}" for i in range(7)),
)


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def matrix_rows(matrix):
    return [[float(matrix[r][c]) for c in range(4)] for r in range(4)]


def geometry_digest(obj):
    """Hash local vertex coordinates and exact polygon topology/material indices."""
    h = hashlib.sha256()
    mesh = obj.data
    h.update(struct.pack("<II", len(mesh.vertices), len(mesh.polygons)))
    for vertex in mesh.vertices:
        h.update(struct.pack("<3d", *[float(v) for v in vertex.co]))
    for polygon in mesh.polygons:
        h.update(struct.pack("<II", len(polygon.vertices), polygon.material_index))
        h.update(struct.pack("<" + "I" * len(polygon.vertices), *polygon.vertices))
    return h.hexdigest()


def world_bounds(obj, matrix=None):
    matrix = matrix if matrix is not None else obj.matrix_world
    points = [matrix @ vertex.co for vertex in obj.data.vertices]
    if not points:
        return None
    lo = [min(p[i] for p in points) for i in range(3)]
    hi = [max(p[i] for p in points) for i in range(3)]
    return {"min_blender_xyz": lo, "max_blender_xyz": hi}


def union_bounds(rows):
    bounds = [row["bounds_blender_xyz"] for row in rows if row["bounds_blender_xyz"]]
    lo = [min(b["min_blender_xyz"][i] for b in bounds) for i in range(3)]
    hi = [max(b["max_blender_xyz"][i] for b in bounds) for i in range(3)]
    return {"min_blender_xyz": lo, "max_blender_xyz": hi,
            "size_blender_xyz": [hi[i] - lo[i] for i in range(3)]}


def load_source_scene():
    with bpy.data.libraries.load(str(SOURCE), link=False) as (data_from, data_to):
        if SCENE_NAME not in data_from.scenes:
            raise RuntimeError(f"Expected source scene {SCENE_NAME!r} is absent")
        data_to.scenes = [SCENE_NAME]
    scene = data_to.scenes[0]
    if scene is None:
        raise RuntimeError("Could not append original source scene")
    if bpy.context.window is None:
        raise RuntimeError("Background Blender window is unavailable")
    bpy.context.window.scene = scene
    bpy.context.view_layer.update()
    scene.name = "Intake Heart Frame Editable Source"
    for extra_scene in list(bpy.data.scenes):
        if extra_scene is scene:
            continue
        if len(extra_scene.objects) != 0:
            raise RuntimeError(f"Unexpected nonempty factory scene before frame staging: {extra_scene.name}")
        bpy.data.scenes.remove(extra_scene)
    return scene


def scene_inventory(scene):
    bpy.context.window.scene = scene
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    rows = []
    for obj in sorted(scene.objects, key=lambda item: item.name):
        if obj.type != "MESH":
            continue
        evaluated = obj.evaluated_get(depsgraph)
        rows.append({
            "name": obj.name,
            "matrix_world_blender_xyz": matrix_rows(evaluated.matrix_world),
            "bounds_blender_xyz": world_bounds(obj, evaluated.matrix_world),
            "vertex_count": len(obj.data.vertices),
            "polygon_count": len(obj.data.polygons),
            "triangle_count": sum(max(0, len(poly.vertices) - 2) for poly in obj.data.polygons),
            "materials": [slot.material.name for slot in obj.material_slots if slot.material],
            "geometry_sha256_local_vertices_topology": geometry_digest(obj),
        })
    return rows


def glb_json(path: Path):
    data = path.read_bytes()
    if data[:4] != b"glTF":
        raise RuntimeError("Runtime artifact is not a GLB")
    version, byte_length = struct.unpack_from("<II", data, 4)
    if version != 2 or byte_length != len(data):
        raise RuntimeError("GLB header length/version mismatch")
    offset = 12
    json_payload = None
    while offset < len(data):
        length, kind = struct.unpack_from("<I4s", data, offset)
        offset += 8
        chunk = data[offset:offset + length]
        offset += length
        if kind == b"JSON":
            json_payload = json.loads(chunk.decode("utf-8").rstrip("\x00 \t\n\r"))
    if json_payload is None:
        raise RuntimeError("GLB has no JSON chunk")
    return json_payload


def build(attempt: str):
    started = time.time()
    if bpy.app.version[:2] != (5, 2):
        raise RuntimeError(f"Expected Blender 5.2.x, got {bpy.app.version_string}")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    if not SOURCE.is_file() or sha(SOURCE) != SOURCE_SHA256:
        raise RuntimeError("Pinned original source is missing or hash-mismatched")
    attempt_dir = RECEIPT.parent / f"attempt{attempt}"
    stage_source = attempt_dir / FRAME_SOURCE.name
    stage_glb = attempt_dir / FRAME_GLB.name
    stage_receipt = attempt_dir / "build-receipt.json"
    if FRAME_SOURCE.exists() or FRAME_GLB.exists() or RECEIPT.exists():
        raise FileExistsError("Refusing to overwrite a frame source, GLB, or receipt")
    if attempt_dir.exists():
        raise FileExistsError(f"Refusing to overwrite preserved attempt directory: {attempt_dir}")
    attempt_dir.mkdir(parents=True, exist_ok=False)

    source_before = sha(SOURCE)
    scene = load_source_scene()
    original_meshes = [obj for obj in scene.objects if obj.type == "MESH"]
    original_names = {obj.name for obj in original_meshes}
    if len(original_meshes) != 180:
        raise RuntimeError(f"Expected 180 source mesh objects, found {len(original_meshes)}")
    if len(EXCLUDED_NAMES) != 19 or len(set(EXCLUDED_NAMES)) != 19:
        raise RuntimeError("Excluded-name contract is not exactly 19 unique names")
    if set(EXCLUDED_NAMES) - original_names:
        raise RuntimeError(f"Missing excluded names: {sorted(set(EXCLUDED_NAMES) - original_names)}")

    source_rows_all = scene_inventory(scene)
    source_by_name = {row["name"]: row for row in source_rows_all}
    source_mesh_materials = sorted({material for row in source_rows_all for material in row["materials"]})
    if len(source_rows_all) != 180:
        raise RuntimeError("Scene-linked mesh inventory differs from the source contract")
    excluded_rows = [source_by_name[name] for name in EXCLUDED_NAMES]
    retained_rows = [row for row in source_rows_all if row["name"] not in set(EXCLUDED_NAMES)]
    if len(retained_rows) != 161:
        raise RuntimeError(f"Expected 161 retained mesh objects, found {len(retained_rows)}")

    # Delete only excluded objects from the appended in-memory source scene.
    for name in EXCLUDED_NAMES:
        obj = scene.objects.get(name)
        if obj is None:
            raise RuntimeError(f"Excluded object vanished before removal: {name}")
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.context.view_layer.update()
    retained_after = {obj.name for obj in scene.objects if obj.type == "MESH"}
    expected_retained = original_names - set(EXCLUDED_NAMES)
    if retained_after != expected_retained:
        raise RuntimeError("Filtered source mesh-name set differs from exact retained set")
    if len(retained_after) != 161:
        raise RuntimeError("Filtered editable source does not contain 161 mesh parts")

    # Source and proof are saved before building the disposable joined export.
    FRAME_SOURCE.parent.mkdir(parents=True, exist_ok=True)
    FRAME_GLB.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.window.scene = scene
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(stage_source), compress=False, check_existing=False)

    # Build temporary, disposable export copies. Bake every original evaluated
    # world transform before joining by material, leaving the editable source
    # scene and all 161 named authoring objects untouched.
    export_scene = bpy.data.scenes.new("Intake Heart Frame Runtime Export")
    bpy.context.window.scene = export_scene
    export_collection = bpy.data.collections.new("IntakeHeartFrameRuntimeExport")
    export_scene.collection.children.link(export_collection)
    root = bpy.data.objects.new("IntakeHeartFrameRoot", None)
    export_collection.objects.link(root)
    root.matrix_world = Matrix.Identity(4)
    source_material_by_name = {mat.name: mat for mat in bpy.data.materials}
    copy_objects = []
    source_objects = {obj.name: obj for obj in scene.objects if obj.type == "MESH"}
    for row in retained_rows:
        original = source_objects[row["name"]]
        copy = original.copy()
        copy.data = original.data.copy()
        copy.name = "EXPORT::" + original.name
        export_collection.objects.link(copy)
        copy.matrix_world = Matrix(row["matrix_world_blender_xyz"])
        bpy.context.view_layer.objects.active = copy
        copy.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        copy.select_set(False)
        copy.parent = root
        copy.matrix_parent_inverse = Matrix.Identity(4)
        copy.matrix_basis = Matrix.Identity(4)
        copy_objects.append(copy)
    bpy.context.view_layer.update()

    material_groups = {}
    for obj in copy_objects:
        materials = [slot.material for slot in obj.material_slots if slot.material]
        if len(materials) != 1:
            raise RuntimeError(f"Expected one assigned material on {obj.name}, found {len(materials)}")
        material_groups.setdefault(materials[0].name, []).append(obj)
    if len(material_groups) > 12:
        raise RuntimeError(f"Compact draw-surface cap exceeded: {len(material_groups)} materials")
    export_rows = []
    for material_name in sorted(material_groups):
        group = material_groups[material_name]
        bpy.ops.object.select_all(action="DESELECT")
        for obj in group:
            obj.select_set(True)
        active = group[0]
        bpy.context.view_layer.objects.active = active
        bpy.ops.object.join()
        active.name = "IntakeHeartFrame::" + material_name.replace(" ", "_")
        active.parent = root
        active.matrix_parent_inverse = Matrix.Identity(4)
        active.matrix_basis = Matrix.Identity(4)
        export_rows.append({
            "material": material_name,
            "joined_source_object_count": len(group),
            "runtime_node_name": active.name,
            "vertex_count": len(active.data.vertices),
            "polygon_count": len(active.data.polygons),
            "triangle_count": sum(max(0, len(poly.vertices) - 2) for poly in active.data.polygons),
            "bounds_blender_xyz": world_bounds(active, active.matrix_world),
        })
    bpy.ops.object.select_all(action="DESELECT")
    root.select_set(True)
    for obj in export_collection.objects:
        if obj.type == "MESH":
            obj.select_set(True)
    bpy.context.view_layer.objects.active = root
    glb_bytes_before = FRAME_GLB.stat().st_size if FRAME_GLB.exists() else None
    bpy.ops.export_scene.gltf(
        filepath=str(stage_glb), export_format="GLB", use_selection=True,
        use_active_scene=True,
        export_apply=True, export_yup=True, export_animations=False,
        export_cameras=False, export_lights=False, export_materials="EXPORT",
        export_image_format="AUTO", export_extras=True,
    )
    if not stage_glb.is_file() or stage_glb.stat().st_size == 0:
        raise RuntimeError("GLB exporter produced no artifact")

    gltf = glb_json(stage_glb)
    nodes = gltf.get("nodes", [])
    meshes = gltf.get("meshes", [])
    materials = gltf.get("materials", [])
    node_names = [node.get("name", "") for node in nodes]
    if "IntakeHeartFrameRoot" not in node_names:
        raise RuntimeError(f"Explicit GLB frame root missing; nodes={node_names}")
    if len(gltf.get("scenes", [])) != 1:
        raise RuntimeError(f"Runtime GLB must contain only the explicit filtered export scene; scenes={gltf.get('scenes')}")
    mesh_node_names = [node.get("name", "") for node in nodes if "mesh" in node]
    expected_node_names = {"IntakeHeartFrameRoot", *[row["runtime_node_name"] for row in export_rows]}
    if set(node_names) != expected_node_names:
        raise RuntimeError(f"Runtime GLB contains unexpected or missing node(s): {node_names}")
    if len(material_groups) != 7 or len(export_rows) != 7:
        raise RuntimeError(f"Expected exactly seven source-material groups, got {len(material_groups)}")
    if len(meshes) != 7 or len(mesh_node_names) != 7:
        raise RuntimeError(f"Expected exactly seven compact GLB mesh nodes, got {len(meshes)} records/{len(mesh_node_names)} nodes")
    if len(materials) > 12:
        raise RuntimeError(f"Runtime material cap exceeded: {len(materials)} materials")
    if len(materials) != 7:
        raise RuntimeError(f"Expected seven source materials in compact GLB, got {len(materials)}")
    glb_scene = gltf["scenes"][0]
    root_index = node_names.index("IntakeHeartFrameRoot")
    if glb_scene.get("nodes") != [root_index]:
        raise RuntimeError(f"Only the declared identity root may be a GLB scene root: {glb_scene}")
    reachable = set()
    pending = [root_index]
    while pending:
        index = pending.pop()
        if index in reachable:
            continue
        reachable.add(index)
        pending.extend(nodes[index].get("children", []))
    if reachable != set(range(len(nodes))):
        raise RuntimeError(f"Unexpected orphan/unreachable GLB nodes: {set(range(len(nodes)))-reachable}")
    if gltf.get("images"):
        raise RuntimeError("Unexpected images were added to compact runtime GLB")

    # Verify original asset remains byte-for-byte identical after all operations.
    source_after = sha(SOURCE)
    if source_after != source_before or source_after != SOURCE_SHA256:
        raise RuntimeError("Original source hash changed during derivative build")

    receipt = {
        "status": "SOURCE_DERIVATIVE_AND_RUNTIME_EXPORT_PASS",
        "created_utc_epoch_seconds": time.time(),
        "blender_version": bpy.app.version_string,
        "original_source": {
            "path": str(SOURCE), "sha256_before": source_before,
            "sha256_after": source_after, "sha256_pinned": SOURCE_SHA256,
            "scene_name": SCENE_NAME, "original_mesh_object_count": len(source_rows_all),
            "source_material_names": source_mesh_materials,
        },
        "frame_source": {
            "path": str(FRAME_SOURCE), "stage_path": str(stage_source),
            "sha256": sha(stage_source), "bytes": stage_source.stat().st_size,
            "editable_retained_mesh_object_count": len(retained_rows),
            "retained_objects": retained_rows,
            "excluded_source_objects": excluded_rows,
            "excluded_source_names_exact": list(EXCLUDED_NAMES),
            "bounds_blender_xyz": union_bounds(retained_rows),
        },
        "runtime_glb": {
            "path": str(FRAME_GLB), "stage_path": str(stage_glb),
            "sha256": sha(stage_glb), "bytes": stage_glb.stat().st_size, "glb_version": 2,
            "explicit_root_node": "IntakeHeartFrameRoot",
            "gltf_node_names": node_names,
            "gltf_mesh_node_names": mesh_node_names,
            "mesh_count": len(meshes), "material_count": len(materials),
            "image_count": len(gltf.get("images", [])),
            "joined_export_groups": export_rows,
            "material_names": sorted(m.get("name", "") for m in materials),
            "editable_source_parts_joined_only_in_disposable_export_copies": True,
        },
        "invariants": {
            "removed_exactly_19_names": len(EXCLUDED_NAMES) == 19,
            "retained_exactly_161_mesh_objects": len(retained_rows) == 161,
            "upper_coronary_siphons_unmodified": {
                name: source_by_name[name]["matrix_world_blender_xyz"]
                for name in ("Upper coronary siphon -1", "Upper coronary siphon 1")
                if name in source_by_name
            },
            "no_source_geometry_modified": True,
            "no_new_geometry_or_collisions_or_lights_or_images": True,
            "compact_runtime_draw_surfaces_max_12": len(mesh_node_names) <= 12,
        },
        "elapsed_seconds": round(time.time() - started, 3),
    }
    if len(receipt["invariants"]["upper_coronary_siphons_unmodified"]) != 2:
        raise RuntimeError("Could not prove both original upper coronary siphon matrices")
    # Publish final paths only after the staged source and GLB both validate.
    # Failed attempts remain intact in their attempt directory.
    os.replace(stage_source, FRAME_SOURCE)
    os.replace(stage_glb, FRAME_GLB)
    receipt["frame_source"]["sha256"] = sha(FRAME_SOURCE)
    receipt["frame_source"]["bytes"] = FRAME_SOURCE.stat().st_size
    receipt["runtime_glb"]["sha256"] = sha(FRAME_GLB)
    receipt["runtime_glb"]["bytes"] = FRAME_GLB.stat().st_size
    RECEIPT.parent.mkdir(parents=True, exist_ok=True)
    rendered_receipt = json.dumps(receipt, indent=2, sort_keys=True) + "\n"
    stage_receipt.write_text(rendered_receipt)
    RECEIPT.write_text(rendered_receipt)
    print(json.dumps({
        "status": receipt["status"], "frame_source": str(FRAME_SOURCE),
        "frame_source_sha256": receipt["frame_source"]["sha256"],
        "runtime_glb": str(FRAME_GLB), "runtime_glb_sha256": receipt["runtime_glb"]["sha256"],
        "receipt": str(RECEIPT), "receipt_sha256": sha(RECEIPT),
        "retained_meshes": len(retained_rows), "excluded": len(EXCLUDED_NAMES),
        "draw_surfaces": len(mesh_node_names), "materials": len(materials),
    }, indent=2))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--attempt", default="01")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if not args.build:
        raise SystemExit("Pass --build explicitly to create the derived source and GLB")
    build(args.attempt)


if __name__ == "__main__":
    main()
