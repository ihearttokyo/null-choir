extends Node3D
## Opt-in experimental traps bound to specific scenery and existing encounter groups.
## The bill comes due in the current scene; no new save records or spawned actors.
const FIXTURES := {
	"intake": {"art":"intake_seven_lamps","offset":Vector2(0,0.72),"id":"lamp_bleed","kind":"blood","group":"intake_bell_release",
		"prompt":"OPEN THE LAMP DRAIN","line":"The lamps are full of blood. Step off the tiles.", "cue":"drain_bleed"},
	"foundry": {"art":"foundry_lamp_manifold","offset":Vector2(0.72,0),"id":"lamp_crossfeed","kind":"arc","group":"foundry_crucible_ascent",
		"prompt":"BRIDGE THE DEAD CONTACT","line":"The relay's closing. Step back.", "cue":"relay_arc"},
	"processional": {"art":"processional_seven_reeds","offset":Vector2(0,0.55),"id":"reeds_pressure","kind":"gas","group":"processional_organ_answer",
		"prompt":"OPEN THE PURGE COCK","line":"The pipe's about to vent.", "cue":"pipe_purge"},
	"reliquary": {"art":"reliquary_seven_vessels","offset":Vector2(0,0.62),"id":"vessel_return","kind":"blood","group":"reliquary_wheel_commit",
		"prompt":"DRAIN THE TOP VESSEL","line":"That isn't oil. Get off the floor.", "cue":"drain_bleed"},
}
const RECORD_TRAPS := {
	"foundry": {"id":"casting_copy","kind":"arc","group":"foundry_furnace_crossfire","line":"Copy made. The work lamp just came up.", "cue":"relay_arc"},
	"processional": {"id":"breath_copy","kind":"gas","group":"processional_palanquin_escort","line":"The pipe returned a breath that wasn't yours.", "cue":"pipe_purge"},
}
const TINTS := {"arc":Color(0.36,0.74,1.0),"blood":Color(0.69,0.08,0.14),"gas":Color(0.68,0.8,0.34)}
const WARN_TIME := 1.15
const ACTIVE_TIME := 5.2
const RADIUS := 2.45
var game: Node3D
var chapter := ""
var control: Dictionary = {}
var spent: Dictionary = {}
var floor_point := Vector3.ZERO
var contact := Vector3.ZERO
var switch_mesh: MeshInstance3D
var event: Dictionary = {}
var event_origin := Vector3.ZERO
var elapsed := 0.0
var hit_wait := 0.0
var activated := false
var hazard_root: Node3D
var glow: OmniLight3D
var boundary: MeshInstance3D
var floor_axes := Basis.IDENTITY
var clear_left := 0.0
const DANGER_NAMES := {"blood":"BLOOD DRAIN","arc":"LIVE CONTACT","gas":"GAS LEAK"}
const GET_OUT := {"blood":"Leave the red ring","arc":"Get off the blue tiles","gas":"Back away from the vent"}
var warning_shape: MeshInstance3D
var discharge_shape: Node3D
var hatch: Node3D

func configure(owner_game: Node3D) -> void:
	game = owner_game
	chapter = str(game.level.layout.data.get("id",""))
	control = FIXTURES.get(chapter,{})
	if control.is_empty(): return
	for prop in game.level.layout.data.scenery:
		if prop.art != control.art: continue
		var cell: Vector2 = Vector2(prop.cell[0],prop.cell[1])+control.offset
		floor_point = game.level.layout.world_position([cell.x,cell.y])
		contact = floor_point+Vector3.UP*0.84
		switch_mesh = _cube(Vector3(0.20,0.13,0.22),_material(TINTS[control.kind],0.9,1.1))
		add_child(switch_mesh)
		switch_mesh.position = contact
		return
	control = {}

func interaction(max_distance: float) -> Dictionary:
	if not _current() or control.is_empty() or spent.has(control.id) or not event.is_empty(): return {}
	var observer = game.player
	if observer.global_position.distance_to(contact) >= minf(max_distance,3.3): return {}
	var origin: Vector3 = observer.camera.global_position
	if (-observer.camera.global_basis.z).dot((contact-origin).normalized()) < 0.63: return {}
	if not _clear(origin,contact): return {}
	return {"id":control.id,"kind":"pressure_fixture","prompt":control.prompt}

func operate(id: String) -> void:
	if interaction(3.3).get("id","") == id:
		_begin(control,floor_point)
		if is_instance_valid(switch_mesh): switch_mesh.hide()

func record_copied(point: Vector3) -> void:
	if not RECORD_TRAPS.has(chapter): return
	_begin(RECORD_TRAPS[chapter],point)

func cross_floor(observer: Node3D) -> void:
	if chapter != "foundry" or spent.has("buried_contact") or not event.is_empty() or not _current(): return
	# Pressure switch across the first service landing, not on the spawn point.
	var point: Vector3 = game.level.layout.world_position([17.0,27.0])
	var step: Vector3 = observer.global_position-point
	# A thin strip across tiles 16 and 17, before the first corner.
	if absf(step.x) < 4.10 and absf(step.z) < 0.95 and absf(step.y) < 0.90:
		_begin({"id":"buried_contact","kind":"arc","group":"foundry_furnace_crossfire",
			"line":"Your foot closed the contact. Move.", "cue":"relay_arc"},point)

func _current() -> bool:
	return (
		is_instance_valid(game) and is_instance_valid(get_parent()) and game.level == get_parent()
		and not get_parent().is_queued_for_deletion() and game.playing and not get_tree().paused
		and is_instance_valid(game.player) and game.player._current_map() and game.state.health > 0
	)

func _near(p: Vector3,q: Vector3,radius: float,height: float) -> bool:
	return absf(p.y-q.y) < height and Vector2(p.x-q.x,p.z-q.z).length_squared() < radius*radius

func _clear(from: Vector3,to: Vector3) -> bool:
	return get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from,to,1)).is_empty()

func _begin(spec: Dictionary,point: Vector3) -> void:
	if not _current() or not event.is_empty() or spent.has(spec.id): return
	spent[spec.id] = true
	event = spec
	event_origin = point
	elapsed = 0.0
	hit_wait = 0.0
	activated = false
	clear_left = 0.0
	if not RECORD_TRAPS.has(chapter) or spec.id != RECORD_TRAPS[chapter].id:
		_warn(spec.line,WARN_TIME)
	if game.effects != null: game.effects.play(spec.cue,-10)
	hazard_root = Node3D.new()
	add_child(hazard_root)
	hazard_root.global_position = point
	glow = OmniLight3D.new()
	glow.light_color = TINTS[spec.kind]
	glow.omni_range = 7.2
	glow.light_energy = 0.48
	hazard_root.add_child(glow)
	glow.position = Vector3(0,1.8,0)
	warning_shape = MeshInstance3D.new()
	var ring := CylinderMesh.new()
	var warning_radius := 3.25 if spec.kind == "gas" else RADIUS
	ring.top_radius = warning_radius
	ring.bottom_radius = warning_radius
	ring.height = 0.033
	ring.radial_segments = 28
	warning_shape.mesh = ring
	warning_shape.material_override = _material(TINTS[spec.kind],0.27,0.4)
	warning_shape.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	hazard_root.add_child(warning_shape)
	warning_shape.position.y = 0.065
	boundary = MeshInstance3D.new()
	var rim := TorusMesh.new()
	rim.inner_radius = 0.95
	rim.outer_radius = 1.0
	rim.rings = 48
	rim.ring_segments = 6
	boundary.mesh = rim
	boundary.material_override = _material(TINTS[spec.kind],1.0,1.7)
	boundary.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	boundary.position.y = 0.095
	hazard_root.add_child(boundary)
	# Preserve the horizontal danger radius while following the local pitch
	# of the tiles, including the Processional reeds' sloping service floor.
	var unit: float = game.level.layout.data.cell_size
	var east: Vector3 = game.level.layout.world_position([(point.x+0.5)/unit,point.z/unit])
	var south: Vector3 = game.level.layout.world_position([point.x/unit,(point.z+0.5)/unit])
	floor_axes = Basis(Vector3(1,clampf((east.y-point.y)*2,-.5,.5),0),Vector3.UP,Vector3(0,clampf((south.y-point.y)*2,-.5,.5),1))
	_fit_ring(warning_radius,warning_radius)
	_place_hatch(spec.group)

func _fit_ring(radius: float, maximum: float) -> void:
	boundary.basis = floor_axes*Basis.from_scale(Vector3(radius,1,radius))
	warning_shape.basis = floor_axes*Basis.from_scale(Vector3(radius/maximum,1,radius/maximum))

func _place_hatch(group: String) -> void:
	if "encounter:"+group in game.state.removed: return
	var picked: Node3D
	var nearest := 16.0
	for actor in game.enemies:
		if is_instance_valid(actor) and actor.hp > 0 and actor.encounter_id == group and not actor.active and actor.kind == "crawler":
			var distance: float = actor.global_position.distance_to(event_origin)
			if distance < nearest and _clear(event_origin+Vector3.UP*0.85,actor.global_position+Vector3.UP*0.85):
				picked = actor
				nearest = distance
	if not is_instance_valid(picked): return
	var direction: Vector3 = event_origin-picked.global_position
	direction.y = 0.0
	if direction.length_squared() < 1.0: return
	direction = direction.normalized()
	hatch = Node3D.new()
	hazard_root.add_child(hatch)
	hatch.global_position = picked.global_position+direction*1.05+Vector3.UP*1.0
	hatch.rotation.y = atan2(direction.x,direction.z)
	var metal := _material(Color(0.16,0.091,0.096),1.0,0.0)
	var seam := _material(Color(0.9,0.26,0.10),1.0,0.9)
	for i in range(4):
		var slat := _cube(Vector3(1.65,0.30,0.16),metal)
		hatch.add_child(slat)
		slat.position.y = (i-1.5)*0.32
	var edge := _cube(Vector3(1.60,0.055,0.20),seam)
	hatch.add_child(edge)
	edge.position.y = -0.65

func warning_text() -> String:
	if event.is_empty(): return "FLOOR CLEAR" if clear_left > 0.0 else ""
	var name_text: String = DANGER_NAMES[event.kind]
	if not activated: return "%s  /  %s" % [name_text,GET_OUT[event.kind]]
	return "%s  /  KEEP OUT  %ds" % [name_text,maxi(1,ceili(ACTIVE_TIME+WARN_TIME-elapsed))]

func _physics_process(delta: float) -> void:
	if event.is_empty():
		if clear_left > 0.0 and _current(): clear_left = maxf(0.0,clear_left-delta)
		return
	if not _current(): return
	elapsed += delta
	if not activated and elapsed >= WARN_TIME:
		activated = true
		_discharge()
	if not activated: return
	if is_instance_valid(hatch):
		hatch.position.y += delta*3.6
		if elapsed >= WARN_TIME+0.82:
			hatch.queue_free()
			hatch = null
	if elapsed > WARN_TIME+ACTIVE_TIME:
		hazard_root.queue_free()
		hazard_root = null
		hatch = null
		discharge_shape = null
		clear_left = 1.25
		event = {}
		return
	hit_wait -= delta
	var feet: Vector3 = game.player.global_position
	var radius := RADIUS
	if event.kind == "gas":
		radius = lerpf(1.45,3.25,clampf((elapsed-WARN_TIME)/1.9,0.0,1.0))
		_fit_ring(radius,3.25)
		if is_instance_valid(discharge_shape):
			discharge_shape.scale = Vector3(radius/2.0,1.0,radius/2.0)
	var height := 1.6 if event.kind == "gas" else 0.75
	if hit_wait <= 0.0 and _near(feet,event_origin,radius,height) and _clear(event_origin+Vector3.UP*0.43,feet+Vector3.UP*0.43):
		hit_wait = 0.67 if event.kind == "arc" else 0.92
		game.hurt_player(13 if event.kind == "arc" else 7 if event.kind == "gas" else 5)

func _warn(line: String, seconds: float) -> void:
	if _current() and (game.message_time <= 0 or not game.message.begins_with("RECOVERY MEMORY ONLY: SAVE FAILED")):
		game.notify(line,seconds)

func _discharge() -> void:
	var tint: Color = TINTS[event.kind]
	glow.light_energy = 1.25
	if game.effects != null and is_instance_valid(hatch): game.effects.play("hatch_unseat",-12)
	game.activate_encounter(event.group)
	# The dedicated hazard strip stays readable even across encounter or save notices.
	# The lamp exposes you only while you're in the open; otherwise they get the noise at the switch.
	var witness := event_origin
	var feet: Vector3 = game.player.global_position
	if _near(feet,event_origin,7.2,2.3) and _clear(event_origin+Vector3.UP*1.8,feet+Vector3.UP*0.72):
		witness = feet
	for actor in game.enemies:
		if not is_instance_valid(actor) or actor.hp <= 0 or not actor.active: continue
		if actor.has_method("hear_player_shot"): actor.call("hear_player_shot",witness,40.0)
	var material := _material(tint,0.30 if event.kind == "gas" else 0.48,1.2)
	discharge_shape = Node3D.new()
	hazard_root.add_child(discharge_shape)
	if event.kind == "blood":
		for i in range(5):
			var pool := MeshInstance3D.new()
			var disc := CylinderMesh.new()
			disc.top_radius = 1.1 if i == 0 else 0.40+0.12*float(i)
			disc.bottom_radius = disc.top_radius
			disc.height = 0.02
			disc.radial_segments = 18
			pool.mesh = disc
			pool.material_override = _material(Color(0.41,0.012,0.045),0.69,0.11)
			pool.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			discharge_shape.add_child(pool)
			pool.position = Vector3(cos(float(i)*1.8)*0.31*float(i),0.048+float(i)*0.012,sin(float(i)*1.8)*0.31*float(i))
		return
	for i in range(7):
		var angle := float(i)*TAU/7.0
		var radial := Vector3(cos(angle),0,sin(angle))
		var tall: bool = event.kind == "gas"
		var rib := _cube(Vector3(0.14 if not tall else 0.44,0.07 if not tall else 0.98,1.20 if not tall else 0.53),material)
		discharge_shape.add_child(rib)
		rib.position = radial*(1.28 if not tall else 1.50)+Vector3.UP*(0.10 if not tall else 0.51)
		rib.rotation.y = atan2(radial.x,radial.z)

func _material(tint: Color, alpha: float, energy: float) -> StandardMaterial3D:
	var result := StandardMaterial3D.new()
	result.albedo_color = Color(tint.r,tint.g,tint.b,alpha)
	if alpha < 1.0: result.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	result.emission_enabled = energy > 0.0
	result.emission = tint
	result.emission_energy_multiplier = energy
	result.roughness = 0.66
	return result

func _cube(size: Vector3,material: Material) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	node.mesh = mesh
	node.material_override = material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return node
