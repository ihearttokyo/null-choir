extends SceneTree
const StaticSelectedLevel = preload("res://tests/fixtures/static_selected_level.gd")
## Arranged, scripted-input geometry witness. Not earned combat, physical input,
## campaign completion, rendering or performance acceptance. Level keeps every
## production art/scenery/floor/wall/door collider; no Enemy instances are spawned.
const Level = preload("res://scripts/level.gd")
const Player = preload("res://scripts/player.gd")
const Campaign = preload("res://scripts/campaign.gd")
const Preferences = preload("res://scripts/preferences.gd")
const MOVEMENT = ["move_left","move_right","move_forward","move_back"]
const ROUTES = [
	preload("res://tests/test_intake_gallery_traversal_v2.gd").CASES,
	preload("res://tests/test_foundry_gantry_traversal_v2.gd").CASES,
	preload("res://tests/test_processional_choir_walk_traversal_v2.gd").CASES,
	preload("res://tests/test_reliquary_archive_rim_traversal_v2.gd").CASES,
	preload("res://tests/test_nursery_crossing_traversal_v2.gd").CASES,
	preload("res://tests/test_ossuary_marrow_traversal_v3.gd").CASES,
	preload("res://tests/test_inversion_crossing_traversal_v2.gd").CASES,
	preload("res://tests/test_heart_crossing_traversal_v2.gd").CASES,
]
class Host extends Node:
	var state = Campaign.new()
	var level
	var player
	var playing = false
	var settings = {"head_bob":false,"camera_shake":false,"sensitivity":1.0,"invert_y":false}
	func hurt_player(damage: int) -> void: state.health -= damage
var failures: int = 0
var host
var total_ticks: int = 0

func _initialize() -> void: call_deferred("run")
func expect(ok: bool, message: String) -> bool:
	if not ok:
		failures += 1
		push_error(message)
	return ok
func release_actions() -> void:
	for action in MOVEMENT:
		if InputMap.has_action(action): Input.action_release(action)

func run() -> void:
	Preferences.new().apply_bindings()
	var index := -1
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--level="): index = int(arg.get_slice("=",1))
	if not expect(index in range(8) and Engine.physics_ticks_per_second==60 and Engine.time_scale==1.0,"Explicit route and native clock required"):
		quit(1)
		return
	host = Host.new()
	root.add_child(host)
	host.state = StaticSelectedLevel.fresh_selected(index,1)
	host.level = Level.new()
	host.add_child(host.level)
	var expected: int = ROUTES[index].size()*2
	var exercised := 0
	if expect(expected >= 2 and host.level.build(host,index),"Production geometry with actual floor revision"):
		await physics_frame
		await physics_frame
		for spec in ROUTES[index]:
			for reverse in [false,true]:
				var cells: Array = spec.cells.duplicate(true)
				if reverse: cells.reverse()
				await traverse(spec.id+(":reverse" if reverse else ":forward"),cells)
				exercised += 1
				release_actions()
				host.playing = false
				if is_instance_valid(host.player): host.player.free()
				host.player = null
	host.free()
	await physics_frame
	await process_frame
	var ok := failures == 0 and expected == exercised
	print("PASS" if ok else "FAIL"," ROUTES ",index," exercised=",exercised," expected=",expected," failures=",failures," ticks=",total_ticks)
	quit(0 if ok else 1)

func traverse(id: String, cells: Array) -> void:
	var player = Player.new()
	host.player = player
	host.level.add_child(player)
	player.configure(host)
	player.position = host.level.layout.world_position(cells[0])+Vector3.UP*.08
	host.playing = true
	for tick in 30: await physics_frame
	if not expect(player.is_on_floor(),id+": start real floor"): return
	var health: int = host.state.health
	var ticks := 0
	var grounded := 0
	for index in range(1,cells.size()):
		var target: Vector3 = host.level.layout.world_position(cells[index])
		var reached := false
		for step in 720:
			var delta: Vector3 = target-player.position
			var distance := Vector2(delta.x,delta.z).length()
			var velocity := Vector2(player.velocity.x,player.velocity.z)
			if distance < .18 and velocity.length() < .7:
				reached = true
				break
			# Brake the current autorun controller with real opposing input. The old
			# fixtures coasted several metres past the target after releasing Forward.
			var desired := Vector2(delta.x,delta.z).limit_length(3.0)*4.0
			var command := (desired-velocity*.88)/4.0
			player.look(Vector2(wrapf(player.rotation.y-atan2(-command.x,-command.y),-PI,PI),0))
			Input.action_press("move_forward",minf(1.0,command.length()))
			await physics_frame
			ticks += 1
			total_ticks += 1
			if player.is_on_floor(): grounded += 1
			var floor_point: Vector3 = host.level.layout.world_position([player.position.x/4.0,player.position.z/4.0])
			var gap: float = player.position.y-floor_point.y
			if not expect(player.position.is_finite() and host.state.health==health and gap >= -.10 and gap <= .75,id+": native support/health"): return
		release_actions()
		if not expect(reached,id+": waypoint "+str(index)+" at "+str(player.position)): return
	for tick in 20: await physics_frame
	var end: Vector3 = host.level.layout.world_position(cells.back())
	var gap := Vector2(player.position.x-end.x,player.position.z-end.z).length()
	expect(gap<.4 and player.is_on_floor() and ticks>0 and grounded>=ticks*.9,id+": grounded arrival")
	print("ROUTE ",id," gap=",gap," grounded=",grounded," ticks=",ticks)
