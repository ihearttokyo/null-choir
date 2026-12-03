extends SceneTree
## Main/Level Intake machine contract; uses native physics only.
## Does not claim a human playthrough, navigation route, rendered-art approval or release readiness.

const Main = preload("res://scripts/main.gd")
const Campaign = preload("res://scripts/campaign.gd")
const Machinery = preload("res://scripts/intake_machinery.gd")
const Preferences = preload("res://scripts/preferences.gd")

class TestMain:
	extends "res://scripts/main.gd"
	# The test is headless; never capture a host mouse or interact with GUI state.
	func _capture_game_mouse() -> void:
		pass
	# Main's ordinary title screen starts an unrelated MP3. Keep it out of this
	# world contract fixture; the campaign track used by start_level is stopped
	# explicitly during teardown.
	func show_title() -> void:
		super.show_title()
		if music != null: music.stop()
		if effects != null: effects.stop()

class PhysicsDriver:
	extends Node
	signal completed
	var game: Node
	var pending: String = ""
	var observed: Dictionary = {}

	func _physics_process(_delta: float) -> void:
		if pending.is_empty(): return
		var action: String = pending
		pending = ""
		if action == "observe":
			observed = game.nearest_interaction()
		elif action == "interact":
			game.interact()
		completed.emit()

var failures: int = 0
var game: Node
var driver: PhysicsDriver
var prefix: String = "user://intake_machine_world_"+str(OS.get_process_id())+"_"+str(Time.get_ticks_usec())

func _initialize() -> void:
	AudioServer.set_bus_mute(0,true)
	call_deferred("run")

func check(ok: bool, label: String) -> void:
	if not ok:
		failures += 1
		push_error(label)

func _request(action: String) -> void:
	driver.pending = action
	await driver.completed

func _press_menu(label: String) -> bool:
	for node in game.menu.get_children():
		if node is Button and not node.is_queued_for_deletion() and node.text == label:
			node.pressed.emit()
			return true
	return false

func _await_service_transition(id: String) -> void:
	var transition: Variant = game.level.intake_machine_services[id].get("tween")
	if transition is Tween and transition.is_running(): await transition.finished
	await process_frame

func _service_vertices_in_hero_space(id: String) -> Array[Vector3]:
	var service: Dictionary = game.level.intake_machine_services[id]
	var hero: Node3D = service.hero
	var assembly: Node3D = service.assembly
	var vertices: Array[Vector3] = []
	for value in assembly.find_children("*","MeshInstance3D",true,false):
		var mesh_instance: MeshInstance3D = value
		if mesh_instance.mesh == null: continue
		for surface in range(mesh_instance.mesh.get_surface_count()):
			var arrays: Array = mesh_instance.mesh.surface_get_arrays(surface)
			if arrays.size() <= Mesh.ARRAY_VERTEX: continue
			var local_vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			for vertex in local_vertices:
				vertices.append(hero.to_local(mesh_instance.to_global(vertex)))
	return vertices

func _service_geometry_within_base(id: String) -> bool:
	var vertices: Array[Vector3] = _service_vertices_in_hero_space(id)
	if vertices.is_empty(): return false
	for point in vertices:
		if not point.is_finite(): return false
		if id == "skin_bell":
			if Vector2(point.x,point.z).length() > 3.30+0.002: return false
		else:
			if absf(point.x) > 2.75+0.002 or absf(point.z) > 2.25+0.002: return false
	return true

func _anatomy_core_material_is_valid(service: Dictionary) -> bool:
	var core: Node = service.roles.anatomy_core
	if not core is MeshInstance3D or core.mesh == null or core.mesh.get_surface_count() < 1: return false
	var has_color: bool = false
	for surface in range(core.mesh.get_surface_count()):
		var arrays: Array = core.mesh.surface_get_arrays(surface)
		if arrays.size() <= Mesh.ARRAY_COLOR or arrays.size() <= Mesh.ARRAY_VERTEX: return false
		var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var colors: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
		if vertices.is_empty() or colors.size() != vertices.size(): return false
		var active_material: Material = core.get_active_material(surface)
		if not active_material is StandardMaterial3D: return false
		var material: StandardMaterial3D = active_material
		if not material.vertex_color_use_as_albedo or material.vertex_color_is_srgb or material.albedo_texture != null or material.normal_texture != null or material.metallic_texture != null or material.roughness_texture != null: return false
		if absf(material.albedo_color.r-1.0) > 0.001 or absf(material.albedo_color.g-1.0) > 0.001 or absf(material.albedo_color.b-1.0) > 0.001 or absf(material.metallic) > 0.001 or absf(material.roughness-0.42) > 0.01: return false
		for color in colors:
			for component in [color.r,color.g,color.b,color.a]:
				if not is_finite(component) or component < 0.0 or component > 1.0: return false
			if absf(color.r-1.0) > 0.001 or absf(color.g-1.0) > 0.001 or absf(color.b-1.0) > 0.001: has_color = true
	return has_color

func _active_tendon_material(node: Node) -> BaseMaterial3D:
	if not node is MeshInstance3D: return null
	var mesh_instance: MeshInstance3D = node
	if mesh_instance.mesh == null or mesh_instance.mesh.get_surface_count() != 1: return null
	var material: Material = mesh_instance.get_active_material(0)
	if not material is BaseMaterial3D: return null
	return material

func _segment_triangle_fraction(origin: Vector3, endpoint: Vector3, a: Vector3, b: Vector3, c: Vector3) -> float:
	var direction: Vector3 = endpoint-origin
	var edge1: Vector3 = b-a
	var edge2: Vector3 = c-a
	var p: Vector3 = direction.cross(edge2)
	var determinant: float = edge1.dot(p)
	if absf(determinant) < 0.0000001: return INF
	var inverse: float = 1.0/determinant
	var from_a: Vector3 = origin-a
	var u: float = from_a.dot(p)*inverse
	if u < -0.00001 or u > 1.00001: return INF
	var q: Vector3 = from_a.cross(edge1)
	var v: float = direction.dot(q)*inverse
	if v < -0.00001 or u+v > 1.00001: return INF
	var fraction: float = edge2.dot(q)*inverse
	if fraction < 0.00001 or fraction > 1.0: return INF
	return fraction

func _heart_core_camera_patches(core: MeshInstance3D, camera_position: Vector3) -> Array[Dictionary]:
	var patches: Array[Dictionary] = []
	if core.mesh == null: return patches
	for surface in range(core.mesh.get_surface_count()):
		var arrays: Array = core.mesh.surface_get_arrays(surface)
		if arrays.size() <= Mesh.ARRAY_VERTEX: continue
		var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var indices: PackedInt32Array = PackedInt32Array()
		if arrays.size() > Mesh.ARRAY_INDEX and arrays[Mesh.ARRAY_INDEX] is PackedInt32Array: indices = arrays[Mesh.ARRAY_INDEX]
		var count: int = indices.size() if not indices.is_empty() else vertices.size()
		for offset in range(0,count-2,3):
			var ia: int = indices[offset] if not indices.is_empty() else offset
			var ib: int = indices[offset+1] if not indices.is_empty() else offset+1
			var ic: int = indices[offset+2] if not indices.is_empty() else offset+2
			var a: Vector3 = core.to_global(vertices[ia])
			var b: Vector3 = core.to_global(vertices[ib])
			var c: Vector3 = core.to_global(vertices[ic])
			var center: Vector3 = (a+b+c)/3.0
			var normal: Vector3 = (b-a).cross(c-a)
			if normal.length_squared() < 0.0000001 or normal.normalized().dot(camera_position-center) <= 0.00001: continue
			patches.append({"a":a,"b":b,"c":c,"center":center})
	return patches

func _first_heart_frame_blocker(origin: Vector3, target: Vector3, roots: Array, core: Node, coronary: Node) -> String:
	var nearest_fraction: float = 1.0
	var nearest_name: String = ""
	for blocker_root in roots:
		if not is_instance_valid(blocker_root): continue
		for value in blocker_root.find_children("*","MeshInstance3D",true,false):
			var mesh_instance: MeshInstance3D = value
			if mesh_instance == core or mesh_instance == coronary or not mesh_instance.is_visible_in_tree() or mesh_instance.mesh == null: continue
			for surface in range(mesh_instance.mesh.get_surface_count()):
				var arrays: Array = mesh_instance.mesh.surface_get_arrays(surface)
				if arrays.size() <= Mesh.ARRAY_VERTEX: continue
				var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
				var indices: PackedInt32Array = PackedInt32Array()
				if arrays.size() > Mesh.ARRAY_INDEX and arrays[Mesh.ARRAY_INDEX] is PackedInt32Array: indices = arrays[Mesh.ARRAY_INDEX]
				var count: int = indices.size() if not indices.is_empty() else vertices.size()
				for offset in range(0,count-2,3):
					var ia: int = indices[offset] if not indices.is_empty() else offset
					var ib: int = indices[offset+1] if not indices.is_empty() else offset+1
					var ic: int = indices[offset+2] if not indices.is_empty() else offset+2
					var a: Vector3 = mesh_instance.to_global(vertices[ia])
					var b: Vector3 = mesh_instance.to_global(vertices[ib])
					var c: Vector3 = mesh_instance.to_global(vertices[ic])
					var fraction: float = _segment_triangle_fraction(origin,target,a,b,c)
					if fraction < nearest_fraction:
						nearest_fraction = fraction
						nearest_name = mesh_instance.name
	return nearest_name

func _heart_core_camera_visibility(service: Dictionary, camera_position: Vector3, original_model: Node3D) -> Dictionary:
	var core: MeshInstance3D = service.roles.anatomy_core
	var coronary: Node3D = service.roles.coronary_vessels
	var patches: Array[Dictionary] = _heart_core_camera_patches(core,camera_position)
	var sample_count: int = mini(patches.size(),32)
	var frame_clear: int = 0
	var original_clear: int = 0
	var blockers: Dictionary = {}
	# Use the actual supported player-height camera pose, but bound this ray gate
	# to the heart hero and service parts implicated by the occlusion correction.
	var frame_roots: Array = [service.hero]
	var original_roots: Array = [original_model,service.assembly]
	for sample in range(sample_count):
		var index: int = mini(patches.size()-1,int(floor((float(sample)+0.5)*float(patches.size())/float(sample_count))))
		var patch: Dictionary = patches[index]
		var target: Vector3 = patch.center
		var frame_blocker: String = _first_heart_frame_blocker(camera_position,target,frame_roots,core,coronary)
		var original_blocker: String = _first_heart_frame_blocker(camera_position,target,original_roots,core,coronary)
		if frame_blocker.is_empty(): frame_clear += 1
		else: blockers[frame_blocker] = int(blockers.get(frame_blocker,0))+1
		if original_blocker.is_empty(): original_clear += 1
		print("HEART_CORE_LOS ray=",sample," patch=",index," target=",var_to_str(target)," frame=",frame_blocker if not frame_blocker.is_empty() else "CLEAR"," original=",original_blocker if not original_blocker.is_empty() else "CLEAR")
	return {"camera_facing_patches":patches.size(),"rays":sample_count,"frame_clear":frame_clear,"original_clear":original_clear,"frame_blockers":blockers}

func _arrange_at(id: String) -> bool:
	if not game.level.intake_machine_controls.has(id): return false
	var record: Dictionary = game.level.intake_machine_controls[id]
	var contact: Node3D = record.contact
	var outward: Vector3 = record.outward
	var target: Vector3 = contact.global_position
	var layout = game.level.layout
	for distance in [1.35,1.55,1.8,2.1]:
		var point: Vector3 = target+outward*distance
		var cell: Vector2 = Vector2(point.x,point.z)/float(layout.data.cell_size)
		if not layout.is_walkable(Vector2i(cell.floor())): continue
		var support: float = layout.capsule_floor_support(Vector2(point.x,point.z),0.32)
		if not is_finite(support): continue
		point.y = support+0.04
		var service_gap: Vector3 = target-point
		service_gap.y = 0.0
		if service_gap.length() > 2.8: continue
		game.player.global_position = point
		game.player.velocity = Vector3.ZERO
		var camera_delta: Vector3 = target-(point+Vector3.UP*1.55)
		var horizontal: float = Vector2(camera_delta.x,camera_delta.z).length()
		game.player.rotation = Vector3(0.0,atan2(-camera_delta.x,-camera_delta.z),0.0)
		game.player.camera.rotation = Vector3(atan2(camera_delta.y,horizontal),0.0,0.0)
		var floor_ray = PhysicsRayQueryParameters3D.create(point+Vector3.UP*1.6,point-Vector3.UP*0.1,1)
		var floor_hit: Dictionary = game.level.get_world_3d().direct_space_state.intersect_ray(floor_ray)
		if floor_hit.is_empty() or floor_hit.collider not in game.level.floor_bodies or floor_hit.normal.y < 0.7 or absf(floor_hit.position.y-support) > 0.08: continue
		var collider: CollisionShape3D = game.player.get_children().filter(func(node): return node is CollisionShape3D)[0]
		var query := PhysicsShapeQueryParameters3D.new()
		query.shape = collider.shape
		query.transform = game.player.global_transform*collider.transform
		query.collision_mask = game.player.collision_mask
		query.exclude = [game.player.get_rid()]
		if not game.level.get_world_3d().direct_space_state.intersect_shape(query,8).is_empty(): continue
		game.state.position = game.player.position
		game.state.yaw = preload("res://scripts/enemy.gd").canonical_yaw(game.player.rotation.y)
		game.state.pitch = clampf(game.player.camera.rotation.x,-1.35,1.35)
		return true
	return false

func _finish(code: int) -> void:
	if is_instance_valid(driver):
		driver.set_physics_process(false)
		driver.queue_free()
	var playing_recording: WeakRef
	if is_instance_valid(game):
		if game.is_inside_tree():
			game.playing = false
			game.placement_pending = false
			game.get_tree().paused = false
		if game.music != null:
			if is_instance_valid(game.music.player) and game.music.player.stream is AudioStreamMP3:
				playing_recording = weakref(game.music.player.stream)
			game.music.stop()
		if game.effects != null: game.effects.stop()
	# Match the repository's established ownership rule: stop first, then let the
	# native mixer drain its actual 100 ms handoff before disposing audio nodes.
	paused = false
	await create_timer(0.1).timeout
	if is_instance_valid(game):
		game.free()
	for path in [prefix+"_campaign.json",prefix+"_campaign.json.tmp",prefix+"_preferences.json",prefix+"_preferences.json.tmp"]:
		if FileAccess.file_exists(path): DirAccess.remove_absolute(ProjectSettings.globalize_path(path))
	var backup: String = ProjectSettings.globalize_path(prefix+"_campaign.json.pre-intake-v3")
	if DirAccess.dir_exists_absolute(backup):
		for file_name in DirAccess.get_files_at(backup): DirAccess.remove_absolute(backup.path_join(file_name))
		DirAccess.remove_absolute(backup)
	for _frame in 2: await process_frame
	var drain_deadline: int = Time.get_ticks_usec()+2000000
	while playing_recording != null and playing_recording.get_ref() != null and Time.get_ticks_usec() < drain_deadline:
		await process_frame
	if playing_recording != null and playing_recording.get_ref() != null:
		failures += 1
		push_error("Intake machine fixture MP3 did not drain after the stopped native mixer grace")
	print("Intake machine world contract failures=",failures,"; native Main/Level interaction/save path; no traversal or visual acceptance claim")
	quit(code if code != 0 else (0 if failures == 0 else 1))

func run() -> void:
	game = TestMain.new()
	game.settings_path = prefix+"_preferences.json"
	game.progress_path = prefix+"_campaign.json"
	if FileAccess.file_exists(game.settings_path) or FileAccess.file_exists(game.progress_path):
		push_error("Unique test-owned profile collision; refusing mutation")
		quit(2)
		return
	root.add_child(game)
	game.show_settings()
	var reduced_motion_checkbox: CheckButton
	for child in game.menu.get_children():
		if child is CheckButton and child.text == "Reduced motion": reduced_motion_checkbox = child
	check(reduced_motion_checkbox != null and reduced_motion_checkbox.tooltip_text.contains("Intake") and reduced_motion_checkbox.tooltip_text.contains("Sound test"),"Settings exposes one truthful reduced-motion checkbox for Intake mechanisms and the Sound test")
	if reduced_motion_checkbox != null:
		reduced_motion_checkbox.set_pressed_no_signal(true)
		reduced_motion_checkbox.toggled.emit(true)
		var saved_preferences = Preferences.new()
		check(game.settings.sound_test_reduced_motion and saved_preferences.load_file(game.settings_path) and saved_preferences.values.sound_test_reduced_motion and saved_preferences.to_dict().version == 4,"Actual Settings checkbox writes the unchanged sound-test-motion preferences field and version")
		reduced_motion_checkbox.set_pressed_no_signal(false)
		reduced_motion_checkbox.toggled.emit(false)
		check(not game.settings.sound_test_reduced_motion and saved_preferences.load_file(game.settings_path) and not saved_preferences.values.sound_test_reduced_motion,"Reduced-motion preference reset is durable before the animated world test")
	game.state.new_campaign(1)
	await game.start_level()
	if not game.playing or game.level.layout.data.get("id","") != "intake":
		push_error("Intake Level must bind both source-owned service scenes before play: "+str(game.level.layout.load_error))
		await _finish(1)
		return
	var heart_hero_spec: Dictionary = {}
	for hero_spec in game.level.layout.data.heroes:
		if str(hero_spec.get("id","")) == "siphon_heart": heart_hero_spec = hero_spec
	var heart_hero: Node3D = game.level.intake_machine_services.siphon_heart.hero if game.level.intake_machine_services.has("siphon_heart") else null
	var heart_expected_position: Vector3 = game.level.layout.world_position(heart_hero_spec.cell)+Vector3.UP*heart_hero_spec.get("height",0.0) if not heart_hero_spec.is_empty() else Vector3.ZERO
	var heart_base: Node = game.level.get_node_or_null("LandmarkBase_siphon_heart")
	var heart_base_collider: CollisionShape3D
	if heart_base is StaticBody3D:
		for child in heart_base.find_children("*","CollisionShape3D",true,false):
			if child is CollisionShape3D:
				heart_base_collider = child
				break
	var heart_base_size: Vector3 = Vector3(heart_hero_spec.base[0],heart_hero_spec.base[1],heart_hero_spec.base[2]) if heart_hero_spec.has("base") else Vector3.ZERO
	var heart_base_position: Vector3 = game.level.layout.world_position(heart_hero_spec.cell)+Vector3.UP*heart_base_size.y/2.0 if not heart_hero_spec.is_empty() else Vector3.ZERO
	var actual_heart_base_size: Vector3 = (heart_base_collider.shape as BoxShape3D).size if heart_base_collider != null and heart_base_collider.shape is BoxShape3D else Vector3.ZERO
	check(not heart_hero_spec.is_empty() and heart_hero_spec.id == "siphon_heart" and heart_hero != null and heart_hero.name == "siphon_heart" and heart_hero.scene_file_path == "res://assets/art/world/intake_heart_frame_v2.glb" and ResourceLoader.exists("res://assets/art/world/siphon_heart.glb"),"Only the Intake siphon_heart instance uses the explicit frame asset; original merged model remains available elsewhere")
	check(heart_hero != null and heart_hero.position.is_equal_approx(heart_expected_position) and heart_hero.rotation.is_equal_approx(Vector3(0,deg_to_rad(float(heart_hero_spec.get("yaw",0.0))),0)) and heart_hero.scale.is_equal_approx(Vector3.ONE),"Intake frame override preserves the siphon_heart hero placement, yaw and scale")
	check(heart_base is StaticBody3D and heart_base.position.is_equal_approx(heart_base_position) and heart_base.rotation.y == deg_to_rad(float(heart_hero_spec.get("yaw",0.0))) and heart_base_collider != null and heart_base_collider.shape is BoxShape3D and actual_heart_base_size.is_equal_approx(heart_base_size),"Intake frame override preserves the existing siphon_heart base footprint, transform and collision")
	check(Machinery.valid(game.state.intake_machinery) and game.level.intake_machine_services.size() == 2 and game.level.intake_machine_controls.size() == 2,"Actual Intake scene owns both finite machine service controls")
	var bell_import: Dictionary = game.level.intake_machine_services.skin_bell
	check(bell_import.assembly.scene_file_path == "res://assets/art/world/intake_bell_service_v3.glb" and bell_import.source_root.position.is_equal_approx(Vector3(0,0.89,2.7)) and bell_import.source_root.rotation.is_equal_approx(Vector3.ZERO) and bell_import.outward.is_equal_approx(Vector3(0,0,1)),"Godot imports the corrected front-facing bell service v3 contract at its source-authored hero-local root and +Z face")
	var heart_import: Dictionary = game.level.intake_machine_services.siphon_heart
	check(heart_import.assembly.scene_file_path == "res://assets/art/world/intake_heart_service_v3.glb" and heart_import.source_root.position.is_equal_approx(Vector3.ZERO) and heart_import.source_root.rotation.is_equal_approx(Vector3.ZERO) and heart_import.outward.is_equal_approx(Vector3(0,0,1)),"Godot imports the heart v3 reveal/flow service at its identity hero-local root and +Z face")
	for id in Machinery.IDS:
		var service: Dictionary = game.level.intake_machine_services[id]
		var assembly: Node3D = service.assembly
		var reveal: Node = assembly.find_child("IntakeServiceReveal_"+id,true,false)
		check(assembly.find_children("*","CollisionObject3D",true,false).is_empty(),"Source-owned service geometry adds no collision: "+id)
		check(reveal is OmniLight3D and not reveal.shadow_enabled and reveal.light_energy > 0.0,"Machine-specific local reveal practical is unshadowed: "+id)
		if id == "skin_bell":
			check(service.roles.restraint_reveal.visible and service.roles.restraint_effigy.visible and service.roles.restraint_cuffs.visible and service.roles.crown_load_cable.visible and service.roles.crown_load_eye.visible and service.roles.roof_restraint_collar.visible,"Bell restraint and crown load path are fixed visible source geometry")
		else:
			check(service.roles.recirculate_branch.visible and service.roles.shunted_branch.visible and service.roles.recirculate_tendon_taut.visible and not service.roles.recirculate_tendon_slack.visible and not service.roles.shunted_tendon_taut.visible and service.roles.shunted_tendon_slack.visible,"Neutral heart loads only the recirculate tendon while both fixed return branches remain present")
			check(service.roles.anatomy_core.visible and service.roles.coronary_vessels.visible and service.roles.operated_reveal.visible and service.roles.reveal_cover.visible and service.roles.restraint_hardware.visible,"Heart anatomy, endpoints and closed cover exist before operation")
			check(_anatomy_core_material_is_valid(service),"Godot-imported heart core has bounded vertex colors consumed by neutral, texture-free PBR material")
	for actor in game.enemies: actor.set_physics_process(false)
	game.player.set_physics_process(false)
	driver = PhysicsDriver.new()
	driver.game = game
	driver.process_mode = Node.PROCESS_MODE_ALWAYS
	root.add_child(driver)
	await physics_frame
	await physics_frame
	for id in Machinery.IDS:
		check(_service_geometry_within_base(id),"Every imported service mesh vertex remains within the existing hero-base footprint: "+id)

	# Pure predicate only: this hypothetical vector tests the explicit cone,
	# not a physical route or opaque hero collider behind the model.
	var bell_control: Dictionary = game.level.intake_machine_controls.skin_bell
	check(not game._intake_service_side_accepts(bell_control.contact.global_position,bell_control.outward,bell_control.contact.global_position-bell_control.outward*1.35),"Bell source-defined cone rejects hypothetical rear-facing input; no traversal claim")
	if not _arrange_at("skin_bell"):
		check(false,"Bell source-derived front-side capsule pose has real floor support and no shape overlap")
		await _finish(1)
		return
	await _request("observe")
	check(driver.observed.get("kind","") == "intake_machine" and driver.observed.get("machine_id","") == "skin_bell","Bell interaction requires source face, safe capsule support, range, aim and world line of sight")
	var initial_budget: Dictionary = {"health":game.state.health,"armor":game.state.armor,"ammo":game.state.ammo.duplicate(),"owned_weapons":game.state.owned_weapons.duplicate(),"keys":game.state.keys.duplicate(),"discoveries":game.state.discoveries.duplicate()}
	await _request("interact")
	check(game.state.intake_machinery.machines.skin_bell == {"mode":"damped","operated":true},"Bell finite setting commits after ordinary save")
	var bell_service: Dictionary = game.level.intake_machine_services.skin_bell
	var bell_open_tween: Variant = bell_service.get("tween")
	check(bell_open_tween is Tween and bell_open_tween.is_running(),"Successful bell setting starts one bounded hinge/pointer transition")
	await _await_service_transition("skin_bell")
	var bell_baffle_expected: float = bell_service.rest.baffle.y+deg_to_rad(75.0)
	var bell_baffle_actual: float = bell_service.roles.baffle.rotation.y
	var bell_pointer_expected: float = bell_service.rest.pointer.z+deg_to_rad(45.0)
	var bell_pointer_actual: float = bell_service.roles.pointer.rotation.z
	print("POSE_DIAGNOSTIC bell_baffle actual=",var_to_str(bell_baffle_actual)," expected=",var_to_str(bell_baffle_expected))
	print("POSE_DIAGNOSTIC bell_pointer actual=",var_to_str(bell_pointer_actual)," expected=",var_to_str(bell_pointer_expected))
	check(is_equal_approx(bell_baffle_actual,bell_baffle_expected),"Bell blade reaches its source-authored open/reveal pose")
	check(is_equal_approx(bell_pointer_actual,bell_pointer_expected),"Bell pointer follows the visible pressure output")
	check(bell_service.roles.restraint_reveal.visible and bell_service.roles.restraint_effigy.visible and bell_service.roles.restraint_cuffs.visible and bell_service.roles.crown_load_cable.visible and bell_service.roles.crown_load_eye.visible and bell_service.roles.roof_restraint_collar.visible,"Damped bell exposes fixed restraint geometry and crown-linked load path without adding parts dynamically")
	check(_service_geometry_within_base("skin_bell"),"Open bell source vertices remain inside the existing hero-base radial envelope")
	check(game.state.health == initial_budget.health and game.state.armor == initial_budget.armor and game.state.ammo == initial_budget.ammo and game.state.owned_weapons == initial_budget.owned_weapons and game.state.keys == initial_budget.keys and game.state.discoveries == initial_budget.discoveries,"Bell interaction grants no health, armor, ammo, weapons, keys or lore")
	var saved := Campaign.new()
	check(saved.load_progress(game.progress_path) and saved.intake_machinery.machines.skin_bell == {"mode":"damped","operated":true} and saved.checkpoint.intake_machinery == Machinery.fresh() and saved.level_start.intake_machinery == Machinery.fresh(),"Current finite setting persists while independent checkpoint/start remain neutral")

	if not _arrange_at("skin_bell"):
		check(false,"Bell can be re-coupled from its real front-side service capsule pose")
		await _finish(1)
		return
	await _request("interact")
	check(game.state.intake_machinery.machines.skin_bell == {"mode":"coupled","operated":true},"Bell reversal changes its finite mode without clearing operated history")
	await _await_service_transition("skin_bell")
	check(is_equal_approx(bell_service.roles.baffle.rotation.y,bell_service.rest.baffle.y) and is_equal_approx(bell_service.roles.pointer.rotation.z,bell_service.rest.pointer.z),"Bell reversal returns blade and pointer to their coupled rest poses")
	check(bell_service.roles.restraint_effigy.visible and bell_service.roles.restraint_cuffs.visible and game.state.health == initial_budget.health and game.state.ammo == initial_budget.ammo,"Re-coupling changes no resources and leaves the authored restraint load path intact")
	check(saved.load_progress(game.progress_path) and saved.intake_machinery.machines.skin_bell == {"mode":"coupled","operated":true} and saved.checkpoint.intake_machinery == Machinery.fresh() and saved.level_start.intake_machinery == Machinery.fresh(),"Reversed bell mode persists only in the current envelope; checkpoint/start remain neutral")

	if not _arrange_at("siphon_heart"):
		check(false,"Heart source-derived front-side capsule pose has real floor support and no shape overlap")
		await _finish(1)
		return
	await _request("observe")
	check(driver.observed.get("kind","") == "intake_machine" and driver.observed.get("machine_id","") == "siphon_heart","Heart interaction is reachable from its +Z valve face")
	await _request("interact")
	var heart_service: Dictionary = game.level.intake_machine_services.siphon_heart
	check(game.state.intake_machinery.machines.siphon_heart == {"mode":"shunted","operated":true},"Heart finite setting commits independently")
	var heart_open_tween: Variant = heart_service.get("tween")
	check(heart_open_tween is Tween and heart_open_tween.is_running(),"Successful first heart setting opens its owned cover transition")
	await _await_service_transition("siphon_heart")
	var heart_wheel_expected: float = heart_service.rest.wheel.z+deg_to_rad(60.0)
	var heart_wheel_actual: float = heart_service.roles.wheel.rotation.z
	print("POSE_DIAGNOSTIC heart_wheel actual=",var_to_str(heart_wheel_actual)," expected=",var_to_str(heart_wheel_expected))
	check(is_equal_approx(heart_wheel_actual,heart_wheel_expected),"Heart valve wheel reaches its shunt stop")
	check(is_equal_approx(heart_service.roles.reveal_cover.rotation.y,heart_service.rest.reveal_cover.y+deg_to_rad(85.0)),"First operation exposes the fixed heart anatomy behind its splaid cover")
	check(heart_service.roles.recirculate_branch.visible and heart_service.roles.shunted_branch.visible and not heart_service.roles.recirculate.visible and heart_service.roles.shunted.visible,"Heart keeps both fixed return pipes while only the connected flow marker changes")
	check(not heart_service.roles.recirculate_tendon_taut.visible and heart_service.roles.recirculate_tendon_slack.visible and heart_service.roles.shunted_tendon_taut.visible and not heart_service.roles.shunted_tendon_slack.visible,"Shunted load transfers taut/slack poses only between connected tendons")
	var selected_taut_material: BaseMaterial3D = _active_tendon_material(heart_service.roles.shunted_tendon_taut)
	var selected_slack_material: BaseMaterial3D = _active_tendon_material(heart_service.roles.recirculate_tendon_slack)
	if selected_taut_material != null: print("HEART_TENDON_IMPORTED selected_taut emission_enabled=",selected_taut_material.emission_enabled," emission=",var_to_str(selected_taut_material.emission)," albedo=",var_to_str(selected_taut_material.albedo_color))
	if selected_slack_material != null: print("HEART_TENDON_IMPORTED unselected_slack emission_enabled=",selected_slack_material.emission_enabled," emission=",var_to_str(selected_slack_material.emission)," albedo=",var_to_str(selected_slack_material.albedo_color))
	check(selected_taut_material != null and selected_taut_material.emission_enabled and selected_taut_material.emission.b > selected_taut_material.emission.r*1.5 and selected_taut_material.emission.b > selected_taut_material.emission.g,"Imported selected taut tendon retains a cool cyan emissive cue distinct from the dark slack tendon")
	check(selected_slack_material != null and not selected_slack_material.emission_enabled,"Imported unselected slack tendon remains dark and non-emissive")
	check(heart_service.roles.anatomy_core.visible and heart_service.roles.coronary_vessels.visible and heart_service.roles.operated_reveal.visible and heart_service.roles.recirculate_eyelet.visible and heart_service.roles.shunted_eyelet.visible and heart_service.roles.recirculate_cuff.visible and heart_service.roles.shunted_cuff.visible and heart_service.roles.restraint_hardware.visible,"Heart anatomy, coronary detail, eyelets, cuffs and restraint hardware remain present")
	var original_heart_scene: Variant = load("res://assets/art/world/siphon_heart.glb")
	if original_heart_scene is PackedScene:
		var original_heart_model: Variant = original_heart_scene.instantiate()
		if original_heart_model is Node3D:
			game.level.add_child(original_heart_model)
			original_heart_model.transform = heart_service.hero.transform
			for visual in original_heart_model.find_children("*","MeshInstance3D",true,false): visual.layers = 0
			var visibility: Dictionary = _heart_core_camera_visibility(heart_service,game.player.camera.global_position,original_heart_model)
			print("HEART_CORE_LOS_SUMMARY rays=",visibility.rays," frame_clear=",visibility.frame_clear," original_clear=",visibility.original_clear," camera_facing_patches=",visibility.camera_facing_patches," frame_blockers=",var_to_str(visibility.frame_blockers))
			check(visibility.rays > 0 and visibility.frame_clear > 0,"Actual supported service-front camera has at least one unobstructed geometric sample of the imported shared heart core")
			original_heart_model.queue_free()
			await process_frame
		else:
			check(false,"Original merged siphon_heart PackedScene remains instantiable for comparison without replacing the Intake frame")
	else:
		check(false,"Original merged siphon_heart asset remains available outside the Intake-specific frame override")
	check(game.state.intake_machinery.machines.skin_bell.mode == "coupled","Changing the heart does not reset the bell's current state")
	check(_service_geometry_within_base("siphon_heart"),"Opened heart source vertices remain inside the existing hero-base footprint")
	check(saved.load_progress(game.progress_path) and saved.intake_machinery.machines.skin_bell == {"mode":"coupled","operated":true} and saved.intake_machinery.machines.siphon_heart == {"mode":"shunted","operated":true},"Both machine modes and operated latches survive the actual Campaign JSON disk codec")

	if not _arrange_at("siphon_heart"):
		check(false,"Heart remains reachable from the front for a reversible load change")
		await _finish(1)
		return
	await _request("interact")
	check(game.state.intake_machinery.machines.siphon_heart == {"mode":"recirculate","operated":true},"Heart mode reversal preserves its monotonic operated latch")
	await _await_service_transition("siphon_heart")
	check(is_equal_approx(heart_service.roles.reveal_cover.rotation.y,heart_service.rest.reveal_cover.y+deg_to_rad(85.0)),"Heart cover remains open after a later mode reversal")
	check(heart_service.roles.recirculate_branch.visible and heart_service.roles.shunted_branch.visible and heart_service.roles.recirculate.visible and not heart_service.roles.shunted.visible,"Recirculate mode selects only its connected return marker")
	check(heart_service.roles.recirculate_tendon_taut.visible and not heart_service.roles.recirculate_tendon_slack.visible and not heart_service.roles.shunted_tendon_taut.visible and heart_service.roles.shunted_tendon_slack.visible,"Reversal exchanges exact taut/slack tendon visibility on both fixed connected branches")
	check(heart_service.roles.anatomy_core.visible and heart_service.roles.coronary_vessels.visible and heart_service.roles.operated_reveal.visible and _service_geometry_within_base("siphon_heart"),"Opened anatomy persists within the existing heart base after reversal")
	check(saved.load_progress(game.progress_path) and saved.intake_machinery.machines.siphon_heart == {"mode":"recirculate","operated":true} and saved.checkpoint.intake_machinery == Machinery.fresh() and saved.level_start.intake_machinery == Machinery.fresh(),"Heart reversal persists current mode while keeping checkpoint/start state independent")

	# Rapid retoggle cancels/replaces the active Level-owned transition and lands
	# on the latest saved discrete pose without stale callbacks.
	if not _arrange_at("siphon_heart"):
		check(false,"Heart remains reachable to qualify a rapid retoggle")
		await _finish(1)
		return
	await _request("interact")
	var superseded_tween: Variant = heart_service.get("tween")
	check(game.state.intake_machinery.machines.siphon_heart.mode == "shunted" and superseded_tween is Tween and superseded_tween.is_running(),"Rapid retoggle first starts its owned shunt transition")
	if not _arrange_at("siphon_heart"):
		check(false,"Heart remains reachable for the rapid retoggle reversal")
		await _finish(1)
		return
	await _request("interact")
	var replacement_tween: Variant = heart_service.get("tween")
	check(game.state.intake_machinery.machines.siphon_heart.mode == "recirculate" and superseded_tween is Tween and not superseded_tween.is_running() and replacement_tween is Tween and replacement_tween.is_running(),"Reverse operation kills the superseded tween and owns only the replacement transition")
	await _await_service_transition("siphon_heart")
	check(is_equal_approx(heart_service.roles.reveal_cover.rotation.y,heart_service.rest.reveal_cover.y+deg_to_rad(85.0)) and heart_service.roles.operated_reveal.visible,"Rapid reversal preserves the open operated-heart reveal")

	# A user pause freezes the bound transition; unpause resumes the same tween to
	# its final saved state. The test driver itself is always-process so it can
	# observe pause/resume without advancing gameplay while the tree is paused.
	if not _arrange_at("siphon_heart"):
		check(false,"Heart remains reachable for the pause-safety transition")
		await _finish(1)
		return
	await _request("interact")
	var paused_tween: Variant = heart_service.get("tween")
	var wheel_at_start: float = heart_service.roles.wheel.rotation.z
	for _frame in 3: await process_frame
	var wheel_while_paused: float = heart_service.roles.wheel.rotation.z
	var cover_while_paused: float = heart_service.roles.reveal_cover.rotation.y
	check(absf(wheel_while_paused-wheel_at_start) > 0.000001,"Bound hinge tween advances with the unpaused tree before the pause probe")
	paused = true
	for _frame in 4: await process_frame
	check(paused_tween is Tween and paused_tween.is_running() and is_equal_approx(heart_service.roles.wheel.rotation.z,wheel_while_paused) and is_equal_approx(heart_service.roles.reveal_cover.rotation.y,cover_while_paused),"Bound heart hinge/tendon pose transition freezes while the game tree is paused")
	paused = false
	await _await_service_transition("siphon_heart")
	check(game.state.intake_machinery.machines.siphon_heart.mode == "shunted" and is_equal_approx(heart_service.roles.wheel.rotation.z,heart_service.rest.wheel.z+deg_to_rad(60.0)),"Unpause resumes the same bounded transition to its committed stop")

	# Reduced motion cancels an in-flight transition and snaps to the committed
	# pose; reduced-damage-flashes also disables the next transition.
	if not _arrange_at("siphon_heart"):
		check(false,"Heart remains reachable to qualify reduced-motion cancellation")
		await _finish(1)
		return
	await _request("interact")
	var cancelled_tween: Variant = heart_service.get("tween")
	check(cancelled_tween is Tween and cancelled_tween.is_running(),"Reduced-motion setting test begins with a running transition")
	game.settings["sound_test_reduced_motion"] = true
	for _frame in 2: await process_frame
	check(cancelled_tween is Tween and not cancelled_tween.is_running() and game.state.intake_machinery.machines.siphon_heart.mode == "recirculate" and is_equal_approx(heart_service.roles.reveal_cover.rotation.y,heart_service.rest.reveal_cover.y+deg_to_rad(85.0)),"Enabling reduced motion cancels tween and snaps to latest finite state")
	game.settings["sound_test_reduced_motion"] = false
	game.settings["reduced_damage_flashes"] = true
	if not _arrange_at("siphon_heart"):
		check(false,"Heart remains reachable to qualify the reduced-damage-effects path")
		await _finish(1)
		return
	await _request("interact")
	check(game.state.intake_machinery.machines.siphon_heart.mode == "shunted" and not (heart_service.get("tween") is Tween and heart_service.tween.is_running()),"Reduced damage flashes also applies the final mechanical pose immediately")
	game.settings["reduced_damage_flashes"] = false

	# Deliberate write failure must leave only the machine setting unchanged; no
	# resources or previous durable save are refunded/replaced.
	var before_failure: Dictionary = game.state.to_dict().duplicate(true)
	var old_progress: String = game.progress_path
	var prior_save_bytes: PackedByteArray = _read_bytes(old_progress)
	var prior_heart: Dictionary = game.level.intake_machine_services.siphon_heart
	var prior_wheel_rotation: Vector3 = prior_heart.roles.wheel.rotation
	var prior_cover_rotation: Vector3 = prior_heart.roles.reveal_cover.rotation
	var prior_recirculate_visible: bool = prior_heart.roles.recirculate.visible
	var prior_shunted_visible: bool = prior_heart.roles.shunted.visible
	var prior_recirculate_branch_visible: bool = prior_heart.roles.recirculate_branch.visible
	var prior_shunted_branch_visible: bool = prior_heart.roles.shunted_branch.visible
	var prior_recirculate_tendon_taut: bool = prior_heart.roles.recirculate_tendon_taut.visible
	var prior_recirculate_tendon_slack: bool = prior_heart.roles.recirculate_tendon_slack.visible
	var prior_shunted_tendon_taut: bool = prior_heart.roles.shunted_tendon_taut.visible
	var prior_shunted_tendon_slack: bool = prior_heart.roles.shunted_tendon_slack.visible
	var prior_operated_reveal: bool = prior_heart.roles.operated_reveal.visible
	check(not prior_save_bytes.is_empty(),"Successful machine save exists before deliberate write failure")
	game.progress_path = prefix+"_missing_directory/campaign.json"
	check(_arrange_at("siphon_heart"),"Heart remains arranged before failure-path interaction")
	await _request("interact")
	check(game.state.intake_machinery == before_failure.intake_machinery,"Failed save rolls back only finite machine state")
	check(is_equal_approx(game.level.intake_machine_services.siphon_heart.roles.wheel.rotation.z,prior_wheel_rotation.z) and is_equal_approx(game.level.intake_machine_services.siphon_heart.roles.reveal_cover.rotation.y,prior_cover_rotation.y) and game.level.intake_machine_services.siphon_heart.roles.operated_reveal.visible == prior_operated_reveal and game.level.intake_machine_services.siphon_heart.roles.recirculate.visible == prior_recirculate_visible and game.level.intake_machine_services.siphon_heart.roles.shunted.visible == prior_shunted_visible and game.level.intake_machine_services.siphon_heart.roles.recirculate_branch.visible == prior_recirculate_branch_visible and game.level.intake_machine_services.siphon_heart.roles.shunted_branch.visible == prior_shunted_branch_visible and game.level.intake_machine_services.siphon_heart.roles.recirculate_tendon_taut.visible == prior_recirculate_tendon_taut and game.level.intake_machine_services.siphon_heart.roles.recirculate_tendon_slack.visible == prior_recirculate_tendon_slack and game.level.intake_machine_services.siphon_heart.roles.shunted_tendon_taut.visible == prior_shunted_tendon_taut and game.level.intake_machine_services.siphon_heart.roles.shunted_tendon_slack.visible == prior_shunted_tendon_slack,"Failed save leaves the previously visible cover/anatomy/valve/tendon pose and both fixed branches unchanged without re-presenting it")
	check(game.message.begins_with("SAVE FAILED") and not FileAccess.file_exists(game.progress_path),"Deliberate missing-directory save actually fails")
	check(_read_bytes(old_progress) == prior_save_bytes,"Failed save preserves the existing durable machine save byte-for-byte")
	check(game.state.health == before_failure.health and game.state.armor == before_failure.armor and game.state.ammo == before_failure.ammo and game.state.owned_weapons == before_failure.owned_weapons,"Failed operation does not alter player resources")
	game.progress_path = old_progress

	# Exercise the actual production Main title->Continue path after a durable
	# save. The new Level must bind the save on build; no test-side present() call
	# repairs/replays the visual state.
	game.show_title()
	check(not game.playing and game.level == null and paused and _press_menu("Continue"),"Actual production title menu exposes its Continue callback after saving the operated machines")
	for _tick in range(120):
		if game.playing and not game.placement_pending and is_instance_valid(game.level): break
		await physics_frame
	check(game.playing and not game.placement_pending and not paused and is_instance_valid(game.level),"Actual Main Continue rebuilds the campaign scene from the durable v3 save")
	if is_instance_valid(game.level) and game.level.layout.data.get("id","") == "intake":
		var restored_bell: Dictionary = game.level.intake_machine_services.skin_bell
		var restored_heart: Dictionary = game.level.intake_machine_services.siphon_heart
		check(restored_heart.hero.scene_file_path == "res://assets/art/world/intake_heart_frame_v2.glb" and restored_heart.hero.name == "siphon_heart","Actual Main Continue retains the Intake-only heart frame override and established hero name")
		check(game.state.intake_machinery.machines.skin_bell == {"mode":"coupled","operated":true} and game.state.intake_machinery.machines.siphon_heart == {"mode":"shunted","operated":true},"Actual Continue restores both operated machine records without losing the current reversible mode")
		check(game.state.health == initial_budget.health and game.state.armor == initial_budget.armor and game.state.ammo == initial_budget.ammo and game.state.owned_weapons == initial_budget.owned_weapons and game.state.keys == initial_budget.keys and game.state.discoveries == initial_budget.discoveries,"Actual Main Continue grants no resources, keys or discoveries through the new mechanism path")
		check(is_equal_approx(restored_bell.roles.baffle.rotation.y,restored_bell.rest.baffle.y) and is_equal_approx(restored_bell.roles.pointer.rotation.z,restored_bell.rest.pointer.z) and restored_bell.roles.restraint_effigy.visible and restored_bell.roles.crown_load_cable.visible,"Freshly rebuilt bell immediately restores its coupled blade and fixed restraint path")
		check(is_equal_approx(restored_heart.roles.wheel.rotation.z,restored_heart.rest.wheel.z+deg_to_rad(60.0)) and is_equal_approx(restored_heart.roles.reveal_cover.rotation.y,restored_heart.rest.reveal_cover.y+deg_to_rad(85.0)),"Freshly rebuilt heart immediately restores its selected return and operated reveal pose")
		check(not restored_heart.roles.recirculate.visible and restored_heart.roles.shunted.visible and not restored_heart.roles.recirculate_tendon_taut.visible and restored_heart.roles.shunted_tendon_taut.visible and restored_heart.roles.anatomy_core.visible and restored_heart.roles.coronary_vessels.visible,"Freshly rebuilt heart restores the shunted flow/tendon and always-present anatomy without replaying a tween")
		check(restored_bell.get("tween") == null and restored_heart.get("tween") == null and game.state.checkpoint.intake_machinery == Machinery.fresh() and game.state.level_start.intake_machinery == Machinery.fresh(),"Continue snaps restored presentation immediately while the untouched checkpoint/start remain independently neutral")
		check(_service_geometry_within_base("skin_bell") and _service_geometry_within_base("siphon_heart"),"Restored v3 service meshes retain their native-verified base footprints")
	else:
		check(false,"Continued Level is the real Intake map with both service assemblies bound")

	await _finish(0)

func _read_bytes(path: String) -> PackedByteArray:
	var file := FileAccess.open(path,FileAccess.READ)
	if file == null: return PackedByteArray()
	var bytes: PackedByteArray = file.get_buffer(file.get_length())
	file.close()
	return bytes
