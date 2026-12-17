extends SceneTree

const MainSource = preload("res://scripts/main.gd")
const EnemySource = preload("res://scripts/enemy.gd")
const Motion = preload("res://scripts/enemy_motion.gd")
const Projectile = preload("res://scripts/projectile.gd")

const PREVIOUS_COOLDOWNS := {
	"crawler":0.8,"worker":1.7,"caster":2.2,
	"brute":3.0,"guardian":2.6,"summoner":3.8,
	"nursery_warden":3.2,"choir_avatar":3.0}
const TARGET_COOLDOWNS := {
	"crawler":0.68,"worker":1.45,"caster":1.85,
	"brute":2.6,"guardian":2.25,"summoner":3.25,
	"nursery_warden":2.75,"choir_avatar":2.6}
const EXPECTED_RECOVERY := {
	"crawler":0.45,"worker":0.65,"caster":0.9,
	"brute":0.0,"guardian":0.9,"summoner":0.7,
	"nursery_warden":0.0,"choir_avatar":1.1}
const EXPECTED_FAN_PROFILES := [
	{"role":"caster","variant":0,"phase":0,"count":3,"spread":0.22,"radial":false,"origin_height":1.4},
	{"role":"guardian","variant":0,"phase":0,"count":3,"spread":0.10,"radial":false,"origin_height":1.65},
	{"role":"nursery_warden","variant":1,"phase":0,"count":3,"spread":0.16,"radial":false,"origin_height":2.8},
	{"role":"nursery_warden","variant":1,"phase":1,"count":5,"spread":0.16,"radial":false,"origin_height":2.8},
	{"role":"choir_avatar","variant":0,"phase":0,"count":3,"spread":0.22,"radial":false,"origin_height":2.8},
	{"role":"choir_avatar","variant":0,"phase":1,"count":5,"spread":0.22,"radial":false,"origin_height":2.8},
	{"role":"choir_avatar","variant":1,"phase":0,"count":8,"spread":0.0,"radial":true,"origin_height":2.8},
	{"role":"choir_avatar","variant":1,"phase":1,"count":12,"spread":0.0,"radial":true,"origin_height":2.8}]

class FixtureMain extends MainSource:
	func pause_game() -> void: pass # No menu or window focus in this hidden fixture.
	func _ready() -> void:
		set_process(false)

var game
var failures := 0
var fixture_number := 0
var native_metal_readback := false

func _initialize() -> void:
	AudioServer.set_bus_mute(0,true)
	root.hide()
	call_deferred("run")

func run() -> void:
	game = FixtureMain.new()
	root.add_child(game)
	game.state.new_campaign(0)
	game.level = game.Level.new()
	game.add_child(game.level)
	if not game.level.layout.load_level(0):
		push_error("ATTACK RHYTHM RED: actual Intake fixture must load")
		quit(1)
		return
	game.player = game.Player.new()
	game.level.add_child(game.player)
	game.player.configure(game)
	game.player.set_physics_process(false)
	game.player.position = Vector3(0,0.04,0)
	game.player.camera.current = true
	game.playing = true
	native_metal_readback = DisplayServer.get_name() != "headless" and RenderingServer.get_current_rendering_method() == "mobile" and RenderingServer.get_current_rendering_driver_name() == "metal"
	if not native_metal_readback:
		print("SKIP actual MultiMesh world-position readback: this lane-geometry assertion requires the native Mobile/Metal renderer; headless/Dummy does not provide reliable instance-transform readback")
	await physics_frame
	await physics_frame
	check_cooldowns()
	if failures == 0:
		await check_fan_profiles()
	if failures == 0:
		await check_phase_transition_tells()
	if is_instance_valid(game):
		game.free()
		game = null
	await process_frame
	if failures > 0:
		quit(1)
		return
	print("PASS attack rhythm/identity: all eight role intervals shorten without damage/windup/recovery/HP/snapshot changes; committed fan tell geometry matches actual projectile directions across normal/ruptured boss variants. Exact lane world-position readback is a native Mobile/Metal-only check. No human dodgeability, rendered readability or campaign coverage claim.")
	quit(0)

func check_cooldowns() -> void:
	for role in Motion.ATTACK_COOLDOWNS:
		var actor = make_actor(role,Vector3(18.0+fixture_number*2.0,0,18.0))
		if role == "summoner": actor._summoned_total = 6 # Exercise cadence at its finite lifetime cap.
		var saved_snapshot: Dictionary = actor.snapshot()
		actor._begin_attack(game.player.global_position+Vector3.UP)
		check(is_equal_approx(actor.telegraph_time,float(EnemySource.WINDUPS[role])),role+" retains its authored warning duration")
		actor.telegraph_time = 0.0
		actor._release_attack()
		var expected: float = float(TARGET_COOLDOWNS[role])
		check(expected < float(PREVIOUS_COOLDOWNS[role]),role+" has a shorter base rest than the #120 profile")
		check(is_equal_approx(Motion.attack_cooldown(role),expected) and is_equal_approx(actor.attack_time,expected),role+" release uses its frozen role-owned base rest")
		check(is_equal_approx(actor.recovery_time,float(EXPECTED_RECOVERY[role])),role+" preserves its existing release/recovery window")
		check(actor.snapshot() == saved_snapshot and actor.hp == actor.max_hp,role+" attack timing leaves authored/saved actor HP, pose and alert unchanged")
		if role in ["nursery_warden","choir_avatar"]:
			actor.phase = 1 # Arranged rupture-phase multiplier; no HP/save mutation.
			actor._attack_variant = 1
			actor._begin_attack(game.player.global_position+Vector3.UP)
			actor.telegraph_time = 0.0
			actor._release_attack()
			check(is_equal_approx(actor.attack_time,expected*0.8),role+" phase-two cadence retains the established multiplier")
		remove_actor(actor)
		clear_projectiles()
	check(Projectile.SPEED == 12.0 and Projectile.DAMAGE == 14,"Hostile projectile speed and per-hit ceiling are unchanged")

func check_fan_profiles() -> void:
	for profile in EXPECTED_FAN_PROFILES:
		var role: String = profile.role
		var actor = make_actor(role,Vector3(0,0,-8))
		actor.phase = int(profile.phase)
		actor._attack_variant = int(profile.variant)
		game.player.camera.look_at(actor.global_position+Vector3.UP*1.4,Vector3.UP)
		var aim: Vector3 = game.player.global_position+Vector3.UP
		actor._begin_attack(aim)
		var state: Dictionary = actor.combat_visual_state()
		check(state.phase == "windup" and int(state.fan_count) == int(profile.count),role+" committed tell advertises the exact lane count")
		check(is_equal_approx(float(state.fan_spread),float(profile.spread)) and bool(state.fan_radial) == bool(profile.radial),role+" committed tell advertises the attack's exact spacing and shape")
		var saved_snapshot: Dictionary = actor.snapshot()
		var saved_hp: int = actor.hp
		var tell = actor.get_node_or_null("CommittedShotTell")
		if is_instance_valid(tell): tell._physics_process(1.0/60.0)
		var dots = tell.get_node_or_null("CommittedProjectileFan") if is_instance_valid(tell) else null
		check(is_instance_valid(dots) and dots.visible and dots.multimesh.visible_instance_count == int(profile.count)*6,role+" draws one six-sample telegraph lane per committed shot")
		if is_instance_valid(dots) and native_metal_readback:
			check_tell_points(actor,state,dots,float(profile.origin_height))
		actor._release_attack()
		var flights: Array = game.level.get_children().filter(func(node): return node.get_script() == Projectile and node.shooter == actor and not node.is_queued_for_deletion())
		check(flights.size() == int(profile.count),role+" releases exactly its advertised number of projectiles")
		check_flight_vectors(actor,state,flights,float(profile.origin_height))
		if role == "guardian": check_guardian_close_geometry(actor,flights,float(profile.origin_height))
		check(actor.snapshot() == saved_snapshot and actor.hp == saved_hp,role+" committed volley does not alter saved actor HP/pose/alert")
		remove_actor(actor)
		clear_projectiles()

func check_tell_points(actor: Node3D,state: Dictionary,tell: MultiMeshInstance3D,origin_height: float) -> void:
	var origin: Vector3 = actor.global_position+Vector3.UP*origin_height
	var aim: Vector3 = actor.get("_committed_aim")
	var forward: Vector3 = (aim-origin).normalized()
	var count: int = int(state.fan_count)
	var spread: float = float(state.fan_spread)
	var radial: bool = bool(state.fan_radial)
	for lane_index in count:
		var angle: float = float(lane_index)*TAU/count if radial else (lane_index-(count-1)/2.0)*spread
		var lane_direction: Vector3 = forward.rotated(Vector3.UP,angle)
		for sample in 6:
			var expected: Vector3 = origin+lane_direction*(4.0+sample*4.0)
			var actual: Vector3 = (tell.global_transform*tell.multimesh.get_instance_transform(lane_index*6+sample)).origin
			check(actual.is_equal_approx(expected),"visible committed lane samples match its immutable fan vector")

func check_phase_transition_tells() -> void:
	for profile in [
		{"role":"nursery_warden","variant":1,"origin_height":2.8,"before":3,"next_variant":0,"next_count":0,"next_radial":false},
		{"role":"choir_avatar","variant":0,"origin_height":2.8,"before":3,"next_variant":1,"next_count":12,"next_radial":true},
		{"role":"choir_avatar","variant":1,"origin_height":2.8,"before":8,"next_variant":0,"next_count":5,"next_radial":false}]:
		var role: String = profile.role
		var actor = make_actor(role,Vector3(0,0,-8))
		actor.phase = 0
		actor._attack_variant = int(profile.variant)
		game.player.camera.look_at(actor.global_position+Vector3.UP*1.4,Vector3.UP)
		actor._begin_attack(game.player.global_position+Vector3.UP)
		var ordinary: Dictionary = actor.combat_visual_state()
		var tell = actor.get_node_or_null("CommittedShotTell")
		if is_instance_valid(tell): tell._physics_process(1.0/60.0)
		check(int(ordinary.fan_count) == int(profile.before),role+" initially advertises the normal-phase lanes")
		actor._counter_time = 2.0
		actor.take_damage(int(actor.max_hp/2)+1,game.player)
		actor._physics_process(0.0)
		check(actor.phase==1 and actor.telegraph_time>0,"real damage crosses the threshold without staggering the active tell")
		var ruptured: Dictionary = actor.combat_visual_state()
		if is_instance_valid(tell): tell._physics_process(1.0/60.0)
		var current_fan = tell.get_node_or_null("CommittedProjectileFan") if is_instance_valid(tell) else null
		check(int(ruptured.fan_count) == int(profile.before) and ruptured.variant == int(profile.variant) and actor._committed_phase == 0,role+" freezes the original lane count/phase/variant through the same windup")
		check(is_instance_valid(current_fan) and current_fan.visible and current_fan.multimesh.visible_instance_count == int(profile.before)*6,role+" keeps the previously advertised lane geometry stable until release")
		if is_instance_valid(current_fan) and native_metal_readback: check_tell_points(actor,ruptured,current_fan,float(profile.origin_height))
		actor._release_attack()
		var flights: Array = game.level.get_children().filter(func(node): return node.get_script() == Projectile and node.shooter == actor and not node.is_queued_for_deletion())
		check(flights.size() == int(profile.before),role+" discharge uses the exact lanes advertised before the phase transition")
		check_flight_vectors(actor,ruptured,flights,float(profile.origin_height))
		check(is_equal_approx(actor.attack_time,float(Motion.ATTACK_COOLDOWNS[role])),role+" uses the cooldown phase committed at windup start")
		actor._begin_attack(game.player.global_position+Vector3.UP)
		var next: Dictionary = actor.combat_visual_state()
		check(next.variant == int(profile.next_variant) and actor._committed_phase == 1,role+" next commitment captures the new rupture phase and correct next variant")
		check(int(next.fan_count) == int(profile.next_count) and bool(next.fan_radial) == bool(profile.next_radial),role+" next commitment advertises the new phase's exact attack geometry")
		remove_actor(actor)
		clear_projectiles()

func check_guardian_close_geometry(actor: Node3D,flights: Array,origin_height: float) -> void:
	if flights.size() != 3: return
	var origin: Vector3 = actor.global_position+Vector3.UP*origin_height
	var forward: Vector3 = (actor.get("_committed_aim")-origin).normalized()
	for distance in [5.0,10.0]:
		var center: Vector3 = origin+forward*distance
		var offsets: Array[float] = []
		for flight in flights:
			var lane: Vector3 = flight.velocity.normalized()
			var plane_distance: float = distance/lane.dot(forward)
			var lane_point: Vector3 = origin+lane*plane_distance
			offsets.append(lane_point.distance_to(center))
		offsets.sort()
		check(offsets.size() == 3 and offsets[0] < 0.001 and offsets[1] > 0.32 and offsets[2] > 0.32,"guardian exact committed shots keep only the centerline within the 0.32m target radius at "+str(distance)+"m")

func check_flight_vectors(actor: Node3D,state: Dictionary,flights: Array,origin_height: float) -> void:
	if flights.size() != int(state.fan_count): return
	var origin: Vector3 = actor.global_position+Vector3.UP*origin_height
	var aim: Vector3 = actor.get("_committed_aim")
	var forward: Vector3 = (aim-origin).normalized()
	var count: int = int(state.fan_count)
	var spread: float = float(state.fan_spread)
	var radial: bool = bool(state.fan_radial)
	for lane_index in count:
		var angle: float = float(lane_index)*TAU/count if radial else (lane_index-(count-1)/2.0)*spread
		var expected: Vector3 = forward.rotated(Vector3.UP,angle)*Projectile.SPEED
		var matching: Array = flights.filter(func(node): return node.global_position.is_equal_approx(origin) and node.velocity.is_equal_approx(expected))
		check(matching.size() == 1,str(actor.kind)+" projectile lane matches the warned committed vector exactly once")

func make_actor(role: String,point: Vector3):
	fixture_number += 1
	var actor = EnemySource.new()
	game.level.add_child(actor)
	actor.configure(game,{"id":"attack_rhythm_"+role+"_"+str(fixture_number),"kind":role,"cell":[0.5,0.5],"yaw":0.0})
	actor.position = point
	actor.set_physics_process(false)
	actor.target = game.player
	game.enemies.append(actor)
	return actor

func remove_actor(actor: Node) -> void:
	if game.enemies.has(actor): game.enemies.erase(actor)
	if is_instance_valid(actor): actor.free()

func clear_projectiles() -> void:
	for child in game.level.get_children():
		if child.get_script() == Projectile: child.free()

func check(condition: bool,message: String) -> void:
	if condition:
		return
	failures += 1
	push_error("ATTACK RHYTHM: "+message)
