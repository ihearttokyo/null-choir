extends Node3D

const SpriteHitQuery = preload("res://scripts/sprite_hit_query.gd")

const SPEED = 12.0
const DAMAGE = 14
const MARROW_SPEED = 24.0
const BLAST_RADIUS = 4.0
var game: Node
var shooter: CollisionObject3D
var velocity: Vector3
var lifetime: float = 4.0
var blast_damage: int = 0
var visual_sequence: int = 0

func configure(owner_game: Node, source: CollisionObject3D, origin: Vector3, destination: Vector3, marrow_damage: int = 0, sequence: int = 0) -> void:
	game = owner_game
	shooter = source
	blast_damage = marrow_damage
	visual_sequence = sequence
	global_position = origin
	velocity = (destination-origin).normalized()*(MARROW_SPEED if blast_damage > 0 else SPEED)
	if blast_damage > 0:
		if game.has_method("ammo_visuals"):
			var visuals = game.ammo_visuals()
			if visuals != null: visuals.marrow(self)
	else:
		# Role-coded hostile shots remain legible within broader volleys; player
		# projectiles keep the established warm red because they have no enemy kind.
		var role: String = str(shooter.get("kind")) if is_instance_valid(shooter) and shooter.has_method("combat_visual_state") else ""
		var shot_color: Color = Color(1.0,.3,.12)
		if role == "caster": shot_color = Color(1.0,.36,.16)
		elif role == "guardian": shot_color = Color(1.0,.72,.32)
		elif role == "nursery_warden": shot_color = Color(.96,.18,.14)
		elif role == "choir_avatar": shot_color = Color(.83,.28,.72)
		var mesh = MeshInstance3D.new()
		mesh.mesh = SphereMesh.new()
		mesh.mesh.radius = 0.18
		mesh.mesh.height = 0.36
		var material = StandardMaterial3D.new()
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		material.albedo_color = shot_color
		material.emission_enabled = true
		material.emission = material.albedo_color
		material.emission_energy_multiplier = 3.0
		mesh.material_override = material
		add_child(mesh)
		var light = OmniLight3D.new()
		light.light_color = shot_color
		light.light_energy = 2.0
		light.omni_range = 3.0
		add_child(light)
	_observe_debug("configured_birth",{"origin":origin,"destination":destination})

func _physics_process(delta: float) -> void:
	if is_queued_for_deletion(): return
	if not _current_map():
		queue_free()
		return
	if not game.playing: return
	var original_map: Node = game.level
	var original_player: Node = game.player
	var ray_start: Vector3 = global_position
	var end = ray_start+velocity*minf(delta,lifetime)
	var excluded: Array[RID] = []
	if is_instance_valid(shooter): excluded.append(shooter.get_rid())
	var view: Camera3D = null
	if is_instance_valid(original_player):
		var candidate: Variant = original_player.get("camera")
		if candidate is Camera3D and is_instance_valid(candidate): view = candidate
	# Retain the player's physical capsule and mask; only enemy sprite bodies
	# use shared current-frame alpha coverage for this finite swept segment.
	var catalog: Variant = game.get("enemies")
	var actors: Array = catalog if catalog is Array else []
	var hit = SpriteHitQuery.cast(get_world_3d().direct_space_state, ray_start, end, view, actors, excluded, 1|2|4)
	if not hit.is_empty():
		global_position = hit.position
		queue_free()
		var accepted_contact: bool = true
		if blast_damage > 0:
			# Offset toward the exposed side, never through thin cover to the hidden victims.
			_blast(hit.position+hit.normal*0.05,hit.collider)
		elif hit.collider == original_player:
			var observed: bool = _observe_debug("queued_player_contact",{"ray_start":ray_start,"ray_end":end,"hit":hit})
			if not is_instance_valid(self): return
			if not observed or (_current_map() and game.level == original_map and game.player == original_player and is_instance_valid(original_player) and not original_player.is_queued_for_deletion() and original_player.get_parent() == original_map and game.playing):
				game.hurt_player(int(DAMAGE*[0.7,1.0,1.4][game.state.difficulty]))
		elif hit.collider.has_method("take_damage"):
			accepted_contact = false
			var original_victim: Node = hit.collider
			var observed: bool = _observe_debug("queued_enemy_contact",{"ray_start":ray_start,"ray_end":end,"hit":hit})
			if not is_instance_valid(self): return
			if not observed or (_current_map() and game.level == original_map and game.player == original_player and is_instance_valid(original_player) and not original_player.is_queued_for_deletion() and original_player.get_parent() == original_map and is_instance_valid(original_victim) and not original_victim.is_queued_for_deletion() and original_victim.get_parent() == original_map and game.playing):
				var before: Variant = original_victim.get("hp")
				original_victim.take_damage(DAMAGE,shooter if is_instance_valid(shooter) else null,{"attack_kind":"projectile","incoming_direction":velocity.normalized(),"hit_position":hit.position})
				if not is_instance_valid(self): return
				if _current_map() and game.level == original_map and game.player == original_player and is_instance_valid(original_victim) and not original_victim.is_queued_for_deletion() and original_victim.get_parent() == original_map and game.playing:
					var after: Variant = original_victim.get("hp")
					if before is int or before is float:
						accepted_contact = (after is int or after is float) and after < before
					else:
						# Legacy nonvisual callback acceptance is not HP-decrease proof.
						accepted_contact = not original_victim.has_method("visual_hit_sprite")
		if accepted_contact and _current_map() and game.level == original_map and game.player == original_player and game.playing and game.has_method("impact"):
			if blast_damage > 0 and shooter == original_player and game.has_method("weapon_impact"):
				game.weapon_impact(hit.position,4,visual_sequence,"flesh" if is_instance_valid(hit.get("collider")) and hit.collider.has_method("take_damage") else "structure")
			else: game.impact(hit.position)
		return
	global_position = end
	lifetime = maxf(0,lifetime-delta)
	if lifetime <= 0: queue_free()

func _observe_debug(event: String, data: Dictionary) -> bool:
	if not OS.is_debug_build() or not is_instance_valid(game) or game.is_queued_for_deletion() or not game.has_method("_debug_projectile_event"): return false
	data.merge({"projectile":self,"source":shooter,"map":get_parent(),"player":game.player,"tick":Engine.get_physics_frames(),"position":global_position,"velocity":velocity,"lifetime":lifetime,"blast_damage":blast_damage})
	game.call("_debug_projectile_event",self,event,data.duplicate(true))
	return true

func _current_map() -> bool:
	return is_instance_valid(game) and not game.is_queued_for_deletion() and is_instance_valid(game.level) and game.level == get_parent() and not game.level.is_queued_for_deletion()

func _blast(origin: Vector3, direct_hit: Node) -> void:
	var victims: Array = game.enemies.duplicate()
	victims.append(game.player)
	for victim in victims:
		if not _current_map() or not game.playing: return
		if not is_instance_valid(victim) or victim.is_queued_for_deletion() or victim.get_parent() != get_parent(): continue
		var is_player: bool = victim == game.player
		if (game.state.health if is_player else victim.hp) <= 0: continue
		var center: Vector3 = victim.global_position+Vector3.UP*0.85
		var distance: float = origin.distance_to(center)
		if victim != direct_hit:
			if distance >= BLAST_RADIUS: continue
			var sight = PhysicsRayQueryParameters3D.create(origin,center,1)
			sight.hit_from_inside = true
			if not get_world_3d().direct_space_state.intersect_ray(sight).is_empty(): continue
		var amount: int = blast_damage if victim == direct_hit else maxi(1,int(round(blast_damage*(1.0-distance/BLAST_RADIUS))))
		if is_player:
			game.hurt_player(int(amount*[0.7,1.0,1.4][game.state.difficulty]))
		else:
			victim.take_damage(amount,shooter if is_instance_valid(shooter) else null,{"attack_kind":"blast","origin":origin})
			if _current_map() and game.playing and game.has_method("hit_feedback"): game.hit_feedback()
