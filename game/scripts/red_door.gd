extends Node3D
## New Campaign only. No Campaign state, actor registry, map geometry or saves.
signal finished
signal pause_requested

const GroundMovement = preload("res://scripts/ground_movement.gd")
enum Beat {CALL, POWER, REVEAL, RETURN}
const OBJECTIVES = [
	"Answer the emergency radio.",
	"Throw the breaker on the stair landing.",
	"Stay out of the red doorway. Check the radio.",
	"Find Mara downstairs. Use the stair behind the lift."
]
const PROMPTS = ["Answer emergency radio", "Throw the breaker", "Check Mara’s location", "Descend into Intake"]
const BAY_ART_PATH := "res://assets/art/world/red_door_bay_v8.glb"
const SCORE_PATH := "res://audio/red-door/last-shift.ogg"
const FOCAL_VISUALS := {
	"RadioFace": {"center":Vector3(0,1.24,5.05),"max_size":Vector3(0.84,0.74,0.56),"min_face":Vector2(0.48,0.42)},
	"BreakerFace": {"center":Vector3(4.25,1.92,-7.67),"max_size":Vector3(0.84,0.74,0.58),"min_face":Vector2(0.53,0.42)}
}
const DECOY_PAUSE := 2.8
const RADIO_CALL := "If you’re there, say my name."
const REPLY := "Ellis, I’m on the radio. That wasn’t me. I’m one level below you."
const LINES = [
	["RECOVERY TECHNICIAN / ELLIS MARR", "You’re Ellis Marr. They sent you to restart the Intake pumps. The night crew never came up."],
	["MARA / RADIO", "Ellis? Mara, night shift. There’s a pipe across my leg. I can hear the lift, but the doors are dead. Can you get the power back on?\n[Two knocks behind the red door.]"],
	["FROM THE RED DOOR", RADIO_CALL],
	["MARA / RADIO", "There’s a stair behind your lift. Take it down to Intake. I’m on the other side of the gate."]
]
const STAIR_HINT := "Third tread’s gone. Keep to the strip beside it. When the doors open, I’ll call to you. "+RADIO_CALL

var beat: int = Beat.CALL
var body: CharacterBody3D
var camera: Camera3D
var door: Node3D
var terminal: Array[StaticBody3D] = []
var settings: Dictionary
var binding: String
var panel: PanelContainer
var objective: Label
var dialogue: Label
var prompt: Label
var mover = GroundMovement.new()
var active := true
var _finished := false
var _interact_pending := false
var _release_required := true
var silhouette: Sprite3D
var _live_breaker_lamp: MeshInstance3D
var _cross_time := 0.0
var bay_art: Node3D
var knocks: AudioStreamPlayer3D
var score: AudioStreamPlayer
var _score_target_db := 0.0 # Score authored at -28.79 dBFS RMS, leave the normal bed at unity.
var _heard_stair_hint := false
var _reveal_elapsed := 0.0
var _decoy_answered := false
var _control_placeholders: Dictionary = {}


func configure(player_settings: Dictionary, interact_binding: String) -> void:
	settings = player_settings
	binding = interact_binding
	process_mode = Node.PROCESS_MODE_PAUSABLE
	_build_room()
	_instance_bay_art()
	_build_player()
	_build_hud()
	_start_score()
	_refresh()

func _instance_bay_art() -> void:
	var pack := load(BAY_ART_PATH) as PackedScene if ResourceLoader.exists(BAY_ART_PATH) else null
	if pack == null:
		push_warning("Red Door editable-derived service-bay art not available in this build")
		return
	var instance := pack.instantiate()
	# Visual dressing deliberately cannot introduce invisible obstacles,
	# duplicated local lights or a substitute camera.
	if not _render_only_bay(instance):
		instance.free()
		push_warning("Red Door service-bay art violates render-only contract")
		return
	bay_art = instance
	bay_art.name = "ServiceBayDressing"
	add_child(bay_art)
	_bind_focal_visuals()

func _placeholder(parts: Array[Node3D]) -> Array[MeshInstance3D]:
	var mesh_parts: Array[MeshInstance3D] = []
	for part in parts:
		var mesh := part.get_child(0) as MeshInstance3D
		if not is_instance_valid(mesh): return []
		mesh_parts.append(mesh)
	return mesh_parts

func _bind_focal_visuals() -> void:
	# Swap only presentation. The same StaticBody targets retain their shapes,
	# transforms, collision layers and all interaction/visibility ray behavior.
	# Assets without a unique, aligned, visible replacement keep the old faces.
	for key in FOCAL_VISUALS:
		var matches := bay_art.find_children(key,"MeshInstance3D",true,false)
		if matches.size() != 1: continue
		var part := matches[0] as MeshInstance3D
		if not is_instance_valid(part) or not part.is_visible_in_tree() or not _opaque_focal_mesh(part): continue
		var spec: Dictionary = FOCAL_VISUALS[key]
		var bounds: AABB = (global_transform.affine_inverse()*part.global_transform)*part.get_aabb()
		var center: Vector3 = spec.center
		var extent: Vector3 = spec.max_size
		var envelope := AABB(center-extent*0.5,extent)
		if not _admit_focal_bounds(bounds,envelope,center,spec.min_face): continue
		for legacy in _control_placeholders.get(key,[]):
			legacy.hide()

static func _opaque_focal_mesh(part: MeshInstance3D) -> bool:
	if part.mesh == null or part.mesh.get_surface_count() < 1 or part.transparency != 0.0: return false
	for surface in part.mesh.get_surface_count():
		var material := part.get_active_material(surface) as BaseMaterial3D
		if material == null or material.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED: return false
	return true

static func _admit_focal_bounds(bounds: AABB, envelope: AABB, center: Vector3, minimum: Vector2) -> bool:
	if not bounds.position.is_finite() or not bounds.size.is_finite() or not envelope.grow(0.002).encloses(bounds): return false
	if bounds.size.x < minimum.x or bounds.size.y < minimum.y: return false
	# The sightline target must remain within the old face's projected area,
	# with new geometry at least slightly forward of its center along +Z.
	return center.x >= bounds.position.x and center.x <= bounds.end.x and center.y >= bounds.position.y and center.y <= bounds.end.y and bounds.end.z > center.z+0.09

static func _render_only_bay(instance: Node) -> bool:
	if not instance is Node3D or instance is CollisionObject3D or instance is Light3D or instance is Camera3D: return false
	if instance.get_script() != null: return false
	for child in instance.find_children("*","",true,false):
		if child is CollisionObject3D or child is Light3D or child is Camera3D or child.get_script() != null: return false
	return true

func _start_score() -> void:
	var recording := load(SCORE_PATH) as AudioStreamOggVorbis if ResourceLoader.exists(SCORE_PATH) else null
	if recording == null or recording.get_length() <= 0:
		push_warning("Red Door local score not available in this build")
		return
	# Duplicate only the stream resource so no other player/role changes loop state.
	recording = recording.duplicate() as AudioStreamOggVorbis
	recording.loop = true
	recording.loop_offset = 0.0
	score = AudioStreamPlayer.new()
	score.name = "LastShiftScore"
	score.bus = &"Music"
	score.volume_db = _score_target_db
	score.stream = recording
	add_child(score)
	score.play()

func _process(delta: float) -> void:
	if is_instance_valid(score) and active:
		score.volume_db = move_toward(score.volume_db,_score_target_db,delta*70.0)

func _block(at: Vector3, extent: Vector3, color: Color, solid: bool = true, glow: bool = false, parent: Node3D = self) -> Node3D:
	var part: Node3D = StaticBody3D.new() if solid else Node3D.new()
	parent.add_child(part)
	part.position = at
	var mesh := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = extent
	mesh.mesh = box
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.roughness = 0.85
	if glow:
		mat.emission_enabled = true
		mat.emission = color
		mat.emission_energy_multiplier = 0.75
	mesh.material_override = mat
	part.add_child(mesh)
	if solid:
		var collider := CollisionShape3D.new()
		var shape := BoxShape3D.new()
		shape.size = extent
		collider.shape = shape
		part.add_child(collider)
	return part

func _light(at: Vector3, color: Color, reach: float, energy: float) -> void:
	var light := OmniLight3D.new()
	light.position = at
	light.light_color = color
	light.omni_range = reach
	light.light_energy = energy
	add_child(light)

func _task_light(at: Vector3, target: Vector3, tint: Color, energy: float) -> void:
	var lamp := SpotLight3D.new()
	lamp.light_color = tint
	lamp.light_energy = energy
	lamp.spot_range = 3.2
	lamp.spot_angle = 28.0
	lamp.spot_attenuation = 1.5
	lamp.shadow_enabled = false
	add_child(lamp)
	lamp.position = at
	lamp.look_at(to_global(target),Vector3.UP)

func _sign(title: String, at: Vector3, yaw: float, tint: Color) -> void:
	var label := Label3D.new()
	label.text = title
	label.position = at
	label.rotation.y = yaw
	label.font_size = 42
	label.pixel_size = 0.007
	label.modulate = tint
	add_child(label)

func _door_sound() -> AudioStreamPlayer3D:
	var rate := 22050
	var wave := AudioStreamWAV.new()
	wave.mix_rate = rate
	wave.format = AudioStreamWAV.FORMAT_16_BITS
	var bytes := PackedByteArray()
	bytes.resize(int(rate*0.54)*2)
	for i in range(int(bytes.size()/2.0)):
		var time := float(i)/rate
		var attack := time if time < 0.28 else time-0.28
		var impact := (sin(TAU*122.0*attack) + 0.35*sin(TAU*431.0*attack)) * exp(-34.0*attack)
		bytes.encode_s16(i*2,int(clampf(impact*0.53,-1.0,1.0)*32767.0))
	wave.data = bytes
	var source := AudioStreamPlayer3D.new()
	source.stream = wave
	source.bus = &"Effects"
	source.position = Vector3(-2,1.35,-7.65)
	source.unit_size = 4.0
	source.max_distance = 19.0
	add_child(source)
	return source

func _clad(part: Node3D, at: Vector3, facing: Vector3, extent: Vector2, texture: Texture2D, tint: Color, rough: float) -> void:
	# Replace only the inner render face of the primitive bay shell; its
	# exact physics body survives. Planar UVs use a single texture sample
	# rather than triplanar projections or transparency.
	var plane := PlaneMesh.new()
	plane.size = extent
	var material := StandardMaterial3D.new()
	material.albedo_color = tint
	material.albedo_texture = texture
	material.texture_repeat = true
	material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST_WITH_MIPMAPS
	material.roughness = rough
	material.uv1_scale = Vector3(extent.x/4.0,extent.y/4.0,1)
	var lining := MeshInstance3D.new()
	lining.mesh = plane
	lining.material_override = material
	lining.position = at
	lining.rotation = facing
	add_child(lining)
	(part.get_child(0) as MeshInstance3D).hide()

func _build_room() -> void:
	var steel := Color("#44474c")
	var wall := Color("#36363b")
	var amber := Color("#f7bb73")
	var cold := Color("#a7d6da")
	var floor_skin: Texture2D = preload("res://assets/art/textures/floor.png")
	var wall_skin: Texture2D = preload("res://assets/art/textures/wall.png")
	var ceiling_skin: Texture2D = wall_skin
	var floor := _block(Vector3(0,-0.2,0),Vector3(16,0.4,20),steel)
	_clad(floor,Vector3(0,0.0,0),Vector3.ZERO,Vector2(16,20),floor_skin,Color("#949193"),0.72)
	var roof := _block(Vector3(0,4,0),Vector3(16,0.3,20),wall)
	_clad(roof,Vector3(0,3.85,0),Vector3(PI,0,0),Vector2(16,20),ceiling_skin,Color("#6a7879"),0.92)
	for direction in [-1.0,1.0]:
		var side := _block(Vector3(direction*8.0,2,0),Vector3(0.4,4,20),wall)
		_clad(side,Vector3(direction*7.8,2,0),Vector3(0,0,direction*PI/2.0),Vector2(4,20),wall_skin,Color("#9eaea4"),0.88)
		var bulkhead := _block(Vector3(0,2,direction*10.0),Vector3(16,4,0.4),wall)
		_clad(bulkhead,Vector3(0,2,direction*9.8),Vector3(-direction*PI/2.0,0,0),Vector2(16,4),wall_skin,Color("#a7aaa2"),0.88)
	# A pocket behind the hoist shutter catches the player's eye, never a route.
	_block(Vector3(-2,1.55,-9.55),Vector3(3.4,3.1,0.45),Color("#13151a"))
	_block(Vector3(-2,3.52,-8.22),Vector3(3.68,0.57,0.59),steel)
	# A visible safety grille protects the narrow pump recess. Its 0.25 m
	# gaps are real holes but narrower than the original 0.64 m capsule.
	for index in range(11):
		_block(Vector3(-3.46+index*0.292,1.48,-8.86),Vector3(0.046,2.96,0.075),Color("#333b3d"))
	_block(Vector3(-2,0.84,-8.86),Vector3(3,0.055,0.07),steel,false)
	_block(Vector3(-2,1.99,-8.86),Vector3(3,0.055,0.07),steel,false)
	# A pale inset and inset speaker visually belong to the opening, not the
	# moving slats. Both stay occluded until the door rises.
	_block(Vector3(-2,2.48,-9.30),Vector3(0.43,0.09,0.045),Color("#a8c1af"),false,true)
	_block(Vector3(-2.38,1.47,-9.29),Vector3(0.39,0.45,0.11),Color("#4e473c"),false)
	for index in range(4):
		_block(Vector3(-2.38,1.35+0.067*index,-9.23),Vector3(0.28,0.021,0.011),Color("#15191e"),false)
	_block(Vector3(-2.38,1.18,-9.30),Vector3(0.04,0.32,0.04),Color("#7e563a"),false)
	_light(Vector3(-2,2.35,-9.19),Color("#589086"),2.2,0.50)
	for x in [-3.7,-0.3]:
		_block(Vector3(x,1.6,-8.25),Vector3(0.26,3.2,0.55),steel)
	door = Node3D.new()
	add_child(door)
	door.position = Vector3(-2,2.9,-8.1)
	for i in range(7):
		_block(Vector3(0,-0.19-0.39*i,0),Vector3(3.0,0.375,0.16),Color("#852c2a") if i%2 == 0 else Color("#742725"),false,false,door)
	_block(Vector3(0.95,-1.45,0.11),Vector3(0.27,0.10,0.08),amber,false,false,door)
	_block(Vector3(0.72,-1.31,0.09),Vector3(0.27,0.20,0.02),Color("#482627"),false,false,door)
	_block(Vector3(-2,3.23,-8.08),Vector3(1.3,0.11,0.15),amber,false,true)
	# Separate shallow treads and flush walkable strip over a collision ramp.
	var ramp := _block(Vector3(5.1,0.44,-4.05),Vector3(2.4,0.18,5.7),steel)
	ramp.rotation.x = 0.19
	for i in range(5):
		if i == 2: continue
		_block(Vector3(5.47,0.18+0.19*i,-1.9-0.9*i),Vector3(1.45,0.09,0.63),wall,false)
	_block(Vector3(5.1,0.48,-7.18),Vector3(2.4,0.96,1.55),steel)
	# Four distinct real target bodies; line-of-sight required to use them.
	terminal.append(_block(Vector3(0.0,1.24,5.05),Vector3(0.55,0.54,0.29),steel,true) as StaticBody3D)
	_block(Vector3(0,0.48,5.05),Vector3(0.32,0.96,0.32),steel)
	var radio_led := _block(Vector3(-0.11,1.36,5.2),Vector3(0.09,0.075,0.018),cold,false,true)
	var radio_face := _block(Vector3(0.1,1.16,5.2),Vector3(0.16,0.12,0.018),Color("#9a6050"),false)
	_control_placeholders.RadioFace = _placeholder([terminal[0],radio_led,radio_face])
	terminal.append(_block(Vector3(4.25,1.92,-7.67),Vector3(0.64,0.55,0.3),Color("#5a4b3f"),true) as StaticBody3D)
	terminal.append(_block(Vector3(4.94,1.86,-7.72),Vector3(0.36,0.31,0.26),Color("#375452"),true) as StaticBody3D)
	var lever := _block(Vector3(4.25,1.92,-7.49),Vector3(0.11,0.29,0.11),steel,false)
	lever.rotation.z = -0.37
	var breaker_led := _block(Vector3(4.41,2.06,-7.50),Vector3(0.09,0.055,0.026),amber,false,true)
	_control_placeholders.BreakerFace = _placeholder([terminal[1],lever,breaker_led])
	# Separate steady power-return pilot, inset in the bank beside the two
	# use targets. It lights only once, when the circuit is restored.
	_block(Vector3(3.83,1.91,-7.44),Vector3(.13,.28,.06),Color("#304447"),false)
	for y in [1.874,1.946]:
		_block(Vector3(3.83,y,-7.403),Vector3(.087,.045,.038),Color("#111d1e"),false)
	var pilot := _block(Vector3(3.83,1.91,-7.378),Vector3(.091,.17,.030),Color("#b9ead9"),false,true)
	_live_breaker_lamp = pilot.get_child(0) as MeshInstance3D
	_live_breaker_lamp.hide()
	for offset in [-0.065,0.0,0.065]:
		_block(Vector3(4.94,1.83+offset,-7.58),Vector3(0.24,0.023,0.019),Color("#171c1d"),false)
	_block(Vector3(5.02,1.96,-7.58),Vector3(0.075,0.028,0.019),cold,false,true)
	terminal.append(_block(Vector3(-4.7,1.5,8.75),Vector3(2.4,3.0,0.4),Color("#36575a"),true) as StaticBody3D)
	_block(Vector3(-4.7,3.1,8.48),Vector3(1.45,0.13,0.14),cold,false,true)
	_sign("SERVICE  /  01",Vector3(-2,3.02,-7.96),0,amber)
	_sign("BREAKER",Vector3(4.25,2.40,-7.5),0,amber)
	_sign("LOWER STAIR",Vector3(-4.7,2.77,8.48),PI,cold)
	knocks = _door_sound()
	# Architectural ribs and floor edging provide orientation without brighter ambient.
	for z in [-6.4,-0.7,6.0]:
		for x in [-7.37,7.37]:
			_block(Vector3(x,1.96,z),Vector3(0.64,3.9,0.56),steel,false)
		_block(Vector3(0,3.78,z),Vector3(15.3,0.22,0.36),steel,false)
	for i in range(8):
		_block(Vector3(2.75,0.012,3.75-1.21*i),Vector3(0.38,0.023,0.15),Color("#99705a"),false)
	_block(Vector3(-4.7,2.98,8.45),Vector3(2.5,0.14,0.13),steel,false)
	_light(Vector3(0,3,5.6),cold,8,2.3)
	_light(Vector3(-2,3.15,-7.1),amber,8,2.9)
	_light(Vector3(5.1,3.3,-5.5),cold,8,2.6)
	_light(Vector3(-4.7,2.9,7.55),cold,7,2.6)
	_light(Vector3(0,2.8,0),Color("#958f81"),9,1.85)
	# Local work lamps pick out touch surfaces without lifting the room's shadows.
	_task_light(Vector3(-.33,2.70,6.45),Vector3(0,1.23,5.12),Color("#fbd8ae"),1.7)
	_task_light(Vector3(4.69,2.86,-6.36),Vector3(4.25,1.89,-7.48),Color("#e5ebe7"),2.6)
	silhouette = Sprite3D.new()
	silhouette.texture = preload("res://assets/art/sprites/bodies-v1/crawler.png")
	silhouette.hframes = 8
	silhouette.vframes = 5
	silhouette.pixel_size = 0.019
	silhouette.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	silhouette.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	# A bounded cool-air/warm-body separation: easy to read while moving,
	# without flooding the room or putting effects on the camera.
	silhouette.modulate = Color("#937772")
	silhouette.position = Vector3(-2,0.65,-5.2)
	silhouette.hide()
	add_child(silhouette)

func _build_player() -> void:
	body = CharacterBody3D.new()
	body.position = Vector3(-0.72,0.05,7.8)
	body.collision_layer = 2
	body.collision_mask = 1
	body.floor_snap_length = 0.5
	add_child(body)
	var collider := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.32
	capsule.height = 1.65
	collider.shape = capsule
	collider.position.y = 0.85
	body.add_child(collider)
	camera = Camera3D.new()
	camera.position.y = 1.55
	camera.fov = 85
	camera.near = 0.08
	body.add_child(camera)
	camera.make_current()

func _build_hud() -> void:
	var hud := CanvasLayer.new()
	hud.layer = 4
	add_child(hud)
	panel = PanelContainer.new()
	panel.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	panel.offset_left = 28
	panel.offset_right = -28
	panel.offset_bottom = -16
	panel.offset_top = -16
	panel.grow_vertical = Control.GROW_DIRECTION_BEGIN
	var ink := StyleBoxFlat.new()
	ink.bg_color = Color(0.045,0.051,0.056,0.93)
	ink.content_margin_left = 10
	ink.content_margin_right = 10
	ink.content_margin_top = 7
	ink.content_margin_bottom = 7
	panel.add_theme_stylebox_override("panel",ink)
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud.add_child(panel)
	var stack := VBoxContainer.new()
	panel.add_child(stack)
	objective = Label.new()
	dialogue = Label.new()
	prompt = Label.new()
	for part in [objective,dialogue,prompt]:
		part.mouse_filter = Control.MOUSE_FILTER_IGNORE
		part.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		part.add_theme_font_size_override("font_size",12)
		stack.add_child(part)
	objective.modulate = Color("#ffcf92")
	prompt.modulate = Color("#b9e9e7")
	var aim := Label.new()
	aim.text = "+"
	aim.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	aim.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	aim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	aim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud.add_child(aim)

func _refresh() -> void:
	objective.text = OBJECTIVES[beat]
	dialogue.text = LINES[beat][0]+"\n"+LINES[beat][1]
	prompt.text = ""

func set_active(value: bool) -> void:
	active = value
	panel.get_parent().visible = value
	mover.reset()
	body.velocity = Vector3.ZERO
	_interact_pending = false
	_release_required = true

func _look(delta: Vector2) -> void:
	body.rotation.y -= delta.x
	camera.rotation.x = clampf(camera.rotation.x-delta.y*(-1 if settings.invert_y else 1),-1.35,1.35)

func _unhandled_input(event: InputEvent) -> void:
	if not active: return
	if event.is_action_pressed("pause") and not event.is_echo():
		get_viewport().set_input_as_handled()
		pause_requested.emit()
	elif event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		_look(event.screen_relative * float(settings.sensitivity) * 0.002)
	elif event.is_action_pressed("interact") and not event.is_echo() and not _release_required:
		_interact_pending = true

func _physics_process(delta: float) -> void:
	if not active or _finished: return
	var axes := Vector2(Input.get_axis("move_left","move_right"),Input.get_axis("move_back","move_forward"))
	var distance: Vector2 = mover.travel(delta,axes,Vector2(body.basis.x.x,body.basis.x.z),Vector2(-body.basis.z.x,-body.basis.z.z),true,body.is_on_floor())
	body.velocity.x = distance.x/delta
	body.velocity.z = distance.y/delta
	body.velocity.y = -0.5 if body.is_on_floor() else body.velocity.y-delta*24.0
	body.move_and_slide()
	for i in body.get_slide_collision_count():
		var normal := body.get_slide_collision(i).get_normal()
		if absf(normal.y) < cos(body.floor_max_angle): mover.block(Vector2(normal.x,normal.z))
	_look(Input.get_vector("look_left","look_right","look_up","look_down")*delta*2.6*float(settings.sensitivity))
	_update_story(delta)
	var target := _target_visible()
	prompt.text = PROMPTS[beat]+"  ["+(binding if not binding.is_empty() else "Set an Interact binding")+"]" if target else ""
	if not Input.is_action_pressed("interact"): _release_required = false
	if _interact_pending:
		_interact_pending = false
		if target: _advance()
	if beat == Beat.RETURN and not _finished: _update_crossing(delta)

func _target_visible() -> bool:
	if beat == Beat.REVEAL and not _decoy_answered: return false
	var target := terminal[beat]
	var offset := target.global_position-camera.global_position
	if offset.length_squared() > 3.4*3.4 or offset.normalized().dot(-camera.global_basis.z) < 0.67: return false
	var ray := PhysicsRayQueryParameters3D.create(camera.global_position,target.global_position,1)
	return get_world_3d().direct_space_state.intersect_ray(ray).get("collider") == target

func _advance() -> void:
	if _finished: return
	if beat == Beat.RETURN:
		_finished = true
		finished.emit()
		return
	beat += 1
	if beat == Beat.POWER or beat == Beat.REVEAL: knocks.play()
	if beat == Beat.REVEAL:
		_live_breaker_lamp.show()
		_score_target_db = -39.0 # The authored score recedes for the imitation and real reply.
		objective.text = "The red door is opening."
		dialogue.text = "[Two knocks against the frame.]"
		prompt.text = ""
	else:
		if beat == Beat.RETURN: _score_target_db = -2.0
		_refresh()

func _reduced_effects() -> bool:
	return bool(settings.get("sound_test_reduced_motion",false)) or bool(settings.get("reduced_damage_flashes",false))

func _update_story(delta: float) -> void:
	if beat == Beat.POWER and not _heard_stair_hint and body.position.z < 0.9:
		_heard_stair_hint = true
		dialogue.text = "MARA / RADIO\n"+STAIR_HINT
	if beat != Beat.REVEAL or _decoy_answered: return
	_reveal_elapsed += delta
	# Motion is optional; a steady reduced-effects shutter and caption say the same thing.
	var rise := 1.0 if _reduced_effects() else clampf(_reveal_elapsed/0.72,0.0,1.0)
	door.scale.y = maxf(0.045,1.0-rise)
	if _reveal_elapsed >= 0.72:
		objective.text = "Someone is behind the red door."
		dialogue.text = LINES[Beat.REVEAL][0]+"\n"+LINES[Beat.REVEAL][1]
	if _reveal_elapsed >= DECOY_PAUSE:
		_decoy_answered = true
		objective.text = OBJECTIVES[Beat.REVEAL]
		# Keep both lines visible here; sprinting does not make the correction missable.
		dialogue.text = LINES[Beat.REVEAL][0]+"\n"+LINES[Beat.REVEAL][1]+"\nMARA / RADIO: "+REPLY

func _update_crossing(delta: float) -> void:
	# Trigger only on the familiar return, inside its sightline, after Mara's warning.
	if _cross_time == 0.0:
		var sightline := Vector3(0,0.8,1.6)-camera.global_position
		if body.position.z < -4.8 or body.position.z > 1.0 or sightline.normalized().dot(-camera.global_basis.z) < 0.58: return
	_cross_time += delta
	var steady := _reduced_effects()
	silhouette.visible = _cross_time < 0.9
	silhouette.position.x = -1.4 if steady else lerpf(-1.4,2.2,clampf(_cross_time/0.9,0,1))
	silhouette.position.z = 1.6
	# Pick a directional native movement pose, not the head-on idle sprite.
	# Reduced effects leave one readable pose and never cycle frames.
	var facing := camera.global_position-silhouette.global_position
	var direction := 2 if steady else posmod(int(round(atan2(facing.z,facing.x)/TAU*8.0)),8)
	var stride := 1 if steady else 1+int(_cross_time*8.0)%2
	silhouette.frame = stride*8+direction
