extends SceneTree
const MainSource = preload("res://scripts/main.gd")
class Fixture extends MainSource:
	func _capture_game_mouse() -> void: pass
var failures := 0

func _initialize() -> void:
	root.hide()
	call_deferred("run")

func check(ok: bool, detail: String) -> void:
	if not ok:
		failures += 1
		push_error(detail)

func run() -> void:
	var home := OS.get_environment("HOME")
	if not home.ends_with("/validation-home") or not OS.get_user_data_dir().begins_with(home+"/"):
		quit(2);return
	AudioServer.set_bus_mute(0,true)
	var game := Fixture.new()
	root.add_child(game)
	game.start_campaign(1)
	await physics_frame
	await physics_frame
	var player = game.player
	player.set_physics_process(false)
	for enemy in game.enemies: enemy.set_physics_process(false)
	var runtime = game.earned_runtime
	var id := "intake_reservoir_entry"
	var row: Dictionary = game.level.healing_stations[id]
	var aim: Vector3 = game.level.healing_machinery.station_world_point(id)
	player.global_position = Vector3(aim.x,row.root.global_position.y,aim.z-1.5)
	var direction: Vector3 = (aim-player.camera.global_position).normalized()
	player.rotation.y = atan2(-direction.x,-direction.z)
	player.camera.rotation.x = asin(direction.y)
	await physics_frame
	check(runtime.nearest_station(game).get("id")==id,"Close facing station missing")
	runtime._cache_display(game)
	check(runtime.display(game).get("id")==id,"Close prompt missing")
	# This optional comparator uses the exact previous Runtime script. It tests
	# CPU search only; no GPU draw/physical presentation claim.
	var baseline_path := OS.get_environment("NC_RESERVOIR_BASELINE")
	if not baseline_path.is_empty():
		var old_script = load(baseline_path)
		if old_script==null:
			check(false,"Cannot load old resolver")
		else:
			var old = old_script.new()
			old._markers=runtime._markers.duplicate()
			check(old.nearest_station(game)==runtime.nearest_station(game),"Old/new near result differs")
			for i in range(30):
				old._cache_display(game)
				runtime._cache_display(game)
			var old_samples: Array[float]=[]
			var new_samples: Array[float]=[]
			for round_index in range(6):
				for pass_index in range(2):
					var is_old := (pass_index+round_index)%2==0
					var start := Time.get_ticks_usec()
					for i in range(100):
						if is_old:
							old._cache_display(game)
							old._cache_display(game)
						else:
							runtime._cache_display(game)
					var elapsed := (Time.get_ticks_usec()-start)/100.0
					if is_old: old_samples.append(elapsed)
					else: new_samples.append(elapsed)
			old_samples.sort();new_samples.sort()
			print("Close-prompt CPU microseconds/physics-tick, old two passes vs new one: ",old_samples," -> ",new_samples)
	# Tamper with an exact bound component. Preflight cannot authorize a prompt.
	var dial: MeshInstance3D = row.nodes.DialFace
	var original := dial.position
	dial.position.x+=0.1
	check(runtime.nearest_station(game).is_empty(),"Moved dial bypassed validation")
	dial.position=original
	check(runtime.nearest_station(game).get("id")==id,"Restored canonical dial not admitted")
	player.rotation.y+=PI
	check(runtime.nearest_station(game).is_empty() and runtime.display(game).is_empty(),"Rear-facing or stale prompt admitted")
	player.global_position.z-=5.0
	check(runtime.nearest_station(game).is_empty(),"Out-of-range machine admitted")
	game.music.stop();game.effects.stop()
	await create_timer(0.18,true,false,true).timeout
	game.queue_free()
	await process_frame
	if failures==0: print("PASS native reservoir reach/aim, immediate prompt, strict live binding and invalidation")
	quit(1 if failures else 0)
