"""Editable, room-scale Red Door service-bay dressing v8; background Blender only.

All authoring coordinates use the Godot room convention (x, y-up, z-forward).
The GLB contains opaque static meshes only: no lights, cameras, collision or
gameplay nodes. Geometry is batched by room zone and stays clear of authored
interaction faces and the central / stair safe routes.
"""
from __future__ import annotations

import hashlib
import json
import math
import struct
import sys
import zlib
from pathlib import Path

import bpy
from mathutils import Vector


REPO = Path(__file__).resolve().parents[1]
SOURCE = REPO / "source/art/red-door"
SOURCE_BLEND = SOURCE / "red_door_service_bay_v8.blend"
RUNTIME_GLB = REPO / "game/assets/art/world/red_door_bay_v8.glb"
PROVENANCE = SOURCE / "provenance-v8.json"
REFERENCE = REPO.parent / "work/red-door-v0099-20261202/reference/service-bay-v1.png"
REFERENCE_SHA256 = "b7fc7121ac94af108030134c3465527f8ad89340c18206fe31dc8657f64b6575"
V6_SOURCE = SOURCE / "red_door_service_bay_v6.blend"
V6_GLB = REPO / "game/assets/art/world/red_door_bay_v6.glb"
V6_SOURCE_SHA256 = "c6ba4b134276dbf3362f6bfd1f6b04263a01a230b33abdc6b8037b31b087247e"
V6_GLB_SHA256 = "1c1409d34c430b882081998fff9c3ca65a448c94e9673875c5305ae5cd999465"
V7_SOURCE = SOURCE / "red_door_service_bay_v7.blend"
V7_GLB = REPO / "game/assets/art/world/red_door_bay_v7.glb"
V7_SOURCE_SHA256 = "346bfabfd7a1c2e97bc60e8c7358076dbc383aef428e50e67d7963e6d3fc753a"
V7_GLB_SHA256 = "7c5f087e263538420d428dba579def23037df451838f17561249d4483d6cfbb1"
PIXEL_REFERENCES = (
    ("../work/red-door-v0099-20261202/render13-v7-engine-mix/01-elliss-lift.png", "68bc739119e3b07e139369cebee4d1e35d7324c80ee19fe64223bf2916437a99"),
    ("../work/red-door-v0099-20261202/render13-v7-engine-mix/03-breaker-facing.png", "2ee420479cabc8009b4ccd602c304458f9863fd2e161e500226d190acd15f3c9"),
)
# V7/V8 deliberately replace exactly the two flat focal faces that are also
# owned by the existing interaction bodies. V8 preserves their fitted V7
# pivots/extents. These authored AABBs are the only permitted exceptions to
# the matching V6 target-clearance reservations.
REPLACEMENT_VOLUMES = {
    "RadioFace": {
        "pivot_xyz_m": (0.0, 1.24, 5.05),
        "aabb_m": (-0.42, 0.87, 4.77, 0.42, 1.61, 5.33),
        "allowed_reserves": {"radio target body", "radio active face/approach"},
        "front_face_z_m": 5.245,
    },
    "BreakerFace": {
        "pivot_xyz_m": (4.25, 1.92, -7.67),
        "aabb_m": (3.83, 1.55, -7.96, 4.67, 2.29, -7.38),
        "allowed_reserves": {"breaker use faces"},
        "front_face_z_m": -7.43,
    },
}
CLEARANCE_RESERVES = (
    ("radio target body", (-0.275, 0.97, 4.905, 0.275, 1.51, 5.195)),
    ("radio active face/approach", (-0.29, 0.96, 5.195, 0.29, 1.56, 5.50)),
    ("spawn-to-shutter landmark lane", (-1.15, 1.35, 4.68, -0.90, 2.20, 5.20)),
    ("arrival portal opening", (-2.74, 0.00, 5.76, 2.74, 3.36, 5.92)),
    ("shutter leaf/opening", (-3.52, 0.00, -8.18, -0.48, 2.91, -7.96)),
    ("breaker use faces", (3.87, 1.58, -7.76, 5.34, 2.28, -7.62)),
    ("stair walk strip", (4.25, 0.00, -6.85, 5.95, 1.70, -1.30)),
    ("breaker sign face", (3.50, 2.18, -7.80, 5.20, 2.68, -7.30)),
    ("service-lift portal opening", (3.82, 0.00, -6.90, 6.35, 3.48, -6.05)),
    ("lower hatch face", (-5.86, 0.00, 8.52, -3.54, 3.00, 9.50)),
)

# sRGB palette, converted to linear values for Blender's Principled BSDF.
def srgb_channel(value: int) -> float:
    x = value / 255.0
    return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4


def rgb(hex_color: str) -> tuple[float, float, float, float]:
    value = hex_color.lstrip("#")
    return tuple(srgb_channel(int(value[i:i + 2], 16)) for i in (0, 2, 4)) + (1.0,)


def linear_to_srgb_channel(value: float) -> float:
    value = max(0.0, min(1.0, value))
    return 12.92 * value if value <= 0.0031308 else 1.055 * (value ** (1.0 / 2.4)) - 0.055


PALETTE = {
    "Steel": ("#758087", 0.72, 0.43),
    "WornSteel": ("#56544E", 0.74, 0.64),
    "Rust": ("#8D4930", 0.48, 0.78),
    "Bronze": ("#A47D49", 0.76, 0.48),
    "Copper": ("#B87349", 0.78, 0.40),
    "ColdEnamel": ("#4E858C", 0.06, 0.39),
    "DarkIron": ("#252C30", 0.50, 0.72),
    "MachineGreen": ("#466B52", 0.20, 0.72),
    "StencilOrange": ("#D96F32", 0.18, 0.73),
}


SURFACE_IMAGES: dict[str, bpy.types.Image] = {}


def hash01(x: int, y: int, seed: int) -> float:
    """Deterministic integer hash for repeatable authored texture pixels."""
    n = (x * 374761393 + y * 668265263 + seed * 2246822519) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n ^= n >> 16
    return n / 0xFFFFFFFF


def periodic_noise(u: float, v: float, cells: int, seed: int) -> float:
    """Smooth, tileable value noise in [0,1]."""
    px, py = u * cells, v * cells
    x0, y0 = math.floor(px), math.floor(py)
    fx, fy = px - x0, py - y0
    fx = fx * fx * (3.0 - 2.0 * fx)
    fy = fy * fy * (3.0 - 2.0 * fy)
    x1, y1 = x0 + 1, y0 + 1
    a = hash01(x0 % cells, y0 % cells, seed)
    b = hash01(x1 % cells, y0 % cells, seed)
    c = hash01(x0 % cells, y1 % cells, seed)
    d = hash01(x1 % cells, y1 % cells, seed)
    low = a * (1.0 - fx) + b * fx
    high = c * (1.0 - fx) + d * fx
    return low * (1.0 - fy) + high * fy


def make_surface_image(material_name: str) -> bpy.types.Image:
    """Create and pack a small tileable paint/cast/ceramic finish texture."""
    if material_name in SURFACE_IMAGES:
        return SURFACE_IMAGES[material_name]
    base = rgb(PALETTE[material_name][0])[:3]
    size = 128
    pixels = [0.0] * (size * size * 4)
    seed = {"MachineGreen": 17, "WornSteel": 43, "ColdEnamel": 71}[material_name]
    amplitude = {"MachineGreen": 0.13, "WornSteel": 0.12, "ColdEnamel": 0.055}[material_name]
    wear_color = rgb({"MachineGreen": "#8D6D50", "WornSteel": "#96938A", "ColdEnamel": "#77979A"}[material_name])[:3]
    for y in range(size):
        v = y / size
        for x in range(size):
            u = x / size
            coarse = periodic_noise(u, v, 5, seed)
            medium = periodic_noise(u, v, 17, seed + 3)
            fine = periodic_noise(u, v, 41, seed + 7)
            grain = (0.50 * coarse + 0.32 * medium + 0.18 * fine - 0.5) * 2.0
            worn = max(0.0, periodic_noise(u, v, 9, seed + 13) - 0.73) * 0.20
            grain *= amplitude
            i = (y * size + x) * 4
            for channel in range(3):
                value = base[channel] * (1.0 + grain)
                value = value * (1.0 - worn) + wear_color[channel] * worn
                # Generated image bytes are exported as sRGB PNG. Re-encode
                # this computed linear shader color before it enters that byte
                # image, so Godot's sRGB decode restores the intended palette.
                pixels[i + channel] = linear_to_srgb_channel(value)
            pixels[i + 3] = 1.0
    image = bpy.data.images.new("RedDoor_" + material_name + "_TiledSurface_128", width=size, height=size, alpha=False)
    image.pixels.foreach_set(pixels)
    image.update()
    image.pack()
    SURFACE_IMAGES[material_name] = image
    return image


def mat(name: str) -> bpy.types.Material:
    color, metallic, roughness = PALETTE[name]
    material = bpy.data.materials.new("RedDoor_" + name)
    material.diffuse_color = rgb(color)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = rgb(color)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    if name in {"MachineGreen", "WornSteel", "ColdEnamel"}:
        image_node = material.node_tree.nodes.new("ShaderNodeTexImage")
        image_node.name = "Packed authored surface variation"
        image_node.label = "Subtle tileable wear; no external image"
        image_node.image = make_surface_image(name)
        image_node.interpolation = "Linear"
        uv_node = material.node_tree.nodes.new("ShaderNodeUVMap")
        uv_node.uv_map = "UVMap"
        material.node_tree.links.new(uv_node.outputs["UV"], image_node.inputs["Vector"])
        material.node_tree.links.new(image_node.outputs["Color"], shader.inputs["Base Color"])
    return material


MATERIALS: dict[str, bpy.types.Material] = {}


def blender_xyz(p: Vector | tuple[float, float, float]) -> tuple[float, float, float]:
    """Map project (x,y,z) to Blender's (x,-z,y); export restores Y-up."""
    return (float(p[0]), -float(p[2]), float(p[1]))


def panel_axes(yaw: float, pitch: float):
    """Right/up/normal basis for a slightly tilted player-facing service plate."""
    right = Vector((math.cos(yaw), 0.0, -math.sin(yaw)))
    up = Vector((math.sin(yaw) * math.sin(pitch), math.cos(pitch), math.cos(yaw) * math.sin(pitch)))
    return right, up, right.cross(up).normalized()


def panel_point(center, yaw: float, pitch: float, u: float, v: float, depth: float):
    right, up, normal = panel_axes(yaw, pitch)
    p = Vector(center) + right * u + up * v + normal * depth
    return tuple(p)


class ZoneBatch:
    """One editable mesh per spatial zone, with indexed material faces."""

    def __init__(self, name: str, pivot_xyz_m=(0.0, 0.0, 0.0)):
        self.name = name
        self.pivot = Vector(pivot_xyz_m)
        self.vertices: list[tuple[float, float, float]] = []
        self.faces: list[tuple[int, ...]] = []
        self.material_ids: list[str] = []
        self.smooth: list[bool] = []
        self.primitive_bounds: list[tuple[tuple[float, float, float], tuple[float, float, float]]] = []

    def _append(self, vertices, faces, material: str, smooth_sides: bool = False):
        offset = len(self.vertices)
        points = [tuple(map(float, v)) for v in vertices]
        self.vertices.extend(points)
        self.primitive_bounds.append((
            tuple(min(p[i] for p in points) for i in range(3)),
            tuple(max(p[i] for p in points) for i in range(3)),
        ))
        self.faces.extend(tuple(offset + int(i) for i in face) for face in faces)
        self.material_ids.extend([material] * len(faces))
        self.smooth.extend([smooth_sides] * len(faces))

    def box(self, center, size, material: str):
        cx, cy, cz = center
        sx, sy, sz = (float(v) / 2.0 for v in size)
        verts = [(cx + x * sx, cy + y * sy, cz + z * sz) for x, y, z in (
            (-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
            (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1),
        )]
        faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
                 (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        self._append(verts, faces, material)

    def oriented_box(self, center, size, material: str, yaw: float = 0.0, pitch: float = 0.0):
        c = Vector(center)
        right, up, normal = panel_axes(yaw, pitch)
        sx, sy, sz = (float(v) / 2.0 for v in size)
        verts = []
        for x, y, z in (
            (-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
            (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1),
        ):
            verts.append(tuple(c + right * (x * sx) + up * (y * sy) + normal * (z * sz)))
        faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
                 (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        self._append(verts, faces, material)

    def sloped_slab(self, center_x: float, width: float, z_back: float, z_front: float,
                    y_back: float, y_front: float, thickness: float, material: str):
        """A six-sided shallow work surface, high at the receiver and low at the player."""
        half = width * 0.5
        verts = [
            (center_x - half, y_back, z_back), (center_x + half, y_back, z_back),
            (center_x + half, y_front, z_front), (center_x - half, y_front, z_front),
            (center_x - half, y_back - thickness, z_back),
            (center_x + half, y_back - thickness, z_back),
            (center_x + half, y_front - thickness, z_front),
            (center_x - half, y_front - thickness, z_front),
        ]
        faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
                 (3, 7, 6, 2), (0, 4, 7, 3), (1, 2, 6, 5)]
        self._append(verts, faces, material)

    def beveled_panel(self, center_x: float, center_y: float, z_front: float,
                      width: float, height: float, depth: float, bevel: float,
                      edge_material: str, face_material: str):
        """Eight-corner plate with a real sloped edge catch and a recessed face."""
        half_w, half_h = width * 0.5, height * 0.5
        cut = min(bevel * 0.75, half_w * 0.24, half_h * 0.24)

        def octagon(hw, hh, corner):
            return [(-hw + corner, -hh), (hw - corner, -hh),
                    (hw, -hh + corner), (hw, hh - corner),
                    (hw - corner, hh), (-hw + corner, hh),
                    (-hw, hh - corner), (-hw, -hh + corner)]

        outer_xy = octagon(half_w, half_h, cut)
        inner_hw, inner_hh = half_w - bevel, half_h - bevel
        inner_cut = min(max(0.004, cut - bevel * 0.35), inner_hw * 0.24, inner_hh * 0.24)
        inner_xy = octagon(inner_hw, inner_hh, inner_cut)
        back_z = z_front - depth
        vertices = [(center_x + x, center_y + y, back_z) for x, y in outer_xy]
        vertices.extend((center_x + x, center_y + y, z_front) for x, y in inner_xy)
        faces = [tuple((i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i)) for i in range(8)]
        faces.append(tuple(reversed(range(8))))
        self._append(vertices, faces, edge_material)
        front_vertices = [(center_x + x, center_y + y, z_front) for x, y in inner_xy]
        self._append(front_vertices, [tuple(range(8))], face_material)

    def beam(self, a, b, width: float, height: float, material: str):
        a, b = Vector(a), Vector(b)
        axis = (b - a).normalized()
        up = Vector((0, 1, 0)) - axis * axis.dot(Vector((0, 1, 0)))
        if up.length < 1e-5:
            up = Vector((0, 0, 1)) - axis * axis.dot(Vector((0, 0, 1)))
        up.normalize()
        side = axis.cross(up).normalized()
        center = (a + b) * 0.5
        half_length = (b - a).length * 0.5
        verts = []
        for along, across, vertical in (
            (-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
            (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1),
        ):
            p = center + axis * (along * half_length) + side * (across * width * 0.5) + up * (vertical * height * 0.5)
            verts.append(tuple(p))
        faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
                 (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        self._append(verts, faces, material)

    def cylinder(self, a, b, radius: float, material: str, sides: int = 10):
        """Low-poly tube with real end caps; all dimensions are in meters."""
        a, b = Vector(a), Vector(b)
        axis = (b - a).normalized()
        guide = Vector((0, 1, 0))
        if abs(axis.dot(guide)) > 0.94:
            guide = Vector((1, 0, 0))
        u = axis.cross(guide).normalized()
        v = axis.cross(u).normalized()
        verts = []
        for end in (a, b):
            for i in range(sides):
                angle = math.tau * i / sides
                p = end + radius * (math.cos(angle) * u + math.sin(angle) * v)
                verts.append(tuple(p))
        faces = []
        for i in range(sides):
            j = (i + 1) % sides
            faces.append((i, j, sides + j, sides + i))
        faces.extend([tuple(reversed(range(sides))), tuple(range(sides, 2 * sides))])
        self._append(verts, faces, material, smooth_sides=True)

    def build(self, collection: bpy.types.Collection):
        data = bpy.data.meshes.new(self.name + "_mesh")
        data.from_pydata([blender_xyz(Vector(v) - self.pivot) for v in self.vertices], [], self.faces)
        data.update()
        uv_layer = data.uv_layers.new(name="UVMap")
        tile_meters = 0.52
        for polygon, face in zip(data.polygons, self.faces):
            a, b, c = (Vector(self.vertices[int(i)]) for i in face[:3])
            normal = (b - a).cross(c - a)
            dominant = max(range(3), key=lambda axis: abs(normal[axis]))
            uv_axes = [axis for axis in range(3) if axis != dominant]
            for loop_index, vertex_index in zip(polygon.loop_indices, face):
                point = self.vertices[int(vertex_index)]
                uv_layer.data[loop_index].uv = (point[uv_axes[0]] / tile_meters,
                                                point[uv_axes[1]] / tile_meters)
        used = sorted(set(self.material_ids))
        for name in used:
            data.materials.append(MATERIALS[name])
        slot = {name: i for i, name in enumerate(used)}
        for polygon, material_name, smooth in zip(data.polygons, self.material_ids, self.smooth):
            polygon.material_index = slot[material_name]
            polygon.use_smooth = smooth
        obj = bpy.data.objects.new(self.name, data)
        collection.objects.link(obj)
        obj.location = blender_xyz(self.pivot)
        obj["room_zone"] = self.name
        obj["coordinate_contract"] = "Godot room meters: x right, y up, z forward"
        obj["collision"] = "none; static visual dressing"
        obj["interaction_clearance"] = "out of target hit paths; no gameplay nodes"
        obj["pivot_xyz_m"] = list(self.pivot)
        if self.vertices:
            obj["authored_world_bounds_m"] = [
                [min(v[i] for v in self.vertices) for i in range(3)],
                [max(v[i] for v in self.vertices) for i in range(3)],
            ]
            obj["authored_mesh_local_bounds_m"] = [
                [min(v[i] - self.pivot[i] for v in self.vertices) for i in range(3)],
                [max(v[i] - self.pivot[i] for v in self.vertices) for i in range(3)],
            ]
        return obj


def make_structure(batch: ZoneBatch):
    # Repeated restrained uprights and modest service beams establish the room
    # scale without changing its existing 16 x 20 m shell.
    for x in (-7.42, 7.42):
        for z in (-8.5, -5.0, -1.5, 2.0, 5.5, 8.8):
            batch.box((x, 1.90, z), (0.30, 3.74, 0.34), "WornSteel")
            batch.box((x, 0.28, z), (0.48, 0.34, 0.42), "Rust")
            batch.box((x, 3.52, z), (0.45, 0.22, 0.40), "Steel")
            for y in (0.48, 3.32):
                batch.cylinder((x, y, z + 0.18), (x, y, z + 0.235), 0.045, "Rust", 8)
    # Paired compact top rails, deliberately above the 1.65 m camera/actor.
    for x in (-6.95, 6.95):
        batch.beam((x, 3.60, -9.0), (x, 3.60, 9.0), 0.14, 0.14, "Steel")
        batch.cylinder((x, 3.46, -8.9), (x, 3.46, 8.9), 0.042, "Copper", 8)
    for z in (-6.2, 0.0, 6.2):
        batch.beam((-7.05, 3.56, z), (-6.15, 3.56, z), 0.12, 0.16, "Rust")
        batch.beam((6.15, 3.56, z), (7.05, 3.56, z), 0.12, 0.16, "Rust")

    # Human-scale pump casing and paired pressure lines remain at the left wall.
    batch.cylinder((-7.28, 1.55, -3.0), (-6.72, 1.55, -3.0), 0.42, "WornSteel", 16)
    batch.cylinder((-7.34, 1.55, -3.0), (-7.26, 1.55, -3.0), 0.50, "Rust", 16)
    batch.cylinder((-6.77, 1.55, -3.0), (-6.69, 1.55, -3.0), 0.48, "Rust", 16)
    for i in range(8):
        angle = math.tau * i / 8
        yy, zz = 1.55 + math.cos(angle) * 0.47, -3.0 + math.sin(angle) * 0.47
        batch.cylinder((-7.355, yy, zz), (-7.295, yy, zz), 0.035, "Rust", 8)
    batch.cylinder((-7.1, 1.96, -3.0), (-7.1, 2.80, -3.0), 0.12, "Copper", 12)
    batch.cylinder((-7.1, 2.78, -3.0), (-7.1, 3.30, -3.0), 0.08, "WornSteel", 12)
    batch.cylinder((-7.0, 1.16, -3.0), (-7.0, 0.52, -3.0), 0.10, "Copper", 10)
    batch.beam((-7.1, 2.65, -3.0), (-6.25, 2.65, -3.0), 0.18, 0.18, "Steel")
    for y in (0.62, 2.20, 2.88):
        batch.box((-7.04, y, -3.0), (0.22, 0.09, 0.30), "Rust")

    # Small wall service grille on the opposite side, vanes turned away from
    # the stair controls and the main walking strip.
    batch.box((7.66, 2.12, 1.25), (0.12, 1.15, 1.52), "WornSteel")
    for i in range(7):
        y = 1.70 + i * 0.14
        batch.beam((7.57, y, 0.68), (7.57, y, 1.82), 0.035, 0.045, "Steel")
    batch.box((7.56, 2.12, 1.25), (0.08, 0.08, 1.68), "Rust")

    # Wall-hugging mechanical/copper risers add grounded utility silhouettes.
    for z, radius in ((-0.25, 0.12), (0.16, 0.075), (0.48, 0.055)):
        batch.cylinder((-7.36, 0.24, z), (-7.36, 3.35, z), radius, "Copper", 10)
        for y in (0.72, 1.72, 2.72):
            batch.cylinder((-7.43, y, z), (-7.27, y, z), radius * 1.34, "Rust", 10)

    # Foreground pump assembly introduces readable parallax against the flat
    # left wall, echoing the reference's close pump/pipe silhouette. It remains
    # wholly left of the central route and below the player's camera line.
    pump_start = len(batch.primitive_bounds)
    cx, cy, cz = -6.62, 1.24, 2.88
    batch.box((cx, 0.27, cz), (1.10, 0.42, 0.98), "WornSteel")
    batch.box((cx, 0.52, cz), (0.92, 0.12, 0.82), "Steel")
    batch.cylinder((cx, cy, 2.48), (cx, cy, 3.27), 0.40, "WornSteel", 16)
    batch.cylinder((cx, cy, 3.27), (cx, cy, 3.37), 0.49, "Rust", 16)
    batch.cylinder((cx, cy, 3.37), (cx, cy, 3.41), 0.32, "Steel", 16)
    batch.cylinder((cx, cy, 3.41), (cx, cy, 3.45), 0.15, "WornSteel", 12)
    for i in range(8):
        angle = math.tau * i / 8
        bx, by = cx + math.cos(angle) * 0.43, cy + math.sin(angle) * 0.43
        batch.cylinder((bx, by, 3.36), (bx, by, 3.43), 0.034, "Steel", 8)
    # Open, waist-height guard: an outline only, not a cage across the view.
    for x in (-7.40, -5.94):
        batch.cylinder((x, 0.12, 2.12), (x, 1.16, 2.12), 0.035, "Steel", 8)
        batch.cylinder((x, 0.12, 3.66), (x, 1.16, 3.66), 0.035, "Steel", 8)
    batch.beam((-7.40, 0.96, 2.12), (-5.94, 0.96, 2.12), 0.06, 0.07, "Rust")
    batch.beam((-7.40, 0.96, 3.66), (-5.94, 0.96, 3.66), 0.06, 0.07, "Rust")
    # Copper feed rises at the wall, bends across the casing's rear, then drops.
    batch.cylinder((-7.34, 0.40, 2.78), (-7.34, 2.75, 2.78), 0.085, "Copper", 10)
    batch.cylinder((-7.34, 2.75, 2.78), (-6.63, 2.75, 2.78), 0.085, "Copper", 10)
    batch.cylinder((-6.63, 2.75, 2.78), (-6.63, 1.70, 2.78), 0.075, "Copper", 10)
    batch.cylinder((-6.63, 1.70, 2.78), (-6.63, 1.70, 3.36), 0.075, "Copper", 10)
    for minimum, maximum in batch.primitive_bounds[pump_start:]:
        assert maximum[0] <= -5.80, ("foreground pump crossed reserved route", minimum, maximum)


def make_arrival_portal(batch: ZoneBatch):
    # A near-field lintel makes the entrance read as a lift portal. The paired
    # jambs sit outboard of the radio, spawn-to-door sightline and floor route;
    # the top rails tie directly into the existing side ceiling members.
    for x in (-2.85, 2.85):
        batch.box((x, 1.82, 5.84), (0.14, 3.48, 0.16), "WornSteel")
        batch.box((x, 0.08, 5.84), (0.18, 0.14, 0.34), "Rust")
        batch.box((x, 3.48, 5.84), (0.20, 0.18, 0.24), "Steel")
        for z in (5.72, 5.96):
            batch.cylinder((x, 0.15, z), (x, 0.205, z), 0.034, "Rust", 8)
    # The lintel and its two long outboard ties form one connected head-frame.
    batch.beam((-2.85, 3.64, 5.84), (2.85, 3.64, 5.84), 0.20, 0.18, "WornSteel")
    batch.beam((-2.85, 3.64, 5.84), (-6.95, 3.64, 5.84), 0.12, 0.14, "Steel")
    batch.beam((2.85, 3.64, 5.84), (6.95, 3.64, 5.84), 0.12, 0.14, "Steel")
    # Fine warm seam on the camera-facing lintel edge adds a readable join.
    batch.box((0.0, 3.64, 5.945), (5.48, 0.045, 0.025), "Rust")


def make_shutter_hoist(batch: ZoneBatch):
    # The existing red leaf remains the only shutter leaf. These are fixed
    # side guides, counterweight cables and a compact overhead hoist assembly.
    for x in (-3.91, -0.09):
        batch.box((x, 1.56, -8.03), (0.12, 3.10, 0.13), "Steel")
        batch.box((x, 1.56, -7.94), (0.21, 2.72, 0.05), "Rust")
        batch.cylinder((x, 0.18, -7.90), (x, 3.00, -7.90), 0.035, "Copper", 8)
        for y in (0.30, 0.92, 1.54, 2.16, 2.78):
            batch.cylinder((x, y, -7.84), (x, y, -7.77), 0.045, "Rust", 8)
    batch.beam((-4.28, 3.68, -8.44), (0.28, 3.68, -8.44), 0.16, 0.12, "Rust")
    batch.beam((-4.06, 3.44, -8.42), (0.06, 3.44, -8.42), 0.08, 0.08, "Steel")
    # Open side braces strengthen the fixed hoist silhouette without crossing
    # the leaf, the SERVICE label or the decoy-door opening.
    batch.beam((-4.28, 3.40, -8.42), (-4.56, 3.67, -8.42), 0.07, 0.07, "Copper")
    batch.beam((0.28, 3.40, -8.42), (0.56, 3.67, -8.42), 0.07, 0.07, "Copper")

    # Two fixed sheaves, axle caps and thin cable drops sit outboard of the
    # shutter silhouette rather than covering its moving/articulated surface.
    for x in (-4.12, 0.12):
        batch.cylinder((x, 3.30, -8.28), (x, 3.30, -8.18), 0.24, "WornSteel", 16)
        batch.cylinder((x, 3.30, -8.35), (x, 3.30, -8.26), 0.12, "Rust", 12)
        batch.cylinder((x, 3.30, -8.17), (x, 3.30, -8.10), 0.07, "Rust", 10)
        batch.cylinder((x, 3.06, -8.28), (x, 0.37, -8.28), 0.024, "Copper", 8)
        batch.cylinder((x, 0.37, -8.28), (x, 0.22, -8.28), 0.095, "WornSteel", 10)

    # Hoist drive housing is to the right of the false door, clear of the
    # existing SERVICE label and its center sightline.
    batch.box((-4.42, 2.82, -8.10), (0.48, 0.72, 0.36), "WornSteel")
    batch.box((-4.42, 2.82, -7.89), (0.38, 0.50, 0.06), "Rust")
    batch.cylinder((-4.66, 2.82, -7.87), (-4.59, 2.82, -7.87), 0.16, "Steel", 12)
    for y in (2.57, 2.82, 3.07):
        batch.cylinder((-4.78, y, -7.85), (-4.72, y, -7.85), 0.036, "Rust", 8)


def make_radio_station(batch: ZoneBatch):
    # Low machine-green console: the live receiver remains the focal insert,
    # while all new geometry stays below or outboard of its body and face.
    batch.box((0.0, 0.34, 5.04), (1.56, 0.60, 0.64), "MachineGreen")
    batch.box((0.0, 0.245, 5.378), (1.40, 0.19, 0.055), "DarkIron")
    batch.box((0.0, 0.244, 5.410), (1.18, 0.055, 0.018), "StencilOrange")
    batch.box((0.0, 0.51, 5.388), (1.40, 0.19, 0.045), "MachineGreen")
    batch.box((0.0, 0.515, 5.414), (0.78, 0.11, 0.012), "DarkIron")
    # Fascia plate and small status/stencil marks face the spawn camera.
    for x, material in ((-0.26, "ColdEnamel"), (-0.09, "StencilOrange"),
                        (0.09, "ColdEnamel"), (0.26, "Bronze")):
        batch.box((x, 0.515, 5.476), (0.08, 0.052, 0.012), material)
    for x in (-0.55, 0.55):
        batch.cylinder((x, 0.56, 5.405), (x, 0.56, 5.445), 0.030, "DarkIron", 10)
        batch.cylinder((x, 0.56, 5.445), (x, 0.56, 5.458), 0.018, "Bronze", 8)

    # Camera-facing sloped machine top, not a tall rear panel. The front apron
    # is low enough to keep the receiver's active face and ray unobstructed.
    batch.sloped_slab(0.0, 1.58, 5.26, 5.75, 0.92, 0.74, 0.075, "MachineGreen")
    batch.beam((-0.75, 0.91, 5.28), (0.75, 0.91, 5.28), 0.045, 0.045, "Steel")
    batch.beam((-0.72, 0.76, 5.73), (0.72, 0.76, 5.73), 0.055, 0.060, "Steel")
    for x in (-0.72, 0.72):
        batch.beam((x, 0.90, 5.32), (x, 0.77, 5.69), 0.035, 0.045, "Steel")
    # Black inset control pad, orange labels and service toggles sit on the
    # sloped top surface, not behind the radio.
    batch.sloped_slab(-0.23, 0.80, 5.34, 5.48, 0.89, 0.84, 0.018, "DarkIron")
    batch.sloped_slab(-0.23, 0.42, 5.355, 5.39, 0.884, 0.871, 0.008, "StencilOrange")
    for x, material in ((-0.48, "Bronze"), (-0.25, "ColdEnamel"), (-0.02, "DarkIron")):
        top_y = 0.92 - (5.43 - 5.26) / (5.75 - 5.26) * (0.92 - 0.74)
        batch.cylinder((x, top_y + 0.008, 5.43), (x, top_y + 0.060, 5.43), 0.026, material, 10)

    # Shallow inset surround: side cheeks, top brow and lower rail frame only
    # the existing live radio face. No green wall or detached wing remains.
    for x in (-0.40, 0.40):
        batch.box((x, 1.255, 5.095), (0.11, 0.60, 0.12), "MachineGreen")
        batch.box((x, 1.255, 5.160), (0.025, 0.52, 0.018), "ColdEnamel")
        for y in (1.03, 1.43):
            batch.cylinder((x, y, 5.164), (x, y, 5.200), 0.028, "DarkIron", 10)
            batch.cylinder((x, y, 5.200), (x, y, 5.214), 0.017, "Bronze", 8)
    batch.box((0.0, 1.645, 5.090), (0.96, 0.075, 0.16), "MachineGreen")
    batch.box((0.0, 1.644, 5.176), (0.62, 0.026, 0.018), "StencilOrange")
    batch.box((0.0, 0.910, 5.115), (0.96, 0.075, 0.15), "Bronze")
    batch.box((0.0, 0.902, 5.198), (0.72, 0.025, 0.018), "DarkIron")

    # Bolted table brackets join the shallow radio surround to the lower
    # console top; all endpoints remain outside the live face AABB.
    for x in (-0.40, 0.40):
        batch.beam((x, 0.93, 5.20), (x, 0.85, 5.31), 0.055, 0.070, "Steel")
        batch.cylinder((x, 0.82, 5.31), (x, 0.86, 5.31), 0.032, "Bronze", 8)

    # Handset cradle is bolted directly to the right-hand worktop, with a
    # black insulated receiver held between two metal uprights.
    batch.box((0.53, 0.837, 5.555), (0.34, 0.038, 0.24), "DarkIron")
    batch.box((0.53, 0.862, 5.555), (0.25, 0.018, 0.16), "Bronze")
    for x in (0.41, 0.65):
        batch.cylinder((x, 0.865, 5.555), (x, 1.105, 5.555), 0.022, "Steel", 8)
    batch.cylinder((0.53, 0.895, 5.555), (0.53, 1.085, 5.555), 0.052, "DarkIron", 12)
    for y in (0.92, 1.06):
        batch.cylinder((0.49, y, 5.555), (0.57, y, 5.555), 0.060, "Copper", 10)
    batch.beam((0.41, 1.09, 5.555), (0.65, 1.09, 5.555), 0.028, 0.032, "Steel")

    # A visible knockout box and short copper drop finish the service join at
    # the right foot; nothing is hidden on a rear green backing slab.
    batch.box((0.77, 0.39, 4.98), (0.20, 0.24, 0.18), "DarkIron")
    batch.box((0.77, 0.39, 5.075), (0.13, 0.15, 0.025), "MachineGreen")
    batch.cylinder((0.77, 0.27, 4.98), (0.77, 0.12, 4.98), 0.034, "Copper", 10)
    batch.cylinder((0.77, 0.12, 4.98), (0.77, 0.08, 5.25), 0.028, "Copper", 8)


def make_radio_surface_details(batch: ZoneBatch):
    # Surface-authored console faceplate: cast bevel ring, painted recessed
    # center, visible fasteners and distinct ceramic/status marks at 640 px.
    batch.beveled_panel(0.0, 0.515, 5.465, 0.92, 0.17, 0.050, 0.028,
                        "WornSteel", "MachineGreen")
    batch.box((0.0, 0.465, 5.472), (0.48, 0.018, 0.010), "DarkIron")
    for x in (-0.34, 0.34):
        for y in (0.465, 0.565):
            batch.cylinder((x, y, 5.467), (x, y, 5.493), 0.020, "Bronze", 10)
    for x in (-0.13, 0.13):
        batch.cylinder((x, 0.515, 5.470), (x, 0.515, 5.510), 0.027, "DarkIron", 10)
        batch.cylinder((x, 0.515, 5.510), (x, 0.515, 5.538), 0.014, "Bronze", 8)

    # A small real pull handle and aged collars make the desk read as serviceable
    # equipment rather than a diffuse slab. It sits low and clear of the route.
    for x in (-0.205, 0.205):
        batch.box((x, 0.335, 5.442), (0.060, 0.090, 0.050), "Steel")
        batch.cylinder((x - 0.026, 0.335, 5.469), (x + 0.026, 0.335, 5.469), 0.038, "Bronze", 10)
    batch.cylinder((-0.175, 0.335, 5.469), (0.175, 0.335, 5.469), 0.024, "WornSteel", 12)


def make_breaker_surface_details(batch: ZoneBatch):
    # Two shallow beveled mounting plates sit behind (never on top of) the
    # game-owned control bodies. Their inset dark centers, ceramic index bars
    # and corner rivets make the authored hardware read as installed.
    for x, y in ((4.25, 1.92), (4.94, 1.86)):
        batch.beveled_panel(x, y, -8.145, 0.64, 0.62, 0.060, 0.060,
                            "WornSteel", "DarkIron")
        batch.box((x, y + 0.205, -8.126), (0.30, 0.048, 0.014), "ColdEnamel")
        batch.box((x, y - 0.205, -8.126), (0.23, 0.026, 0.014), "Bronze")
        for sx in (-0.26, 0.26):
            for sy in (-0.24, 0.24):
                batch.cylinder((x + sx, y + sy, -8.143),
                               (x + sx, y + sy, -8.112), 0.022, "Bronze", 10)

    # Oxide-dark washers and worn bronze ferrules are attached to the three
    # outboard decorative disconnects, safely beyond the live breaker faces.
    for x in (5.46, 5.72, 5.98):
        batch.cylinder((x, 2.16, -8.382), (x, 2.16, -8.326), 0.063, "WornSteel", 12)
        batch.cylinder((x, 2.16, -8.326), (x, 2.16, -8.305), 0.047, "Bronze", 10)
        tip_x, tip_y = x + 0.065, 2.37
        batch.cylinder((tip_x, tip_y, -8.382), (tip_x, tip_y, -8.330), 0.046, "WornSteel", 12)
        batch.cylinder((tip_x, tip_y, -8.330), (tip_x, tip_y, -8.307), 0.036, "Bronze", 10)


PIXEL_GLYPHS = {
    "R": ("110", "101", "110", "101", "101"),
    "X": ("101", "101", "010", "101", "101"),
    "0": ("110", "101", "101", "101", "110"),
    "3": ("110", "001", "010", "001", "110"),
    "I": ("111", "010", "010", "010", "111"),
    "N": ("101", "111", "111", "111", "101"),
    "T": ("111", "010", "010", "010", "010"),
    "A": ("010", "101", "111", "101", "101"),
    "K": ("101", "110", "100", "110", "101"),
    "E": ("111", "100", "110", "100", "111"),
}


def pixel_text(batch: ZoneBatch, text: str, center_x: float, center_y: float,
               front_z: float, material: str, cell: float, gap: float,
               depth: float = 0.006):
    """Emboss a compact 3x5 hard-stencil label as actual beveled-volume bars."""
    assert text and all(character in PIXEL_GLYPHS for character in text), text
    glyph_width = len(PIXEL_GLYPHS[text[0]][0])
    glyph_height = len(PIXEL_GLYPHS[text[0]])
    assert all(len(PIXEL_GLYPHS[character][0]) == glyph_width
               and len(PIXEL_GLYPHS[character]) == glyph_height for character in text)
    advance = glyph_width * cell + gap
    total_width = len(text) * glyph_width * cell + (len(text) - 1) * gap
    first_x = center_x - total_width / 2.0
    for character_index, character in enumerate(text):
        pattern = PIXEL_GLYPHS[character]
        for row, values in enumerate(pattern):
            for column, value in enumerate(values):
                if value != "1":
                    continue
                x = first_x + character_index * advance + (column + 0.5) * cell
                y = center_y + ((glyph_height - 1) / 2.0 - row) * cell
                batch.box((x, y, front_z), (cell * 0.86, cell * 0.86, depth), material)


def seven_segment_number(batch: ZoneBatch, digit: str, center_x: float, center_y: float,
                         front_z: float, material: str, cell: float, depth: float = 0.006):
    """Build one bold industrial stencil digit from seven legible metal bars."""
    segments = {
        "0": ("top", "upper_left", "upper_right", "lower_left", "lower_right", "bottom"),
        "3": ("top", "upper_right", "middle", "lower_right", "bottom"),
    }
    assert digit in segments, digit
    half_w = cell * 1.15
    half_h = cell * 1.85
    bar = cell * 0.38
    layout = {
        "top": (0.0, half_h, cell * 1.55, bar),
        "middle": (0.0, 0.0, cell * 1.55, bar),
        "bottom": (0.0, -half_h, cell * 1.55, bar),
        "upper_left": (-half_w, cell * 0.95, bar, cell * 1.48),
        "upper_right": (half_w, cell * 0.95, bar, cell * 1.48),
        "lower_left": (-half_w, -cell * 0.95, bar, cell * 1.48),
        "lower_right": (half_w, -cell * 0.95, bar, cell * 1.48),
    }
    for segment in segments[digit]:
        dx, dy, width, height = layout[segment]
        batch.box((center_x + dx, center_y + dy, front_z), (width, height, depth), material)


def make_radio_face(batch: ZoneBatch):
    """Readable service receiver with bold ID, tactile tuner and localized wear."""
    # V7's exact cast housing, bezel silhouette, named object, pivot and bounds remain.
    batch.box((0.0, 1.24, 4.995), (0.80, 0.68, 0.44), "WornSteel")
    batch.beveled_panel(0.0, 1.24, 5.245, 0.82, 0.72, 0.060, 0.075,
                        "WornSteel", "DarkIron")

    # A safety-orange channel strip carries a legible, raised RX03 callout;
    # it is large stencil geometry, not a texture-only or projected decal.
    batch.box((-0.03, 1.46, 5.255), (0.46, 0.112, 0.014), "StencilOrange")
    pixel_text(batch, "RX03", -0.03, 1.46, 5.267, "DarkIron", cell=0.018, gap=0.028)

    # Deep speaker field with thicker cast-metal ribs reads as a functional grille.
    batch.box((-0.045, 1.205, 5.251), (0.405, 0.275, 0.012), "DarkIron")
    for y in (1.115, 1.158, 1.201, 1.244, 1.287, 1.330):
        batch.beam((-0.22, y, 5.263), (0.13, y, 5.263), 0.014, 0.018, "WornSteel")
    for x in (-0.22, 0.13):
        batch.beam((x, 1.12, 5.263), (x, 1.33, 5.263), 0.010, 0.010, "WornSteel")

    # Local lamp, inset fasteners and a layered rotary channel tuner form a
    # clear accent/control hierarchy without changing the separate use collider.
    batch.box((0.265, 1.39, 5.253), (0.12, 0.12, 0.020), "WornSteel")
    batch.cylinder((0.265, 1.39, 5.263), (0.265, 1.39, 5.282), 0.043, "StencilOrange", 12)
    batch.cylinder((0.265, 1.39, 5.282), (0.265, 1.39, 5.296), 0.030, "StencilOrange", 12)
    for x in (-0.345, 0.345):
        for y in (0.94, 1.54):
            batch.cylinder((x, y, 5.238), (x, y, 5.260), 0.020, "WornSteel", 10)
    for y in (1.05, 1.12):
        batch.cylinder((0.245, y, 5.246), (0.245, y, 5.268), 0.018, "DarkIron", 10)

    # Stacked ferrule, dark hub and orange dial have enough face area to read at
    # the retained 640 px approach view. Rub marks sit only beside the contact edge.
    batch.cylinder((0.255, 1.025, 5.247), (0.255, 1.025, 5.264), 0.078, "WornSteel", 14)
    batch.cylinder((0.255, 1.025, 5.264), (0.255, 1.025, 5.277), 0.064, "DarkIron", 14)
    batch.cylinder((0.255, 1.025, 5.277), (0.255, 1.025, 5.290), 0.052, "StencilOrange", 14)
    batch.box((0.255, 1.049, 5.292), (0.011, 0.030, 0.004), "DarkIron")
    batch.beam((0.333, 0.982, 5.263), (0.386, 1.008, 5.263), 0.010, 0.015, "WornSteel")
    batch.beam((0.333, 1.044, 5.263), (0.384, 1.070, 5.263), 0.010, 0.015, "WornSteel")


def make_breaker_face(batch: ZoneBatch):
    """High-contrast service disconnect with a large label, number and worn pull."""
    # Keep the exact V7 cast-shell silhouette, pivot, named mesh and world extents.
    batch.box((4.25, 1.92, -7.705), (0.80, 0.48, 0.47), "WornSteel")
    batch.beveled_panel(4.25, 1.92, -7.43, 0.82, 0.50, 0.060, 0.060,
                        "WornSteel", "DarkIron")

    # Replacing the uniform cyan fill with a dark contact plate makes the orange
    # intake stripe, raised stencil and exposed edge metal separate at 640 px.
    batch.box((4.25, 2.075, -7.414), (0.60, 0.13, 0.020), "StencilOrange")
    pixel_text(batch, "INTAKE", 4.15, 2.075, -7.398, "DarkIron", cell=0.0125, gap=0.016)
    seven_segment_number(batch, "0", 4.430, 2.075, -7.398, "DarkIron", cell=0.020)
    seven_segment_number(batch, "3", 4.498, 2.075, -7.398, "DarkIron", cell=0.020)
    batch.box((4.25, 1.990, -7.414), (0.57, 0.018, 0.010), "WornSteel")

    # Real steel washer, dark pivot and enamel-orange pull: the shaft and sweep
    # remain entirely within the declared render-only target envelope.
    batch.cylinder((4.25, 1.855, -7.436), (4.25, 1.855, -7.405), 0.095, "WornSteel", 16)
    batch.cylinder((4.25, 1.855, -7.405), (4.25, 1.855, -7.387), 0.071, "DarkIron", 16)
    batch.cylinder((4.25, 1.775, -7.414), (4.25, 1.900, -7.414), 0.028, "StencilOrange", 12)
    batch.cylinder((4.25, 1.900, -7.440), (4.25, 1.900, -7.410), 0.047, "StencilOrange", 12)
    batch.beam((4.16, 1.900, -7.408), (4.34, 1.900, -7.408), 0.040, 0.046, "StencilOrange")

    # Broad contact-rub streaks show where the gloved pull is handled repeatedly.
    for side in (-1, 1):
        batch.beam((4.25 + side * 0.078, 1.802, -7.408),
                   (4.25 + side * 0.145, 1.835, -7.408), 0.012, 0.018, "WornSteel")
    batch.beam((4.25, 1.700, -7.412), (4.25, 1.720, -7.412), 0.010, 0.014, "WornSteel")

    # Four larger, worn-fastener heads visibly clamp the cast lip to its shell.
    for x in (3.91, 4.59):
        for y in (1.72, 2.12):
            batch.cylinder((x, y, -7.432), (x, y, -7.395), 0.021, "WornSteel", 10)


def stair_floor_y(z: float) -> float:
    # Existing collision ramp is centered at y=.44,z=-4.05 and rises toward -z.
    return max(0.0, 0.44 - (z + 4.05) * math.tan(0.19))


def make_stair_and_breaker(batch: ZoneBatch):
    for x in (3.72, 6.48):
        zs = (-1.35, -2.55, -3.75, -4.95, -6.15, -7.05)
        for z in zs:
            floor = stair_floor_y(z)
            batch.cylinder((x, floor + 0.04, z), (x, floor + 0.95, z), 0.045, "WornSteel", 8)
            batch.cylinder((x - 0.07, floor + 0.12, z), (x + 0.07, floor + 0.12, z), 0.09, "WornSteel", 8)
        batch.cylinder((x, stair_floor_y(-1.35) + 0.95, -1.35),
                       (x, stair_floor_y(-7.05) + 0.95, -7.05), 0.055, "Bronze", 10)
        batch.cylinder((x, stair_floor_y(-1.35) + 0.28, -1.35),
                       (x, stair_floor_y(-7.05) + 0.28, -7.05), 0.028, "WornSteel", 8)

    # Breaker is a backboard/enclosure behind, not in front of, the two authored
    # use targets; no surface overlaps their face or approach corridor.
    batch.box((4.60, 2.40, -8.88), (2.12, 1.50, 0.16), "WornSteel")
    batch.box((4.60, 2.40, -8.775), (1.92, 1.30, 0.055), "WornSteel")
    for x, y in ((4.25, 1.92), (4.94, 1.86)):
        batch.box((x, y, -8.725), (0.47, 0.40, 0.045), "Bronze")
        batch.box((x, y, -8.695), (0.38, 0.30, 0.035), "WornSteel")
        batch.cylinder((x - 0.18, y + 0.12, -8.66), (x - 0.18, y + 0.12, -8.63), 0.025, "ColdEnamel", 8)
        batch.cylinder((x + 0.18, y - 0.12, -8.66), (x + 0.18, y - 0.12, -8.63), 0.025, "WornSteel", 8)
    # Copper conduit exits above the enclosure and stays tight to the wall.
    batch.cylinder((5.55, 2.95, -8.82), (5.55, 3.40, -8.82), 0.055, "WornSteel", 10)
    batch.cylinder((5.55, 3.40, -8.82), (6.40, 3.40, -8.82), 0.055, "WornSteel", 10)
    # Lift bulkhead jambs and cable track sit behind controls and board faces.
    for x in (3.34, 5.86):
        batch.box((x, 1.72, -8.62), (0.16, 3.08, 0.20), "WornSteel")
        batch.box((x, 1.72, -8.49), (0.055, 2.76, 0.035), "ColdEnamel")
    batch.beam((3.30, 3.34, -8.62), (5.90, 3.34, -8.62), 0.12, 0.12, "WornSteel")
    batch.cylinder((6.03, 0.28, -8.54), (6.03, 3.42, -8.54), 0.055, "WornSteel", 10)
    batch.cylinder((6.03, 3.42, -8.54), (6.62, 3.42, -8.54), 0.055, "ColdEnamel", 10)
    # Fine, non-emissive landing trim and small fasteners add a warm/cold
    # material break at close range. All details stay at the board margins;
    # authored levers and prompt faces remain game-owned in front of it.
    for x in (3.69, 5.51):
        batch.box((x, 2.40, -8.695), (0.045, 1.10, 0.035), "Rust")
        for y in (1.82, 2.98):
            batch.cylinder((x, y, -8.68), (x, y, -8.63), 0.032, "Bronze", 8)
    batch.box((5.45, 1.78, -8.685), (0.11, 0.055, 0.025), "Bronze")

    # Outboard power-disconnect bank and bus trunk add real mechanical depth
    # behind the authored controls; the sign and active faces stay in front.
    batch.box((5.80, 2.22, -8.64), (0.46, 1.66, 0.28), "WornSteel")
    batch.box((5.80, 2.22, -8.465), (0.38, 1.46, 0.055), "WornSteel")
    for x in (5.46, 5.72, 5.98):
        batch.box((x, 2.22, -8.425), (0.18, 0.58, 0.075), "Rust")
        batch.box((x, 2.22, -8.378), (0.12, 0.44, 0.035), "ColdEnamel")
        batch.beam((x, 2.16, -8.345), (x + 0.065, 2.37, -8.345), 0.045, 0.045, "Bronze")
        for y in (2.01, 2.43):
            batch.cylinder((x, y, -8.35), (x, y, -8.31), 0.026, "Bronze", 8)
    batch.beam((5.32, 2.72, -8.34), (6.12, 2.72, -8.34), 0.07, 0.06, "Bronze")
    batch.box((6.20, 1.62, -8.55), (0.30, 0.32, 0.22), "WornSteel")
    batch.box((6.20, 1.62, -8.415), (0.20, 0.20, 0.035), "ColdEnamel")
    batch.cylinder((6.16, 1.80, -8.49), (6.16, 3.18, -8.49), 0.035, "WornSteel", 8)
    batch.cylinder((6.16, 3.18, -8.49), (5.98, 3.34, -8.49), 0.035, "WornSteel", 8)
    for x in (5.39, 6.13):
        for y in (1.38, 3.01):
            batch.cylinder((x, y, -8.39), (x, y, -8.34), 0.034, "Bronze", 8)

    # A connected lift head-frame now lands on the adjacent stair rail and
    # fixed breaker bulkhead. No sill or crossbar enters the opening.
    for x in (3.53, 6.65):
        batch.box((x, 1.78, -6.42), (0.12, 3.50, 0.16), "WornSteel")
        batch.box((x, 0.08, -6.42), (0.30, 0.12, 0.34), "Rust")
        for z in (-6.54, -6.30):
            batch.cylinder((x, 0.15, z), (x, 0.205, z), 0.032, "Bronze", 8)
    batch.beam((3.53, 3.61, -6.42), (6.65, 3.61, -6.42), 0.20, 0.20, "WornSteel")
    batch.box((5.09, 3.61, -6.305), (2.90, 0.10, 0.025), "WornSteel")
    batch.box((5.09, 3.61, -6.285), (1.40, 0.025, 0.016), "Bronze")
    # Short boots and bolted plates make the uprights visibly land on the stair
    # structure; the main walk strip begins farther inward at x=4.25.
    batch.beam((3.53, 0.20, -6.42), (3.72, 0.92, -6.15), 0.075, 0.075, "WornSteel")
    batch.beam((6.65, 0.20, -6.42), (6.48, 0.92, -6.15), 0.075, 0.075, "WornSteel")
    # Overhead ties make this portal part of the wall/ceiling frame rather than
    # two isolated posts; they stay above the sign and all active faces.
    batch.beam((3.53, 3.61, -6.42), (3.34, 3.34, -8.62), 0.11, 0.12, "WornSteel")
    batch.beam((6.65, 3.61, -6.42), (6.95, 3.61, -6.42), 0.11, 0.12, "WornSteel")


def make_lower_hatch(batch: ZoneBatch):
    # A flush, cyan-trimmed surround sits behind the actual exit trigger/body.
    # The visible aperture remains open; no extra slab is placed in front.
    x, z = -4.70, 8.34
    batch.box((x, 1.56, z - 0.04), (2.60, 3.08, 0.10), "DarkIron")
    for side in (-1, 1):
        xx = x + side * 1.23
        batch.box((xx, 1.55, z + 0.04), (0.14, 3.00, 0.14), "Steel")
        batch.box((xx - side * 0.045, 1.55, z + 0.125), (0.04, 2.68, 0.025), "ColdEnamel")
        for y in (0.32, 0.62, 2.48, 2.78):
            batch.cylinder((xx, y, z + 0.14), (xx, y, z + 0.19), 0.04, "Bronze", 8)
    batch.box((x, 3.08, z + 0.04), (2.60, 0.16, 0.14), "Steel")
    batch.box((x, 0.08, z + 0.04), (2.56, 0.16, 0.14), "Bronze")
    batch.box((x, 2.98, z + 0.13), (1.84, 0.04, 0.025), "ColdEnamel")


def validate_room_bounds(batches: list[ZoneBatch]):
    all_points = [p for batch in batches for p in batch.vertices]
    assert all_points, "No geometry was authored"
    for x, y, z in all_points:
        assert -7.90 <= x <= 7.90, ("outside room x", (x, y, z))
        assert 0.0 <= y <= 3.82, ("outside room y", (x, y, z))
        assert -9.50 <= z <= 9.50, ("outside room z", (x, y, z))

    # Guard authored target sightlines/clearance; the last coordinate is the
    # front face seen by the player's +Z-facing approach.
    for batch in batches:
        replacement = REPLACEMENT_VOLUMES.get(batch.name)
        for minimum, maximum in batch.primitive_bounds:
            if replacement:
                xmin, ymin, zmin, xmax, ymax, zmax = replacement["aabb_m"]
                assert (minimum[0] >= xmin - 1e-6 and minimum[1] >= ymin - 1e-6 and minimum[2] >= zmin - 1e-6
                        and maximum[0] <= xmax + 1e-6 and maximum[1] <= ymax + 1e-6 and maximum[2] <= zmax + 1e-6), (
                            "replacement escaped its declared target AABB", batch.name, minimum, maximum, replacement["aabb_m"])
            for label, (xmin, ymin, zmin, xmax, ymax, zmax) in CLEARANCE_RESERVES:
                overlaps = (maximum[0] > xmin and minimum[0] < xmax
                            and maximum[1] > ymin and minimum[1] < ymax
                            and maximum[2] > zmin and minimum[2] < zmax)
                if replacement and label in replacement["allowed_reserves"]:
                    continue
                assert not overlaps, (batch.name, label, minimum, maximum)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_glb(path: Path) -> dict:
    data = path.read_bytes()
    magic, version, length = struct.unpack_from("<4sII", data, 0)
    assert magic == b"glTF" and version == 2 and length == len(data)
    chunk_length, chunk_type = struct.unpack_from("<II", data, 12)
    assert chunk_type == 0x4E4F534A
    return json.loads(data[20:20 + chunk_length].decode("utf-8"))


def read_glb_bundle(path: Path) -> tuple[dict, bytes]:
    data = path.read_bytes()
    magic, version, length = struct.unpack_from("<4sII", data, 0)
    assert magic == b"glTF" and version == 2 and length == len(data)
    offset = 12
    document = None
    binary = b""
    while offset < len(data):
        chunk_length, chunk_type = struct.unpack_from("<II", data, offset)
        start = offset + 8
        payload = data[start:start + chunk_length]
        if chunk_type == 0x4E4F534A:
            document = json.loads(payload.decode("utf-8"))
        elif chunk_type == 0x004E4942:
            binary = payload
        offset = start + chunk_length
    assert document is not None
    return document, binary


GLTF_COMPONENT_BYTES = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
GLTF_TYPE_COMPONENTS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT2": 4, "MAT3": 9, "MAT4": 16}


def accessor_payload(gltf: dict, binary: bytes, accessor_index: int) -> tuple[dict, bytes]:
    """Return a tightly packed, accessor-local signature independent of GLB offsets."""
    accessor = gltf["accessors"][accessor_index]
    view = gltf["bufferViews"][accessor["bufferView"]]
    width = GLTF_COMPONENT_BYTES[accessor["componentType"]] * GLTF_TYPE_COMPONENTS[accessor["type"]]
    stride = view.get("byteStride", width)
    start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    payload = b"".join(binary[start + i * stride:start + i * stride + width]
                        for i in range(accessor["count"]))
    assert len(payload) == accessor["count"] * width
    metadata = {key: accessor.get(key) for key in ("componentType", "type", "count", "normalized")}
    return metadata, payload


def node_transform(gltf: dict, name: str) -> dict:
    node = next(node for node in gltf.get("nodes", []) if node.get("name") == name)
    return {key: node.get(key) for key in ("matrix", "translation", "rotation", "scale")}


def mesh_signature(gltf: dict, binary: bytes, name: str) -> dict:
    node = next(node for node in gltf.get("nodes", []) if node.get("name") == name)
    mesh = gltf["meshes"][node["mesh"]]
    primitives = []
    for primitive in mesh["primitives"]:
        attributes = {}
        for semantic, index in sorted(primitive.get("attributes", {}).items()):
            metadata, payload = accessor_payload(gltf, binary, index)
            attributes[semantic] = {"metadata": metadata, "sha256": hashlib.sha256(payload).hexdigest()}
        indices = None
        if "indices" in primitive:
            metadata, payload = accessor_payload(gltf, binary, primitive["indices"])
            indices = {"metadata": metadata, "sha256": hashlib.sha256(payload).hexdigest()}
        material = None
        if "material" in primitive:
            material = gltf["materials"][primitive["material"]].get("name")
        primitives.append({"mode": primitive.get("mode", 4), "attributes": attributes,
                           "indices": indices, "material": material})
    return {"transform": node_transform(gltf, name), "primitives": primitives}


def png_rgb_medians(png: bytes) -> tuple[float, float, float]:
    """Decode embedded 8-bit PNG pixels and return byte-space RGB medians."""
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    offset = 8
    width = height = bit_depth = color_type = interlace = None
    idat = bytearray()
    while offset < len(png):
        chunk_length = struct.unpack_from(">I", png, offset)[0]
        chunk_type = png[offset + 4:offset + 8]
        payload = png[offset + 8:offset + 8 + chunk_length]
        offset += 12 + chunk_length
        if chunk_type == b"IHDR":
            width, height, bit_depth, color_type, _, _, interlace = struct.unpack(">IIBBBBB", payload)
        elif chunk_type == b"IDAT":
            idat.extend(payload)
        elif chunk_type == b"IEND":
            break
    assert bit_depth == 8 and color_type in (2, 6) and interlace == 0, (bit_depth, color_type, interlace)
    channels = 3 if color_type == 2 else 4
    bpp = channels
    row_bytes = width * channels
    raw = zlib.decompress(bytes(idat))
    previous = bytearray(row_bytes)
    channel_values = [[], [], []]
    cursor = 0

    def paeth(a: int, b: int, c: int) -> int:
        p = a + b - c
        pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
        return a if pa <= pb and pa <= pc else (b if pb <= pc else c)

    for _y in range(height):
        filter_type = raw[cursor]
        cursor += 1
        row = bytearray(raw[cursor:cursor + row_bytes])
        cursor += row_bytes
        for i in range(row_bytes):
            left = row[i - bpp] if i >= bpp else 0
            up = previous[i]
            up_left = previous[i - bpp] if i >= bpp else 0
            if filter_type == 1:
                predictor = left
            elif filter_type == 2:
                predictor = up
            elif filter_type == 3:
                predictor = (left + up) // 2
            elif filter_type == 4:
                predictor = paeth(left, up, up_left)
            else:
                assert filter_type == 0, filter_type
                predictor = 0
            row[i] = (row[i] + predictor) & 0xFF
        for x in range(width):
            start = x * channels
            for c in range(3):
                channel_values[c].append(row[start + c])
        previous = row
    medians = []
    for values in channel_values:
        values.sort()
        mid = len(values) // 2
        medians.append((values[mid - 1] + values[mid]) / 2.0 if len(values) % 2 == 0 else float(values[mid]))
    return tuple(medians)


def main():
    SOURCE.mkdir(parents=True, exist_ok=True)
    RUNTIME_GLB.parent.mkdir(parents=True, exist_ok=True)
    assert REFERENCE.is_file(), f"Selected art reference not found: {REFERENCE}"
    assert sha256(REFERENCE) == REFERENCE_SHA256, "Selected art reference changed after inspection"
    for relative, expected_sha in PIXEL_REFERENCES:
        pixel_reference = (REPO / relative).resolve()
        assert pixel_reference.is_file(), f"Inspected render reference not found: {pixel_reference}"
        assert sha256(pixel_reference) == expected_sha, f"Inspected render reference changed: {pixel_reference}"
    assert V6_SOURCE.is_file() and sha256(V6_SOURCE) == V6_SOURCE_SHA256, "Frozen V6 Blender source changed"
    assert V6_GLB.is_file() and sha256(V6_GLB) == V6_GLB_SHA256, "Frozen V6 GLB changed"
    assert V7_SOURCE.is_file() and sha256(V7_SOURCE) == V7_SOURCE_SHA256, "Frozen V7 editable source changed"
    assert V7_GLB.is_file() and sha256(V7_GLB) == V7_GLB_SHA256, "Frozen V7 runtime GLB changed"
    V7_RECEIPT = json.loads((SOURCE / "provenance-v7.json").read_text())
    assert V7_RECEIPT.get("asset_id") == "red_door_bay_v7"
    assert V7_RECEIPT.get("source_sha256") == V7_SOURCE_SHA256
    assert V7_RECEIPT.get("runtime_sha256") == V7_GLB_SHA256
    replace_owned = "--replace-owned" in sys.argv
    outputs = (SOURCE_BLEND, RUNTIME_GLB, PROVENANCE)
    existing = [path for path in outputs if path.exists()]
    if existing:
        assert replace_owned, f"Refusing to overwrite {existing[0]}; rerun only with --replace-owned after confirming this task owns it"
        assert PROVENANCE.is_file(), "Refusing replacement without the existing provenance receipt"
        old = json.loads(PROVENANCE.read_text())
        assert old.get("asset_id") == "red_door_bay_v8" and old.get("reference_sha256") == REFERENCE_SHA256

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.render.film_transparent = False
    collection = bpy.data.collections.new("RedDoor_ServiceBay_Dressing")
    scene.collection.children.link(collection)
    scene["asset_id"] = "red_door_bay_v8"
    scene["authoring_contract"] = "Editable static art dressing around existing red_door.gd room; Godot meter coordinates"
    scene["selected_reference_sha256"] = REFERENCE_SHA256
    scene["inspected_render13_hashes"] = json.dumps([{"path": path, "sha256": digest} for path, digest in PIXEL_REFERENCES])
    scene["declared_clearance_reserves"] = json.dumps([{"name": name, "aabb_m": list(bounds)} for name, bounds in CLEARANCE_RESERVES])
    scene["declared_replacement_volumes"] = json.dumps({
        name: {"pivot_xyz_m": list(spec["pivot_xyz_m"]), "aabb_m": list(spec["aabb_m"]),
               "allowed_reserves": sorted(spec["allowed_reserves"]), "front_face_z_m": spec["front_face_z_m"]}
        for name, spec in REPLACEMENT_VOLUMES.items()
    })
    scene["runtime_scope"] = "Opaque visual meshes only; no collisions, camera, light, animation, shader effects, or gameplay"
    scene["surface_finish_contract"] = "Packed tileable base-color finishes; focal-face label, stripe, number, knob and contact-wear hierarchy uses existing opaque materials; no external texture files or lighting changes"

    MATERIALS.update({name: mat(name) for name in PALETTE})

    batches = [
        ZoneBatch("RD_Structure_And_Pump_Runs"),
        ZoneBatch("RD_Fixed_Shutter_Hoist"),
        ZoneBatch("RD_Radio_Service_Station"),
        ZoneBatch("RD_Stair_Guards_And_Breaker_Backboard"),
        ZoneBatch("RD_Lower_Hatch_Surround"),
        ZoneBatch("RadioFace", REPLACEMENT_VOLUMES["RadioFace"]["pivot_xyz_m"]),
        ZoneBatch("BreakerFace", REPLACEMENT_VOLUMES["BreakerFace"]["pivot_xyz_m"]),
    ]
    make_structure(batches[0])
    make_arrival_portal(batches[0])
    make_shutter_hoist(batches[1])
    make_radio_station(batches[2])
    make_radio_surface_details(batches[2])
    make_stair_and_breaker(batches[3])
    make_breaker_surface_details(batches[3])
    make_lower_hatch(batches[4])
    make_radio_face(batches[5])
    make_breaker_face(batches[6])
    validate_room_bounds(batches)

    # The focal replacement may change surface storytelling, but cannot change
    # either fitted pivot or the exact bounds accepted for V7.
    for name, spec in REPLACEMENT_VOLUMES.items():
        batch = next(batch for batch in batches if batch.name == name)
        current_bounds = [
            [min(vertex[axis] for vertex in batch.vertices) for axis in range(3)],
            [max(vertex[axis] for vertex in batch.vertices) for axis in range(3)],
        ]
        prior = V7_RECEIPT["replacement_mesh_contracts"][name]
        assert tuple(prior["pivot_xyz_m"]) == tuple(spec["pivot_xyz_m"])
        for current_side, prior_side in zip(current_bounds, prior["actual_world_bounds_m"]):
            assert all(abs(a - b) <= 1e-6 for a, b in zip(current_side, prior_side)), (name, current_bounds, prior_side)

    objects = [batch.build(collection) for batch in batches]
    bpy.context.view_layer.update()
    triangles = 0
    surfaces = 0
    for obj in objects:
        obj.data.calc_loop_triangles()
        triangles += len(obj.data.loop_triangles)
        surfaces += len(obj.data.materials)
    assert triangles <= 12_000, triangles
    assert surfaces <= 31, surfaces
    assert surfaces == 31, surfaces
    assert not any(obj.type in {"LIGHT", "CAMERA"} for obj in bpy.data.objects)
    assert all(obj.type == "MESH" for obj in objects)
    assert len(objects) == 7
    assert surfaces == sum(len(obj.data.materials) for obj in objects)

    # The .blend is editable source; GLB includes unchanged V6 dressing plus
    # exactly the two render-only focal replacement meshes.
    bpy.context.preferences.filepaths.save_version = 0
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE_BLEND), compress=True, check_existing=False)
    bpy.ops.export_scene.gltf(
        filepath=str(RUNTIME_GLB), export_format="GLB", use_selection=True,
        export_animations=False, export_cameras=False, export_lights=False,
        export_apply=False, export_yup=True, export_tangents=True,
        export_image_format="AUTO", export_materials="EXPORT", export_extras=True,
    )

    gltf, glb_binary = read_glb_bundle(RUNTIME_GLB)
    v7_gltf, v7_binary = read_glb_bundle(V7_GLB)
    preserved_zone_names = (
        "RD_Structure_And_Pump_Runs", "RD_Fixed_Shutter_Hoist",
        "RD_Radio_Service_Station", "RD_Stair_Guards_And_Breaker_Backboard",
        "RD_Lower_Hatch_Surround",
    )
    for name in preserved_zone_names:
        assert mesh_signature(gltf, glb_binary, name) == mesh_signature(v7_gltf, v7_binary, name), name
    for name in REPLACEMENT_VOLUMES:
        assert node_transform(gltf, name) == node_transform(v7_gltf, name), (name, "focal pivot/transform changed")
    gltf_surfaces = sum(len(mesh.get("primitives", [])) for mesh in gltf.get("meshes", []))
    gltf_triangles = 0
    for mesh in gltf.get("meshes", []):
        for primitive in mesh.get("primitives", []):
            if "indices" in primitive:
                gltf_triangles += gltf["accessors"][primitive["indices"]]["count"] // 3
            else:
                gltf_triangles += gltf["accessors"][primitive["attributes"]["POSITION"]]["count"] // 3
    assert gltf_surfaces <= 31, gltf_surfaces
    assert gltf_surfaces == 31, gltf_surfaces
    assert gltf_triangles <= 12_000, gltf_triangles
    assert gltf_triangles - 9232 <= 3000, (gltf_triangles, 9232)
    assert len(gltf.get("nodes", [])) == 7, gltf.get("nodes")
    gltf_node_names = {node.get("name") for node in gltf.get("nodes", [])}
    assert {"RadioFace", "BreakerFace"} <= gltf_node_names, gltf_node_names
    assert not gltf.get("cameras") and not gltf.get("animations")
    assert all(material.get("alphaMode", "OPAQUE") == "OPAQUE" for material in gltf.get("materials", []))
    assert len(gltf.get("materials", [])) == 9, len(gltf.get("materials", []))
    images = gltf.get("images", [])
    assert len(images) == 3, images
    assert all("bufferView" in image for image in images), images
    assert len(gltf.get("textures", [])) == 3, gltf.get("textures")
    assert all("TEXCOORD_0" in primitive.get("attributes", {})
               for mesh in gltf.get("meshes", []) for primitive in mesh.get("primitives", []))
    textured_materials = [material for material in gltf.get("materials", [])
                          if "baseColorTexture" in material.get("pbrMetallicRoughness", {})]
    assert len(textured_materials) == 3, textured_materials
    texture_medians = []
    for image in images:
        view = gltf["bufferViews"][image["bufferView"]]
        start = view.get("byteOffset", 0)
        end = start + view["byteLength"]
        png = glb_binary[start:end]
        assert len(png) == view["byteLength"] and png.startswith(b"\x89PNG\r\n\x1a\n")
        median = png_rgb_medians(png)
        material_name = image["name"].removeprefix("RedDoor_").split("_TiledSurface_", 1)[0]
        expected_rgb = tuple(int(PALETTE[material_name][0].lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
        assert all(abs(actual - expected) <= 8 for actual, expected in zip(median, expected_rgb)), (material_name, median, expected_rgb)
        texture_medians.append({"material": material_name, "median_rgb_srgb": list(median), "palette_rgb_srgb": list(expected_rgb)})
    assert RUNTIME_GLB.stat().st_size < 2_000_000

    provenance = {
        "asset_id": "red_door_bay_v8",
        "reference_path": "../work/red-door-v0099-20261202/reference/service-bay-v1.png",
        "reference_sha256": REFERENCE_SHA256,
        "reference_role": "visual design reference only; no projected image or copied full-scene geometry",
        "inspected_pixel_references": [{"path": path, "sha256": digest} for path, digest in PIXEL_REFERENCES],
        "builder": "tools/build_red_door_service_bay_v8.py",
        "editable_source": str(SOURCE_BLEND.relative_to(REPO)),
        "runtime_asset": str(RUNTIME_GLB.relative_to(REPO)),
        "coordinate_contract": "Godot room meters: x right, y up, z forward; room x +/-8, floor y=0, ceiling y=3.85, z +/-10",
        "zone_batches": [obj.name for obj in objects],
        "triangle_count_blender": triangles,
        "triangle_count_glb": gltf_triangles,
        "incremental_triangles_over_v6": gltf_triangles - 9232,
        "surface_count_blender": surfaces,
        "surface_count_glb": gltf_surfaces,
        "incremental_surfaces_over_v6": gltf_surfaces - 25,
        "material_count": len(gltf.get("materials", [])),
        "embedded_surface_images": [
            {"name": name, "size_px": [image.size[0], image.size[1]], "packed": bool(image.packed_file)}
            for name, image in SURFACE_IMAGES.items()
        ],
        "embedded_surface_png_medians_srgb": texture_medians,
        "declared_clearance_reserves": [{"name": name, "aabb_m": list(bounds)} for name, bounds in CLEARANCE_RESERVES],
        "geometry_budget_reserve": {
            "triangle_cap": 12000,
            "triangle_reserve": 12000 - gltf_triangles,
            "surface_cap": 31,
            "surface_reserve": 31 - gltf_surfaces,
            "incremental_triangle_cap": 3000,
            "incremental_surface_cap": 6,
        },
        "v6_base": {
            "editable_source": str(V6_SOURCE.relative_to(REPO)),
            "source_sha256": V6_SOURCE_SHA256,
            "runtime_asset": str(V6_GLB.relative_to(REPO)),
            "runtime_sha256": V6_GLB_SHA256,
        },
        "v7_base": {
            "editable_source": str(V7_SOURCE.relative_to(REPO)),
            "source_sha256": V7_SOURCE_SHA256,
            "runtime_asset": str(V7_GLB.relative_to(REPO)),
            "runtime_sha256": V7_GLB_SHA256,
            "triangle_count_glb": V7_RECEIPT["triangle_count_glb"],
            "surface_count_glb": V7_RECEIPT["surface_count_glb"],
        },
        "incremental_triangles_over_v7": gltf_triangles - V7_RECEIPT["triangle_count_glb"],
        "incremental_surfaces_over_v7": gltf_surfaces - V7_RECEIPT["surface_count_glb"],
        "preserved_non_focal_zone_meshes": list(preserved_zone_names),
        "focal_node_transforms_match_v7": True,
        "focal_world_bounds_match_v7": True,
        "replacement_mesh_contracts": {
            name: {
                "node_name": name,
                "pivot_xyz_m": list(spec["pivot_xyz_m"]),
                "declared_world_aabb_m": list(spec["aabb_m"]),
                "allowed_clearance_reserves": sorted(spec["allowed_reserves"]),
                "front_face_z_m": spec["front_face_z_m"],
                "actual_world_bounds_m": [
                    [min(v[i] for v in next(batch for batch in batches if batch.name == name).vertices) for i in range(3)],
                    [max(v[i] for v in next(batch for batch in batches if batch.name == name).vertices) for i in range(3)],
                ],
                "actual_mesh_local_bounds_m": [
                    [min(v[i] - spec["pivot_xyz_m"][i] for v in next(batch for batch in batches if batch.name == name).vertices) for i in range(3)],
                    [max(v[i] - spec["pivot_xyz_m"][i] for v in next(batch for batch in batches if batch.name == name).vertices) for i in range(3)],
                ],
            }
            for name, spec in REPLACEMENT_VOLUMES.items()
        },
        "v8_changes": [
            "preserved all V7 non-focal GLB mesh payloads/material assignments byte-for-byte and preserved both focal node names, transforms, pivots and actual world bounds",
            "authored bold raised RX03 / INTAKE 03 identification, orange service stripes, a tactile tuner, dark inset contrast, fasteners and readable contact-wear patches within the fitted V7 faces",
            "the BreakerFace replaces its uniform cyan face field with dark metal, orange enamel identification and worn-steel edges without adding a material surface",
            "no room layout, lighting, GDScript, interaction bodies, collider or LOS paths changed; native integration is separate",
        ],
        "foreground_pump_max_x_m": -5.80,
        "opaque_only": True,
        "lights_cameras_collisions_animations": "none",
        "authored_clearance": ["radio face and active approach except exact RadioFace replacement AABB", "shutter leaf/opening", "breaker use faces except exact BreakerFace replacement AABB", "stair walk strip", "lower hatch face"],
        "runtime_integration": "not yet verified; parent integration/runtime/art acceptance remains separate",
        "source_sha256": sha256(SOURCE_BLEND),
        "runtime_sha256": sha256(RUNTIME_GLB),
    }
    PROVENANCE.write_text(json.dumps(provenance, indent=2) + "\n")
    print(json.dumps({"source": str(SOURCE_BLEND), "glb": str(RUNTIME_GLB),
                      "triangles": gltf_triangles, "surfaces": gltf_surfaces,
                      "nodes": sorted(gltf_node_names),
                      "materials": len(gltf.get("materials", [])),
                      "texture_medians_srgb": texture_medians,
                      "glb_bytes": RUNTIME_GLB.stat().st_size}, sort_keys=True))


main()
