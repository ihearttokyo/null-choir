"""Build the additive Intake service-accessory v2 source and runtime GLBs.

Bounded geometry/export only: this recipe never renders and does not edit the
accepted v1 accessory files, hero sources, runtime, map data, or save schema.
It writes a self-contained Blender source plus two new GLBs to fresh targets
after the external v2 contract and its prebuild hash manifest have been frozen.

Coordinates are Blender XYZ, Z up, front -Y. GLB export is Y-up and maps to
Godot (x,z,-y) without runtime compensation. Execute background-only using
the approved Blender 5.2.2 binary; do not run while another art CPU preview is
active.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import shutil
import struct
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

import bpy
from mathutils import Matrix, Vector


ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "source" / "art"
WORLD = ROOT / "game" / "assets" / "art" / "world"
EVIDENCE = ROOT.parent / "work" / "intake-upgrade-20261104" / "services" / "v2"
CONTRACT = EVIDENCE / "part-contract-v2.json"
PREBUILD_NAME = "prebuild-manifest.json"
V1_EVIDENCE = ROOT.parent / "work" / "intake-upgrade-20261104" / "services"
V1_CONTRACT = V1_EVIDENCE / "part-contract-v1.json"
V1_SOURCE = ART / "intake_services_v1.blend"
V1_BELL = WORLD / "intake_bell_service.glb"
V1_HEART = WORLD / "intake_heart_service.glb"
BLEND = ART / "intake_services_v2.blend"
BELL_GLB = WORLD / "intake_bell_service_v2.glb"
HEART_GLB = WORLD / "intake_heart_service_v2.glb"
TOOLS = ROOT / "tools"
ART_HELPER = TOOLS / "build_art.py"
V1_RECIPE = TOOLS / "build_intake_services.py"
HEART_ANATOMY_HELPER = TOOLS / "intake_heart_anatomy.py"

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


def godot_to_blender(point: tuple[float, float, float]) -> tuple[float, float, float]:
    x, y, z = point
    return (x, -z, y)


def add_front_torus_at(v1, vertices, faces, center, radius, tube_radius,
                       major_segments=24, minor_segments=6):
    local_v: list[tuple[float, float, float]] = []
    local_f: list[tuple[int, ...]] = []
    v1.add_torus_front(local_v, local_f, radius, tube_radius, 0.0,
                       major_segments, minor_segments)
    cx, cy, cz = center
    offset = len(vertices)
    vertices.extend((x + cx, y + cy, z + cz) for x, y, z in local_v)
    faces.extend(tuple(offset + index for index in face) for face in local_f)


def add_horizontal_torus(vertices: list[tuple[float, float, float]],
                         faces: list[tuple[int, ...]], center: tuple[float, float, float],
                         radius: float, tube_radius: float,
                         major_segments: int = 24, minor_segments: int = 6) -> None:
    """Ring around source vertical Z; maps to a Godot horizontal collar."""
    cx, cy, cz = center
    offset = len(vertices)
    for major in range(major_segments):
        theta = math.tau * major / major_segments
        for minor in range(minor_segments):
            phi = math.tau * minor / minor_segments
            radial = radius + tube_radius * math.cos(phi)
            vertices.append((cx + radial * math.cos(theta),
                             cy + radial * math.sin(theta),
                             cz + tube_radius * math.sin(phi)))
    for major in range(major_segments):
        nxt = (major + 1) % major_segments
        for minor in range(minor_segments):
            minor_next = (minor + 1) % minor_segments
            a = offset + major * minor_segments + minor
            b = offset + nxt * minor_segments + minor
            c = offset + nxt * minor_segments + minor_next
            d = offset + major * minor_segments + minor_next
            faces.append((a, d, c, b))


def add_ellipsoid(vertices: list[tuple[float, float, float]],
                  faces: list[tuple[int, ...]], center: tuple[float, float, float],
                  radii: tuple[float, float, float], rings: int = 8,
                  sectors: int = 12) -> None:
    cx, cy, cz = center
    rx, ry, rz = radii
    offset = len(vertices)
    for row in range(rings + 1):
        latitude = -math.pi / 2.0 + math.pi * row / rings
        cos_lat, sin_lat = math.cos(latitude), math.sin(latitude)
        for sector in range(sectors):
            longitude = math.tau * sector / sectors
            vertices.append((cx + rx * cos_lat * math.cos(longitude),
                             cy + ry * cos_lat * math.sin(longitude),
                             cz + rz * sin_lat))
    for row in range(rings):
        for sector in range(sectors):
            nxt = (sector + 1) % sectors
            a = offset + row * sectors + sector
            b = offset + row * sectors + nxt
            c = offset + (row + 1) * sectors + nxt
            d = offset + (row + 1) * sectors + sector
            if row == 0:
                faces.append((a, c, d))
            elif row == rings - 1:
                faces.append((a, b, c))
            else:
                faces.append((a, b, c, d))


def add_xz_prism(vertices: list[tuple[float, float, float]],
                 faces: list[tuple[int, ...]],
                 outline: list[tuple[float, float]],
                 y_front: float = -0.035, y_back: float = 0.035) -> None:
    """Extrude a closed Blender X/Z outline through source Y thickness."""
    if len(outline) < 3:
        raise ValueError("A restraint silhouette needs a closed outline")
    offset = len(vertices)
    n = len(outline)
    vertices.extend((x, y_front, z) for x, z in outline)
    vertices.extend((x, y_back, z) for x, z in outline)
    # The input outline is CCW in x/z, so its front normal is Blender -Y.
    faces.append(tuple(offset + i for i in range(n)))
    faces.append(tuple(offset + n + i for i in reversed(range(n))))
    for i in range(n):
        nxt = (i + 1) % n
        faces.append((offset + i, offset + nxt, offset + n + nxt, offset + n + i))


def add_elliptic_front_ribbon(v1, vertices, faces, center, rx, rz, tube_radius,
                              start: float = 0.0, end: float = math.tau,
                              segments: int = 28, center_y: float = -0.02):
    points = []
    for index in range(segments + 1):
        t = start + (end - start) * index / segments
        points.append((center[0] + rx * math.cos(t), center_y,
                       center[1] + rz * math.sin(t)))
    local_v: list[tuple[float, float, float]] = []
    local_f: list[tuple[int, ...]] = []
    v1.add_tube(local_v, local_f, points, [tube_radius] * len(points), 8)
    offset = len(vertices)
    vertices.extend(local_v)
    faces.extend(tuple(offset + i for i in face) for face in local_f)


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def _add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def _scale(a, factor):
    return tuple(x * factor for x in a)


def _closest_point_triangle(point, a, b, c):
    """Ericson closest-point test, used only for source vessel attachment proof."""
    ab, ac, ap = _sub(b, a), _sub(c, a), _sub(point, a)
    d1, d2 = _dot(ab, ap), _dot(ac, ap)
    if d1 <= 0.0 and d2 <= 0.0:
        return a
    bp = _sub(point, b)
    d3, d4 = _dot(ab, bp), _dot(ac, bp)
    if d3 >= 0.0 and d4 <= d3:
        return b
    vc = d1 * d4 - d3 * d2
    if vc <= 0.0 and d1 >= 0.0 and d3 <= 0.0:
        v = d1 / (d1 - d3)
        return _add(a, _scale(ab, v))
    cp = _sub(point, c)
    d5, d6 = _dot(ab, cp), _dot(ac, cp)
    if d6 >= 0.0 and d5 <= d6:
        return c
    vb = d5 * d2 - d1 * d6
    if vb <= 0.0 and d2 >= 0.0 and d6 <= 0.0:
        w = d2 / (d2 - d6)
        return _add(a, _scale(ac, w))
    va = d3 * d6 - d5 * d4
    if va <= 0.0 and (d4 - d3) >= 0.0 and (d5 - d6) >= 0.0:
        w = (d4 - d3) / ((d4 - d3) + (d5 - d6))
        return _add(b, _scale(_sub(c, b), w))
    denominator = 1.0 / (va + vb + vc)
    v, w = vb * denominator, vc * denominator
    return _add(a, _add(_scale(ab, v), _scale(ac, w)))


def nearest_core_surface_distance(point, vertices, faces):
    best_sq = float("inf")
    for face in faces:
        a, b, c = (vertices[index] for index in face)
        nearest = _closest_point_triangle(point, a, b, c)
        delta = _sub(point, nearest)
        distance_sq = _dot(delta, delta)
        if distance_sq < best_sq:
            best_sq = distance_sq
    return math.sqrt(best_sq)


def mesh_object(v1, collection, name, vertices, faces, material, *, parent=None,
                location=(0.0, 0.0, 0.0), part_id=None, bevel=0.0):
    obj = v1.mesh_object(collection, name, vertices, faces, material, parent=parent,
                         location=location, part_id=part_id, bevel=bevel)
    obj["nc_asset_source"] = "tools/build_intake_services_v2.py"
    return obj


def empty_object(v1, collection, name, *, parent=None, location=(0.0, 0.0, 0.0),
                 rotation=(0.0, 0.0, 0.0), part_id=None):
    obj = v1.empty_object(collection, name, parent=parent, location=location,
                          rotation=rotation, part_id=part_id)
    obj["nc_asset_source"] = "tools/build_intake_services_v2.py"
    return obj


def build_bell_v2(v1, collection, materials, root):
    baffle = bpy.data.objects.get("Baffle")
    pointer = bpy.data.objects.get("Pointer")
    if baffle is None or pointer is None or baffle.parent != root or pointer.parent != root:
        raise ValueError("The preserved v1 bell pivots are not present under BellServiceRoot")
    baffle["nc_discrete_pose_degrees"] = json.dumps(
        {"coupled_or_redirect": 0.0, "damped_or_open": 75.0}, sort_keys=True)
    baffle["nc_motion_axis_godot"] = "local +Y"
    pointer["nc_discrete_pose_degrees"] = json.dumps(
        {"coupled_or_redirect": 0.0, "damped_or_open": 45.0}, sort_keys=True)

    reveal = empty_object(v1, collection, "RestraintReveal", parent=root,
                          location=(0.0, 0.76, 2.22),
                          part_id="NC_BELL_V2_RESTRAINT_REVEAL")
    reveal["nc_role"] = "fixed anatomical restraint reveal behind Baffle; source local center Godot (0,2.22,-.76)"

    body_v: list[tuple[float, float, float]] = []
    body_f: list[tuple[int, ...]] = []
    # Offset head/torso silhouette within the fully occluded 0.70 m envelope.
    add_xz_prism(body_v, body_f, [
        (-0.31, 0.025), (-0.295, 0.085), (-0.255, 0.125), (-0.145, 0.125),
        (-0.105, 0.085), (-0.09, 0.025), (-0.135, -0.12), (-0.20, -0.16),
        (-0.265, -0.12),
    ])
    add_ellipsoid(body_v, body_f, (-0.20, -0.038, 0.17), (0.055, 0.045, 0.055), 8, 12)
    # Thin arms join the offset torso to both fixed cuffs; no detached icon.
    arm_points = [(-0.285, -0.045, 0.04), (-0.22, -0.06, 0.065),
                  (-0.12, -0.06, 0.045), (-0.02, -0.05, 0.025),
                  (0.12, -0.05, 0.02), (0.285, -0.045, 0.02)]
    v1.add_tube(body_v, body_f, arm_points,
                [0.017, 0.020, 0.018, 0.017, 0.017, 0.018], 8)
    mesh_object(v1, collection, "RestraintEffigy", body_v, body_f, materials["ivory"],
                parent=reveal, part_id="NC_BELL_V2_RESTRAINT_EFFIGY")

    cuffs_v: list[tuple[float, float, float]] = []
    cuffs_f: list[tuple[int, ...]] = []
    for x in (-0.285, 0.285):
        add_front_torus_at(v1, cuffs_v, cuffs_f, (x, -0.05, 0.02),
                           0.043, 0.010, 20, 5)
        v1.add_tube(cuffs_v, cuffs_f,
                    [(x - 0.045, -0.045, 0.02), (x + 0.045, -0.045, 0.02)],
                    [0.012, 0.012], 6)
    mesh_object(v1, collection, "RestraintCuffs", cuffs_v, cuffs_f, materials["brass"],
                parent=reveal, part_id="NC_BELL_V2_RESTRAINT_CUFFS")

    # Godot-local cable path is mapped explicitly to source Blender axes.
    cable_path_godot = [
        (-0.20, 2.43, -0.76), (-0.16, 2.72, -1.05),
        (-0.12, 3.30, -1.25), (-0.06, 4.50, -1.65),
        (0.0, 6.10, -2.01931), (0.0, 7.21, -2.96931),
        (0.0, 8.97, -2.96931), (0.0, 9.14, -2.96931),
    ]
    cable_v: list[tuple[float, float, float]] = []
    cable_f: list[tuple[int, ...]] = []
    v1.add_tube(cable_v, cable_f, [godot_to_blender(point) for point in cable_path_godot],
                [0.035, 0.038, 0.038, 0.040, 0.040, 0.035, 0.035, 0.030], 10)
    mesh_object(v1, collection, "CrownLoadCable", cable_v, cable_f, materials["iron"],
                parent=root, part_id="NC_BELL_V2_CROWN_LOAD_CABLE")

    eye_v: list[tuple[float, float, float]] = []
    eye_f: list[tuple[int, ...]] = []
    add_horizontal_torus(eye_v, eye_f, (0.0, 0.0, 0.0), 0.105, 0.024, 24, 6)
    mesh_object(v1, collection, "CrownLoadEye", eye_v, eye_f, materials["brass"],
                parent=root, location=(0.0, 2.01931, 6.10),
                part_id="NC_BELL_V2_CROWN_LOAD_EYE")

    collar_v: list[tuple[float, float, float]] = []
    collar_f: list[tuple[int, ...]] = []
    add_horizontal_torus(collar_v, collar_f, (0.0, 0.0, 0.0), 0.145, 0.030, 24, 6)
    mesh_object(v1, collection, "RoofRestraintCollar", collar_v, collar_f, materials["brass"],
                parent=root, location=(0.0, 2.96931, 8.97),
                part_id="NC_BELL_V2_ROOF_RESTRAINT_COLLAR")
    return baffle, pointer, reveal


def build_heart_v2(v1, collection, materials, root, heart_oxblood, heart_vessel,
                   anatomy_module):
    # Stable empty anchors keep runtime semantic names separate from the shared
    # combined hardware meshes and preserve the original return pipe hierarchy.
    for name, point, part_id in [
        ("HeartEyeletRecirculate", (-0.34, 2.25, 0.48), "NC_HEART_V2_EYELET_RECIRCULATE"),
        ("HeartEyeletShunted", (0.34, 2.25, 0.48), "NC_HEART_V2_EYELET_SHUNTED"),
        ("RestraintCuffRecirculate", (-2.10, 0.36, 0.05), "NC_HEART_V2_CUFF_RECIRCULATE"),
        ("RestraintCuffShunted", (2.10, 0.36, 0.05), "NC_HEART_V2_CUFF_SHUNTED"),
    ]:
        empty_object(v1, collection, name, parent=root,
                     location=godot_to_blender(point), part_id=part_id)

    hardware_v: list[tuple[float, float, float]] = []
    hardware_f: list[tuple[int, ...]] = []
    for x in (-0.34, 0.34):
        add_front_torus_at(v1, hardware_v, hardware_f, (x, -0.50, 2.25),
                           0.065, 0.017, 18, 5)
        v1.add_tube(hardware_v, hardware_f,
                    [(x - 0.055, -0.50, 2.25), (x + 0.055, -0.50, 2.25)],
                    [0.013, 0.013], 6)
    # Eyelet and cuff hardware share a single source mesh to preserve the
    # per-assembly 20-mesh budget. The named EMPTY anchors remain independent.
    for x in (-2.10, 2.10):
        add_horizontal_torus(hardware_v, hardware_f, (x, -0.05, 0.36), 0.145, 0.025, 20, 6)
        # A short brass jaw touches the fixed return pipe end, making the
        # branch-to-restraint connection physically legible.
        v1.add_tube(hardware_v, hardware_f,
                    [(x, 0.0, 0.30), (x, -0.025, 0.35)], [0.090, 0.070], 8)
    mesh_object(v1, collection, "HeartRestraintHardware", hardware_v, hardware_f,
                materials["brass"], parent=root,
                part_id="NC_HEART_V2_RESTRAINT_HARDWARE")

    helper_report = anatomy_module.validate()
    core_vertices_godot, core_faces, core_colors = anatomy_module.core_mesh()
    if helper_report.get("vertices") != len(core_vertices_godot) or helper_report.get("triangles") != len(core_faces):
        raise ValueError("Heart anatomy helper validate/core_mesh counts disagree")
    core_v = [godot_to_blender(tuple(point)) for point in core_vertices_godot]
    core_mesh = mesh_object(v1, collection, "HeartAnatomyCore", core_v, core_faces,
                            heart_oxblood, parent=root,
                            part_id="NC_HEART_V2_ANATOMY_CORE")
    if len(core_colors) != len(core_v):
        raise ValueError("Heart core vertex color count differs from its vertex count")
    color_layer = core_mesh.data.color_attributes.new(
        name="Color", type="FLOAT_COLOR", domain="POINT")
    for index, color in enumerate(core_colors):
        color_layer.data[index].color = tuple(float(channel) for channel in color)
    core_mesh.data.color_attributes.active_color_index = len(core_mesh.data.color_attributes) - 1
    for polygon in core_mesh.data.polygons:
        polygon.use_smooth = True
    core_mesh["nc_vertex_color_route"] = "linear FLOAT_COLOR point attribute exported as glTF COLOR_0"
    core_mesh["nc_anatomy_helper_sha256"] = sha(HEART_ANATOMY_HELPER)
    core_bsdf = next((node for node in heart_oxblood.node_tree.nodes if node.type == "BSDF_PRINCIPLED"), None)
    if core_bsdf is None:
        raise ValueError("HeartOxblood material lacks Principled BSDF")
    color_node = heart_oxblood.node_tree.nodes.new("ShaderNodeVertexColor")
    color_node.layer_name = "Color"
    color_node.label = "Linear HeartOxblood COLOR_0"
    heart_oxblood.node_tree.links.new(color_node.outputs["Color"], core_bsdf.inputs["Base Color"])

    vessel_vertices: list[tuple[float, float, float]] = []
    vessel_faces: list[tuple[int, ...]] = []
    paths = anatomy_module.coronary_paths()
    if len(paths) != 4:
        raise ValueError("Heart anatomy helper must provide four surface coronary paths")
    contact_records = []
    maximum_faceted_surface_deviation = 0.0
    for path_index, path in enumerate(paths):
        godot_points = path["points"]
        godot_radii = path["radii"]
        contacts = path["surface_contacts"]
        if len(godot_points) < 8 or len(godot_points) != len(godot_radii) or len(godot_points) != len(contacts):
            raise ValueError(f"Coronary path {path_index} has inconsistent centerline/radius/contact arrays")
        if any(not math.isfinite(radius) or radius < 0.02 - 1e-9 or radius > 0.04 + 1e-9
               for radius in godot_radii):
            raise ValueError(f"Coronary path {path_index} radius is outside 20-40mm")
        max_centerline_offset = max(math.dist(a, b) for a, b in zip(godot_points, contacts))
        if abs(max_centerline_offset - 0.012) > 1e-7:
            raise ValueError(f"Coronary path {path_index} centerline offset differs from 12mm contract")
        faceted_distances = [nearest_core_surface_distance(tuple(contact), core_vertices_godot, core_faces)
                             for contact in contacts]
        max_facet_error = max(faceted_distances)
        maximum_faceted_surface_deviation = max(maximum_faceted_surface_deviation, max_facet_error)
        if max_facet_error > 0.004:
            raise ValueError(f"Coronary path {path_index} misses the faceted core by {max_facet_error:.6f}m")
        embedding_margin = min(godot_radii) - max_centerline_offset - max_facet_error
        if embedding_margin < 0.004:
            raise ValueError(f"Coronary path {path_index} has less than 4mm embedding margin: {embedding_margin:.6f}m")
        v1.add_tube(vessel_vertices, vessel_faces,
                    [godot_to_blender(tuple(point)) for point in godot_points],
                    [float(radius) for radius in godot_radii], 8)
        contact_records.append({"path_index": path_index, "samples": len(godot_points),
            "radius_min_m": min(godot_radii), "radius_max_m": max(godot_radii),
            "centerline_offset_max_m": max_centerline_offset,
            "max_analytic_contact_to_faceted_mesh_m": max_facet_error,
            "minimum_tube_embedding_margin_m": embedding_margin,
            "surface_contacts_godot": [[round(float(c), 9) for c in point] for point in contacts]})
    vessels = mesh_object(v1, collection, "HeartCoronaryVessels", vessel_vertices, vessel_faces,
                          heart_vessel, parent=root,
                          part_id="NC_HEART_V2_CORONARY_VESSELS")
    for polygon in vessels.data.polygons:
        polygon.use_smooth = True
    vessels["nc_anatomy_helper_sha256"] = sha(HEART_ANATOMY_HELPER)

    # Both routes share the exact existing cradle endpoints and anatomical
    # eyelets. The alternate member is a visibly sagged rope, never a vanished
    # pipe or a disconnected indicator.
    paths_godot = {
        "RecirculateTaut": [(-2.10, 0.36, 0.05), (-1.90, 0.70, 0.12),
                            (-1.48, 1.15, 0.27), (-0.92, 1.73, 0.40), (-0.34, 2.25, 0.48)],
        "RecirculateSlack": [(-2.10, 0.36, 0.05), (-1.80, 0.62, 0.24),
                             (-1.25, 0.82, 0.54), (-0.78, 1.42, 0.55), (-0.34, 2.25, 0.48)],
    }
    paths_godot["ShuntedTaut"] = [(-x, y, z) for x, y, z in paths_godot["RecirculateTaut"]]
    paths_godot["ShuntedSlack"] = [(-x, y, z) for x, y, z in paths_godot["RecirculateSlack"]]
    tendons = [
        ("RestraintTendonRecirculateTaut", "ReturnBranchRecirculate", "RecirculateTaut", 0.043,
         "NC_HEART_V2_TENDON_RECIRCULATE_TAUT"),
        ("RestraintTendonRecirculateSlack", "ReturnBranchRecirculate", "RecirculateSlack", 0.035,
         "NC_HEART_V2_TENDON_RECIRCULATE_SLACK"),
        ("RestraintTendonShuntedTaut", "ReturnBranchShunted", "ShuntedTaut", 0.043,
         "NC_HEART_V2_TENDON_SHUNTED_TAUT"),
        ("RestraintTendonShuntedSlack", "ReturnBranchShunted", "ShuntedSlack", 0.035,
         "NC_HEART_V2_TENDON_SHUNTED_SLACK"),
    ]
    for name, branch_name, path_key, radius, part_id in tendons:
        branch = bpy.data.objects.get(branch_name)
        if branch is None or branch.parent != root:
            raise ValueError("Missing fixed return branch for tendon " + name)
        vertices: list[tuple[float, float, float]] = []
        faces: list[tuple[int, ...]] = []
        source_path = [godot_to_blender(point) for point in paths_godot[path_key]]
        radii = [radius * (1.0 if i in (0, len(source_path) - 1) else 0.92)
                 for i in range(len(source_path))]
        v1.add_tube(vertices, faces, source_path, radii, 9)
        mesh_object(v1, collection, name, vertices, faces,
                    materials["ivory"] if "Taut" in name else materials["brass"],
                    parent=branch, part_id=part_id)

    # The anatomy exists as fixed geometry before and after operation. The
    # separate opaque split cover masks it until the existing operated latch
    # rotates this one semantic pivot open; mode changes do not recreate it.
    anatomy_v: list[tuple[float, float, float]] = []
    anatomy_f: list[tuple[int, ...]] = []
    add_elliptic_front_ribbon(v1, anatomy_v, anatomy_f, (0.0, 0.0),
                              0.17, 0.115, 0.018, 0.0, math.tau, 32, -0.005)
    for side in (-1.0, 1.0):
        v1.add_tube(anatomy_v, anatomy_f,
                    [(side * 0.11, -0.015, -0.07),
                     (side * 0.07, -0.022, -0.02),
                     (side * 0.035, -0.015, 0.04)],
                    [0.018, 0.015, 0.010], 7)
    mesh_object(v1, collection, "OperatedHeartReveal", anatomy_v, anatomy_f,
                materials["ivory"], parent=root, location=(0.0, -0.62, 2.25),
                part_id="NC_HEART_V2_OPERATED_REVEAL")

    cover = empty_object(v1, collection, "HeartRevealCover", parent=root,
                         location=(0.0, -0.70, 2.25),
                         part_id="NC_HEART_V2_REVEAL_COVER")
    cover["nc_motion_axis_godot"] = "local +Y"
    cover["nc_discrete_pose_degrees"] = json.dumps({"not_operated": 0.0, "operated": 85.0}, sort_keys=True)
    cover["nc_latch"] = "existing machines.siphon_heart.operated; remains open through mode reversals"
    cover_v: list[tuple[float, float, float]] = []
    cover_f: list[tuple[int, ...]] = []
    v1.add_box(cover_v, cover_f, (-0.106, -0.035, 0.0), (0.205, 0.035, 0.295))
    v1.add_box(cover_v, cover_f, (0.106, -0.035, 0.0), (0.205, 0.035, 0.295))
    v1.add_tube(cover_v, cover_f,
                [(-0.212, -0.061, -0.12), (-0.106, -0.067, -0.015),
                 (0.0, -0.071, 0.0), (0.106, -0.067, -0.015), (0.212, -0.061, -0.12)],
                [0.016, 0.018, 0.020, 0.018, 0.016], 8)
    mesh_object(v1, collection, "HeartRevealCoverShell", cover_v, cover_f,
                materials["brass"], parent=cover,
                part_id="NC_HEART_V2_REVEAL_COVER_SHELL")
    return cover, {"helper_validation": helper_report,
                   "core_vertex_count": len(core_v), "core_triangle_count": len(core_faces),
                   "core_bounds_godot": {"min":[min(point[i] for point in core_vertices_godot) for i in range(3)],
                                         "max":[max(point[i] for point in core_vertices_godot) for i in range(3)]},
                   "core_color_attribute": color_layer.name,
                   "core_linear_color_bounds": {
                       "r": [min(c[0] for c in core_colors), max(c[0] for c in core_colors)],
                       "g": [min(c[1] for c in core_colors), max(c[1] for c in core_colors)],
                       "b": [min(c[2] for c in core_colors), max(c[2] for c in core_colors)]},
                   "coronary_paths": contact_records,
                   "max_contact_to_faceted_core_m": maximum_faceted_surface_deviation,
                   "vessel_vertex_count": len(vessel_vertices), "vessel_triangle_count": len(vessel_faces)}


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


def evaluated_points(objects):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    result = []
    for obj in objects:
        if obj.type != "MESH":
            continue
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        for vertex in mesh.vertices:
            world_point = obj.matrix_world @ vertex.co
            gp = GLTF_TO_GODOT @ Vector((world_point.x, world_point.y, world_point.z, 1.0))
            point = (float(gp.x), float(gp.y), float(gp.z))
            if not all(math.isfinite(value) for value in point):
                evaluated.to_mesh_clear()
                raise ValueError("Non-finite geometry in " + obj.name)
            result.append((obj.name, point))
        evaluated.to_mesh_clear()
    if not result:
        raise ValueError("No mesh vertices in validation set")
    return result


def radius_diagnostics(points):
    maxima = {}
    for name, point in points:
        r = math.hypot(point[0], point[2])
        previous = maxima.get(name)
        if previous is None or r > previous[0]:
            maxima[name] = (r, point)
    return [{"object": name, "max_xz_radius": round(value[0], 9),
             "offending_vertex_godot": [round(v, 9) for v in value[1]]}
            for name, value in sorted(maxima.items(), key=lambda item: item[1][0], reverse=True)]


def descendants(collection, root):
    objects = list(collection.all_objects)
    found = {root}
    changed = True
    while changed:
        changed = False
        for obj in objects:
            if obj.parent in found and obj not in found:
                found.add(obj)
                changed = True
    return [obj for obj in objects if obj in found]


def bounds_for(points):
    return {"min": [round(min(p[1][axis] for p in points), 6) for axis in range(3)],
            "max": [round(max(p[1][axis] for p in points), 6) for axis in range(3)]}


def validate_geometry(contract, bell_collection, heart_collection):
    bell = list(bell_collection.all_objects)
    heart = list(heart_collection.all_objects)
    for label, objects in (("bell", bell), ("heart", heart)):
        bad = [f"{obj.name}:{obj.type}" for obj in objects if obj.type not in {"MESH", "EMPTY"}]
        if bad:
            raise ValueError(label + " source contains unsupported authoring objects: " + ", ".join(bad))
        if any(obj.name.startswith(("Collision", "Collider", "Hitbox")) for obj in objects):
            raise ValueError(label + " contains collision/damage-named source object")
        ids = [obj.get("nc_part_id") for obj in objects if obj.get("nc_part_id")]
        if len(ids) != len(set(ids)):
            raise ValueError(label + " has duplicate semantic part IDs")
        meshes = [obj for obj in objects if obj.type == "MESH"]
        triangles = sum(sum(len(poly.vertices) - 2 for poly in obj.data.polygons) for obj in meshes)
        if len(meshes) > 20 or triangles > 20000:
            raise ValueError(f"{label} mesh budget exceeded: {len(meshes)} meshes, {triangles} triangles")
        if not meshes:
            raise ValueError(label + " has no mesh geometry")

    baffle = bpy.data.objects.get("Baffle")
    cover = bpy.data.objects.get("HeartRevealCover")
    if baffle is None or cover is None:
        raise ValueError("Missing Baffle or HeartRevealCover finite-pose pivot")
    baffle_objects = descendants(bell_collection, baffle)
    cover_objects = descendants(heart_collection, cover)
    pose_report = {"bell": {}, "heart": {}}
    baffle_rest = baffle.rotation_euler.copy()
    cover_rest = cover.rotation_euler.copy()
    all_bell_pose_radii = {}
    all_heart_pose_bounds = {}
    try:
        for name, degrees in (("coupled_or_redirect", 0.0), ("damped_or_open", 75.0)):
            baffle.rotation_euler[2] = math.radians(degrees)
            bpy.context.view_layer.update()
            b_points = evaluated_points(bell)
            baffle_points = evaluated_points(baffle_objects)
            b_bounds = bounds_for(baffle_points)
            if b_bounds["min"][1] <= 2.20:
                raise ValueError(f"Baffle lower clearance is too low in {name}: {b_bounds['min'][1]}")
            radii = radius_diagnostics(b_points)
            all_bell_pose_radii[name] = radii
            outliers = [item for item in radii if item["max_xz_radius"] > 3.30]
            if outliers:
                raise ValueError("Bell footprint exceeds 3.30m in " + name + ": " + json.dumps(outliers))
            pose_report["bell"][name] = {"degrees": degrees, "baffle_bounds_godot": b_bounds,
                                         "all_object_radii": radii,
                                         "full_bounds_godot": bounds_for(b_points)}

        for name, degrees in (("not_operated", 0.0), ("operated", 85.0)):
            cover.rotation_euler[2] = math.radians(degrees)
            bpy.context.view_layer.update()
            h_points = evaluated_points(heart)
            bounds = bounds_for(h_points)
            outliers = []
            for object_name, point in h_points:
                if abs(point[0]) > 2.75 or abs(point[2]) > 2.25:
                    outliers.append({"object": object_name, "vertex_godot": list(point)})
            if outliers:
                raise ValueError("Heart footprint exceeds existing +/-2.75 x +/-2.25m envelope in "
                                 + name + ": " + json.dumps(outliers[:20]))
            all_heart_pose_bounds[name] = bounds
            pose_report["heart"][name] = {"degrees": degrees, "full_bounds_godot": bounds}
    finally:
        baffle.rotation_euler = baffle_rest
        cover.rotation_euler = cover_rest
        bpy.context.view_layer.update()

    return {"poses": pose_report,
            "bell_pose_object_radii": all_bell_pose_radii,
            "heart_pose_bounds": all_heart_pose_bounds,
            "bell_rest_bounds_godot": bounds_for(evaluated_points(bell)),
            "heart_rest_bounds_godot": bounds_for(evaluated_points(heart)),
            "mesh_budget": {
                "bell_mesh_count": sum(obj.type == "MESH" for obj in bell),
                "bell_triangles": sum(sum(len(poly.vertices) - 2 for poly in obj.data.polygons)
                                       for obj in bell if obj.type == "MESH"),
                "heart_mesh_count": sum(obj.type == "MESH" for obj in heart),
                "heart_triangles": sum(sum(len(poly.vertices) - 2 for poly in obj.data.polygons)
                                        for obj in heart if obj.type == "MESH"),
            }}


def glb_json(path: Path):
    data = path.read_bytes()
    if len(data) < 20 or data[:4] != b"glTF":
        raise ValueError("Not a GLB2 file: " + str(path))
    magic, version, total = struct.unpack_from("<4sII", data, 0)
    if version != 2 or total != len(data):
        raise ValueError("Invalid GLB header/length: " + str(path))
    cursor = 12
    doc = None
    while cursor + 8 <= len(data):
        length, chunk_type = struct.unpack_from("<II", data, cursor)
        cursor += 8
        chunk = data[cursor:cursor + length]
        cursor += length
        if chunk_type == 0x4E4F534A:
            doc = json.loads(chunk.rstrip(b" \t\r\n\x00").decode("utf-8"))
            break
    if doc is None:
        raise ValueError("GLB has no JSON chunk: " + str(path))
    return doc


def tree_summary(doc):
    nodes = doc.get("nodes", [])
    by_index = {index: node for index, node in enumerate(nodes)}
    children = set(child for node in nodes for child in node.get("children", []))
    roots = [index for index in range(len(nodes)) if index not in children]
    def walk(index, depth=0):
        node = by_index[index]
        rows = ["  " * depth + str(node.get("name", "<unnamed>"))]
        for child in node.get("children", []):
            rows.extend(walk(child, depth + 1))
        return rows
    return {"node_count": len(nodes), "mesh_count": len(doc.get("meshes", [])),
            "material_count": len(doc.get("materials", [])), "image_count": len(doc.get("images", [])),
            "nodes": nodes, "hierarchy_lines": [line for index in roots for line in walk(index)]}


def verify_glb_parentage(doc, expected_parent):
    nodes = doc.get("nodes", [])
    by_index = {index: node for index, node in enumerate(nodes)}
    actual_parent = {}
    for index, node in enumerate(nodes):
        for child in node.get("children", []):
            if child in actual_parent:
                raise ValueError("GLB node has more than one parent: " + str(by_index[child].get("name")))
            actual_parent[child] = node.get("name", f"<unnamed:{index}>")
    names_to_indices = {node.get("name"): index for index, node in enumerate(nodes)}
    mismatches = {}
    for child_name, parent_name in expected_parent.items():
        child_index = names_to_indices.get(child_name)
        if child_index is None:
            mismatches[child_name] = {"expected_parent": parent_name, "actual_parent": None,
                                      "reason": "missing_node"}
            continue
        actual = actual_parent.get(child_index)
        if actual != parent_name:
            mismatches[child_name] = {"expected_parent": parent_name, "actual_parent": actual}
    if mismatches:
        raise ValueError("GLB semantic parentage mismatch: " + json.dumps(mismatches, sort_keys=True))
    return {"checked_node_count": len(expected_parent), "parentage": expected_parent}


def verify_core_color0(doc):
    nodes = doc.get("nodes", [])
    core = next((node for node in nodes if node.get("name") == "HeartAnatomyCore"), None)
    if core is None or "mesh" not in core:
        raise ValueError("Heart GLB has no HeartAnatomyCore mesh node")
    mesh = doc.get("meshes", [])[core["mesh"]]
    primitives = mesh.get("primitives", [])
    if len(primitives) != 1:
        raise ValueError("HeartAnatomyCore must export as exactly one material primitive")
    attrs = primitives[0].get("attributes", {})
    color_accessor = attrs.get("COLOR_0")
    if color_accessor is None:
        raise ValueError("Heart GLB omitted authored linear vertex COLOR_0")
    accessors = doc.get("accessors", [])
    color_count = accessors[color_accessor].get("count")
    position_count = accessors[attrs["POSITION"]].get("count")
    if color_count != 1106 or position_count != 1106 or color_count != position_count:
        raise ValueError(f"Heart COLOR_0/vertex count mismatch: {color_count} vs {position_count}")
    material_index = primitives[0].get("material")
    pbr = doc.get("materials", [])[material_index].get("pbrMetallicRoughness", {})
    base_color = pbr.get("baseColorFactor", [1.0, 1.0, 1.0, 1.0])
    roughness = float(pbr.get("roughnessFactor", 1.0))
    metallic = float(pbr.get("metallicFactor", 1.0))
    if any(abs(float(a) - b) > 1e-5 for a, b in zip(base_color, (1.0, 1.0, 1.0, 1.0))):
        raise ValueError("HeartAnatomyCore base material is not neutral white for linear COLOR_0")
    if abs(roughness - 0.42) > 1e-4 or metallic > 0.001:
        raise ValueError("HeartAnatomyCore PBR material differs from source roughness/metal contract")
    return {"color_attribute":"COLOR_0", "accessor_count":color_count,
            "base_color_factor":base_color, "roughness_factor":roughness,
            "metallic_factor":metallic, "color_space":"linear"}


def export_asset(v1, collection, root_obj, staged_path):
    objects = list(collection.all_objects)
    for obj in bpy.context.selected_objects:
        obj.select_set(False)
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = root_obj
    bpy.ops.export_scene.gltf(filepath=str(staged_path), export_format="GLB",
        use_selection=True, use_active_scene=True, export_apply=True, export_yup=True,
        export_animations=False, export_cameras=False, export_lights=False,
        export_materials="EXPORT", export_image_format="AUTO",
        export_vertex_color="ACTIVE", export_all_vertex_colors=False)
    doc = glb_json(staged_path)
    summary = tree_summary(doc)
    names = {node.get("name") for node in summary["nodes"]}
    if summary["image_count"] != 0:
        raise ValueError("Export unexpectedly embeds an image dependency: " + str(staged_path))
    expected = ({"BellServiceRoot", "Baffle", "Pointer", "RestraintReveal", "RestraintEffigy",
                 "RestraintCuffs", "CrownLoadCable", "CrownLoadEye", "RoofRestraintCollar"}
                if "bell" in staged_path.name else
                {"HeartServiceRoot", "ReturnBranchRecirculate", "ReturnBranchShunted", "ValveWheel",
                 "HeartEyeletRecirculate", "HeartEyeletShunted", "RestraintCuffRecirculate",
                 "RestraintCuffShunted", "RestraintTendonRecirculateTaut",
                 "RestraintTendonRecirculateSlack", "RestraintTendonShuntedTaut",
                 "RestraintTendonShuntedSlack", "OperatedHeartReveal", "HeartRevealCover",
                 "HeartAnatomyCore", "HeartCoronaryVessels", "HeartRestraintHardware"})
    missing = sorted(expected - names)
    if missing:
        raise ValueError("GLB semantic node export missing: " + ", ".join(missing))
    expected_parent = ({
        "BellServiceRoot": None,
        "ServiceHousing": "BellServiceRoot", "LoadLink": "BellServiceRoot", "IndexedPlaque": "BellServiceRoot",
        "PlaqueFace": "IndexedPlaque", "PlaqueIndexRing": "IndexedPlaque", "PlaqueIndexMarks": "IndexedPlaque",
        "Baffle": "BellServiceRoot", "BaffleReflector": "Baffle", "BaffleFrame": "Baffle", "BaffleLumen": "Baffle",
        "Pointer": "BellServiceRoot", "PointerNeedle": "Pointer", "PointerAxle": "Pointer",
        "RestraintReveal": "BellServiceRoot", "RestraintEffigy": "RestraintReveal", "RestraintCuffs": "RestraintReveal",
        "CrownLoadCable": "BellServiceRoot", "CrownLoadEye": "BellServiceRoot", "RoofRestraintCollar": "BellServiceRoot",
    } if "bell" in staged_path.name else {
        "HeartServiceRoot": None, "HeartReturnManifold": "HeartServiceRoot", "ManifoldBranchSockets": "HeartServiceRoot",
        "ReturnBranchRecirculate": "HeartServiceRoot", "ReturnPipeRecirculate": "ReturnBranchRecirculate",
        "ReturnPipeRecirculateCollars": "ReturnBranchRecirculate", "ReturnRecirculate": "ReturnBranchRecirculate",
        "RecirculateFlowMarker": "ReturnRecirculate",
        "ReturnBranchShunted": "HeartServiceRoot", "ReturnPipeShunted": "ReturnBranchShunted",
        "ReturnPipeShuntedCollars": "ReturnBranchShunted", "ReturnShunted": "ReturnBranchShunted",
        "ShuntedFlowMarker": "ReturnShunted",
        "ValveWheel": "HeartServiceRoot", "ValveWheelBody": "ValveWheel",
        "ValveWheelIndexCap": "ValveWheel", "ValveWheelLumen": "ValveWheel",
        "HeartAnatomyCore": "HeartServiceRoot", "HeartCoronaryVessels": "HeartServiceRoot",
        "HeartRestraintHardware": "HeartServiceRoot", "HeartEyeletRecirculate": "HeartServiceRoot",
        "HeartEyeletShunted": "HeartServiceRoot", "RestraintCuffRecirculate": "HeartServiceRoot",
        "RestraintCuffShunted": "HeartServiceRoot", "OperatedHeartReveal": "HeartServiceRoot",
        "HeartRevealCover": "HeartServiceRoot", "HeartRevealCoverShell": "HeartRevealCover",
        "RestraintTendonRecirculateTaut": "ReturnBranchRecirculate",
        "RestraintTendonRecirculateSlack": "ReturnBranchRecirculate",
        "RestraintTendonShuntedTaut": "ReturnBranchShunted",
        "RestraintTendonShuntedSlack": "ReturnBranchShunted",
    })
    parentage = verify_glb_parentage(doc, expected_parent)
    color0 = verify_core_color0(doc) if "heart" in staged_path.name else None
    return {"sha256": sha(staged_path), "bytes": staged_path.stat().st_size,
            "tree": summary, "required_nodes": sorted(expected), "semantic_parentage": parentage,
            "export_options": {
                "format": "GLB", "export_yup": True, "use_selection": True,
                "export_apply": True, "export_animations": False,
                "export_cameras": False, "export_lights": False,
                "export_vertex_color": "ACTIVE", "export_all_vertex_colors": False},
            "heart_core_COLOR_0": color0}


def preflight_paths(attempt_name: str):
    if ROOT.resolve() != ROOT.absolute():
        raise RuntimeError("Canonical repository path must not be a symlink")
    for directory in (ART, WORLD, EVIDENCE):
        if directory.is_symlink() or not directory.is_dir():
            raise RuntimeError("Unsafe or missing target directory: " + str(directory))
    for path in (BLEND, BELL_GLB, HEART_GLB):
        if path.exists() or path.is_symlink():
            raise FileExistsError("Refusing to overwrite fresh v2 target: " + str(path))
    for path in (CONTRACT, V1_CONTRACT, V1_SOURCE, V1_BELL, V1_HEART,
                 V1_RECIPE, ART_HELPER, HEART_ANATOMY_HELPER):
        if path.is_symlink() or not path.is_file():
            raise RuntimeError("Missing or unsafe pinned input: " + str(path))
    attempt = EVIDENCE / attempt_name
    if attempt.is_symlink() or not attempt.is_dir():
        raise RuntimeError("Attempt folder must be created before build: " + str(attempt))
    manifest = attempt / PREBUILD_NAME
    if manifest.is_symlink() or not manifest.is_file():
        raise RuntimeError("Attempt-scoped prebuild hash manifest is missing or unsafe: " + str(manifest))
    unexpected = [path.name for path in attempt.iterdir() if path.name != PREBUILD_NAME]
    if unexpected:
        raise FileExistsError("Attempt evidence folder contains prior output: " + str(attempt / unexpected[0]))
    return attempt


def parse_args(argv):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true", help="Explicitly execute the bounded build/export")
    parser.add_argument("--attempt", default="attempt01", help="Fresh external attempt folder name")
    args = parser.parse_args(argv)
    if not args.build:
        parser.error("Refusing implicit output writes; pass --build after parent resource admission")
    if not args.attempt.startswith("attempt") or "/" in args.attempt or ".." in args.attempt:
        parser.error("--attempt must be a safe attemptNN folder name")
    return args


def build(attempt_name: str):
    attempt = preflight_paths(attempt_name)
    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    prebuild_path = attempt / PREBUILD_NAME
    manifest = json.loads(prebuild_path.read_text(encoding="utf-8"))
    if contract.get("state") != "design_contract_before_blender_build":
        raise RuntimeError("Unexpected v2 contract state")
    if manifest.get("contract_sha256") != sha(CONTRACT):
        raise RuntimeError("Prebuild manifest contract hash differs")
    if manifest.get("recipe_sha256") != sha(Path(__file__).resolve()):
        raise RuntimeError("Prebuild manifest recipe hash differs; freeze a new manifest before build")
    if bpy.app.version[:3] != (5, 2, 2):
        raise RuntimeError("Recipe is pinned to Blender 5.2.2 LTS; got " + bpy.app.version_string)

    input_hashes = {
        "part_contract_v2": sha(CONTRACT), "recipe_v2": sha(Path(__file__).resolve()),
        "prebuild_manifest": sha(prebuild_path), "v1_part_contract": sha(V1_CONTRACT),
        "v1_blend": sha(V1_SOURCE), "v1_bell_glb": sha(V1_BELL),
        "v1_heart_glb": sha(V1_HEART), "v1_recipe": sha(V1_RECIPE),
        "build_art_helper": sha(ART_HELPER), "heart_anatomy_helper": sha(HEART_ANATOMY_HELPER),
    }
    expected = manifest.get("inputs_sha256", {})
    if expected != {key: value for key, value in input_hashes.items() if key not in {"prebuild_manifest"}}:
        raise RuntimeError("A pinned source/helper/contract hash changed since prebuild manifest")

    stage_dir = attempt / "staging"
    stage_dir.mkdir()
    stage_blend = stage_dir / "intake_services_v2.blend"
    stage_bell = stage_dir / "intake_bell_service_v2.glb"
    stage_heart = stage_dir / "intake_heart_service_v2.glb"
    start = {
        "schema_version": 1, "candidate_id": "INTAKE-SERVICES-v2",
        "attempt": attempt_name, "state": "started_background_source_export",
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "blender_version": bpy.app.version_string,
        "blender_binary": bpy.app.binary_path,
        "blender_binary_sha256": sha(Path(bpy.app.binary_path)) if Path(bpy.app.binary_path).is_file() else None,
        "input_hashes": input_hashes,
        "stage_targets": [str(stage_blend), str(stage_bell), str(stage_heart)],
        "canonical_targets_remain_absent_until_all_validation_passes": True,
    }
    start_path = attempt / "build-start.json"
    start_path.write_text(json.dumps(start, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    try:
        sys.path.insert(0, str(TOOLS))
        import build_art as art
        import build_intake_services as v1

        scene = art.setup()
        scene.name = "Intake Service Accessories v2"
        scene["nc_asset_family"] = "intake_services_v2"
        scene["nc_source_recipe"] = "tools/build_intake_services_v2.py"
        scene["nc_axis_contract"] = "Blender Z up, front -Y; GLB Y up; no runtime compensation"

        materials = {
            "iron": art.material("ServiceIron - Restraint Cast Iron", MATERIAL_COLORS["iron"], metal=0.58, rough=0.78),
            "brass": art.material("ServiceBrass - Worn Service Brass", MATERIAL_COLORS["brass"], metal=0.66, rough=0.68),
            "ivory": art.material("ServiceIvory - Warm Index Bone", MATERIAL_COLORS["ivory"], metal=0.05, rough=0.72),
            "active": art.material("ActiveReturn - Local Flow Marker", MATERIAL_COLORS["active"], metal=0.18, rough=0.46, emission=0.18),
        }
        heart_oxblood = art.material("HeartOxblood - Linear COLOR_0", "#FFFFFF", metal=0.0, rough=0.42)
        heart_vessel = art.material("HeartVessels - Restrained Oxblood", "#71373D", metal=0.0, rough=0.48)
        heart_oxblood["nc_service_material_id"] = "heart_oxblood_vertex_color"
        heart_vessel["nc_service_material_id"] = "heart_oxblood_vessels"
        for key, material in materials.items():
            material["nc_service_material_id"] = key

        spec = importlib.util.spec_from_file_location("intake_heart_anatomy_v2", HEART_ANATOMY_HELPER)
        if spec is None or spec.loader is None:
            raise RuntimeError("Could not load pinned root-owned heart anatomy generator")
        anatomy_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(anatomy_module)
        anatomy_witness = anatomy_module.validate()

        bell_collection = bpy.data.collections.new("NC_INTAKE_BELL_SERVICE_V2")
        heart_collection = bpy.data.collections.new("NC_INTAKE_HEART_SERVICE_V2")
        scene.collection.children.link(bell_collection)
        scene.collection.children.link(heart_collection)
        bell_root = v1.build_bell_service(bell_collection, materials)
        heart_root = v1.build_heart_service(heart_collection, materials)
        build_bell_v2(v1, bell_collection, materials, bell_root)
        _, anatomy_report = build_heart_v2(v1, heart_collection, materials, heart_root,
                                           heart_oxblood, heart_vessel, anatomy_module)
        all_objects = list(bell_collection.all_objects) + list(heart_collection.all_objects)
        for obj in all_objects:
            obj["nc_asset_source"] = "tools/build_intake_services_v2.py"
        bpy.context.view_layer.update()

        geometry_report = validate_geometry(contract, bell_collection, heart_collection)
        art.sanitize_source_paths(bpy)
        source_objects = [object_record(obj) for obj in sorted(all_objects, key=lambda item: item.name)]
        triangles_by_asset = {}
        for label, collection in (("bell", bell_collection), ("heart", heart_collection)):
            triangles_by_asset[label] = sum(
                sum(len(poly.vertices) - 2 for poly in obj.data.polygons)
                for obj in collection.all_objects if obj.type == "MESH")
        source_materials = sorted({slot.material.name for obj in all_objects if obj.type == "MESH"
                                   for slot in obj.material_slots if slot.material})

        bpy.ops.wm.save_as_mainfile(filepath=str(stage_blend), compress=False, check_existing=False)
        art.sanitize_source_paths(bpy)
        bell_export = export_asset(v1, bell_collection, bell_root, stage_bell)
        heart_export = export_asset(v1, heart_collection, heart_root, stage_heart)

        # Decode and verify node names/hierarchy before exposing the new paths.
        for name, export in (("bell", bell_export), ("heart", heart_export)):
            if export["tree"]["mesh_count"] > 20:
                raise ValueError(name + " GLB mesh count exceeds 20")
        for destination in (BLEND, BELL_GLB, HEART_GLB):
            if destination.exists() or destination.is_symlink():
                raise FileExistsError("Refusing to overwrite v2 output created during build: " + str(destination))
        shutil.copy2(stage_blend, BLEND)
        shutil.copy2(stage_bell, BELL_GLB)
        shutil.copy2(stage_heart, HEART_GLB)
        if sha(BLEND) != sha(stage_blend) or sha(BELL_GLB) != sha(stage_bell) or sha(HEART_GLB) != sha(stage_heart):
            raise IOError("Canonical v2 output hash differs from its staged source")

        receipt = {
            "schema_version": 1, "candidate_id": "INTAKE-SERVICES-v2",
            "built_utc": datetime.now(timezone.utc).isoformat(),
            "state": "source_and_GLB_exports_written_not_Godot_import_or_visual_acceptance",
            "blender_version": bpy.app.version_string,
            "blender_version_tuple": list(bpy.app.version),
            "blender_binary": bpy.app.binary_path,
            "blender_binary_sha256": start["blender_binary_sha256"],
            "input_hashes": input_hashes,
            "contract_path": str(CONTRACT.relative_to(ROOT.parent)),
            "contract_sha256": sha(CONTRACT),
            "recipe": "tools/build_intake_services_v2.py",
            "source_recipe_sha256": sha(Path(__file__).resolve()),
            "helper_sha256": {"tools/build_art.py": sha(ART_HELPER), "tools/build_intake_services.py": sha(V1_RECIPE)},
            "heart_anatomy_helper": {"path":"tools/intake_heart_anatomy.py",
                                     "sha256":sha(HEART_ANATOMY_HELPER),
                                     "validate_witness":anatomy_witness,
                                     "geometry_report":anatomy_report},
            "axis_conversion_matrix_blender_to_godot": matrix_rows(GLTF_TO_GODOT),
            "export_options": {"format": "GLB", "export_yup": True, "use_selection": True,
                "export_apply": True, "export_animations": False, "export_cameras": False,
                "export_lights": False, "collision": "none; existing hero collision remains authoritative"},
            "collections": {"bell": {"name": bell_collection.name, "root": bell_root.name},
                             "heart": {"name": heart_collection.name, "root": heart_root.name}},
            "source_objects": source_objects,
            "source_materials": source_materials,
            "dependencies": {"linked_libraries": len(bpy.data.libraries),
                "images": [image.name for image in bpy.data.images],
                "packed_images": sum(1 for image in bpy.data.images if image.packed_file),
                "lights": sum(1 for obj in all_objects if obj.type == "LIGHT"),
                "cameras": sum(1 for obj in all_objects if obj.type == "CAMERA"),
                "authoring_objects_other_than_mesh_or_empty": [obj.name for obj in all_objects if obj.type not in {"MESH", "EMPTY"}]},
            "geometry_validation": geometry_report,
            "outputs": {
                "source": {"path": str(BLEND.relative_to(ROOT)), "sha256": sha(BLEND), "bytes": BLEND.stat().st_size,
                           "staged_sha256": sha(stage_blend)},
                "bell_glb": {"path": str(BELL_GLB.relative_to(ROOT)), "sha256": sha(BELL_GLB),
                             "bytes": BELL_GLB.stat().st_size, "source_triangles": triangles_by_asset["bell"], **bell_export},
                "heart_glb": {"path": str(HEART_GLB.relative_to(ROOT)), "sha256": sha(HEART_GLB),
                              "bytes": HEART_GLB.stat().st_size, "source_triangles": triangles_by_asset["heart"], **heart_export},
            },
            "limits": [
                "No render or preview was produced by the source/export recipe.",
                "Decoded GLB node names are file-level evidence only, not a Godot import/runtime proof.",
                "No visual acceptance, gameplay, save-state, performance, or campaign claim is made.",
                "The Y=10.03 map-roof cable endpoint is decorative geometry only; no roof collision is authored.",
            ],
        }
        if (receipt["dependencies"]["linked_libraries"] or receipt["dependencies"]["images"]
                or receipt["dependencies"]["lights"] or receipt["dependencies"]["cameras"]
                or receipt["dependencies"]["authoring_objects_other_than_mesh_or_empty"]):
            raise ValueError("V2 sources must remain self-contained and free of images/lights/cameras/other objects")
        (attempt / "build-receipt.json").write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        start["state"] = "completed_source_and_export_validation"
        start["finished_utc"] = datetime.now(timezone.utc).isoformat()
        (attempt / "build-start.json").write_text(json.dumps(start, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print("INTAKE_SERVICES_V2_BUILD_OK " + json.dumps(receipt["outputs"], sort_keys=True), flush=True)
    except BaseException as exc:
        failure = {"candidate_id": "INTAKE-SERVICES-v2", "attempt": attempt_name,
                   "failed_utc": datetime.now(timezone.utc).isoformat(),
                   "error_type": type(exc).__name__, "error": str(exc),
                   "traceback": traceback.format_exc(),
                   "canonical_targets_present": [str(path) for path in (BLEND, BELL_GLB, HEART_GLB) if path.exists()],
                   "staged_files": [str(path) for path in stage_dir.iterdir()] if stage_dir.exists() else []}
        failure_path = attempt / "build-failure.json"
        if not failure_path.exists():
            failure_path.write_text(json.dumps(failure, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        raise


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--attempt", default="attempt01")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if not args.build:
        raise SystemExit("Refusing implicit output writes; pass --build after parent resource admission")
    if not args.attempt.startswith("attempt") or "/" in args.attempt or ".." in args.attempt:
        raise SystemExit("--attempt must be a safe attemptNN folder name")
    build(args.attempt)


if __name__ == "__main__":
    main()
