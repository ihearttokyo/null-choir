extends SceneTree
## Verifies the narrowly scoped Intake heart logical-art alias using the real Main/Level fixture.
## This is a source fixture, not a gameplay, rendered-art, or export-package qualification.

const Main = preload("res://scripts/main.gd")
const Level = preload("res://scripts/level.gd")
const StaticSelectedLevel = preload("res://tests/fixtures/static_selected_level.gd")

var failures: int = 0

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var game = Main.new() # Deliberately do not enter Main or initialize audio, UI, or saves.
	game.state = StaticSelectedLevel.fresh_selected(0,1)
	var level = Level.new()
	game.level = level
	root.add_child(level)
	var foreign_assembly: Node3D = null
	check(level.build(game,0),"Actual Intake Level builds for the export-art fixture")
	if failures == 0:
		var hero: Node3D = level.get_node_or_null("siphon_heart")
		var service: Dictionary = level.intake_machine_services.get("siphon_heart",{})
		var assembly: Node3D = service.get("assembly")
		var source_root: Node3D = service.get("source_root")
		var roles: Dictionary = service.get("roles",{})
		var core: MeshInstance3D = roles.get("anatomy_core")
		check(hero != null and hero.scene_file_path == Level.INTAKE_HEART_FRAME_SCENE,"The logical heart uses the exact Intake frame scene")
		check(assembly != null and assembly.get_parent() == hero and assembly.scene_file_path == Level.INTAKE_SERVICE_SCENES["siphon_heart"],"The live service assembly is the exact direct child scene")
		check(source_root != null and level._intake_service_hierarchy_is_valid("siphon_heart",source_root,roles),"The live semantic service roles satisfy the production hierarchy contract")
		check(core != null and core.mesh != null and core.mesh.get_surface_count() > 0,"The actual imported anatomy core has mesh surfaces")
		check(bool(game._export_art_checks().get("art_siphon_heart",false)),"Exact Intake frame plus live heart service satisfies logical siphon_heart art count")

		var saved_frame: String = hero.scene_file_path
		hero.scene_file_path = "res://assets/art/world/siphon_heart.glb"
		check(_heart_art_rejected(game),"Wrong frame scene path is not aliased")
		hero.scene_file_path = saved_frame

		var saved_service: Dictionary = service
		level.intake_machine_services.erase("siphon_heart")
		check(_heart_art_rejected(game),"Missing live service record is not aliased")
		level.intake_machine_services["siphon_heart"] = saved_service

		var saved_name: StringName = hero.name
		hero.name = "unrelated_hero"
		check(_heart_art_rejected(game),"Wrong logical hero name is not aliased")
		hero.name = saved_name

		assembly.reparent(level,true)
		check(_heart_art_rejected(game),"Service assembly outside the hero subtree is not aliased")
		assembly.reparent(hero,true)

		var saved_roles: Dictionary = service.roles
		saved_roles.erase("anatomy_core")
		check(_heart_art_rejected(game),"Missing anatomy_core role is not aliased")
		saved_roles["anatomy_core"] = core

		var saved_service_scene: String = assembly.scene_file_path
		assembly.scene_file_path = "res://assets/art/world/other_service.glb"
		check(_heart_art_rejected(game),"Wrong service scene path is not aliased")
		assembly.scene_file_path = saved_service_scene

		var foreign_scene: PackedScene = load(Level.INTAKE_SERVICE_SCENES["siphon_heart"])
		foreign_assembly = foreign_scene.instantiate() as Node3D
		root.add_child(foreign_assembly)
		var foreign_source_root: Node3D = foreign_assembly
		if foreign_source_root.name != "HeartServiceRoot" and foreign_assembly.get_child_count() == 1:
			foreign_source_root = foreign_assembly.get_child(0) as Node3D
		var foreign_roles: Dictionary = {}
		for role_name in roles:
			var original_part: Node3D = roles[role_name]
			foreign_roles[role_name] = foreign_source_root.find_child(original_part.name,true,false)
		var foreign_source_binding_valid: bool = foreign_source_root == foreign_assembly
		if foreign_source_root != foreign_assembly:
			foreign_source_binding_valid = foreign_assembly.get_child_count() == 1 and foreign_source_root.get_parent() == foreign_assembly and level._intake_identity_transform(foreign_assembly)
		foreign_source_binding_valid = foreign_source_binding_valid and level._intake_service_root_transform_is_valid("siphon_heart",foreign_source_root)
		check(foreign_source_root != source_root and foreign_source_binding_valid and level._intake_service_hierarchy_is_valid("siphon_heart",foreign_source_root,foreign_roles),
			"Independent imported service has its own valid wrapper, source root, transform, and semantic roles")
		var saved_source_root: Node3D = service.source_root
		var saved_live_roles: Dictionary = service.roles
		service["source_root"] = foreign_source_root
		service["roles"] = foreign_roles
		check(_heart_art_rejected(game),"A foreign but internally valid HeartServiceRoot/role tree is not aliased")
		service["source_root"] = saved_source_root
		service["roles"] = saved_live_roles

		check(bool(game._export_art_checks().get("art_siphon_heart",false)) and assembly.get_parent() == hero and service.roles.get("anatomy_core") == core,
			"All verifier-only negative mutations are restored")
	if is_instance_valid(foreign_assembly): foreign_assembly.free()
	if is_instance_valid(level): level.free()
	if is_instance_valid(game): game.free()
	if failures == 0:
		print("PASS Intake export art alias fixture: exact production identity/path/role gates and negative controls; no gameplay or package claim")
	quit(0 if failures == 0 else 1)

func _heart_art_rejected(game: Node) -> bool:
	return not bool(game._export_art_checks().get("art_siphon_heart",false))

func check(condition: bool, detail: String) -> void:
	if not condition:
		failures += 1
		push_error(detail)
