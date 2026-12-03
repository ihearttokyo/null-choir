extends Node3D

const Layout = preload("res://scripts/level_data.gd")
const HealingMachinery = preload("res://scripts/healing_machinery.gd")
const Routes = preload("res://scripts/navigation_routes.gd")
const Landmarks = preload("res://scripts/level_landmarks.gd")
const GateArt = preload("res://scripts/gate_art.gd")
const WallArchitecture = preload("res://scripts/wall_architecture.gd")
const IntakePracticals = preload("res://scripts/intake_practicals.gd")
const IntakeMachineryState = preload("res://scripts/intake_machinery.gd")
const INTAKE_SERVICE_SCENES: Dictionary = {
	"skin_bell":"res://assets/art/world/intake_bell_service_v3.glb",
	"siphon_heart":"res://assets/art/world/intake_heart_service_v3.glb"
}
const INTAKE_HEART_FRAME_SCENE: String = "res://assets/art/world/intake_heart_frame_v2.glb"
const PURPOSE_ART = {
	"ammo":"marker_ammo", "health":"marker_health", "armor":"marker_armor",
	"key":"marker_key", "weapon":"marker_weapon", "story":"marker_story",
	"checkpoint":"marker_checkpoint", "exit":"marker_exit"
}
const AMMO_ART = ["marker_ammo","marker_ammo","marker_ammo_shells","marker_ammo_sawtooth","marker_ammo_marrow","marker_ammo_choir"]
var _marker_glyphs: Texture2D
var layout = Layout.new()
var game: Node
var doors: Dictionary = {}
var markers: Dictionary = {}
var machine_lights: Dictionary = {}
var healing_stations: Dictionary = {}
var healing_machinery = HealingMachinery.new()
var gate_presentations: Dictionary = {}
var floor_bodies: Array[StaticBody3D] = []
# Instances retain meshes, not their PackedScene; cache scenes by art ID/path contract.
var _model_scenes: Dictionary = {}
var _threat_stand_resources: Dictionary = {}
var _intake_seven_lamp_practicals: Node3D
var _intake_practicals_reduced: bool = false
var intake_machine_services: Dictionary = {}
var intake_machine_controls: Dictionary = {}

func build(owner_game: Node, index: int) -> bool:
	if not layout.load_level(index):
		return false
	game = owner_game
	_intake_seven_lamp_practicals = null
	_intake_practicals_reduced = _reduced_intake_effects()
	intake_machine_services.clear()
	intake_machine_controls.clear()
	_build_geometry()
	_build_environment()
	_build_scenery()
	Landmarks.build(self,layout)
	for hero in layout.data.heroes:
		var hero_scene_override: String = ""
		if str(layout.data.get("id","")) == "intake" and str(hero.get("id","")) == "siphon_heart":
			hero_scene_override = INTAKE_HEART_FRAME_SCENE
		var hero_root: Node3D = _place_model(hero.id,layout.world_position(hero.cell)+Vector3.UP*hero.get("height",0.0),hero.yaw,[1,1,1],hero_scene_override)
		if hero_root == null:
			return false
		if index == 0 and IntakeMachineryState.IDS.has(hero.id):
			if not _attach_intake_machine_service(hero,hero_root): return false
		if not hero.has("base"): continue
		var base = _box(Vector3(hero.base[0],hero.base[1],hero.base[2]),layout.world_position(hero.cell)+Vector3.UP*(hero.base[1]/2),null,true)
		if hero.get("round",false):
			var cylinder = CylinderShape3D.new()
			cylinder.radius = hero.base[0]/2
			cylinder.height = hero.base[1]
			base.get_child(0).shape = cylinder
		base.name = "LandmarkBase_"+hero.id
		base.rotation.y = deg_to_rad(hero.yaw)
	for spec in layout.data.doors:
		_build_gate(spec)
	for spec in layout.data.pickups + layout.data.interactions:
		if spec.id in game.state.removed:
			continue
		markers[spec.id] = _place_marker(spec)
	# Fixed visible machinery/collision participates in nav AND later safe player/actor placement.
	if not healing_machinery.build(self,game.state.earned_supply):
		layout.load_error=healing_machinery.error
		return false
	_build_healing_practicals()
	refresh_machine_lights()
	if not present_intake_machinery(game.state.intake_machinery):
		layout.load_error = "Intake service visual state cannot bind the saved finite machine modes"
		return false
	_build_navigation()
	return true

func _attach_intake_machine_service(hero: Dictionary, hero_root: Node3D) -> bool:
	var id: String = str(hero.get("id",""))
	var path: String = INTAKE_SERVICE_SCENES.get(id,"")
	if path.is_empty() or not ResourceLoader.exists(path):
		layout.load_error = "Intake machine service asset unavailable for "+id+": "+path
		return false
	var packed: Variant = load(path)
	if not packed is PackedScene:
		layout.load_error = "Intake machine service asset is not a scene for "+id+": "+path
		return false
	var assembly: Variant = packed.instantiate()
	if not assembly is Node3D:
		if assembly is Node: assembly.free()
		layout.load_error = "Intake machine service root must be Node3D for "+id
		return false
	var expected_root: String = "BellServiceRoot" if id == "skin_bell" else "HeartServiceRoot"
	var source_root: Node3D = assembly
	if assembly.name != expected_root:
		# Godot 4.7 imports these GLBs beneath an identity scene wrapper. Bind only
		# the one exact contract root directly below it; no alias/deep-name search.
		if assembly.get_child_count() != 1 or not assembly.get_child(0) is Node3D or assembly.get_child(0).name != expected_root or not _intake_identity_transform(assembly):
			assembly.free()
			layout.load_error = "Intake service "+id+" imported root wrapper violates the exact v2 scene contract"
			return false
		source_root = assembly.get_child(0)
	if not _intake_service_root_transform_is_valid(id,source_root):
		assembly.free()
		layout.load_error = "Intake service "+id+" source root transform differs from its part contract"
		return false
	assembly.name = "IntakeService_"+id
	# Source/export local origin is hero-local; inherit its authored transform once.
	hero_root.add_child(assembly)
	if not assembly.find_children("*","CollisionObject3D",true,false).is_empty():
		assembly.queue_free()
		layout.load_error = "Intake service asset must not add gameplay collision for "+id
		return false
	var roles: Dictionary = {}
	if id == "skin_bell":
		roles = {"housing":"ServiceHousing","load_link":"LoadLink","plaque":"IndexedPlaque","baffle":"Baffle","pointer":"Pointer",
			"restraint_reveal":"RestraintReveal","restraint_effigy":"RestraintEffigy","restraint_cuffs":"RestraintCuffs",
			"crown_load_cable":"CrownLoadCable","crown_load_eye":"CrownLoadEye","roof_restraint_collar":"RoofRestraintCollar"}
	else:
		roles = {"recirculate_branch":"ReturnBranchRecirculate","shunted_branch":"ReturnBranchShunted",
			"wheel":"ValveWheel","recirculate":"ReturnRecirculate","shunted":"ReturnShunted",
			"recirculate_tendon_taut":"RestraintTendonRecirculateTaut","recirculate_tendon_slack":"RestraintTendonRecirculateSlack",
			"shunted_tendon_taut":"RestraintTendonShuntedTaut","shunted_tendon_slack":"RestraintTendonShuntedSlack",
			"recirculate_eyelet":"HeartEyeletRecirculate","shunted_eyelet":"HeartEyeletShunted","restraint_hardware":"HeartRestraintHardware",
			"recirculate_cuff":"RestraintCuffRecirculate","shunted_cuff":"RestraintCuffShunted",
			"anatomy_core":"HeartAnatomyCore","coronary_vessels":"HeartCoronaryVessels",
			"operated_reveal":"OperatedHeartReveal","reveal_cover":"HeartRevealCover","reveal_cover_shell":"HeartRevealCoverShell"}
	for role in roles:
		var part: Node = source_root.find_child(str(roles[role]),true,false)
		if part == null or not part is Node3D:
			assembly.queue_free()
			layout.load_error = "Intake service "+id+" missing Node3D part "+str(roles[role])
			return false
		roles[role] = part
	if id == "skin_bell":
		if roles.pointer == roles.baffle:
			assembly.queue_free()
			layout.load_error = "Intake bell pointer and baffle must be independent semantic parts"
			return false
		if not _intake_service_hierarchy_is_valid(id,source_root,roles):
			assembly.queue_free()
			layout.load_error = "Intake bell service hierarchy violates the source part contract"
			return false
	else:
		if roles.recirculate == roles.shunted or roles.wheel == roles.recirculate or roles.wheel == roles.shunted or roles.recirculate_branch == roles.shunted_branch:
			assembly.queue_free()
			layout.load_error = "Intake heart valve and both return markers must be independent"
			return false
		if not _intake_service_hierarchy_is_valid(id,source_root,roles):
			assembly.queue_free()
			layout.load_error = "Intake heart service hierarchy violates the source part contract"
			return false
		if not _prepare_imported_heart_core_material(roles.anatomy_core):
			assembly.queue_free()
			layout.load_error = "Intake heart anatomy core lacks the exact imported COLOR_0 material contract"
			return false
	var contact: Node3D = roles.pointer if id == "skin_bell" else roles.wheel
	var outward_local: Vector3 = Vector3(0,0,1)
	var outward: Vector3 = hero_root.global_basis * outward_local
	if outward.length_squared() < 0.99:
		assembly.queue_free()
		layout.load_error = "Intake service face transform is not finite for "+id
		return false
	var record: Dictionary = {"id":id,"hero":hero_root,"assembly":assembly,"source_root":source_root,"contact":contact,
		"roles":roles,"outward":outward.normalized(),"rest":{},"tween":null}
	for role in roles:
		record.rest[role] = roles[role].rotation
	var practical := OmniLight3D.new()
	practical.name = "IntakeServiceReveal_"+id
	practical.light_color = Color(1.0,0.62,0.34)
	practical.light_energy = 0.85 if id == "skin_bell" else 0.72
	practical.omni_range = 4.8 if id == "skin_bell" else 3.8
	practical.shadow_enabled = false
	practical.set_meta("practical_source","intake_service_"+id)
	var light_mount: Node3D = roles.baffle if id == "skin_bell" else roles.wheel
	light_mount.add_child(practical)
	intake_machine_services[id] = record
	intake_machine_controls[id] = {"contact":contact,"outward":record.outward,"service":record}
	return true

func _intake_service_hierarchy_is_valid(id: String, assembly: Node3D, roles: Dictionary) -> bool:
	# A copied name in the wrong exported branch is not a bindable animation target.
	# The part contract is deliberately an exact tree, not a fuzzy alias search.
	var expected_parents: Dictionary = {}
	if id == "skin_bell":
		expected_parents = {"housing":assembly,"load_link":assembly,"plaque":assembly,"baffle":assembly,"pointer":assembly,
			"restraint_reveal":assembly,"restraint_effigy":roles.restraint_reveal,"restraint_cuffs":roles.restraint_reveal,
			"crown_load_cable":assembly,"crown_load_eye":assembly,"roof_restraint_collar":assembly}
	else:
		expected_parents = {"recirculate_branch":assembly,"shunted_branch":assembly,"wheel":assembly,
			"recirculate":roles.recirculate_branch,"recirculate_tendon_taut":roles.recirculate_branch,"recirculate_tendon_slack":roles.recirculate_branch,
			"shunted":roles.shunted_branch,"shunted_tendon_taut":roles.shunted_branch,"shunted_tendon_slack":roles.shunted_branch,
			"recirculate_eyelet":assembly,"shunted_eyelet":assembly,"restraint_hardware":assembly,
			"recirculate_cuff":assembly,"shunted_cuff":assembly,
			"anatomy_core":assembly,"coronary_vessels":assembly,"operated_reveal":assembly,"reveal_cover":assembly,
			"reveal_cover_shell":roles.reveal_cover}
	var seen: Dictionary = {assembly.get_instance_id():true}
	for role in roles:
		var part: Variant = roles[role]
		if not part is Node3D or part == assembly or part.get_parent() != expected_parents.get(role): return false
		var instance_id: int = part.get_instance_id()
		if seen.has(instance_id): return false
		seen[instance_id] = true
	return expected_parents.size() == roles.size()

func _intake_identity_transform(node: Node3D) -> bool:
	return node.position.is_equal_approx(Vector3.ZERO) and node.rotation.is_equal_approx(Vector3.ZERO) and node.scale.is_equal_approx(Vector3.ONE)

func _intake_service_root_transform_is_valid(id: String, source_root: Node3D) -> bool:
	if not source_root.scale.is_equal_approx(Vector3.ONE): return false
	if id == "skin_bell":
		return source_root.position.is_equal_approx(Vector3(0,0.89,2.7)) and source_root.rotation.is_equal_approx(Vector3.ZERO)
	return source_root.position.is_equal_approx(Vector3.ZERO) and source_root.rotation.is_equal_approx(Vector3.ZERO)

func _prepare_imported_heart_core_material(core_node: Node) -> bool:
	# Godot's GLTF importer preserves COLOR_0 in the mesh but leaves the active
	# StandardMaterial3D vertex-color switch off. Adapt a per-instance override,
	# never the shared imported mesh/material resource, after exact source checks.
	if not core_node is MeshInstance3D or core_node.mesh == null or core_node.mesh.get_surface_count() < 1: return false
	var core: MeshInstance3D = core_node
	for surface in range(core.mesh.get_surface_count()):
		var arrays: Array = core.mesh.surface_get_arrays(surface)
		if arrays.size() <= Mesh.ARRAY_VERTEX or arrays.size() <= Mesh.ARRAY_COLOR: return false
		var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var colors: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
		if vertices.is_empty() or vertices.size() != colors.size(): return false
		var imported_material: Material = core.get_active_material(surface)
		if not imported_material is StandardMaterial3D: return false
		var source_material: StandardMaterial3D = imported_material
		if source_material.albedo_texture != null or source_material.normal_texture != null or source_material.metallic_texture != null or source_material.roughness_texture != null: return false
		if absf(source_material.albedo_color.r-1.0) > 0.001 or absf(source_material.albedo_color.g-1.0) > 0.001 or absf(source_material.albedo_color.b-1.0) > 0.001 or absf(source_material.metallic) > 0.001 or absf(source_material.roughness-0.42) > 0.01: return false
		var nonwhite: bool = false
		for color in colors:
			for component in [color.r,color.g,color.b,color.a]:
				if not is_finite(component) or component < 0.0 or component > 1.0: return false
			if absf(color.r-1.0) > 0.001 or absf(color.g-1.0) > 0.001 or absf(color.b-1.0) > 0.001: nonwhite = true
		if not nonwhite: return false
		var adapted: StandardMaterial3D = source_material.duplicate() as StandardMaterial3D
		if adapted == null: return false
		adapted.vertex_color_use_as_albedo = true
		adapted.vertex_color_is_srgb = false
		adapted.albedo_color = Color.WHITE
		core.set_surface_override_material(surface,adapted)
		var active: Material = core.get_active_material(surface)
		if not active is StandardMaterial3D: return false
		var active_standard: StandardMaterial3D = active
		if not active_standard.vertex_color_use_as_albedo or active_standard.vertex_color_is_srgb: return false
	return true

func present_intake_machinery(payload: Variant, animate: bool = false) -> bool:
	if not IntakeMachineryState.valid(payload): return false
	if layout.data.get("id","") != "intake": return payload == IntakeMachineryState.fresh()
	for id in IntakeMachineryState.IDS:
		if not intake_machine_services.has(id): return false
		var record: Dictionary = intake_machine_services[id]
		var roles: Dictionary = record.roles
		var rest: Dictionary = record.rest
		var machine: Dictionary = payload.machines[id]
		var mode: String = str(machine.mode)
		var tween: Tween = record.get("tween")
		if tween != null and tween.is_running(): tween.kill()
		record["tween"] = null
		var targets: Dictionary = {}
		if id == "skin_bell":
			targets["baffle"] = rest.baffle + Vector3(0,deg_to_rad(75.0) if mode == "damped" else 0.0,0)
			targets["pointer"] = rest.pointer + Vector3(0,0,deg_to_rad(45.0) if mode == "damped" else 0.0)
			roles.restraint_reveal.visible = true
			roles.restraint_effigy.visible = true
			roles.restraint_cuffs.visible = true
			roles.crown_load_cable.visible = true
			roles.crown_load_eye.visible = true
			roles.roof_restraint_collar.visible = true
		else:
			targets["wheel"] = rest.wheel + Vector3(0,0,deg_to_rad(60.0) if mode == "shunted" else 0.0)
			targets["reveal_cover"] = rest.reveal_cover + Vector3(0,deg_to_rad(85.0) if machine.operated else 0.0,0)
			roles.recirculate_branch.visible = true
			roles.shunted_branch.visible = true
			roles.recirculate.visible = mode == "recirculate"
			roles.shunted.visible = mode == "shunted"
			roles.recirculate_tendon_taut.visible = mode == "recirculate"
			roles.recirculate_tendon_slack.visible = mode == "shunted"
			roles.shunted_tendon_taut.visible = mode == "shunted"
			roles.shunted_tendon_slack.visible = mode == "recirculate"
			for role in ["recirculate_eyelet","shunted_eyelet","restraint_hardware","recirculate_cuff","shunted_cuff","anatomy_core","coronary_vessels","operated_reveal","reveal_cover_shell"]:
				roles[role].visible = true
		if animate and not _reduced_intake_effects() and is_inside_tree():
			var transition: Tween = create_tween()
			transition.set_pause_mode(Tween.TWEEN_PAUSE_BOUND)
			transition.set_parallel(true)
			transition.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
			for role in targets:
				transition.tween_property(roles[role],"rotation",targets[role],0.65)
			record["tween"] = transition
		else:
			for role in targets: roles[role].rotation = targets[role]
	return true

func _build_gate(spec: Dictionary) -> void:
	var removed: bool = spec.id in game.state.removed
	var door: StaticBody3D
	if not removed:
		door = _box(Vector3(spec.size[0],spec.size[1],spec.size[2]), layout.world_position(spec.cell) + Vector3(0,spec.size[1]/2,0), _material(Color(0.14,0.08,0.09)), true)
		door.rotation.y = deg_to_rad(spec.yaw)
		doors[spec.id] = door
	var result: Dictionary = GateArt.create(spec)
	var rig: Variant = result.get("rig")
	var cover: Variant = result.get("cover")
	if not rig is Node3D or not cover is Node3D or rig.get_parent() != null or (cover != rig and not rig.is_ancestor_of(cover)):
		if rig is Node:
			rig.free()
		return # Keep the closed fallback; removed IDs remain a clear/open route.
	if not rig.has_method("hydrate") or not rig.has_method("present_keys") or not rig.has_method("begin_open_visuals") or not rig.has_method("present_removed"):
		rig.free()
		return
	rig.position = layout.world_position(spec.cell)
	rig.rotation.y = deg_to_rad(float(spec.yaw))
	add_child(rig)
	rig.hydrate("blood" in game.state.keys, "ivory" in game.state.keys, removed)
	if removed:
		rig.present_removed()
	else:
		# The original body/collider remains authoritative; only its visual fallback is hidden.
		door.hide()
	gate_presentations[spec.id] = {"rig":rig,"cover":cover,"body":door,"removed":removed}

func refresh_gate_presentations() -> void:
	if game == null or not is_instance_valid(game): return
	var keys: Array = game.state.keys.duplicate()
	for id in gate_presentations:
		var presentation: Dictionary = gate_presentations[id]
		if presentation.get("removed",false): continue
		var rig: Variant = presentation.get("rig")
		if is_instance_valid(rig) and rig.has_method("present_keys"):
			rig.present_keys("blood" in keys,"ivory" in keys)

func _place_marker(spec: Dictionary) -> Node3D:
	var art: String = PURPOSE_ART[spec.kind]
	if spec.kind == "key" and spec.key == "ivory": art = "marker_ivorykey"
	elif spec.kind == "ammo": art = AMMO_ART[int(spec.weapon)]
	var marker = _place_model(art,layout.world_position(spec.cell)+Vector3.UP*0.06,180)
	if spec.kind == "weapon":
		if _marker_glyphs == null: _marker_glyphs = load("res://assets/art/hud/marker_glyphs.png")
		var emblem = Sprite3D.new()
		emblem.name = "WeaponIdentity"
		emblem.texture = _marker_glyphs
		emblem.hframes = 4
		emblem.vframes = 4
		emblem.frame = 10+int(spec.weapon)
		emblem.position = Vector3(0,1.04,0)
		emblem.pixel_size = 0.008
		emblem.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		emblem.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
		emblem.shaded = false
		emblem.double_sided = true
		emblem.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		marker.add_child(emblem)
	return marker

func _build_navigation() -> void:
	var actor = preload("res://scripts/enemy.gd")
	var profiles := {}
	for spec in layout.data.enemies:
		if actor.LATE.get(spec.kind,{}).get("speed",1.0) == 0: continue
		profiles[spec.kind] = {"radius":actor.capsule_radius(spec.kind),"height":actor.capsule_height(spec.kind),"hover":1.16 if spec.kind in ["caster","choir_avatar"] else 0.0}
	var routes = Routes.new()
	routes.name = "NavigationRoutes"
	add_child(routes)
	if not routes.configure(self,profiles): routes.queue_free()

func _material(color: Color, emission: float = 0.0) -> StandardMaterial3D:
	var material = StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.83
	material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	if emission > 0:
		material.emission_enabled = true
		material.emission = color
		material.emission_energy_multiplier = emission
	return material

func _box(size: Vector3, location: Vector3, material: Material, solid: bool) -> Node3D:
	var root = StaticBody3D.new() if solid else Node3D.new()
	add_child(root)
	root.position = location
	if material != null:
		var mesh = MeshInstance3D.new()
		var shape = BoxMesh.new()
		shape.size = size
		mesh.mesh = shape
		mesh.material_override = material
		root.add_child(mesh)
	if solid:
		root.collision_layer = 1
		var collider = CollisionShape3D.new()
		var box = BoxShape3D.new()
		box.size = size
		collider.shape = box
		root.add_child(collider)
	return root

func _roof_height(cell: Vector2i) -> float:
	return layout.roof_height(cell)

func _build_geometry() -> void:
	var floor_material = _material(Color.WHITE)
	var wall_material = _material(Color.WHITE)
	var roof_material = _material(Color(0.8,0.85,0.85))
	for entry in [[floor_material,"floor"],[wall_material,"wall"],[roof_material,"grate"]]:
		entry[0].albedo_texture = load("res://assets/art/textures/"+entry[1]+".png")
	var chunks = {}
	var size = float(layout.data.cell_size)
	for cell in layout.tiles:
		# Compatibility selects at most eight local lights per mesh. Keep geometry local.
		var chunk = Vector2i(floori(cell.x/4.0),floori(cell.y/4.0))
		if not chunks.has(chunk):
			chunks[chunk] = [SurfaceTool.new(),SurfaceTool.new()]
			for tool in chunks[chunk]:
				tool.begin(Mesh.PRIMITIVE_TRIANGLES)
				tool.set_smooth_group(-1)
		var corners: Array[Vector3] = []
		for offset in [Vector2.ZERO,Vector2.RIGHT,Vector2.ONE,Vector2.DOWN]:
			var point = Vector2(cell)+offset
			corners.append(Vector3(point.x*size,layout.height_at(point),point.y*size))
		if not layout.OssuarySurfaces.enabled(layout.data):
			for i in [0,1,2,0,2,3]:
				chunks[chunk][0].set_uv(Vector2(corners[i].x/size,corners[i].z/size))
				chunks[chunk][0].add_vertex(corners[i])
		for i in [0,2,1,0,3,2]:
			chunks[chunk][1].set_uv(Vector2(corners[i].x/size,corners[i].z/size))
			chunks[chunk][1].add_vertex(corners[i]+Vector3.UP*_roof_height(cell))
		for direction in [Vector2i.LEFT,Vector2i.RIGHT,Vector2i.UP,Vector2i.DOWN]:
			var point = Vector2(cell)+Vector2(0.5,0.5)+Vector2(direction)*0.5
			var tall = _roof_height(cell)
			if layout.is_walkable(cell+direction) and tall > _roof_height(cell+direction):
				var h = layout.height_at(point)
				var drop = tall-_roof_height(cell+direction)
				var dimensions = Vector3(0.28,drop,size) if direction.x else Vector3(size,drop,0.28)
				_box(dimensions,Vector3(point.x*size,h+tall-drop/2,point.y*size),wall_material,false)
	WallArchitecture.build(self,layout,wall_material)
	if layout.OssuarySurfaces.enabled(layout.data):
		_build_surface_patch(floor_material)
	for chunk in chunks:
		for i in range(2):
			if i == 0 and layout.OssuarySurfaces.enabled(layout.data): continue
			var mesh = MeshInstance3D.new()
			mesh.name = ("Floor" if i == 0 else "Ceiling")+str(chunk.x)+"_"+str(chunk.y)
			chunks[chunk][i].generate_normals()
			mesh.mesh = chunks[chunk][i].commit()
			mesh.material_override = floor_material if i == 0 else roof_material
			add_child(mesh)
			if i == 0:
				mesh.create_trimesh_collision()
				floor_bodies.append(mesh.get_child(0))
				mesh.get_child(0).get_child(0).shape.backface_collision = true


# Render and physical collision commit the SAME exact triangle entries, including new visible deck.
func _build_surface_patch(bank_material: Material) -> void:
	var materials = {"bank":bank_material,"bone":_material(Color(.57,.49,.34)),"marrow":_material(Color(.19,.035,.025),.12)}
	var tools = {}
	for face in layout.surface_faces():
		var t: Array = face.triangle
		var key = str(floori(t[0].x/16.0))+"_"+str(floori(t[0].z/16.0))+"_"+face.material
		if not tools.has(key):
			var tool = SurfaceTool.new()
			tool.begin(Mesh.PRIMITIVE_TRIANGLES)
			tool.set_smooth_group(-1)
			tools[key] = {"tool":tool,"material":face.material}
		for vertex in t:
			tools[key].tool.set_uv(Vector2(vertex.x,vertex.z)/4.0)
			tools[key].tool.add_vertex(vertex)
	for key in tools:
		var tool = tools[key].tool
		tool.generate_normals()
		var mesh = MeshInstance3D.new()
		mesh.name = "AuthoredSurface_"+key
		mesh.mesh = tool.commit()
		mesh.material_override = materials[tools[key].material]
		# Visible both sides, matching backface collision on thin deck/vertical cut walls.
		mesh.material_override = mesh.material_override.duplicate()
		mesh.material_override.cull_mode = BaseMaterial3D.CULL_DISABLED
		add_child(mesh)
		mesh.create_trimesh_collision()
		mesh.get_child(0).get_child(0).shape.backface_collision = true
		floor_bodies.append(mesh.get_child(0))

# Blender -Y fronts export as Godot +Z; these are Godot-space yaw angles.
func _place_model(id: String, position_world: Vector3, yaw: float = 0.0, scale_model: Array = [1,1,1], scene_path_override: String = "") -> Node3D:
	var scene_path: String = scene_path_override if not scene_path_override.is_empty() else "res://assets/art/world/"+id+".glb"
	# Keep the existing PackedScene ownership cache, with a path-specific key for
	# the Intake-only frame so the unchanged original siphon_heart scene remains
	# available to every other context and cannot be a silent missing-frame fallback.
	var cache_key: String = id if scene_path_override.is_empty() else id+"::"+scene_path_override
	if not _model_scenes.has(cache_key):
		if not scene_path_override.is_empty() and not ResourceLoader.exists(scene_path):
			layout.load_error = "Required Intake heart frame asset unavailable: "+scene_path
			return null
		var loaded: Resource = load(scene_path)
		if not loaded is PackedScene:
			if not scene_path_override.is_empty():
				layout.load_error = "Required Intake heart frame asset is not a scene: "+scene_path
			return null
		_model_scenes[cache_key] = loaded
	var model: Variant = _model_scenes[cache_key].instantiate()
	if not model is Node3D:
		if model is Node: model.free()
		if not scene_path_override.is_empty():
			layout.load_error = "Required Intake heart frame root must be Node3D: "+scene_path
		return null
	if not scene_path_override.is_empty():
		# Keep the hero's established scene-instance name while swapping only the
		# Intake art payload; the frame's imported internal root remains untouched.
		model.name = id
	add_child(model)
	model.position = position_world
	model.rotation.y = deg_to_rad(yaw)
	model.scale = Vector3(scale_model[0],scale_model[1],scale_model[2])
	return model

func _reduced_intake_effects() -> bool:
	if game == null or not is_instance_valid(game):
		return false
	return bool(game.settings.get("sound_test_reduced_motion",false) or game.settings.get("reduced_damage_flashes",false))

func _process(_delta: float) -> void:
	var reduced: bool = _reduced_intake_effects()
	if reduced == _intake_practicals_reduced:
		return
	_intake_practicals_reduced = reduced
	if is_instance_valid(_intake_seven_lamp_practicals) and _intake_seven_lamp_practicals.has_method("set_reduced_effects"):
		_intake_seven_lamp_practicals.call("set_reduced_effects",reduced)
	if reduced and layout.data.get("id","") == "intake" and is_instance_valid(game):
		# A new reduced-effects preference cancels any in-flight mechanical pose;
		# final mode/reveal state stays exact and no transition data is persisted.
		present_intake_machinery(game.state.intake_machinery)

func _build_scenery() -> void:
	# Boundary ribs are now actual chapter wall volumes, not repeated front overlays.
	for spec in layout.data.scenery:
		var position_world = layout.world_position(spec.cell)+Vector3.UP*spec.get("height",0.0)
		var model: Node3D = _place_model(spec.art,position_world,spec.get("yaw",0),spec.get("scale",[1,1,1]))
		if spec.art == "intake_seven_lamps":
			# Attach to this actual imported model, inheriting its authored transform exactly once.
			_intake_seven_lamp_practicals = IntakePracticals.attach_seven_lamp_flames(model,_reduced_intake_effects())
			_intake_practicals_reduced = _reduced_intake_effects()
		for support in spec.get("supports",[]):
			var scale_model = spec.get("scale",[1,1,1])
			var factor = Vector3(scale_model[0],scale_model[1],scale_model[2])
			var dimensions = Vector3(support.size[0],support.size[1],support.size[2])*factor
			var offset = Vector3(support.offset[0],support.offset[1],support.offset[2])*factor
			var base = _box(dimensions,position_world+offset.rotated(Vector3.UP,deg_to_rad(spec.get("yaw",0)))+Vector3.UP*dimensions.y/2,null,true)
			base.name = "ScenerySupport_"+spec.art
			base.rotation.y = deg_to_rad(spec.get("yaw",0))
		if spec.has("solid"):
			var dimensions = Vector3(spec.solid[0],spec.solid[1],spec.solid[2])
			var base = _box(dimensions,position_world+Vector3.UP*dimensions.y/2,null,true)
			# Invisible envelope prevents walking through peripheral machinery.
			base.rotation.y = deg_to_rad(spec.get("yaw",0))

func _build_environment() -> void:
	var world = WorldEnvironment.new()
	var environment = Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(0.025,0.04,0.045)
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	# No global fill: creature surfaces are revealed only by nearby sources.
	environment.ambient_light_color = Color.BLACK
	environment.ambient_light_energy = 0.0
	environment.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	environment.fog_enabled = true
	environment.fog_mode = Environment.FOG_MODE_DEPTH
	environment.fog_light_color = Color(0.008,0.009,0.012)
	environment.fog_depth_begin = 16
	environment.fog_depth_end = 68
	environment.fog_density = 0.72
	environment.glow_enabled = true
	environment.glow_intensity = 0.16
	world.environment = environment
	add_child(world)
	for spec in layout.data.lights:
		# Old broad atmosphere lamps were room fill, not visible practical sources.
		if str(spec.get("id","")).begins_with("atmosphere_"): continue
		var light = SpotLight3D.new() if spec.has("target") else OmniLight3D.new()
		light.position = layout.world_position(spec.cell)+Vector3.UP*spec.height
		light.light_color = Color(spec.color[0],spec.color[1],spec.color[2])
		# Keep each chapter's authored colors, positions and machine-state cues.
		# Shadowed hero feeds retain reach; sconces become smaller pools of light.
		var threat_practical: bool = spec.get("threat_stand",false)
		var reach: float = 0.9 if spec.get("shadow",false) or threat_practical else 0.72
		# Existing visible threat sconces reveal the body, not only its unlit label.
		if threat_practical: light.light_color = light.light_color.lerp(Color(0.78,0.82,0.88),0.4)
		light.light_energy = spec.energy*(1.8 if threat_practical else 1.0)
		light.shadow_enabled = spec.get("shadow",false)
		add_child(light)
		if spec.has("id"): machine_lights[spec.id] = light
		if light is SpotLight3D:
			light.spot_range = spec.range*reach
			light.spot_angle = 66 if threat_practical else 48
			var target_height: float = 2.5
			if threat_practical:
				target_height = 1.6
				for actor in layout.data.enemies:
					if actor.id != spec.threat_for: continue
					if actor.kind in ["nursery_warden","choir_avatar"]: target_height = 3.4
					elif actor.kind in ["brute","guardian","summoner"]: target_height = 2.1
					break
			light.look_at(layout.world_position(spec.target)+Vector3.UP*target_height)
		else:
			light.omni_range = spec.range*reach
		if spec.has("fixture_yaw"):
			if spec.get("threat_stand",false):
				_build_threat_practical_stand(spec,layout.world_position(spec.cell))
			_place_model("lumen_sconce",layout.world_position(spec.cell)+Vector3.UP*(spec.height-1.0),spec.fixture_yaw)

func _build_healing_practicals() -> void:
	# The visible ivory header is the utility lamp. Keep its steady local pool
	# outside the exact imported hierarchy; stock, collision and inputs stay owned.
	for id in healing_stations:
		var station: Dictionary = healing_stations[id]
		var header: MeshInstance3D = station.nodes.HeaderIvoryInlay
		var source: Vector3 = header.to_global(header.mesh.get_aabb().get_center())
		var practical := SpotLight3D.new()
		practical.name = "HealingPractical_"+id
		practical.position = to_local(source+station.root.global_basis*Vector3(0,-0.06,-0.12))
		practical.rotation.x = -PI/2.0 # Downward; reveals the base and nearby approach.
		practical.light_color = Color(0.9,0.72,0.48)
		practical.light_energy = 1.35
		practical.spot_range = 4.0
		practical.spot_angle = 70
		practical.shadow_enabled = false
		practical.set_meta("source_station",id)
		practical.set_meta("practical_source","HeaderIvoryInlay")
		add_child(practical)
		machine_lights["healing_practical_"+id] = practical

func _build_threat_practical_stand(spec: Dictionary, floor_point: Vector3) -> void:
	# Code-native, non-colliding brass/bone stand supports the existing sconce in open arenas.
	if _threat_stand_resources.is_empty():
		var foot = CylinderMesh.new()
		foot.top_radius = 0.20
		foot.bottom_radius = 0.24
		foot.height = 0.12
		foot.radial_segments = 8
		var shaft = CylinderMesh.new()
		shaft.top_radius = 0.065
		shaft.bottom_radius = 0.09
		shaft.height = 1.76
		shaft.radial_segments = 8
		var collar = CylinderMesh.new()
		collar.top_radius = 0.18
		collar.bottom_radius = 0.18
		collar.height = 0.16
		collar.radial_segments = 8
		_threat_stand_resources = {
			"foot_mesh":foot,"shaft_mesh":shaft,"collar_mesh":collar,
			"foot_material":_material(Color(0.12,0.09,0.08)),
			"shaft_material":_material(Color(0.20,0.15,0.12)),
			"collar_material":_material(Color(0.34,0.22,0.14))
		}
	var stand = Node3D.new()
	stand.name = "ThreatPracticalStand_"+str(spec.get("threat_for","unknown"))
	stand.position = floor_point
	add_child(stand)
	_add_threat_stand_piece(stand,"Foot",_threat_stand_resources.foot_mesh,_threat_stand_resources.foot_material,0.06)
	_add_threat_stand_piece(stand,"Shaft",_threat_stand_resources.shaft_mesh,_threat_stand_resources.shaft_material,0.94)
	_add_threat_stand_piece(stand,"SconceCollar",_threat_stand_resources.collar_mesh,_threat_stand_resources.collar_material,1.88)

func _add_threat_stand_piece(parent: Node3D, label: String, mesh: Mesh, material: Material, y: float) -> void:
	var piece = MeshInstance3D.new()
	piece.name = label
	piece.mesh = mesh
	piece.material_override = material
	piece.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	piece.position.y = y
	parent.add_child(piece)

func apply_encounter_cue(spec: Dictionary, _restoring: bool) -> void:
	# Steady feed light: no flicker, motion, audio or text to replay on restoration.
	for id in spec.cue.light_ids:
		if machine_lights.has(id): machine_lights[id].light_color = Color(1.0,0.28,0.1)
	refresh_machine_lights()

func refresh_machine_lights() -> void:
	# Earned seals override a live feed, including version-1 saves without encounter flags.
	for hero in layout.data.heroes:
		if not hero.get("seal","") in game.state.keys: continue
		for id in hero.get("light_ids",[]):
			if machine_lights.has(id): machine_lights[id].light_color = Color(1.0,0.76,0.44)

func remove_marker(id: String) -> void:
	if markers.has(id):
		markers[id].queue_free()
		markers.erase(id)

func open_door(id: String) -> void:
	if not doors.has(id): return
	var door = doors[id]
	var presentation: Dictionary = gate_presentations.get(id,{})
	# Collision and every moving opaque visual clear in this same synchronous transaction.
	# The normal release pose is presented only after the original Level work below.
	door.collision_layer = 0
	var cover: Variant = presentation.get("cover")
	if is_instance_valid(cover): cover.hide()
	door.hide()
	var tween = create_tween()
	tween.tween_property(door,"position:y",door.position.y+6.0,0.65)
	tween.finished.connect(door.queue_free)
	doors.erase(id)
	var routes = get_node_or_null("NavigationRoutes")
	if routes != null: routes.invalidate_doors()
	var rig: Variant = presentation.get("rig")
	if is_instance_valid(rig) and rig.has_method("begin_open_visuals"):
		rig.begin_open_visuals()
