extends CharacterBody3D

const GroundMovement = preload("res://scripts/ground_movement.gd")
const Variation = preload("res://scripts/weapon_variation.gd")
const Projectile = preload("res://scripts/projectile.gd")
const SpriteHitQuery = preload("res://scripts/sprite_hit_query.gd")
const AmmoPools = preload("res://scripts/ammo_pools.gd")
const WEAPONS = [
	{"name":"IMPACT TOOL","asset":"painted-v3/impact_tool","damage":28,"interval":0.36,"range":2.7,"pellets":1,"max_ammo":0,"low_ammo":0,"useful_range":2.7},
	{"name":"RIVET PISTOL","asset":"native-v5/rivet_pistol","damage":22,"interval":0.21,"range":140.0,"pellets":1,"max_ammo":240,"low_ammo":20,"useful_range":140.0},
	{"name":"SCATTERGUN","asset":"painted-v3/scattergun","damage":15,"interval":0.7,"range":32.0,"pellets":7,"max_ammo":32,"low_ammo":4,"useful_range":8.0},
	{"name":"SAWTOOTH REPEATER","asset":"painted-v3/sawtooth_repeater","damage":16,"interval":0.085,"range":140.0,"pellets":1,"max_ammo":240,"low_ammo":30,"useful_range":24.0},
	{"name":"MARROW LAUNCHER","asset":"painted-v3/marrow_launcher","damage":110,"interval":0.8,"range":96.0,"pellets":1,"max_ammo":24,"low_ammo":3,"useful_range":48.0},
	{"name":"CHOIR DISRUPTOR","asset":"painted-v3/choir_disruptor","damage":40,"interval":0.16,"range":24.0,"pellets":3,"max_ammo":120,"low_ammo":12,"useful_range":16.0}]
const SPREAD = [Vector2.ZERO,Vector2(-0.065,0),Vector2(0.065,0),Vector2(-0.0325,-0.039),Vector2(0.0325,-0.039),Vector2(-0.0325,0.039),Vector2(0.0325,0.039)]
var game: Node
var camera: Camera3D
var weapon_cooldowns: Array[float] = [0.0,0.0,0.0,0.0,0.0,0.0]
var cooldown: float:
	get:
		return weapon_cooldowns[game.state.weapon] if game != null else 0.0
	set(value):
		if game != null: weapon_cooldowns[game.state.weapon] = maxf(0,value)
var dry_fire_time: float = 0.0
var shot_flash: float = 0.0
var stride: float = 0.0
var recoil: float = 0.0
# No initializer/setter on construction: restoring/recreating Player keeps saved heat.
var _repeater_spread: float:
	get: return float(game.state.repeater_heat) if game != null else 0.0
	set(value):
		if game != null: game.state.repeater_heat = clampf(value,0.0,0.07)
var _visual_sequence: Array[int] = [0,0,0,0,0,0]
var active_play_time: float = 0.0
var _combat_relay_remaining: float = 0.0
var _combat_relay_primed: bool = false
var _last_shots: Array[float] = [-INF,-INF,-INF,-INF,-INF,-INF]
var _repeat_release_intervals: Array[float] = [0.0,0.0,0.0,0.0,0.0,0.0]
var _repeat_weapon: int = -1
var _repeat_started_at: float = -1.0
var _fire_pressed: bool = false
# One real edge, admitted only during the last 80 ms of an existing recovery.
# Never alter the cooldown, synthesize a hold or carry a shot to another weapon.
const TAP_GRACE := 0.080
var _tap_weapon := -1
var _weapon_intent: int = -1
var _fire_release_required: bool = false
var _interact_release_required: bool = false
var _ground_movement = GroundMovement.new()

func configure(owner_game: Node) -> void:
	game = owner_game
	collision_layer = 2
	collision_mask = 1 | 4
	floor_snap_length = 0.5
	var shape = CollisionShape3D.new()
	var capsule = CapsuleShape3D.new()
	capsule.radius = 0.32
	capsule.height = 1.65
	shape.shape = capsule
	shape.position.y = 0.85
	add_child(shape)
	camera = Camera3D.new()
	camera.position.y = 1.55
	camera.fov = 85
	camera.near = 0.08
	add_child(camera)
	camera.current = true

func _unhandled_input(event: InputEvent) -> void:
	if not _current_map() or not game.playing: return
	if event is InputEventMouseMotion:
		look(event.screen_relative * game.settings.sensitivity * 0.002)
	if game.has_method("queue_use_asset_input") and game.queue_use_asset_input(self,event):
		_fire_pressed = false
		_tap_weapon = -1
		if event.is_action_pressed("fire"): _fire_release_required = true
		return
	if event.is_action_released("interact"): _interact_release_required = false
	if event.is_action_pressed("interact") and not event.is_echo() and not _interact_release_required and game.has_method("_queue_interaction_input"):
		game._queue_interaction_input(self)
	if event.is_action_released("fire"):
		_end_repeat()
		_fire_release_required = false
	if event.is_action_pressed("fire") and not event.is_echo() and not _fire_release_required:
		_fire_pressed = true
		_tap_weapon = game.state.weapon if cooldown > 0.0 and cooldown <= TAP_GRACE else -1
	if not event.is_echo():
		if event.is_action_pressed("weapon_next"): _weapon_intent = 6
		if event.is_action_pressed("weapon_previous"): _weapon_intent = 7
		for index in range(6):
			if event.is_action_pressed("weapon_"+str(index+1)): _weapon_intent = index

func look(delta: Vector2) -> void:
	if delta != Vector2.ZERO and game.has_method("clear_observations"): game.clear_observations()
	rotation.y -= delta.x
	camera.rotation.x = clampf(camera.rotation.x - delta.y * (-1 if game.settings.invert_y else 1), -1.35, 1.35)

func _physics_process(delta: float) -> void:
	if not _current_map() or not game.playing or game.state.health <= 0: return
	var held := Input.is_action_pressed("fire") and not _fire_release_required
	if _repeat_weapon >= 0 and (not held or _repeat_weapon != game.state.weapon): _end_repeat()
	active_play_time += delta
	if _combat_relay_primed:
		_combat_relay_remaining = maxf(0.0,_combat_relay_remaining-delta)
		if _combat_relay_remaining <= 0.0: _combat_relay_primed = false
	for index in range(weapon_cooldowns.size()):
		var remaining := weapon_cooldowns[index]-delta
		weapon_cooldowns[index] = remaining if index == _repeat_weapon and held else maxf(0,remaining)
	if not Input.is_action_pressed("fire"): _fire_release_required = false
	if not Input.is_action_pressed("interact"): _interact_release_required = false
	if game.state.weapon != 3 or not Input.is_action_pressed("fire"):
		_repeater_spread = move_toward(_repeater_spread,0,delta*0.06)
	dry_fire_time = maxf(0,dry_fire_time-delta)
	shot_flash = maxf(0,shot_flash-delta)
	recoil = move_toward(recoil,0,delta*7)
	# Action strengths honor remaps/analog input without normalizing digital diagonals.
	var axes := Vector2(Input.get_axis("move_left","move_right"),Input.get_axis("move_back","move_forward"))
	var right := Vector2(basis.x.x,basis.x.z)
	var forward := Vector2(-basis.z.x,-basis.z.z)
	# Automatic fast movement. The preserved legacy run binding has no speed effect.
	var travel: Vector2 = _ground_movement.travel(delta,axes,right,forward,true,is_on_floor())
	velocity.x = travel.x/delta
	velocity.z = travel.y/delta
	if not is_on_floor(): velocity.y -= delta*24
	else: velocity.y = -0.5
	move_and_slide()
	for index in get_slide_collision_count():
		var normal := get_slide_collision(index).get_normal()
		if absf(normal.y) >= cos(floor_max_angle): continue # Preserve walkable slopes/ceilings.
		_ground_movement.block(Vector2(normal.x,normal.z))
	var stick = Input.get_vector("look_left","look_right","look_up","look_down")
	look(stick * delta * 2.6 * game.settings.sensitivity)
	stride += Vector2(velocity.x,velocity.z).length()*delta
	camera.position.y = 1.55 + (sin(stride*1.8)*0.035 if game.settings.head_bob else 0.0)
	if game.settings.camera_shake: camera.position.x = sin(shot_flash*200)*shot_flash*0.1
	else: camera.position.x = 0
	var interaction: bool = game._consume_interaction_input(self,not _interact_release_required) if game.has_method("_consume_interaction_input") else false
	if interaction: game.interact()
	if not _current_map() or not game.playing: return # Interaction may retire this player/map.
	var selection := _weapon_intent
	_weapon_intent = -1
	if selection < 0:
		if Input.is_action_just_pressed("weapon_next"): selection = 6
		if Input.is_action_just_pressed("weapon_previous"): selection = 7
		for index in range(6):
			if Input.is_action_just_pressed("weapon_"+str(index+1)): selection = index
	if selection == 6: cycle_weapon(1)
	elif selection == 7: cycle_weapon(-1)
	elif selection in game.state.owned_weapons: game.state.weapon = selection
	if _repeat_weapon >= 0 and _repeat_weapon != game.state.weapon: _end_repeat()
	if _tap_weapon >= 0 and _tap_weapon != game.state.weapon:
		_fire_pressed = false # A released edge belongs to the old weapon, even on this tick.
		_tap_weapon = -1
	if cooldown > TAP_GRACE or _fire_release_required:
		_tap_weapon = -1
	var attempt := _fire_pressed or held or (_tap_weapon >= 0 and cooldown <= 0.0)
	if attempt and cooldown <= 0.0: _tap_weapon = -1
	_fire_pressed = false
	var fired := fire() if attempt else false
	if not _current_map() or not game.playing: return
	if not fired and game.has_method("observe_player"): game.observe_player()
	elif fired and game.has_method("observe_interaction"): game.observe_interaction()
	if game.has_method("update_passive_triggers"): game.update_passive_triggers(self)
	if not _current_map() or not game.playing: return
	if game.has_method("update_encounter_triggers"): game.update_encounter_triggers(self)
	if not _current_map() or not game.playing: return
	game.state.position = position
	game.state.yaw = preload("res://scripts/enemy.gd").canonical_yaw(rotation.y)
	# Native float32 Euler limits can round beyond the serialized +/-1.35 bound.
	game.state.pitch = clampf(camera.rotation.x,-1.35,1.35)
	if position.y < -12: game.hurt_player(200)

func cycle_weapon(direction: int) -> void:
	var inventory = game.state.owned_weapons
	var index = inventory.find(game.state.weapon)
	game.state.weapon = inventory[posmod(index+direction,inventory.size())]

func shot_age(index: int = -1) -> float:
	if index < 0: index = game.state.weapon
	return active_play_time-_last_shots[index]

func combat_relay_seconds() -> float:
	return _combat_relay_remaining if _combat_relay_primed else 0.0

func prime_combat_relay() -> void:
	if not _current_map() or not game.playing or game.state.health <= 0: return
	# A second close defeat refreshes the same single charge; it never stacks.
	_combat_relay_remaining = 3.0
	_combat_relay_primed = true

func last_shot_sequence(index: int = -1) -> int:
	return _visual_sequence[game.state.weapon if index < 0 else index]

func weapon_frame() -> int:
	var age := shot_age()
	var interval: float = WEAPONS[game.state.weapon].interval
	if age >= interval: return 0
	return 1 if age < interval*0.5 else 2

func _end_repeat() -> void:
	if _repeat_weapon < 0: return
	var index := _repeat_weapon
	var minimum_recovery: float = _repeat_release_intervals[index]
	if minimum_recovery <= 0.0: minimum_recovery = WEAPONS[index].interval
	weapon_cooldowns[index] = maxf(weapon_cooldowns[index],minimum_recovery-shot_age(index))
	_repeat_weapon = -1
	_repeat_started_at = -1.0

func cancel_actions() -> void:
	velocity = Vector3.ZERO
	_ground_movement.reset() # Existing pause/restore cancellation must not revive old momentum.
	if game.has_method("clear_observations"): game.clear_observations()
	_end_repeat()
	_fire_pressed = false
	_tap_weapon = -1
	_weapon_intent = -1
	if game != null and game.has_method("_cancel_interaction_input"): game._cancel_interaction_input(self)
	_fire_release_required = Input.is_action_pressed("fire")
	_interact_release_required = Input.is_action_pressed("interact")
	if game != null and game.has_method("cancel_supply_input"): game.cancel_supply_input()

func fire() -> bool:
	if not Engine.is_in_physics_frame(): return false
	if not _current_map() or not game.playing or game.state.health <= 0: return false
	var original_map: Node = game.level
	var index = game.state.weapon
	var ammo_pool: int = AmmoPools.pool_for(index)
	if ammo_pool > 0 and game.state.ammo[ammo_pool] <= 0:
		_tap_weapon = -1
		if dry_fire_time <= 0:
			dry_fire_time = 0.35
			if game.has_method("dry_fire"): game.dry_fire(index)
			if not _shot_current(original_map): return false
		var inventory = game.state.owned_weapons
		var selected = inventory.find(index)
		game.state.weapon = 0
		for offset in range(1,inventory.size()+1):
			var candidate = inventory[posmod(selected+offset,inventory.size())]
			var candidate_pool: int = AmmoPools.pool_for(candidate)
			if candidate_pool > 0 and game.state.ammo[candidate_pool] > 0:
				game.state.weapon = candidate
				break
		_end_repeat()
		return false
	if cooldown > 0: return false
	_tap_weapon = -1
	# Same accepted-fire transaction as ammo/cooldown, before reentrant callbacks.
	var relay_recock := _combat_relay_primed and _combat_relay_remaining > 0.0
	var sequence: int = game.state.shot_sequence[index]
	game.state.shot_sequence[index] = (sequence+1)%Variation.PERIOD
	_visual_sequence[index] = sequence
	var weapon = WEAPONS[index]
	var held := Input.is_action_pressed("fire") and not _fire_release_required
	var continuing_press: bool = held and _repeat_weapon == index
	var shell_cost: int = 1
	var pellet_count: int = int(weapon.pellets)
	if index == 2 and continuing_press and _repeat_started_at >= 0.0 and active_play_time-_repeat_started_at >= 0.32 and game.state.ammo[ammo_pool] >= 2:
		shell_cost = 2
		pellet_count = 14
	if ammo_pool > 0:
		game.state.ammo[ammo_pool] -= shell_cost
	var recovery: float = weapon.interval
	if _repeat_weapon == index and held:
		recovery += cooldown
		# Skip missed slots after a hitch; never discharge more than once in this tick.
		if recovery <= 0:
			recovery = weapon.interval-fposmod(-cooldown,weapon.interval)
		if is_zero_approx(recovery): recovery = weapon.interval
	if relay_recock: recovery *= 0.75
	_repeat_release_intervals[index] = recovery if relay_recock else weapon.interval
	cooldown = recovery
	if relay_recock:
		_combat_relay_primed = false
		_combat_relay_remaining = 0.0
	_last_shots[index] = active_play_time
	if held:
		if not continuing_press: _repeat_started_at = active_play_time
		_repeat_weapon = index
	else:
		_repeat_weapon = -1
		_repeat_started_at = -1.0
	shot_flash = 0.12
	recoil = 1
	game.shot(index)
	if not _shot_current(original_map): return true
	var origin = camera.global_position
	var direction = -camera.global_basis.z
	var excluded: Array[RID] = [get_rid()]
	var catalog: Variant = game.get("enemies")
	var actors: Array = catalog if catalog is Array else []
	var space = get_world_3d().direct_space_state
	if game.has_method("resolve_aim"):
		var solution: Dictionary = game.resolve_aim(origin,direction,weapon.range,index == 0)
		if not _shot_current(original_map): return true
		direction = solution.direction
		game.aim_observation = solution
	if index == 4:
		var projectile = Projectile.new()
		game.level.add_child(projectile)
		projectile.configure(game,self,origin,origin+direction*weapon.range,weapon.damage,sequence)
		return true
	if index == 5:
		var endpoint: Vector3 = origin+direction*weapon.range
		for actor_hit in range(weapon.pellets):
			if not _shot_current(original_map): break
			var hit = SpriteHitQuery.cast(space, origin, origin+direction*weapon.range, camera, actors, excluded, 1|4)
			if hit.is_empty(): break
			if (hit.collider.collision_layer & 1) != 0 or not hit.collider.has_method("take_damage"):
				endpoint = hit.position
				_weapon_impact(hit,index,sequence)
				break
			if actor_hit == weapon.pellets-1: endpoint = hit.position
			# The shared query skips transparent texels before selecting a victim, so
			# holes never consume the three-victim limit. The finite wall query remains.
			excluded.append(hit.collider.get_rid())
			var accepted: bool = _damage_shot_target(hit.collider, weapon.damage, {"attack_kind":"piercing","sprite_contact":_sprite_contact(hit),"weapon":index,"shot_tick":Engine.get_physics_frames(),"shot_sequence":sequence,"origin":origin,"incoming_direction":direction,"hit_position":hit.position}, original_map)
			if not _shot_current(original_map): break
			if accepted and game.has_method("hit_feedback"): game.hit_feedback()
			if accepted and _shot_current(original_map): _weapon_impact(hit,index,sequence)
		if _shot_current(original_map) and game.has_method("ammo_visuals"):
			var visuals = game.ammo_visuals()
			if visuals != null: visuals.trace(index,origin,endpoint,sequence)
		return true
	var right = direction.cross(camera.global_basis.y).normalized()
	var up = right.cross(direction).normalized()
	for pellet in range(pellet_count):
		if not _shot_current(original_map): break
		var spread = SPREAD[pellet % int(weapon.pellets)] if weapon.pellets > 1 else Vector2.ZERO
		if index == 2:
			if pellet >= 7: spread *= 0.70
			spread = Variation.scatter(sequence,pellet,spread)
		if index == 3:
			spread = Variation.disk(sequence,index,0)*_repeater_spread
			_repeater_spread = minf(0.07,_repeater_spread+0.004)
		var ray_direction = (direction+right*spread.x+up*spread.y).normalized()
		var endpoint: Vector3 = origin+ray_direction*weapon.range
		var hit = SpriteHitQuery.cast(space, origin, endpoint, camera, actors, excluded, 1|4)
		if index > 0 and game.has_method("ammo_visuals"):
			var visuals = game.ammo_visuals()
			if visuals != null: visuals.trace(index,origin,hit.position if not hit.is_empty() else endpoint,sequence)
		if not _shot_current(original_map): break
		if not hit.is_empty() and is_instance_valid(hit.get("collider")):
			var accepted_contact: bool = not hit.collider.has_method("take_damage")
			if hit.collider.has_method("take_damage"):
				var damage: int = weapon.damage
				if index == 2:
					var falloff = clampf((origin.distance_to(hit.position)-weapon.useful_range)/(weapon.range-weapon.useful_range),0,1)
					damage = maxi(1,int(round(weapon.damage*lerpf(1.0,0.2,falloff))))
				accepted_contact = _damage_shot_target(hit.collider, damage, {"attack_kind":"melee" if index == 0 else "hitscan","sprite_contact":_sprite_contact(hit),"weapon":index,"shot_tick":Engine.get_physics_frames(),"shot_sequence":sequence,"origin":origin,"incoming_direction":ray_direction,"hit_position":hit.position}, original_map)
				if not _shot_current(original_map): break
				if accepted_contact and game.has_method("hit_feedback"): game.hit_feedback()
			if not _shot_current(original_map): break
			if accepted_contact and _shot_current(original_map): _weapon_impact(hit,index,sequence)
	return true

func _weapon_impact(hit: Dictionary, weapon: int, sequence: int) -> void:
	if game.has_method("weapon_impact"):
		game.weapon_impact(hit.position,weapon,sequence,"flesh" if is_instance_valid(hit.get("collider")) and hit.collider.has_method("take_damage") else "structure")
	elif game.has_method("impact"): game.impact(hit.position) # Existing nonvisual test-host API.

func _sprite_contact(hit: Dictionary) -> Dictionary:
	# Forward the existing query's actual accepted texel; never recast a headbox.
	if hit.get("coverage") != "visible_sprite": return {}
	return {"coverage":hit.coverage,"collider_id":hit.get("collider_id"),"sprite_frame":hit.get("sprite_frame"),
		"sprite_pixel":hit.get("sprite_pixel"),"frame_pixel":hit.get("frame_pixel")}

func _shot_current(original_map: Node) -> bool:
	return _current_map() and game.playing and game.level == original_map

func _damage_shot_target(victim: Node, amount: int, context: Dictionary, original_map: Node) -> bool:
	if not _shot_current(original_map) or not is_instance_valid(victim) or victim.is_queued_for_deletion() or victim.get_parent() != original_map: return false
	if victim.has_method("_current_map") and not victim._current_map(): return false
	var before: Variant = victim.get("hp")
	var numeric_health: bool = before is int or before is float
	# Real sprite actors require actual live health. Retain the separate legacy
	# nonvisual damageable callback contract (e.g. test_player's hit counter).
	if victim.has_method("visual_hit_sprite") and not numeric_health: return false
	if numeric_health and before <= 0: return false
	victim.take_damage(amount, self, context)
	# Reentrant damage/event callbacks can change maps or retire either object.
	# Sprite actors need an actual HP decrease on the same live-map target.
	# Nonvisual callback compatibility is separately identified below.
	if not _shot_current(original_map) or not is_instance_valid(victim) or victim.is_queued_for_deletion() or victim.get_parent() != original_map: return false
	if victim.has_method("_current_map") and not victim._current_map(): return false
	if not numeric_health:
		# Accepted nonvisual callback on the same current map, NOT HP-decrease proof.
		return not victim.has_method("visual_hit_sprite")
	var after: Variant = victim.get("hp")
	return (after is int or after is float) and after < before

func _current_map() -> bool:
	return is_instance_valid(game) and not game.is_queued_for_deletion() and is_instance_valid(game.level) and game.level == get_parent() and not game.level.is_queued_for_deletion() and game.player == self and not is_queued_for_deletion()
