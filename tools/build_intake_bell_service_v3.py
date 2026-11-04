"""Front-mounted bell mechanism: a source-derived correction to the hidden v2 rig.

Blender 5.2.2 background only. No original/source-v2 writes, renders, or physics.
The original pier niches face inward, so v2's outward service view was blocked.
This version mounts between the piers, below the actual front mouth. It proves
closed/open subject rays against the evaluated ORIGINAL bell before export.
"""
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

REPO = Path(__file__).resolve().parents[1]
EVIDENCE = REPO.parent / "work/intake-upgrade-20261104/services/bell-v3"
V2 = REPO / "source/art/intake_services_v2.blend"
ORIGINAL = REPO / "source/art/skin_bell_v2.blend"
SOURCE = REPO / "source/art/intake_bell_service_v3.blend"
EXPORT = REPO / "game/assets/art/world/intake_bell_service_v3.glb"
PINS = {V2: "7d2a0f8fa9e488da5bcc56bec2b344f18775443a6c0cc4eccb17f8beb4564a50",
        ORIGINAL: "f7a208e8a727df03a079e1e26e0e954c44ed4a6615b862be85f5391ba15fde7a"}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    with path.open("x") as file:
        json.dump(value, file, indent=2)


def xyz(godot):
    x, y, z = godot
    return (x, -z, y)


def root_local(hero):
    return (hero[0], hero[1] - .89, hero[2] - 2.7)


def replace_tubes(obj, paths, helper):
    vertices, faces = helper.tube_geometry(paths)
    mesh = bpy.data.meshes.new(obj.name + "_v3")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    for material in obj.data.materials:
        mesh.materials.append(material)
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    obj.data = mesh


def main():
    assert bpy.app.background and bpy.app.version[:3] == (5, 2, 2)
    attempt = EVIDENCE / sys.argv[sys.argv.index("--") + 1]
    attempt.mkdir(parents=True, exist_ok=False)
    assert not SOURCE.exists() and not EXPORT.exists()
    assert all(digest(path) == pin for path, pin in PINS.items())
    contract = {
        "id": "INTAKE-BELL-SERVICE-v3", "source_inputs": {str(p.relative_to(REPO)): h for p,h in PINS.items()},
        "root_godot": [0, .89, 2.7], "root_yaw_degrees": 0, "front_godot": [0,0,1],
        "baffle_local_godot": [0,2.22,0], "baffle_degrees": [0,75], "pointer_degrees": [0,45],
        "reveal_local_godot": [0,2.27,-.18], "base_radius": 3.3,
        "source_anchor": "Broad ivory mouth front (0,3.54,2.54), Crown pressure collar, 10m roof",
        "no_collision_or_resource_or_codec_changes": True,
        "reason": "Actual v2 Metal witness: original inward-facing niche/pier hid the reveal from its outward control stance",
    }
    write_json(attempt / "contract.json", contract)
    write_json(attempt / "start.json", {"recipe_sha256": digest(Path(__file__)), "contract_sha256": digest(attempt/"contract.json")})
    bpy.ops.wm.open_mainfile(filepath=str(V2))
    scene = bpy.context.scene
    scene.name = "Intake Bell Service v3"
    scene["nc_asset_family"] = "intake_bell_service_v3"
    scene["nc_source_recipe"] = "tools/build_intake_bell_service_v3.py"
    collection = bpy.data.collections["NC_INTAKE_BELL_SERVICE_V2"]
    collection.name = "NC_INTAKE_BELL_SERVICE_V3"
    keep = set(collection.all_objects)
    for obj in list(bpy.data.objects):
        if obj not in keep:
            bpy.data.objects.remove(obj, do_unlink=True)
    root = bpy.data.objects["BellServiceRoot"]
    root.location = xyz((0,.89,2.7))
    root.rotation_euler = (0,0,0)
    baffle = bpy.data.objects["Baffle"]
    baffle.location = xyz((0,2.22,0))
    for obj in baffle.children:
        if obj.type == "MESH":
            for vertex in obj.data.vertices:
                vertex.co.z *= .58/.48
    reveal = bpy.data.objects["RestraintReveal"]
    reveal.location = xyz((0,2.27,-.18))
    for obj in reveal.children:
        if obj.type == "MESH":
            for vertex in obj.data.vertices:
                vertex.co.z *= .36/.42
    spec = importlib.util.spec_from_file_location("intake_v1", REPO/"tools/build_intake_services.py")
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    link_paths = []
    for side in (-1,1):
        # The fixed fork runs BEHIND the subject, not across its face.
        points = [(side*.35,.34,0), (side*.40,.80,-.25), (side*.42,1.42,-.25),
                  (side*.43,2.22,-.25), (side*.43,2.60,-.16)]
        link_paths.append(([xyz(p) for p in points], [.07,.065,.055,.05,.045], 8))
    link_paths.append(([xyz(p) for p in [(-.43,2.22,-.25),(0,2.22,-.25),(0,2.22,0)]], [.035,.035,.035], 8))
    replace_tubes(bpy.data.objects["LoadLink"], link_paths, helper)
    cable = [(-.20,3.34,2.52),(-.16,3.61,1.92),(-.12,4.19,1.72),(-.06,5.39,1.32),
             (0,6.99,.95),(0,8.10,0),(0,9.86,0),(0,10.03,0)]
    replace_tubes(bpy.data.objects["CrownLoadCable"],
                  [([xyz(root_local(p)) for p in cable],[.035,.038,.038,.04,.04,.035,.035,.03],10)], helper)
    bpy.data.objects["CrownLoadEye"].location = xyz(root_local((0,6.99,.95)))
    bpy.data.objects["RoofRestraintCollar"].location = xyz(root_local((0,9.86,0)))
    for obj in keep:
        obj["nc_asset_source"] = "tools/build_intake_bell_service_v3.py"
    bpy.context.view_layer.update()
    pose_bounds = []
    for angle in (0,75):
        baffle.rotation_euler.z = math.radians(angle)
        bpy.context.view_layer.update()
        points = [obj.matrix_world @ v.co for obj in keep if obj.type == "MESH" for v in obj.data.vertices]
        radius = max(math.hypot(p.x,p.y) for p in points)
        assert radius <= 3.3, (angle, radius)
        moving = [obj.matrix_world @ v.co for obj in baffle.children if obj.type == "MESH" for v in obj.data.vertices]
        assert min(p.z for p in moving) > 2.2
        pose_bounds.append({"angle":angle,"radius_max":radius,"baffle_min_y":min(p.z for p in moving)})
    baffle.rotation_euler.z = 0

    # Add evaluated source meshes temporarily for a genuine occlusion witness.
    with bpy.data.libraries.load(str(ORIGINAL), link=False) as (available, target):
        target.scenes = list(available.scenes)
    original_scene = target.scenes[0]
    bpy.context.window.scene = original_scene
    bpy.context.view_layer.update()
    source_proof = []
    for obj in original_scene.objects:
        if obj.type == "MESH":
            copy = obj.copy()
            copy.parent = None
            copy.name = "PROOF::" + obj.name
            scene.collection.objects.link(copy)
            copy.matrix_world = obj.matrix_world.copy()
            source_proof.append(copy)
    bpy.context.window.scene = scene
    bpy.context.view_layer.update()
    eye = Vector(xyz((0,1.55,4.78)))
    effigy = bpy.data.objects["RestraintEffigy"]
    candidates = [effigy.matrix_world @ vertex.co for vertex in effigy.data.vertices
                  if vertex.co.z > .105 and -.27 < vertex.co.x < -.13]
    head = min(candidates, key=lambda point: (point-eye).length)
    rays = []
    for angle in (0,75):
        baffle.rotation_euler.z = math.radians(angle)
        bpy.context.view_layer.update()
        delta = head-eye
        result = scene.ray_cast(bpy.context.evaluated_depsgraph_get(),eye,delta.normalized(),distance=delta.length+.002)
        rays.append({"angle":angle,"first_hit":result[4].name if result[0] else None,
                     "eye_godot":[eye.x,eye.z,-eye.y],"target_godot":[head.x,head.z,-head.y]})
    assert rays[0]["first_hit"] in {"BaffleReflector","BaffleFrame","BaffleLumen"}, rays
    assert rays[1]["first_hit"] == "RestraintEffigy", rays
    baffle.rotation_euler.z = 0
    for obj in list(bpy.data.objects):
        if obj not in keep:
            bpy.data.objects.remove(obj, do_unlink=True)
    for other in list(bpy.data.scenes):
        if other != scene:
            bpy.data.scenes.remove(other)
    bpy.context.window.scene = scene
    bpy.context.view_layer.update()
    assert all(obj.type in {"MESH","EMPTY"} for obj in bpy.data.objects)
    staged_source, staged_glb = attempt/SOURCE.name, attempt/EXPORT.name
    bpy.ops.wm.save_as_mainfile(filepath=str(staged_source), compress=False)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in keep:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.ops.export_scene.gltf(filepath=str(staged_glb), export_format="GLB", use_selection=True,
                             use_active_scene=True, export_yup=True, export_extras=True,
                             export_animations=False, export_cameras=False, export_lights=False)
    import struct
    data = staged_glb.read_bytes()
    length, kind = struct.unpack_from('<I4s', data, 12)
    gltf = json.loads(data[20:20+length])
    assert len(gltf["scenes"]) == 1 and not gltf.get("images")
    assert len(gltf["meshes"]) == 15
    pending = list(gltf["scenes"][0]["nodes"])
    reached = set()
    while pending:
        node = pending.pop()
        assert node not in reached, "Unexpected multiple parents/cycle"
        reached.add(node)
        pending.extend(gltf["nodes"][node].get("children", []))
    assert len(reached) == len(gltf["nodes"])
    import shutil
    shutil.copy2(staged_source, SOURCE)
    shutil.copy2(staged_glb, EXPORT)
    assert all(digest(path) == pin for path,pin in PINS.items())
    write_json(attempt/"receipt.json", {"id":contract["id"],"contract_sha256":digest(attempt/"contract.json"),
        "source_sha256":digest(SOURCE),"glb_sha256":digest(EXPORT),"original_inputs_unchanged":True,
        "source_objects":len(keep),"mesh_count":len(gltf["meshes"]),"poses":pose_bounds,"source_mesh_head_rays":rays,
        "limits":"Source/export + selected original-mesh ray witness only; no Godot import/native pixel/feature acceptance"})


if __name__ == "__main__":
    main()
