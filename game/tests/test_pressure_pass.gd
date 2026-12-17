extends SceneTree
## Arranged native runtime regression, never uses the installed game's profile.
const MainSource = preload("res://scripts/main.gd")
const Campaign = preload("res://scripts/campaign.gd")
const Supply = preload("res://scripts/earned_supplies.gd")
const Pools = preload("res://scripts/ammo_pools.gd")
const Preferences = preload("res://scripts/preferences.gd")
const WallClock = preload("res://tests/wall_clock_wait.gd")
const EnemySource = preload("res://scripts/enemy.gd")
class ProbeMain extends MainSource:
	# A hidden SubViewport is never the desktop's focused game window.
	# Keep the fixture's rendering and game logic native without capturing the mouse.
	func _capture_game_mouse() -> void: pass
	var read_requested := false
	func pause_game() -> void:
		if read_requested: super.pause_game()

var failures := 0
var view: SubViewport
var frames := OS.get_environment("NULL_CHOIR_CAPTURE_DIR")
func _initialize() -> void:
	root.hide()
	call_deferred("_run")

func snap(name: String) -> void:
	if frames.is_empty(): return
	await process_frame
	await RenderingServer.frame_post_draw
	var picture := view.get_texture().get_image()
	check(picture != null and not picture.is_empty() and picture.save_png(frames.path_join(name+".png")) == OK,"captured "+name)

func check(value: bool, line: String) -> void:
	if value:
		print("PASS "+line)
	else:
		failures += 1
		push_error("PRESSURE: "+line)

func _entry(main: Node,index: int) -> void:
	main.state.new_campaign(0)
	for i in range(index): main.state.complete_level()
	main.loaded_positions = false
	await main.start_level()
	await physics_frame

func _arranged_enemy(main: Node,role: String,point: Vector3) -> Node3D:
	var actor := EnemySource.new()
	main.level.add_child(actor)
	actor.configure(main,{"id":"arranged_"+role,"kind":role,"cell":[0,0],"yaw":0.0})
	actor.global_position = point
	actor.set_physics_process(false)
	return actor

func _check_fans_and_infighting(main: Node) -> void:
	var camera: Camera3D = main.player.camera
	var site := camera.global_position-camera.global_basis.z*8.0-Vector3.UP*1.4
	var aim: Vector3 = main.player.global_position+Vector3.UP
	for role in ["caster","guardian","nursery_warden","choir_avatar"]:
		var actor := _arranged_enemy(main,role,site)
		var tell := actor.get_node_or_null("CommittedShotTell")
		if tell == null:
			check(false,role+" has an attached fan warning")
			actor.queue_free()
			continue
		actor.target = main.player
		if role in ["nursery_warden","choir_avatar"]: actor._attack_variant = 1
		actor._begin_attack(aim)
		tell._physics_process(1.0/60.0)
		var drawn = tell.get_node_or_null("CommittedProjectileFan")
		var lanes: int = actor.combat_visual_state()["fan_count"]
		check(lanes >= 3 and is_instance_valid(drawn) and drawn.visible and drawn.multimesh.visible_instance_count == lanes*6,role+" draws an attached warning for every committed lane")
		actor.queue_free()
	var crawler := _arranged_enemy(main,"crawler",site)
	var worker := _arranged_enemy(main,"worker",site+Vector3.RIGHT*5.0)
	crawler.alerted = true
	crawler._has_last_known = true
	crawler._searching = true
	crawler._search_time = 0.5
	crawler.take_damage(1,worker)
	check(crawler.target == worker,"a living enemy can draw a searcher's attention away from the player")
	crawler._physics_process(1.0/60.0)
	check(not crawler._searching and not crawler._has_last_known and crawler._search_time == 0.0,"infighting clears the stale player search")
	crawler.queue_free()
	worker.queue_free()

func _run() -> void:
	var home := OS.get_environment("HOME")
	if home.is_empty() or not OS.get_user_data_dir().begins_with(home+"/"):
		push_error("PRESSURE: isolated profile required")
		quit(1)
		return
	var original := Campaign.new()
	original.new_campaign(0)
	var legacy: Dictionary = original.to_dict()
	legacy.ammo = [0,53,7,44,2,9]
	check(original.from_dict(legacy),"existing six-slot campaign envelope loads")
	check(original.ammo[1] == 97 and original.ammo[3] == 0,"legacy separate reserve folds into Rivets once")
	var folded: Dictionary = original.to_dict()
	check(original.from_dict(folded) and original.ammo[1] == 97,"Continue does not duplicate folded ammunition")
	var pref := Preferences.new()
	check(pref.binding_text("survey").contains("Tab") and pref.binding_text("records").contains("J"),"Tab and J are visible default bindings")
	var main := ProbeMain.new()
	main.progress_path = "user://pressure_preview_save.json"
	main.settings_path = "user://pressure_preview_preferences.json"
	if not frames.is_empty():
		view = SubViewport.new()
		view.size = Vector2i(640,360)
		view.own_world_3d = true
		view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		root.add_child(view)
		view.add_child(main)
	else:
		root.add_child(main)
	main.set_process_unhandled_input(false)
	await _entry(main,0)
	if not main.playing:
		check(false,"Intake entry")
		quit(1)
		return
	var names := ["tool","rivet","scatter","sawtooth","marrow_report","choir_report"]
	var distinct: Array[int] = []
	for cue in names:
		if main.effects.streams.has(cue):
			var wav: AudioStreamWAV = main.effects.streams[cue]
			distinct.append(hash(wav.data))
	check(distinct.size() == names.size() and distinct.all(func(item): return distinct.count(item) == 1),"all six loaded weapon reports have distinct PCM")
	check(not main.earned_runtime._markers.keys().any(func(key):return str(key).begins_with("carrier:")),"live enemies do not advertise supplies")
	var neighbor
	for actor in main.enemies:
		if actor.active and actor.kind == "worker":
			neighbor = actor
			break
	if is_instance_valid(neighbor):
		neighbor.alerted = false
		check(not neighbor.hear_player_shot(neighbor.global_position+Vector3(20,0,0),4.0) and not neighbor.alerted,"enemy cannot hear outside the weapon's audible radius")
		check(neighbor.hear_player_shot(neighbor.global_position+Vector3(2,0,0),4.0) and neighbor.alerted,"audible shot gives a live worker a target")
	else:
		check(false,"authored active worker exists")
	main.state.owned_weapons.append(3)
	main.state.weapon = 3
	main.state.ammo[1]=25
	main.state.ammo[3]=0
	check(main.player.fire() and main.state.ammo[1] == 24 and main.state.ammo[3] == 0,"actual repeater shot spends the pistol reserve")
	main.state.weapon = 1
	var hud_view: Dictionary = main.hud.draw_state()
	check(not hud_view.arsenal[3].empty and not hud_view.arsenal[1].empty,"HUD sees shared stock for both weapons")
	main.state.owned_weapons.append(2)
	main.state.weapon = 2
	main.state.ammo[2] = 9
	Input.action_press("fire")
	check(main.player.fire() and main.state.ammo[2] == 8,"initial Scattergun shot consumes one shell")
	for i in range(56): await physics_frame
	Input.action_release("fire")
	check(main.state.ammo[2] == 6,"holding through the next recock consumes two shells")
	if not main.playing: main.resume_game()
	main.hud.survey.toggle()
	check(main.hud.survey.visible and main.playing and not paused,"map stays out of the way of live gameplay")
	await snap("intake-corner-map")
	main.hud.survey.hide()
	main.state.discover(0)
	main.notify("Prior incoming transmission",5)
	main.read_requested = true
	main._show_recent_record()
	main.read_requested = false
	check(paused and not main.playing and main.menu_scroll.visible and main.menu.get_child(0).text.contains("Intake Work Order"),"copied record opens from play and pauses the room")
	await process_frame
	await process_frame
	check(not main.hud.message_label.visible,"prior transmission cannot obscure the open record")
	await snap("record-from-play")
	main.resume_game()
	await _entry(main,1)
	if not main.playing:
		check(false,"Foundry entry")
		quit(1)
		return
	var foothold: Vector3 = main.level.layout.world_position([17.0,27.0])
	main.player.global_position=foothold
	main.notify("RECOVERY MEMORY ONLY: SAVE FAILED",5)
	main.pressure_fixtures.cross_floor(main.player)
	check(not main.pressure_fixtures.event.is_empty() and not main.pressure_fixtures.activated,"floor contact warns before damage begins")
	check(main.message.begins_with("RECOVERY MEMORY ONLY: SAVE FAILED"),"trap warning does not hide a pending save failure")
	main.message_time = 0.0
	for i in range(90):
		await physics_frame
	check(main.pressure_fixtures.activated and "encounter:foundry_furnace_crossfire" in main.state.removed,"live lamp calls the existing Foundry squad")
	check(main.pressure_fixtures.warning_text().begins_with("LIVE CONTACT  /  KEEP OUT") and main.hud.labels.Hazard.visible,"the live trap is distinct and survives the encounter cue")
	check(is_equal_approx(main.pressure_fixtures.boundary.scale.x,2.45),"live contact draws the damage perimeter")
	check(main.state.health < 100,"staying on the energized floor damages the player")
	await snap("foundry-live-contact")
	main.player.position = main.level.layout.world_position(main.level.layout.data.spawn)
	for i in 308: await physics_frame
	check(main.pressure_fixtures.warning_text()=="FLOOR CLEAR" and main.pressure_fixtures.event.is_empty(),"clear cue follows retirement, not discharge")
	check(EnemySource.health_cap("nursery_warden",0,1.0)>300,"Merciful boss durability increased")
	await _entry(main,4)
	var boss
	for actor in main.enemies:
		if actor.kind == "nursery_warden":
			boss = actor
			break
	if is_instance_valid(boss) and main.playing:
		if not boss.encounter_id.is_empty(): main.activate_encounter(boss.encounter_id)
		boss.target = main.player
		boss._attack_variant = 1
		boss._begin_attack(main.player.global_position+Vector3.UP)
		boss._release_attack()
		var spray: Array = main.level.get_children().filter(func(node): return node.get_script() == EnemySource.Projectile and node.shooter == boss)
		check(spray.size() >= 3,"actual Merciful Warden release creates a projectile fan")
	else:
		check(false,"authored Merciful Warden loads")
	_check_fans_and_infighting(main)
	main.show_title()
	main.music.stop()
	main.effects.stop()
	await WallClock.seconds(self,0.18)
	main.queue_free()
	await process_frame
	await process_frame
	if failures==0: print("PASS pressure pass source-native regression; arranged, not a campaign playthrough")
	quit(1 if failures>0 else 0)
