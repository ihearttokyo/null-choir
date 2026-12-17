extends SceneTree
## Hidden native contact/receipt checks. Set NULL_CHOIR_CAPTURE_DIR for Metal frames.
const Main = preload("res://scripts/main.gd")
const Clock = preload("res://tests/wall_clock_wait.gd")
class Probe extends Main:
	func _capture_game_mouse() -> void: pass
	func pause_game() -> void: pass

var view: SubViewport
var game: Probe
var failures := 0
var frames := OS.get_environment("NULL_CHOIR_CAPTURE_DIR")

func _initialize() -> void:
	root.hide()
	call_deferred("run")

func check(ok: bool, context: String) -> void:
	if not ok:
		push_error(context)
		failures += 1

func shot(id: String) -> void:
	await process_frame
	await process_frame
	if frames.is_empty(): return
	await RenderingServer.frame_post_draw
	var img := view.get_texture().get_image()
	check(img != null and not img.is_empty() and img.save_png(frames.path_join(id+".png"))==OK,"capture "+id)

func run() -> void:
	var home := OS.get_environment("HOME")
	if not home.ends_with("/validation-home") or not OS.get_user_data_dir().begins_with(home+"/"):
		quit(2)
		return
	view = SubViewport.new()
	view.size = Vector2i(640,360)
	view.own_world_3d = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(view)
	game = Probe.new()
	game.progress_path = "user://return_contacts.json"
	game.settings_path = "user://return_prefs.json"
	view.add_child(game)
	for index in [0,2,4,5]:
		game.state.new_campaign(1)
		for i in index: game.state.complete_level()
		await game.start_level()
		if not game.playing:
			check(false,"entry "+str(index))
			break
		game.player.set_physics_process(false)
		for actor in game.enemies: actor.set_physics_process(false)
		await physics_frame
		await physics_frame
		game.message_time = 0
		if index < 4:
			await hazard(index)
		else:
			await bundle(index)
		game.show_title()
		await process_frame
	game.music.stop()
	game.effects.stop()
	await Clock.seconds(self,.2)
	view.queue_free()
	await process_frame
	await process_frame
	if failures==0: print("PASS active drain and sloped vent, actual Nursery/Ossuary multi-grant pickups; staged poses and damage")
	quit(1 if failures else 0)

func hazard(index: int) -> void:
	var fx = game.pressure_fixtures
	var p: Vector3 = fx.floor_point
	game.player.position = p+Vector3(0,0.2,4)
	game.player.camera.look_at(p,Vector3.UP)
	fx._begin(fx.control,p)
	await shot("warn"+str(index))
	check(not fx.activated and game.state.health==100 and game.hud.labels.Hazard.visible,"advance warning")
	for i in 78: await physics_frame
	await shot("live"+str(index))
	check(fx.activated and fx.warning_text().contains("KEEP OUT"),"distinct live perimeter")
	var radius: float = fx.boundary.basis.x.x
	if index==2:
		check(radius>1.45 and radius<3.25,"expanding gas front")
		for i in 126: await physics_frame
		await shot("gas-full")
		check(is_equal_approx(fx.boundary.basis.x.x,3.25),"gas reaches full extent")
		for i in 16:
			var a := TAU*i/16.0
			var edge: Vector3 = fx.boundary.to_global(Vector3(cos(a),0,sin(a)))
			var floor_at: Vector3 = game.level.layout.world_position([edge.x/4.0,edge.z/4.0])
			check(absf(edge.y-floor_at.y-.095)<.04,"ramp rim supported at "+str(i))
	else: check(is_equal_approx(radius,2.45),"blood hazard size")
	game.player.position = p+Vector3.UP*.04
	await physics_frame
	await physics_frame
	check(game.state.health<100,"contact damage")

func bundle(index: int) -> void:
	var weapon := 3 if index==4 else 4
	var checks := {}
	var ok := await game._verify_registered_weapon(weapon,checks,"bundle")
	check(ok and checks.get("bundle_finite_ammo_conservation",false),"finite ammo and real registered unlock")
	await shot("bundle"+str(index))
	var line: Label = game.hud.labels.Receipt
	print("RECEIPT ",line.text.replace("\n"," | ")," ammo=",game.state.ammo)
	check(line.visible and line.get_visible_line_count()==line.get_line_count() and line.get_line_count()<=2,"receipt entirely visible")
	check(line.text.contains(game.Player.WEAPONS[weapon].name) and line.text.contains(game.AmmoPools.label_for(weapon)),"equipped weapon and pool visible")
	if index==5: check(line.text.contains(game.Player.WEAPONS[2].name),"second unlock retained")
