"""Readable restraint transfer, derived non-destructively from the v2 service.

Keeps the shared anatomical core unchanged. An opaque hinged shield conceals a
large attached muscle feature; loaded/slack cables and steady pipe-mounted flow
traces communicate the selected circuit without stock, damage or floor changes.
"""
import hashlib
import importlib.util
import json
import math
import shutil
import struct
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT.parent / "work/intake-upgrade-20261104/services/heart-v3"
INPUT = ROOT / "source/art/intake_services_v2.blend"
INPUT_SHA = "7d2a0f8fa9e488da5bcc56bec2b344f18775443a6c0cc4eccb17f8beb4564a50"
SOURCE = ROOT / "source/art/intake_heart_service_v3.blend"
GLB = ROOT / "game/assets/art/world/intake_heart_service_v3.glb"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path, data):
    with path.open("x") as file:
        json.dump(data, file, indent=2)


def xyz(point):
    return (point[0], -point[2], point[1])


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def mesh(obj, vertices, faces, materials=None, material_indices=None):
    data = bpy.data.meshes.new(obj.name + "_v3")
    data.from_pydata(vertices, [], faces)
    data.update()
    for material in (materials if materials is not None else obj.data.materials):
        data.materials.append(material)
    for index, polygon in enumerate(data.polygons):
        polygon.use_smooth = True
        if material_indices is not None:
            polygon.material_index = material_indices[index]
    obj.data = data


def material(name, color, roughness=.78, metal=0, emission=0):
    result = bpy.data.materials.new(name)
    result.use_nodes = True
    result.diffuse_color = (*color, 1)
    node = result.node_tree.nodes.get("Principled BSDF")
    node.inputs["Base Color"].default_value = (*color, 1)
    node.inputs["Roughness"].default_value = roughness
    node.inputs["Metallic"].default_value = metal
    node.inputs["Specular IOR Level"].default_value = .30
    node.inputs["Emission Color"].default_value = (*color, 1)
    node.inputs["Emission Strength"].default_value = emission
    return result


def core_signature(obj):
    data = {"vertices":[list(v.co) for v in obj.data.vertices],
            "faces":[list(p.vertices) for p in obj.data.polygons],
            "colors":[list(c.color) for c in obj.data.color_attributes["Color"].data]}
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def main():
    assert bpy.app.background and bpy.app.version[:3] == (5,2,2)
    attempt = OUT / sys.argv[sys.argv.index("--")+1]
    attempt.mkdir(parents=True, exist_ok=False)
    assert sha(INPUT) == INPUT_SHA
    assert not SOURCE.exists() and not SOURCE.is_symlink() and not GLB.exists() and not GLB.is_symlink()
    contract = {"id":"INTAKE-HEART-SERVICE-v3", "input_sha256":INPUT_SHA,
        "shared_core_unchanged":True, "root_godot":[0,0,0], "front_godot":[0,0,1],
        "cover_pivot_godot":[.58,2.22,.62], "cover_y_degrees":[0,85],
        "cover_closed_width_height":[1.12,.80], "cover_opens":"outward from right hinge",
        "eyelets_godot":[[-.62,2.25,.44],[.62,2.25,.44]],
        "cuffs_godot":[[-2.1,.36,.05],[2.1,.36,.05]],
        "cover_latched_by_existing_operated":True, "flow":"steady surface trace on selected existing pipe; no added lights",
        "body_base_xz_half_extents":[2.75,2.25], "new_collision_or_resources_or_save_fields":False}
    dump(attempt/"contract.json", contract)
    dump(attempt/"start.json", {"recipe_sha256":sha(Path(__file__)),"contract_sha256":sha(attempt/"contract.json")})
    helper = module("intake_v1", ROOT/"tools/build_intake_services.py")
    shapes = module("intake_v2", ROOT/"tools/build_intake_services_v2.py")
    anatomy = module("intake_anatomy", ROOT/"tools/intake_heart_anatomy.py")
    bpy.ops.wm.open_mainfile(filepath=str(INPUT))
    scene = bpy.context.scene
    scene.name = "Intake Heart Service v3"
    scene["nc_asset_family"] = "intake_heart_service_v3"
    scene["nc_source_recipe"] = "tools/build_intake_heart_service_v3.py"
    collection = bpy.data.collections["NC_INTAKE_HEART_SERVICE_V2"]
    collection.name = "NC_INTAKE_HEART_SERVICE_V3"
    keep = set(collection.all_objects)
    for obj in list(bpy.data.objects):
        if obj not in keep:
            bpy.data.objects.remove(obj, do_unlink=True)
    core = bpy.data.objects["HeartAnatomyCore"]
    core_before = core_signature(core)
    flesh = material("Exposed muscle — oxblood", (.27,.047,.055), .72)
    fibers = material("Exposed muscle — sinew", (.46,.15,.13), .76)
    restraint = material("Dark flank restraint iron", (.065,.055,.043), .84, .18)
    shield = material("Opaque split restraint shield", (.34,.29,.20), .86, .06)
    loaded = material("Loaded restraint cable — steady tension witness", (.13,.35,.40), .72, .14, .28)
    slack = material("Released restraint cable", (.11,.065,.047), .84, .10)
    flow = material("Steady return flow — pipe inset", (.72,.34,.075), .68, .12, .42)

    # A closed, folded living-tissue pad attaches to the existing core surface.
    # It is fixed anatomy, not spawned when the operation is completed.
    def skin(x, y):
        t = (y-1.55)/2.1
        radial = math.sin(math.pi*t)**.58
        offset = -.16*(1-t)**2
        width = radial*(.87 if x >= offset else .79)
        theta = math.asin(max(-.99,min(.99,(x-offset)/width)))
        return anatomy.surface(t,theta)[2]
    vertices, faces = [], []
    rings, sectors = 6, 32
    for back in (False,True):
        for row in range(rings+1):
            radius = max(.015,row/rings)
            for col in range(sectors):
                angle = math.tau*col/sectors
                x, y = .49*radius*math.cos(angle), 2.22+.34*radius*math.sin(angle)
                depth = -.025 if back else (.018+.105*(1-radius*radius)+.013*math.sin(7*angle+radius*5)**2)
                vertices.append(xyz((x,y,skin(x,y)+depth)))
    layer = (rings+1)*sectors
    for back in range(2):
        for row in range(rings):
            for col in range(sectors):
                nxt = (col+1)%sectors
                a,b = back*layer+row*sectors+col, back*layer+row*sectors+nxt
                face = (a,b,b+sectors,a+sectors)
                faces.append(face if back else tuple(reversed(face)))
        center = tuple(back*layer+col for col in range(sectors))
        faces.append(tuple(reversed(center)) if back else center)
    for col in range(sectors):
        a,b = rings*sectors+col, rings*sectors+(col+1)%sectors
        faces.append((a,a+layer,b+layer,b))
    flesh_faces = len(faces)
    pad_vertex_count = len(vertices)
    pad_mesh = bpy.data.meshes.new("Pad attachment witness only")
    pad_mesh.from_pydata(vertices, [], faces)
    pad_mesh.calc_loop_triangles()
    pad_triangles = [tuple(t.vertices) for t in pad_mesh.loop_triangles]
    max_fiber_distance = 0.0
    # Short chords hug the living pad, never form detached hoses.
    branches = [
        [(-.34,2.00),(-.25,2.11),(-.10,2.22),(.04,2.33),(.16,2.48)],
        [(.34,2.01),(.22,2.13),(.10,2.24),(.04,2.33)],
        [(-.31,2.36),(-.17,2.31),(-.10,2.22)],
        [(.28,2.42),(.17,2.34),(.10,2.24)],
        [(-.38,2.18),(-.25,2.16),(-.10,2.22)],
        [(.38,2.20),(.23,2.22),(.10,2.24)],
    ]
    for branch in branches:
        points = []
        samples = []
        for segment in range(len(branch)-1):
            p0,p1,p2,p3 = (branch[max(0,segment-1)],branch[segment],branch[segment+1],branch[min(len(branch)-1,segment+2)])
            for sample in range(8):
                t=sample/8
                samples.append(tuple(.5*(2*p1[k]+(-p0[k]+p2[k])*t+(2*p0[k]-5*p1[k]+4*p2[k]-p3[k])*t*t+(-p0[k]+3*p1[k]-3*p2[k]+p3[k])*t*t*t) for k in range(2)))
        samples.append(branch[-1])
        for x, yy in samples:
            radial = min(1,math.sqrt((x/.49)**2+((yy-2.22)/.34)**2))
            angle = math.atan2((yy-2.22)/.34,x/.49)
            # 12mm standoff into a 23mm-radius chord: embed rather than hover.
            z = skin(x,yy)+.030+.105*(1-radial*radial)+.013*math.sin(7*angle+radial*5)**2
            points.append(xyz((x,yy,z)))
        distances = [shapes.nearest_core_surface_distance(p,vertices[:pad_vertex_count],pad_triangles) for p in points]
        max_fiber_distance = max(max_fiber_distance,max(distances))
        assert max_fiber_distance < .020, "Actual pad must embed every sampled 23mm chord by at least 3mm"
        helper.add_tube(vertices,faces,points,[.023]*len(points),8)
    bpy.data.meshes.remove(pad_mesh)
    reveal = bpy.data.objects["OperatedHeartReveal"]
    reveal.location = (0,0,0)
    mesh(reveal,vertices,faces,[flesh,fibers],[0]*flesh_faces+[1]*(len(faces)-flesh_faces))
    cover = bpy.data.objects["HeartRevealCover"]
    cover.location = xyz((.58,2.22,.62))
    shell = bpy.data.objects["HeartRevealCoverShell"]
    shell.location = (0,0,0)
    # Formed oval carapace: not a flat rectangular placard over the organ.
    count=16
    cv=[(-.58,-.085,0),(-.58,.03,0)]
    for depth in (-.015,.03):
        cv.extend((-.58+.56*math.cos(math.tau*i/count),depth,.40*math.sin(math.tau*i/count)) for i in range(count))
    cf=[]
    for i in range(count):
        j=(i+1)%count
        cf.extend(((0,2+i,2+j),(1,2+count+j,2+count+i),(2+i,2+count+i,2+count+j,2+j)))
    mesh(shell,cv,cf,[shield])
    for i,polygon in enumerate(shell.data.polygons):
        polygon.use_smooth = i%3 != 2

    hardware_v, hardware_f = [], []
    for side, suffix in ((-1,"Recirculate"),(1,"Shunted")):
        x = side*.62
        bpy.data.objects["HeartEyelet"+suffix].location = xyz((x,2.25,.44))
        shapes.add_front_torus_at(helper,hardware_v,hardware_f,xyz((x,2.25,.44)),.075,.020,20,6)
        helper.add_tube(hardware_v,hardware_f,[xyz((x,2.25,.28)),xyz((x,2.25,.44))],[.046,.046],8)
        shapes.add_horizontal_torus(hardware_v,hardware_f,xyz((side*2.1,.36,.05)),.145,.025,20,6)
        for pose in ("Taut","Slack"):
            points = [(side*2.1,.36,.05),(side*1.8,.70,.20),(side*1.30,1.30,.32),(x,2.25,.44)]
            if pose == "Slack":
                points = [(side*2.1,.36,.05),(side*1.8,.54,.38),(side*1.4,.62,.58),(side*.95,.98,.62),(x,2.25,.44)]
            vv,ff = helper.tube_geometry([([xyz(p) for p in points],[.055 if pose=="Taut" else .045]*len(points),10)])
            mesh(bpy.data.objects["RestraintTendon"+suffix+pose],vv,ff,[loaded if pose=="Taut" else slack])
        marker = bpy.data.objects["Return"+suffix]
        glow = bpy.data.objects[suffix+"FlowMarker"]
        glow.location = (0,0,0)
        # Existing physical pipe centerline, with the thin luminous inset
        # partially embedded in its front skin (no floating chart arrow).
        points = [(p[0],p[2],-p[1]+.09) for p in helper.heart_branch_points(side)]
        origin = marker.location.copy()
        vv,ff = helper.tube_geometry([([tuple(Vector(xyz(p))-origin) for p in points],[.022]*len(points),8)])
        mesh(glow,vv,ff,[flow])
    mesh(bpy.data.objects["HeartRestraintHardware"],hardware_v,hardware_f,[restraint])
    for obj in keep:
        obj["nc_asset_source"] = "tools/build_intake_heart_service_v3.py"
    bpy.context.view_layer.update()
    poses = []
    for angle in (0,85):
        cover.rotation_euler.z = math.radians(angle)
        bpy.context.view_layer.update()
        points = [obj.matrix_world@v.co for obj in keep if obj.type=="MESH" for v in obj.data.vertices]
        assert all(abs(p.x)<=2.75 and abs(p.y)<=2.25 for p in points)
        poses.append({"cover_degrees":angle,"bounds_blender":[[min(p[i] for p in points) for i in range(3)],[max(p[i] for p in points) for i in range(3)]]})
    eye = Vector(xyz((0,1.55,3.7)))
    target = min((v.co.copy() for v in reveal.data.vertices if abs(v.co.x)<.17 and 2.10<v.co.z<2.3),key=lambda p:(p-eye).length)
    rays = []
    for angle in (0,85):
        cover.rotation_euler.z=math.radians(angle)
        bpy.context.view_layer.update()
        delta=target-eye
        hit=scene.ray_cast(bpy.context.evaluated_depsgraph_get(),eye,delta.normalized(),distance=delta.length+.003)
        rays.append({"angle":angle,"first_hit":hit[4].name if hit[0] else None})
    assert rays[0]["first_hit"]=="HeartRevealCoverShell" and rays[1]["first_hit"]=="OperatedHeartReveal",rays
    cover.rotation_euler.z=0
    assert core_signature(core)==core_before
    bpy.context.view_layer.update()
    staged_source, staged_glb=attempt/SOURCE.name,attempt/GLB.name
    bpy.ops.wm.save_as_mainfile(filepath=str(staged_source),compress=False)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in keep:obj.select_set(True)
    bpy.context.view_layer.objects.active=bpy.data.objects["HeartServiceRoot"]
    bpy.ops.export_scene.gltf(filepath=str(staged_glb),export_format="GLB",use_selection=True,use_active_scene=True,
        export_yup=True,export_extras=True,export_animations=False,export_cameras=False,export_lights=False,
        export_vertex_color="ACTIVE",export_all_vertex_colors=False)
    raw=staged_glb.read_bytes();length,_=struct.unpack_from('<I4s',raw,12);doc=json.loads(raw[20:20+length])
    assert len(doc['scenes'])==1 and len(doc['meshes'])==20 and not doc.get('images')
    pending=list(doc['scenes'][0]['nodes']);reached=set()
    while pending:
        node=pending.pop()
        assert node not in reached
        reached.add(node);pending.extend(doc['nodes'][node].get('children',[]))
    assert len(reached)==len(doc['nodes'])
    core_node=next(n for n in doc['nodes'] if n.get('name')=='HeartAnatomyCore')
    attrs=doc['meshes'][core_node['mesh']]['primitives'][0]['attributes']
    assert doc['accessors'][attrs['COLOR_0']]['count']==1106
    assert sha(INPUT)==INPUT_SHA
    shutil.copy2(staged_source,SOURCE);shutil.copy2(staged_glb,GLB)
    dump(attempt/'receipt.json',{'id':contract['id'],'source_sha256':sha(SOURCE),'glb_sha256':sha(GLB),
        'contract_sha256':sha(attempt/'contract.json'),'core_geometry_colors_sha256':core_before,
        'fiber_max_distance_to_actual_pad_m':max_fiber_distance,'fiber_radius_m':.023,
        'core_unchanged':True,'mesh_count':20,'source_objects':len(keep),'cover_poses':poses,'selected_subject_rays':rays,
        'limits':'Source/export and selected cover-subject rays only; no Godot/native-pixel/feature acceptance'})


if __name__=='__main__':main()
