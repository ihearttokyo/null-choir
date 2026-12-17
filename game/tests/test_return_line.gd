extends SceneTree
## Arranged death, pickup, save and Continue boundaries, not played combat.
const Main = preload("res://scripts/main.gd")
const Radio = preload("res://scripts/field_radio.gd")
const Seals = preload("res://scripts/seal_guardians.gd")
var game
var failed := false

func _initialize() -> void:
	root.hide()
	call_deferred("_run")

func check(value: bool, context: String) -> bool:
	if not value:
		failed = true
		push_error(context)
	return value

func _run() -> void:
	var index := -1
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--level="): index = int(arg.get_slice("=",1))
	if not index in range(8) or not OS.get_user_data_dir().begins_with(OS.get_environment("HOME")+"/") or not OS.get_environment("HOME").ends_with("/validation-home"):
		quit(2)
		return
	game = Main.new()
	game.settings_path = "user://radio_preferences.json"
	game.progress_path = "user://radio_save.json"
	root.add_child(game)
	for reverse in [false,true]:
		await exercise(index,reverse)
		game.show_title()
		await process_frame
		if failed: break
	game.music.stop()
	game.effects.stop()
	await preload("res://tests/wall_clock_wait.gd").seconds(self,.2)
	game.free()
	await process_frame
	await process_frame
	if not failed: print("PASS chapter ",index," both seal orders, disk Continue, gate, single-line objectives and restored bearings")
	quit(1 if failed else 0)

func freeze() -> void:
	game.player.set_physics_process(false)
	for actor in game.enemies: actor.set_physics_process(false)
	await physics_frame
	await physics_frame

func exercise(index: int, reverse: bool) -> void:
	game.state.new_campaign(1)
	for prior in index: game.state.complete_level()
	if not check(game._save()==OK,"save handoff"): return
	await game.continue_campaign()
	if not check(game.playing and game.state.level_index==index and game.message==Radio.CALLS[index],"missing chapter call on disk Continue"): return
	await freeze()
	if index == 3 and not reverse:
		# Firing down the entry corridor can hit a dormant Catalogue member.
		# Wake the squad without announcing two seals the player does not have.
		game.activate_encounter("reliquary_catalogue")
		check("encounter:reliquary_catalogue" in game.state.removed and game.message==Radio.CALLS[index],"early alarm must not claim both registers")
	var view = game.hud.draw_state()
	check(view.objective==Radio.TASKS[index] and view.seal_text.contains(Radio.ROUTES[index][0]) and view.seal_text.contains(Radio.ROUTES[index][1]),"both route landmarks")
	var keys: Array = game.level.layout.data.interactions.filter(func(spec): return spec.has("seal_bearer"))
	if not check(keys.size()==2,"two keys"): return
	if reverse: keys.reverse()
	for key in keys:
		var actor = game.enemies.filter(func(a): return a.id==key.seal_bearer)[0]
		var driver = Main.ExportEarnedDeathTick.new()
		driver.game = game
		driver.observer = game.player
		driver.carrier = actor
		game.add_child(driver)
		await physics_frame
		await physics_frame
		check(driver.completed and driver.defeated,"production death "+actor.id)
		driver.free()
		var drop: Dictionary = Seals.drop_for(game.state,key.seal_bearer)
		if not check(not drop.is_empty(),"pending seal at corpse"): return
		var delta := Vector2(drop.position[0]-game.player.position.x,drop.position[2]-game.player.position.z)
		var line: String = game.hud.draw_state().seal_text
		check(line.contains(key.key.to_upper()+": "+Radio.bearing(delta)),"true drop bearing")
		if not check(game._save()==OK,"pending drop saves"): return
		game.show_title()
		await game.continue_campaign()
		if not check(game.playing and game.hud.draw_state().seal_text==line,"restored drop and route"): return
		check(game.message.contains("Walk over") and not game.message.contains("Get both"),"Continue directs the player to the loose seal")
		await freeze()
		game.hud._process(0)
		var label: Label = game.hud.labels.SealState
		check(label.get_visible_line_count()==1 and label.get_line_count()==1,"unclipped seal line")
		game.player.position = Vector3(drop.position[0],drop.position[1]-.16,drop.position[2])
		game.reset_supply_sweep()
		await game._verify_passive_tick()
		if not check(game.state.keys.count(key.key)==1 and Seals.drop_for(game.state,key.seal_bearer).is_empty(),"walk-over seal collection"): return
		# Return to a supported entry pose for the next save.
		game.player.position = game.level.layout.world_position(game.level.layout.data.spawn)
		game.reset_supply_sweep()
		await physics_frame
	if index == 3 and reverse:
		game.activate_encounter("reliquary_catalogue")
		check(game.message=="THE COMMAND CHANNEL RECOGNIZES BOTH REGISTERS","earned cue still plays")
	check(game.unlock_door(game.level.layout.data.doors[0].id),"gate opens after both")
	check(game.hud.draw_state().objective=="BREAK THE RESTRAINT","warden still required")
	print("ORDER ",index," ",keys[0].key," inventory=",game.state.ammo)
