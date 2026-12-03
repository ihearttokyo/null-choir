"""Build source-bound Intake bell/heart service accessories (Blender 5.2.2).

This is a bounded geometry/export recipe, not a renderer or game integration.
It writes one new self-contained .blend and two GLBs only after --build. Never
overwrites a source or an existing output. Blender execution is background-only
and must be admitted by the task owner before use:

  blender --background --disable-autoexec --threads 4 --python-exit-code 1 \
    --python tools/build_intake_services.py -- --build

Source coordinates are Blender XYZ, Z up. Blender -Y is the front; the GLB
export uses the same Y-up convention already recorded by build_art.py and
build_skin_bell_v2.py. Runtime child pivots remain separate from mesh geometry.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector


ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "source" / "art"
WORLD = ROOT / "game" / "assets" / "art" / "world"
EVIDENCE = ROOT.parent / "work" / "intake-upgrade-20261104" / "services"
CONTRACT = EVIDENCE / "part-contract-v1.json"
ATTEMPT = EVIDENCE / "attempt03"
BLEND = ART / "intake_services_v1.blend"
BELL_GLB = WORLD / "intake_bell_service.glb"
HEART_GLB = WORLD / "intake_heart_service.glb"
RECEIPT = ATTEMPT / "build-receipt.json"
START = ATTEMPT / "build-start.json"
FAILURE = ATTEMPT / "build-failure.json"

GLTF_TO_GODOT = Matrix((
    (1.0, 0.0, 0.0, 0.0),
    (0.0, 0.0, 1.0, 0.0),
    (0.0, -1.0, 0.0, 0.0),
    (0.0, 0.0, 0.0, 1.0),
))

MATERIAL_COLORS = {
    "iron": "#28353A",
    "brass": "#9A7147",
    "ivory": "#D1BA8F",
    "active": "#D98946",
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def matrix_rows(matrix: Matrix) -> list[list[float]]:
    return [[round(float(matrix[row][column]), 9) for column in range(4)] for row in range(4)]


def godot_matrix(matrix: Matrix) -> Matrix:
    return GLTF_TO_GODOT @ matrix @ GLTF_TO_GODOT.inverted()


def add_box(vertices: list[tuple[float, float, float]], faces: list[tuple[int, ...]],
            center: tuple[float, float, float], size: tuple[float, float, float]) -> None:
    base = len(vertices)
    cx, cy, cz = center
    hx, hy, hz = (component * 0.5 for component in size)
    vertices.extend([
        (cx - hx, cy - hy, cz - hz), (cx + hx, cy - hy, cz - hz),
        (cx + hx, cy + hy, cz - hz), (cx - hx, cy + hy, cz - hz),
        (cx - hx, cy - hy, cz + hz), (cx + hx, cy - hy, cz + hz),
        (cx + hx, cy + hy, cz + hz), (cx - hx, cy + hy, cz + hz),
    ])
    faces.extend([
        (base + 0, base + 3, base + 2, base + 1),
        (base + 4, base + 5, base + 6, base + 7),
        (base + 0, base + 1, base + 5, base + 4),
        (base + 1, base + 2, base + 6, base + 5),
        (base + 2, base + 3, base + 7, base + 6),
        (base + 3, base + 0, base + 4, base + 7),
    ])


def add_tube(vertices: list[tuple[float, float, float]], faces: list[tuple[int, ...]],
             points: list[tuple[float, float, float]], radii: list[float], segments: int = 8) -> None:
    if len(points) < 2 or len(points) != len(radii) or min(radii) <= 0.0:
        raise ValueError("A swept tube needs at least two points and positive radii")
    offset = len(vertices)
    vectors = [Vector(point) for point in points]
    for index, point in enumerate(vectors):
        tangent = (vectors[min(index + 1, len(vectors) - 1)] - vectors[max(index - 1, 0)]).normalized()
        reference = Vector((0.0, 1.0, 0.0)) if abs(tangent.y) < 0.9 else Vector((1.0, 0.0, 0.0))
        axis_u = tangent.cross(reference).normalized()
        axis_v = tangent.cross(axis_u).normalized()
        for segment in range(segments):
            angle = math.tau * segment / segments
            vertex = point + radii[index] * (axis_u * math.cos(angle) + axis_v * math.sin(angle))
            vertices.append((float(vertex.x), float(vertex.y), float(vertex.z)))
    for row in range(len(points) - 1):
        for segment in range(segments):
            a = offset + row * segments + segment
            b = offset + row * segments + (segment + 1) % segments
            faces.append((a, b, b + segments, a + segments))
    faces.append(tuple(reversed([offset + segment for segment in range(segments)])))
    end = offset + (len(points) - 1) * segments
    faces.append(tuple(end + segment for segment in range(segments)))


def add_torus_front(vertices: list[tuple[float, float, float]], faces: list[tuple[int, ...]],
                    radius: float, tube_radius: float, center_y: float = 0.0,
                    major_segments: int = 24, minor_segments: int = 6) -> None:
    """Torus in Blender's XZ front plane, facing -Y."""
    offset = len(vertices)
    for major in range(major_segments):
        theta = math.tau * major / major_segments
        for minor in range(minor_segments):
            phi = math.tau * minor / minor_segments
            radial = radius + tube_radius * math.cos(phi)
            vertices.append((radial * math.cos(theta), center_y + tube_radius * math.sin(phi),
                             radial * math.sin(theta)))
    for major in range(major_segments):
        nxt = (major + 1) % major_segments
        for minor in range(minor_segments):
            minor_next = (minor + 1) % minor_segments
            a = offset + major * minor_segments + minor
            b = offset + nxt * minor_segments + minor
            c = offset + nxt * minor_segments + minor_next
            d = offset + major * minor_segments + minor_next
            faces.append((a, d, c, b))


def mesh_object(collection, name: str, vertices, faces, material, *, parent=None,
                location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
                part_id: str | None = None, bevel: float = 0.0):
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.validate(clean_customdata=True)
    mesh.update(calc_edges=True)
    if material is not None:
        mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
        obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.location = Vector(location)
    obj.rotation_euler = Euler(rotation, "XYZ")
    if part_id:
        obj["nc_part_id"] = part_id
    obj["nc_asset_source"] = "tools/build_intake_services.py"
    if bevel > 0.0:
        modifier = obj.modifiers.new("Source-editable machined edge", "BEVEL")
        modifier.width = bevel
        modifier.segments = 1
        modifier.profile = 0.5
    return obj


def empty_object(collection, name: str, *, parent=None, location=(0.0, 0.0, 0.0),
                 rotation=(0.0, 0.0, 0.0), part_id: str | None = None):
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.12
    collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
        obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.location = Vector(location)
    obj.rotation_euler = Euler(rotation, "XYZ")
    if part_id:
        obj["nc_part_id"] = part_id
    obj["nc_asset_source"] = "tools/build_intake_services.py"
    return obj


def box_geometry(parts: list[tuple[tuple[float, float, float], tuple[float, float, float]]]):
    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    for center, size in parts:
        add_box(vertices, faces, center, size)
    return vertices, faces


def tube_geometry(paths: list[tuple[list[tuple[float, float, float]], list[float], int]]):
    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    for points, radii, segments in paths:
        add_tube(vertices, faces, points, radii, segments)
    return vertices, faces


def make_root(collection, name: str, part_id: str, location, rotation):
    root = empty_object(collection, name, location=location, rotation=rotation, part_id=part_id)
    root["nc_root_frame"] = "hero-local; child locations remain source-relative"
    return root


def build_bell_service(collection, materials):
    root = make_root(collection, "BellServiceRoot", "NC_BELL_SERVICE_ROOT",
                     (2.099619, -2.099619, 0.89), (0.0, 0.0, math.radians(45.0)))

    # The broad bolted foot sits on the existing floor (source root Y=.89); the
    # chest, forked yoke, and plaque have a real load path rather than a loose prop.
    housing_parts = [
        ((0.0, 0.0, -0.80), (0.90, 0.50, 0.18)),
        ((0.0, 0.0, -0.47), (0.70, 0.40, 0.50)),
        ((0.0, 0.0, -0.10), (0.72, 0.42, 0.28)),
        ((0.0, 0.015, 0.27), (0.56, 0.36, 0.46)),
        ((-0.34, 0.0, 0.13), (0.16, 0.44, 0.32)),
        ((0.34, 0.0, 0.13), (0.16, 0.44, 0.32)),
        ((-0.34, -0.015, -0.70), (0.18, 0.42, 0.15)),
        ((0.34, -0.015, -0.70), (0.18, 0.42, 0.15)),
        ((0.0, -0.236, -0.05), (0.40, 0.045, 0.16)),
    ]
    vertices, faces = box_geometry(housing_parts)
    mesh_object(collection, "ServiceHousing", vertices, faces, materials["iron"],
                parent=root, part_id="NC_BELL_SERVICE_HOUSING", bevel=0.025)

    link_paths = []
    for side in (-1.0, 1.0):
        link_paths.append(([
            (side * 0.35, -0.035, 0.34),
            (side * 0.37, 0.04, 0.75),
            (side * 0.30, 0.23, 1.38),
            (side * 0.20, 0.45, 1.93),
            (side * 0.17, 0.54, 2.22),
        ], [0.085, 0.075, 0.065, 0.055, 0.055], 8))
    link_paths.extend([
        ([( -0.35, -0.035, 0.65), (-0.37, 0.04, 0.76), (0.37, 0.04, 0.76), (0.35, -0.035, 0.65)],
         [0.045, 0.05, 0.05, 0.045], 8),
        ([(-0.30, 0.23, 1.38), (0.0, 0.29, 1.51), (0.30, 0.23, 1.38)], [0.055, 0.06, 0.055], 8),
        ([(-0.20, 0.45, 1.93), (0.0, 0.49, 2.05), (0.20, 0.45, 1.93)], [0.045, 0.05, 0.045], 8),
    ])
    vertices, faces = tube_geometry(link_paths)
    mesh_object(collection, "LoadLink", vertices, faces, materials["brass"],
                parent=root, part_id="NC_BELL_SERVICE_LOAD_LINK")

    # Fixed, oversized index plate: a deep face, raised outer ring, and five
    # spaced relief marks. The pointer alone moves; no baked labels or text.
    plaque = empty_object(collection, "IndexedPlaque", parent=root,
                          location=(0.0, -0.22, 0.18), part_id="NC_BELL_INDEXED_PLAQUE")
    plaque["nc_role"] = "fixed indexed pressure plaque"
    plate_v, plate_f = box_geometry([((0.0, 0.0, 0.0), (0.78, 0.035, 0.66))])
    mesh_object(collection, "PlaqueFace", plate_v, plate_f, materials["iron"], parent=plaque,
                location=(0.0, -0.015, 0.0), bevel=0.035)
    ring_v: list[tuple[float, float, float]] = []
    ring_f: list[tuple[int, ...]] = []
    add_torus_front(ring_v, ring_f, radius=0.265, tube_radius=0.028, center_y=-0.048)
    mesh_object(collection, "PlaqueIndexRing", ring_v, ring_f, materials["brass"], parent=plaque,
                location=(0.0, 0.0, 0.025))
    tick_parts = []
    for tick_angle in (-70, -35, 0, 35, 70):
        angle = math.radians(tick_angle)
        x = math.sin(angle) * 0.205
        z = math.cos(angle) * 0.205
        tick_parts.append(((x, -0.055, z), (0.035, 0.025, 0.070)))
    tick_v, tick_f = box_geometry(tick_parts)
    mesh_object(collection, "PlaqueIndexMarks", tick_v, tick_f, materials["ivory"], parent=plaque,
                bevel=0.006)

    baffle = empty_object(collection, "Baffle", parent=root, location=(0.0, 0.54, 2.22),
                          part_id="NC_BELL_MOVABLE_BAFFLE")
    baffle["nc_motion_axis_godot"] = "local +Y"
    baffle["nc_discrete_pose_degrees"] = json.dumps({"coupled_or_redirect": 0.0, "damped_or_open": 34.0}, sort_keys=True)
    baffle["nc_rest_pose"] = "identity; pivot at the hinge; children are mesh-local"

    # A shallow, concave-backed acoustic blade sits beneath the bell lip. Its
    # small .48 m vertical extent leaves the entire moving part above Y=2.2 m.
    blade_v: list[tuple[float, float, float]] = []
    blade_f: list[tuple[int, ...]] = []
    xs = [-0.46, -0.23, 0.0, 0.23, 0.46]
    zs = [-0.24, -0.12, 0.12, 0.24]
    front_y = [-0.055, -0.018, 0.035, -0.018, -0.055]
    back_offset = 0.065
    for layer in range(2):
        for row, z in enumerate(zs):
            for column, x in enumerate(xs):
                y = front_y[column] + (back_offset if layer else 0.0)
                blade_v.append((x, y, z))
    grid_size = len(xs) * len(zs)
    for layer in range(2):
        base = layer * grid_size
        for row in range(len(zs) - 1):
            for column in range(len(xs) - 1):
                a = base + row * len(xs) + column
                quad = (a, a + 1, a + 1 + len(xs), a + len(xs))
                blade_f.append(tuple(reversed(quad)) if layer == 0 else quad)
    # Close the four perimeter edges; no visual hole at the broad reflector rim.
    for column in range(len(xs) - 1):
        a = column
        blade_f.append((a, a + 1, grid_size + a + 1, grid_size + a))
        a = (len(zs) - 1) * len(xs) + column
        blade_f.append((a + 1, a, grid_size + a, grid_size + a + 1))
    for row in range(len(zs) - 1):
        a = row * len(xs)
        blade_f.append((a, a + len(xs), grid_size + a + len(xs), grid_size + a))
        a = row * len(xs) + len(xs) - 1
        blade_f.append((a + len(xs), a, grid_size + a, grid_size + a + len(xs)))
    mesh_object(collection, "BaffleReflector", blade_v, blade_f, materials["brass"], parent=baffle)
    rim_paths = [
        ([(x, front_y[index], -0.24) for index, x in enumerate(xs)], [0.035] * len(xs), 8),
        ([(x, front_y[index], 0.24) for index, x in enumerate(xs)], [0.035] * len(xs), 8),
        ([(-0.46, front_y[0], -0.24), (-0.46, front_y[0], 0.24)], [0.035, 0.035], 8),
        ([(0.46, front_y[-1], -0.24), (0.46, front_y[-1], 0.24)], [0.035, 0.035], 8),
        ([(-0.36, 0.08, 0.0), (0.0, 0.11, 0.0), (0.36, 0.08, 0.0)], [0.025, 0.03, 0.025], 8),
    ]
    rim_v, rim_f = tube_geometry(rim_paths)
    mesh_object(collection, "BaffleFrame", rim_v, rim_f, materials["iron"], parent=baffle)
    lumen_v, lumen_f = box_geometry([
        ((0.0, -0.02, 0.0), (0.095, 0.026, 0.17)),
        ((-0.075, -0.012, 0.0), (0.028, 0.045, 0.23)),
        ((0.075, -0.012, 0.0), (0.028, 0.045, 0.23)),
    ])
    mesh_object(collection, "BaffleLumen", lumen_v, lumen_f, materials["active"], parent=baffle,
                location=(0.0, -0.10, 0.0), bevel=0.008)

    pointer = empty_object(collection, "Pointer", parent=root, location=(0.0, -0.28, 0.18),
                           part_id="NC_BELL_PRESSURE_POINTER")
    pointer["nc_motion_axis_godot"] = "local +Z plaque normal"
    pointer["nc_discrete_pose_degrees"] = json.dumps({"coupled_or_redirect": 0.0, "damped_or_open": 45.0}, sort_keys=True)
    needle_v, needle_f = box_geometry([
        ((0.0, 0.0, 0.095), (0.036, 0.026, 0.20)),
        ((0.0, 0.0, 0.195), (0.095, 0.027, 0.09)),
    ])
    mesh_object(collection, "PointerNeedle", needle_v, needle_f, materials["ivory"], parent=pointer,
                location=(0.0, -0.02, 0.0), bevel=0.008)
    hub_v: list[tuple[float, float, float]] = []
    hub_f: list[tuple[int, ...]] = []
    add_torus_front(hub_v, hub_f, radius=0.045, tube_radius=0.018, center_y=-0.01,
                    major_segments=16, minor_segments=5)
    mesh_object(collection, "PointerAxle", hub_v, hub_f, materials["brass"], parent=pointer,
                location=(0.0, -0.015, 0.0))

    return root


def heart_branch_points(side: float):
    points = [
        (0.0, -1.70, 0.88),
        (side * 0.45, -1.62, 0.80),
        (side * 0.95, -1.40, 0.67),
        (side * 1.40, -1.00, 0.54),
        (side * 1.75, -0.45, 0.39),
        (side * 2.10, 0.0, 0.30),
    ]
    return points


def build_heart_service(collection, materials):
    root = make_root(collection, "HeartServiceRoot", "NC_HEART_SERVICE_ROOT",
                     (0.0, 0.0, 0.0), (0.0, 0.0, 0.0))

    manifold_parts = [
        ((0.0, 0.0, 0.0), (0.76, 0.30, 0.48)),
        ((0.0, -0.02, 0.23), (0.50, 0.38, 0.18)),
        ((-0.36, 0.08, -0.03), (0.18, 0.42, 0.28)),
        ((0.36, 0.08, -0.03), (0.18, 0.42, 0.28)),
    ]
    manifold_v, manifold_f = box_geometry(manifold_parts)
    mesh_object(collection, "HeartReturnManifold", manifold_v, manifold_f, materials["iron"],
                parent=root, location=(0.0, -1.62, 0.92), part_id="NC_HEART_RETURN_MANIFOLD", bevel=0.025)
    socket_paths = [
        ([(0.0, -1.72, 0.93), (-0.46, -1.70, 0.84)], [0.12, 0.11], 10),
        ([(0.0, -1.72, 0.93), (0.46, -1.70, 0.84)], [0.12, 0.11], 10),
    ]
    socket_v, socket_f = tube_geometry(socket_paths)
    mesh_object(collection, "ManifoldBranchSockets", socket_v, socket_f, materials["brass"], parent=root)

    for side, name, part_id, marker_name, marker_id, pipe_name, marker_mesh_name in [
        (-1.0, "ReturnBranchRecirculate", "NC_HEART_BRANCH_RECIRCULATE", "ReturnRecirculate",
         "NC_HEART_FLOW_MARKER_RECIRCULATE", "ReturnPipeRecirculate", "RecirculateFlowMarker"),
        (1.0, "ReturnBranchShunted", "NC_HEART_BRANCH_SHUNTED", "ReturnShunted",
         "NC_HEART_FLOW_MARKER_SHUNTED", "ReturnPipeShunted", "ShuntedFlowMarker"),
    ]:
        branch = empty_object(collection, name, parent=root, part_id=part_id)
        branch["nc_role"] = "fixed visible return pipe; never hidden for the other mode"
        points = heart_branch_points(side)
        radii = [0.095, 0.088, 0.082, 0.078, 0.080, 0.095]
        pipe_v, pipe_f = tube_geometry([(points, radii, 10)])
        mesh_object(collection, pipe_name, pipe_v, pipe_f, materials["brass"], parent=branch)

        collar_paths = []
        for point_index in (0, 2, 5):
            point = Vector(points[point_index])
            tangent = (Vector(points[min(point_index + 1, len(points) - 1)]) -
                       Vector(points[max(point_index - 1, 0)])).normalized()
            extent = 0.075
            collar_paths.append(([
                tuple(point - tangent * extent), tuple(point + tangent * extent)
            ], [0.115, 0.115], 10))
        collar_v, collar_f = tube_geometry(collar_paths)
        mesh_object(collection, pipe_name + "Collars", collar_v, collar_f, materials["iron"], parent=branch)

        marker_position = (side * 0.95, -1.40, 0.67)
        marker = empty_object(collection, marker_name, parent=branch, location=marker_position,
                              part_id=marker_id)
        marker["nc_role"] = "state marker only; fixed branch pipe remains visible"
        direction = -side
        arrow_v, arrow_f = box_geometry([
            ((0.0, 0.0, 0.0), (0.24, 0.028, 0.045)),
            ((direction * 0.12, 0.0, 0.055), (0.10, 0.028, 0.035)),
            ((direction * 0.12, 0.0, -0.055), (0.10, 0.028, 0.035)),
        ])
        mesh_object(collection, marker_mesh_name, arrow_v, arrow_f, materials["active"], parent=marker,
                    location=(0.0, -0.045, 0.0), bevel=0.008)

    wheel = empty_object(collection, "ValveWheel", parent=root, location=(0.0, -1.90, 1.0),
                         part_id="NC_HEART_VALVE_WHEEL")
    wheel["nc_motion_axis_godot"] = "local +Z mouth normal"
    wheel["nc_discrete_pose_degrees"] = json.dumps({"recirculate": 0.0, "shunted": 60.0}, sort_keys=True)
    wheel_v: list[tuple[float, float, float]] = []
    wheel_f: list[tuple[int, ...]] = []
    add_torus_front(wheel_v, wheel_f, radius=0.275, tube_radius=0.035, center_y=0.0,
                    major_segments=28, minor_segments=6)
    add_torus_front(wheel_v, wheel_f, radius=0.075, tube_radius=0.030, center_y=-0.005,
                    major_segments=18, minor_segments=6)
    for spoke in range(3):
        angle = math.tau * spoke / 3.0
        center = (0.145 * math.cos(angle), 0.0, 0.145 * math.sin(angle))
        add_box(wheel_v, wheel_f, center, (0.27, 0.05, 0.055))
    # One long, asymmetrical selector arm makes the discrete index change
    # visually truthful; the circular hardware itself stays visible.
    add_box(wheel_v, wheel_f, (0.0, -0.005, 0.245), (0.095, 0.06, 0.24))
    add_box(wheel_v, wheel_f, (0.0, -0.015, 0.37), (0.19, 0.075, 0.11))
    mesh_object(collection, "ValveWheelBody", wheel_v, wheel_f, materials["brass"], parent=wheel,
                bevel=0.008)
    bolt_v: list[tuple[float, float, float]] = []
    bolt_f: list[tuple[int, ...]] = []
    add_torus_front(bolt_v, bolt_f, radius=0.028, tube_radius=0.013, center_y=-0.045,
                    major_segments=12, minor_segments=5)
    mesh_object(collection, "ValveWheelIndexCap", bolt_v, bolt_f, materials["ivory"], parent=wheel,
                location=(0.0, 0.0, 0.0))
    lumen_v: list[tuple[float, float, float]] = []
    lumen_f: list[tuple[int, ...]] = []
    add_torus_front(lumen_v, lumen_f, radius=0.040, tube_radius=0.012, center_y=-0.025,
                    major_segments=12, minor_segments=4)
    mesh_object(collection, "ValveWheelLumen", lumen_v, lumen_f, materials["active"], parent=wheel,
                location=(0.0, -0.055, 0.0))
    return root


def collection_objects(collection):
    return list(collection.all_objects)


def set_selected(objects, active):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = active


def evaluated_bounds(collection_or_objects):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    points = []
    objects = (collection_or_objects.all_objects if hasattr(collection_or_objects, "all_objects")
               else collection_or_objects)
    for obj in objects:
        if obj.type != "MESH":
            continue
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        for vertex in mesh.vertices:
            world_point = obj.matrix_world @ vertex.co
            godot_point = GLTF_TO_GODOT @ Vector((world_point.x, world_point.y, world_point.z, 1.0))
            points.append((float(godot_point.x), float(godot_point.y), float(godot_point.z)))
        evaluated.to_mesh_clear()
    if not points:
        raise ValueError("Accessory collection contains no geometry: " + collection.name)
    return {
        "min": [round(min(point[axis] for point in points), 6) for axis in range(3)],
        "max": [round(max(point[axis] for point in points), 6) for axis in range(3)],
    }, points


def object_radius_diagnostics(collection):
    """Return each mesh's maximum hero XZ radius and the exact vertex witness."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    records = []
    for obj in collection.all_objects:
        if obj.type != "MESH":
            continue
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        best_radius = -1.0
        best_point = None
        for vertex in mesh.vertices:
            world_point = obj.matrix_world @ vertex.co
            godot_point = GLTF_TO_GODOT @ Vector((world_point.x, world_point.y, world_point.z, 1.0))
            point = (float(godot_point.x), float(godot_point.y), float(godot_point.z))
            radius = math.hypot(point[0], point[2])
            if radius > best_radius:
                best_radius, best_point = radius, point
        evaluated.to_mesh_clear()
        if best_point is not None:
            records.append({"object": obj.name, "max_xz_radius": round(best_radius, 9),
                            "offending_vertex_godot": [round(value, 9) for value in best_point]})
    return sorted(records, key=lambda record: record["max_xz_radius"], reverse=True)


def descendants_in_collection(collection, parent):
    """Return a pivot and all of its nested children, preserving collection membership."""
    objects = collection_objects(collection)
    result = {parent}
    changed = True
    while changed:
        changed = False
        for obj in objects:
            if obj.parent in result and obj not in result:
                result.add(obj)
                changed = True
    return list(result)


def validate_and_report(contract: dict, bell_collection, heart_collection):
    for name, collection, radius_limit, axis_limits in [
        ("bell", bell_collection, None, None),
        ("heart", heart_collection, None, None),
    ]:
        bounds, points = evaluated_bounds(collection)
        if name == "bell":
            # The mapped hero base is a 6.6 m diameter disk. All accessory
            # vertices stay inside it in either pose; only the overhead baffle
            # subtree is checked against floor-clearance, not the pedestal.
            asset_contract = contract["assets"]["bell"]
            baffle = bpy.data.objects.get("Baffle")
            if baffle is None:
                raise ValueError("Missing source Baffle pivot")
            baffle_objects = descendants_in_collection(collection, baffle)
            rest_rotation = baffle.rotation_euler.copy()
            pose_bounds = {}
            pose_radii = {}
            outliers_by_pose = {}
            for pose_name, angle in (("coupled_or_redirect", 0.0), ("damped_or_open", 34.0)):
                baffle.rotation_euler[2] = math.radians(angle)  # Blender +Z == Godot local +Y.
                bpy.context.view_layer.update()
                pose_bounds[pose_name] = evaluated_bounds(baffle_objects)[0]
                if pose_bounds[pose_name]["min"][1] <= 2.2:
                    raise ValueError("Baffle pose approaches the traversable floor cover boundary")
                diagnostics = object_radius_diagnostics(collection)
                pose_radii[pose_name] = diagnostics
                outliers = [record for record in diagnostics if record["max_xz_radius"] > 3.30]
                if outliers:
                    outliers_by_pose[pose_name] = outliers
            baffle.rotation_euler = rest_rotation
            bpy.context.view_layer.update()
            if outliers_by_pose:
                raise ValueError("Bell footprint exceeds 3.30 m; all per-object outliers by pose: "
                                 + json.dumps(outliers_by_pose, sort_keys=True))
            asset_contract["verified_source_bounds_godot"] = bounds
            asset_contract["verified_baffle_pose_bounds_godot"] = pose_bounds
            asset_contract["verified_pose_object_radii"] = pose_radii
        else:
            # The heart accessory retains the existing base envelope x +/-2.75,
            # z +/-2.25 m; fixed return hardware terminates on the existing cage.
            if any(abs(point[0]) > 2.75 or abs(point[2]) > 2.25 for point in points):
                raise ValueError("Heart service geometry exceeds its existing authored base envelope")
            asset_contract = contract["assets"]["heart"]
            asset_contract["verified_source_bounds_godot"] = bounds

    # Every advertised stable ID must have exactly one source owner; no
    # authoring light, camera or collision object can enter either collection.
    all_objects = collection_objects(bell_collection) + collection_objects(heart_collection)
    ids = [obj.get("nc_part_id") for obj in all_objects if obj.get("nc_part_id")]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate nc_part_id in service source")
    for obj in all_objects:
        if obj.type in {"MESH", "EMPTY"}:
            continue
        raise ValueError("Unsupported authoring object type in service source: " + obj.name + " " + obj.type)
    if any(obj.name.startswith(("Collision", "Collider", "Hitbox")) for obj in all_objects):
        raise ValueError("Service accessory cannot own collision or damage geometry")


def object_record(obj):
    world = obj.matrix_world.copy()
    local = obj.matrix_local.copy()
    return {
        "name": obj.name,
        "type": obj.type,
        "nc_part_id": obj.get("nc_part_id"),
        "parent": obj.parent.name if obj.parent else None,
        "source_local_matrix_blender": matrix_rows(local),
        "source_world_matrix_blender": matrix_rows(world),
        "expected_local_matrix_godot": matrix_rows(godot_matrix(local)),
        "expected_world_matrix_godot": matrix_rows(godot_matrix(world)),
    }


def export_collection(collection, path: Path, root_object):
    objects = collection_objects(collection)
    meshes = [obj for obj in objects if obj.type == "MESH"]
    triangles = sum(sum(len(poly.vertices) - 2 for poly in obj.data.polygons) for obj in meshes)
    if not meshes or len(meshes) > 12 or triangles > 12000:
        raise ValueError("Unexpected runtime mesh/triangle budget for " + collection.name)
    set_selected(objects, root_object)
    bpy.ops.export_scene.gltf(
        filepath=str(path), export_format="GLB", use_selection=True,
        use_active_scene=True, export_apply=True, export_yup=True,
        export_animations=False, export_cameras=False, export_lights=False,
        export_materials="EXPORT", export_image_format="AUTO",
    )
    return {"path": str(path.relative_to(ROOT)), "sha256": sha(path), "bytes": path.stat().st_size,
            "source_mesh_nodes": len(meshes), "source_triangles": triangles}


def parse_args(argv):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true", help="Required explicit permission to write the new source/GLBs")
    args = parser.parse_args(argv)
    if not args.build:
        parser.error("Refusing implicit output writes; pass --build after parent resource admission")
    return args


def require_new_targets(*, allow_started: bool = False):
    paths = [BLEND, BELL_GLB, HEART_GLB, RECEIPT, FAILURE]
    if not allow_started:
        paths.append(START)
    for path in paths:
        if path.exists() or path.is_symlink():
            raise FileExistsError("Refusing overwrite of existing service output: " + str(path))
    for path in (ART, WORLD, EVIDENCE, ATTEMPT):
        if path.is_symlink() or not path.is_dir():
            raise RuntimeError("Expected nonsymlink existing output directory: " + str(path))
    if CONTRACT.is_symlink() or not CONTRACT.is_file():
        raise RuntimeError("Missing or unsafe shared part contract: " + str(CONTRACT))
    if ROOT.resolve() != ROOT.absolute():
        raise RuntimeError("Canonical source root must not be a symlink")


def build():
    require_new_targets(allow_started=True)
    if bpy.app.version[:3] != (5, 2, 2):
        raise RuntimeError("This recipe is pinned to the authorized Blender 5.2.2 build; got " + bpy.app.version_string)
    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    if contract.get("state") != "design_contract_before_blender_build":
        raise RuntimeError("Unexpected or already altered part contract state")

    sys.path.insert(0, str(ROOT / "tools"))
    import build_art as art
    scene = art.setup()
    scene.name = "Intake Service Accessories v1"
    scene["nc_asset_family"] = "intake_services_v1"
    scene["nc_source_recipe"] = "tools/build_intake_services.py"
    scene["nc_axis_contract"] = "Blender Z up, front -Y; GLB Y up; no runtime compensation"

    materials = {
        "iron": art.material("ServiceIron - Restraint Cast Iron", MATERIAL_COLORS["iron"], metal=0.58, rough=0.78),
        "brass": art.material("ServiceBrass - Worn Service Brass", MATERIAL_COLORS["brass"], metal=0.66, rough=0.68),
        "ivory": art.material("ServiceIvory - Warm Index Bone", MATERIAL_COLORS["ivory"], metal=0.05, rough=0.72),
        "active": art.material("ActiveReturn - Local Flow Marker", MATERIAL_COLORS["active"], metal=0.18, rough=0.46, emission=0.18),
    }
    for key, material in materials.items():
        material["nc_service_material_id"] = key

    bell_collection = bpy.data.collections.new("NC_INTAKE_BELL_SERVICE")
    heart_collection = bpy.data.collections.new("NC_INTAKE_HEART_SERVICE")
    scene.collection.children.link(bell_collection)
    scene.collection.children.link(heart_collection)
    bell_root = build_bell_service(bell_collection, materials)
    heart_root = build_heart_service(heart_collection, materials)
    bpy.context.view_layer.update()
    validate_and_report(contract, bell_collection, heart_collection)
    art.sanitize_source_paths(bpy)

    source_objects = collection_objects(bell_collection) + collection_objects(heart_collection)
    source_records = [object_record(obj) for obj in sorted(source_objects, key=lambda item: item.name)]
    dependencies = {
        "tools/build_art.py": art.sha(ROOT / "tools" / "build_art.py"),
        "tools/build_intake_services.py": art.sha(Path(__file__).resolve()),
    }
    scene["nc_recipe_sha256"] = dependencies["tools/build_intake_services.py"]
    scene["nc_build_helper_sha256"] = dependencies["tools/build_art.py"]
    scene["nc_part_contract_sha256"] = sha(CONTRACT)

    # Save the authoring source before export. Empty folder path, absent image
    # dependencies, and owned geometry keep the source self-contained.
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND), compress=False, check_existing=False)
    source_digest = sha(BLEND)
    bell_output = export_collection(bell_collection, BELL_GLB, bell_root)
    heart_output = export_collection(heart_collection, HEART_GLB, heart_root)

    outputs = {"source": {"path": str(BLEND.relative_to(ROOT)), "sha256": source_digest,
                           "bytes": BLEND.stat().st_size},
               "runtime_glbs": [bell_output, heart_output]}
    receipt = {
        "schema_version": 1,
        "candidate_id": "INTAKE-SERVICES-v1",
        "built_utc": datetime.now(timezone.utc).isoformat(),
        "state": "source_and_GLbs_written_not_import_or_visual_acceptance",
        "blender_version": bpy.app.version_string,
        "blender_version_tuple": list(bpy.app.version),
        "source_recipe": "tools/build_intake_services.py",
        "recipe_dependencies": dependencies,
        "part_contract_path": str(CONTRACT.relative_to(ROOT.parent)),
        "part_contract_sha256": sha(CONTRACT),
        "axis_conversion_matrix_blender_to_godot": matrix_rows(GLTF_TO_GODOT),
        "export_options": {
            "format": "GLB", "export_yup": True, "use_selection": True,
            "export_apply": True, "export_animations": False,
            "export_cameras": False, "export_lights": False,
            "collision": "none; parent owns existing collision envelope",
        },
        "collections": {
            "bell": {"name": bell_collection.name, "root": bell_root.name},
            "heart": {"name": heart_collection.name, "root": heart_root.name},
        },
        "source_objects": source_records,
        "verified_contract": {
            "bell": contract["assets"]["bell"],
            "heart": contract["assets"]["heart"],
        },
        "materials": [{"name": material.name, "service_id": material.get("nc_service_material_id"),
                       "base_color": [round(float(channel), 6) for channel in material.diffuse_color]}
                      for material in materials.values()],
        "dependencies": {"linked_libraries": len(bpy.data.libraries),
                         "packed_images": sum(1 for image in bpy.data.images if image.packed_file),
                         "images": [image.name for image in bpy.data.images],
                         "lights": sum(1 for obj in source_objects if obj.type == "LIGHT"),
                         "cameras": sum(1 for obj in source_objects if obj.type == "CAMERA")},
        "outputs": outputs,
        "limits": [
            "No Blender preview or painting was rendered by this recipe.",
            "No Godot import/runtime hierarchy or material proof is supplied here.",
            "No numerical visual grade, gameplay state, campaign, or performance acceptance is supplied.",
        ],
    }
    if (receipt["dependencies"]["linked_libraries"] or receipt["dependencies"]["images"]
            or receipt["dependencies"]["lights"] or receipt["dependencies"]["cameras"]):
        raise RuntimeError("Service source must remain self-contained, texture-free, light-free, and camera-free")
    RECEIPT.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("INTAKE_SERVICES_BUILD_OK " + json.dumps(outputs, sort_keys=True), flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parse_args(argv)
    if EVIDENCE.is_symlink():
        raise RuntimeError("Refusing symlinked evidence directory: " + str(EVIDENCE))
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    if ATTEMPT.exists() or ATTEMPT.is_symlink():
        raise FileExistsError("Refusing to overwrite attempt directory: " + str(ATTEMPT))
    ATTEMPT.mkdir()
    require_new_targets()
    if bpy.app.version[:3] != (5, 2, 2):
        raise RuntimeError("This recipe is pinned to Blender 5.2.2; got " + bpy.app.version_string)
    started = {
        "candidate_id": "INTAKE-SERVICES-v1",
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "blender_version": bpy.app.version_string,
        "recipe_sha256": sha(Path(__file__).resolve()),
        "part_contract_sha256": sha(CONTRACT),
        "native_render": False,
    }
    START.write_text(json.dumps(started, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    try:
        build()
    except Exception as error:
        failed = {**started, "failed_utc": datetime.now(timezone.utc).isoformat(),
                  "error_type": type(error).__name__, "error": str(error)}
        if not FAILURE.exists():
            FAILURE.write_text(json.dumps(failed, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        raise


if __name__ == "__main__":
    main()
