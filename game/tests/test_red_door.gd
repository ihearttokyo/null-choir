extends SceneTree
const Bay = preload("res://scripts/red_door.gd")
const MainSource = preload("res://scripts/main.gd")
class TestMain extends MainSource:
	func _capture_game_mouse() -> void: pass
var game: Node
var failed := false

func _initialize() -> void:
	root.hide()
	call_deferred("run")

func check(value: bool, message: String) -> void:
	if not value:
		failed = true
		push_error(message)

func button(label: String) -> Button:
	for node in game.menu.get_children():
		if node is Button and not node.is_queued_for_deletion() and node.text == label: return node
	return null

func aim(at: Vector3) -> void:
	var prologue: Node3D = game.red_door
	var direction: Vector3 = at-prologue.camera.global_position
	prologue.body.rotation.y = atan2(-direction.x,-direction.z)
	prologue.camera.rotation.x = atan2(direction.y,Vector2(direction.x,direction.z).length())

func walk(at: Vector3) -> void:
	var prologue: Node3D = game.red_door
	Input.action_press("move_forward")
	for i in range(420):
		var offset: Vector3 = at-prologue.body.position
		if Vector2(offset.x,offset.z).length() < 0.85: break
		aim(Vector3(at.x,prologue.camera.global_position.y,at.z))
		await physics_frame
	Input.action_release("move_forward")
	prologue.set_active(false)
	prologue.set_active(true)
	await physics_frame
	check(Vector2(prologue.body.position.x-at.x,prologue.body.position.z-at.z).length()<1.1,"Could not walk to "+str(at)+" from "+str(prologue.body.position))

func use(index: int) -> void:
	var prologue: Node3D = game.red_door
	aim(prologue.terminal[index].global_position)
	await physics_frame
	await physics_frame
	check(not prologue.prompt.text.is_empty(),"No native proximity/LOS prompt at action "+str(index))
	var event := InputEventAction.new()
	event.action = "interact"
	event.pressed = true
	root.push_input(event)
	await physics_frame
	await physics_frame
	event = event.duplicate()
	event.pressed = false
	root.push_input(event)
	await physics_frame

func run() -> void:
	var home: String = OS.get_environment("HOME")
	if not OS.get_user_data_dir().begins_with(home+"/") or not home.ends_with("/validation-home"):
		push_error("Requires isolated validation HOME")
		quit(2)
		return
	AudioServer.set_bus_mute(0,true)
	var valid_bay := Node3D.new()
	var lining := MeshInstance3D.new()
	valid_bay.add_child(lining)
	check(Bay._render_only_bay(valid_bay),"Render-only mesh root improperly refused")
	var bad := StaticBody3D.new()
	check(not Bay._render_only_bay(bad),"Physics scene root bypassed render-only contract")
	valid_bay.add_child(bad)
	check(not Bay._render_only_bay(valid_bay),"Nested physics body bypassed render-only contract")
	valid_bay.free()
	var receiver_center := Vector3(0,1.24,5.05)
	var receiver_volume := AABB(receiver_center-Vector3(.42,.37,.28),Vector3(.84,.74,.56))
	var fitted_face := AABB(receiver_center-Vector3(.31,.24,.1),Vector3(.62,.48,.26))
	check(Bay._admit_focal_bounds(fitted_face,receiver_volume,receiver_center,Vector2(.48,.42)),"A centered full replacement inside the live radio volume can render")
	check(not Bay._admit_focal_bounds(AABB(fitted_face.position+Vector3(1,0,0),fitted_face.size),receiver_volume,receiver_center,Vector2(.48,.42)),"A displaced focus asset must not hide the original visible radio")
	check(not Bay._admit_focal_bounds(AABB(fitted_face.position,Vector3(.05,.05,.26)),receiver_volume,receiver_center,Vector2(.48,.42)),"A token fitting isn't a replacement for the entire face")
	var surface := MeshInstance3D.new()
	var shape_mesh := BoxMesh.new()
	var finish := StandardMaterial3D.new()
	shape_mesh.material = finish
	surface.mesh = shape_mesh
	check(Bay._opaque_focal_mesh(surface),"Opaque authored focal presentation is allowed")
	finish.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	check(not Bay._opaque_focal_mesh(surface),"A transparent replacement cannot disable the visible collider fallback")
	surface.free()
	game = TestMain.new()
	root.add_child(game)
	var remap := InputEventKey.new()
	remap.physical_keycode = KEY_PRINT
	remap.pressed = true
	remap.ctrl_pressed = true
	check(game.preferences.bind_event("interact",remap),"Prologue test must exercise a real remapped Interact")
	var snapshot: Dictionary = game.state.to_dict()
	game.show_difficulty()
	button("Relentless").pressed.emit()
	await physics_frame
	await physics_frame
	check(is_instance_valid(game.red_door) and not game.playing and game.level == null,"Difficulty button did not start the standalone prologue")
	check(game.red_door.beat == 0,"Wrong entry phase")
	var legend: String = game.red_door.prompt.text
	check(legend.begins_with("Answer emergency radio") and legend.contains("Print") and legend.contains("Ctrl") and legend.contains("Gamepad bottom") and not legend.contains("Physical"),"Brief opening legend must preserve remap/modifier and use a controller-neutral button name")
	check(is_instance_valid(game.red_door.bay_art) and game.red_door.bay_art.scene_file_path == game.red_door.BAY_ART_PATH,"Actual editable-derived service-bay GLB not active")
	var need_replacements := OS.get_environment("NC_REQUIRE_AUTHORED_FOCALS") == "1"
	for spec in [["RadioFace",0],["BreakerFace",1]]:
		var key: String = spec[0]
		var target: StaticBody3D = game.red_door.terminal[spec[1]]
		var collision := target.get_child(1) as CollisionShape3D
		check(collision != null and not collision.disabled and target.collision_layer == 1,"The exact original use collider stays enabled at "+key)
		var placeholders: Array = game.red_door._control_placeholders.get(key,[])
		check(placeholders.size() == 3,"Track every legacy mesh, never the target body, for "+key)
		if need_replacements:
			check(game.red_door.bay_art.find_children(key,"MeshInstance3D",true,false).size() == 1,"Single authored focal replacement required for "+key)
			check(placeholders.all(func(visual): return not visual.visible),"Authored focal face replaces (not overlays) legacy render meshes at "+key)
	check(is_instance_valid(game.red_door.score) and game.red_door.score.bus == &"Music" and game.red_door.score.playing and game.red_door.score.stream.loop,"Actual looping original prologue track not on Music bus")
	await use(0)
	check(game.red_door.beat == 1,"Radio did not advance the prologue")
	game._pause_red_door()
	check(paused and not game.red_door.active and button("Resume") != null,"Prologue pause not isolated")
	button("Resume").pressed.emit()
	await physics_frame
	await walk(Vector3(5.1,0,0.2))
	await walk(Vector3(5.1,0,-5.7))
	check(game.red_door.body.position.y>0.5,"Player did not climb the stair ramp")
	check(game.red_door._heard_stair_hint and game.red_door.dialogue.text.contains("Third tread") and game.red_door.dialogue.text.contains(Bay.RADIO_CALL),"Approach must earn the stair cue and the line the door repeats")
	check(not game.red_door._live_breaker_lamp.visible,"Power return pilot falsely signals the live circuit before interaction")
	var closed_extent: float = game.red_door.door.scale.y
	await use(1)
	check(game.red_door.beat == 2 and not game.red_door._decoy_answered,"Breaker did not begin the staged reveal")
	check(game.red_door._live_breaker_lamp.visible,"Power return must be indicated after throwing the real breaker")
	check(game.red_door._score_target_db <= -35.0,"Score not ducked for door imitation")
	check(not game.red_door.dialogue.text.contains("one level below"),"Correction spoiled the staged decoy")
	aim(game.red_door.terminal[2].global_position)
	await physics_frame
	await physics_frame
	check(game.red_door.prompt.text.is_empty(),"Reply can skip the decoy")
	await create_timer(0.9).timeout
	check(game.red_door.door.scale.y < closed_extent*0.1 and game.red_door.dialogue.text == "FROM THE RED DOOR\n"+Bay.RADIO_CALL,"Doorway quote not isolated")
	game._pause_red_door()
	var reveal_time: float = game.red_door._reveal_elapsed
	await create_timer(0.2,true).timeout
	check(game.red_door._reveal_elapsed == reveal_time,"Paused reveal advanced")
	button("Resume").pressed.emit()
	await create_timer(2.1).timeout
	check(game.red_door._decoy_answered and game.red_door.dialogue.text.contains("one level below"),"Radio correction or recap missing")
	await use(2)
	check(game.red_door.beat == 3 and game.red_door.objective.text.contains("Mara"),"Rescue route not established")
	check(game.red_door._score_target_db > -25.0,"Score did not return on route to the lower stair")
	await walk(Vector3(5.1,0,-0.8))
	check(game.red_door._cross_time>0.0,"Return silhouette did not trigger on movement")
	await walk(Vector3(-4.7,0,6.6))
	check(game.state.to_dict() == snapshot and not FileAccess.file_exists(game.progress_path),"Prologue changed campaign/save before handoff")
	await use(3)
	await physics_frame
	check(game.red_door == null and game.playing and game.level != null and game.state.level_index == 0,"Handoff failed to start Intake")
	check(not FileAccess.file_exists(game.progress_path),"Opening handoff unexpectedly saved")
	check(game.message == game.FieldRadio.briefing(0) and game.message.contains("both seals") and game.message.contains("MARA") and game.hud.visible,"Normal HUD and rescue cue must survive the handoff")
	check(game.music.playback_context == "campaign" and game.music.player.stream.resource_path == game.music.level_tracks[0],"Opening did not hand off to the unchanged Intake score")
	game.show_title()
	game.state.level_index = 1
	var intermission_state: Dictionary = game.state.to_dict()
	game._show_menu("THE INTAKE RESTORED",[["Descend to The Foundry",game.start_level],["Return to title",game.show_title]])
	game._show_descent_intermission()
	var dispatch: RichTextLabel = game.menu.get_child(game.menu.get_child_count()-1)
	check(dispatch.text.contains("Once you opened the gate, I made it to the service lift.") and dispatch.text.contains("used your voice") and dispatch.text.contains("before they open it"),"Mara payoff missing after Intake")
	check(button("Descend to The Foundry").has_focus() and game.state.to_dict() == intermission_state,"Dispatch displaced Descend focus or changed state")
	game.show_title()
	game.show_difficulty()
	button("Merciful").pressed.emit()
	game.show_title()
	check(game.red_door == null and paused and game.level == null,"Abandon left prologue running")
	game.music.stop()
	game.effects.stop()
	await preload("res://tests/wall_clock_wait.gd").seconds(self,0.18)
	game.queue_free()
	await process_frame
	if not failed: print("PASS Red Door: native movement, ramp, contextual radio/breaker, reveal, pause, first threat, Intake handoff and save isolation")
	quit(1 if failed else 0)
