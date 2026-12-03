extends Node3D
## Source-bound, decorative flame accents for Intake's authored seven-lamp fixture.
## This rig changes no collision, gameplay, save state, or imported asset data.

const RADIAL_SEGMENTS: int = 10
const LIGHT_RANGE_METERS: float = 5.2
const LIGHT_BASE_ENERGY: float = 0.55
const LIGHT_MIN_ENERGY_FACTOR: float = 0.94
const LIGHT_FLICKER_AMPLITUDE: float = 0.06
const FLAME_SCALE_AMPLITUDE: float = 0.025
const FRONT_OFFSET: float = 0.025

# Source: tools/build_religious_art.py::seven_lamps(). These are the seven
# actual cup locations in Blender local (x, z), in central/paired order.
const CUP_SOURCE_XZ: Array[Vector2] = [
	Vector2(0.0, 6.65),
	Vector2(-1.04, 6.60), Vector2(1.04, 6.60),
	Vector2(-1.93, 6.45), Vector2(1.93, 6.45),
	Vector2(-2.82, 6.30), Vector2(2.82, 6.30),
]

# The authored flame tube ends at (x + .05, z + 1.48); GLB export is Y-up
# and maps Blender -Y forward to Godot +Z, so its exact tip is (x+.05,z+1.48,-.1).
const FLAME_TIP_X_OFFSET: float = 0.05
const FLAME_TIP_Z_OFFSET: float = 1.48
const SOURCE_DEPTH_GODOT: float = -0.10
const CUP_LIGHT_HEIGHT_OFFSET: float = 0.47
const CUP_WICK_HEIGHT: float = 0.93

# Slim overlays fit inside the existing amber tubes rather than making a
# second thick candle. Profile Vector3 values are (x offset, y below tip, radius).
const SHELL_PROFILE: Array[Vector3] = [
	Vector3(-0.05, -0.54, 0.012),
	Vector3(-0.11, -0.31, 0.048),
	Vector3(-0.075, -0.13, 0.034),
	Vector3(0.0, 0.0, 0.001),
]
const CORE_PROFILE: Array[Vector3] = [
	Vector3(-0.05, -0.29, 0.008),
	Vector3(-0.075, -0.17, 0.026),
	Vector3(-0.045, -0.075, 0.019),
	Vector3(0.0, -0.018, 0.001),
]
const PHASES: Array[float] = [0.12, 1.04, 2.21, 3.16, 4.08, 5.17, 5.83]

var reduced_effects: bool = false
var _elapsed: float = 0.0
var _shells: MultiMesh
var _cores: MultiMesh
var _anchors: Array[Vector3] = []
var _lights: Array[OmniLight3D] = []
var _light_flame_indices: Array[int] = [5, 6]


## Creates the decorative rig as a child of the actual imported lamp model.
## `reduced` should be supplied by the caller from the applicable accessibility
## preferences; this module does not infer or conflate setting meanings.
static func attach_seven_lamp_flames(asset_root: Node3D, reduced: bool = false) -> Node3D:
	if not is_instance_valid(asset_root):
		return null
	# Load this Script directly rather than relying on the project-wide global
	# class cache, which may not yet include this newly added module.
	var rig: Variant = load("res://scripts/intake_practicals.gd").new()
	rig.name = "IntakeSevenLampPracticals"
	rig.reduced_effects = reduced
	rig._build_visuals()
	asset_root.add_child(rig)
	rig.set_process(not reduced)
	return rig


func set_reduced_effects(enabled: bool) -> void:
	if reduced_effects == enabled:
		return
	reduced_effects = enabled
	set_process(not reduced_effects)
	_apply_flicker(0.0, true)


func _ready() -> void:
	set_process(not reduced_effects)


func _process(delta: float) -> void:
	_elapsed += delta
	_apply_flicker(_elapsed, false)


func _build_visuals() -> void:
	_anchors.clear()
	for cup in CUP_SOURCE_XZ:
		_anchors.append(Vector3(cup.x + FLAME_TIP_X_OFFSET,
			cup.y + FLAME_TIP_Z_OFFSET, SOURCE_DEPTH_GODOT))

	_shells = MultiMesh.new()
	_shells.transform_format = MultiMesh.TRANSFORM_3D
	_shells.mesh = _flame_mesh(SHELL_PROFILE)
	_shells.instance_count = _anchors.size()
	_cores = MultiMesh.new()
	_cores.transform_format = MultiMesh.TRANSFORM_3D
	_cores.mesh = _flame_mesh(CORE_PROFILE)
	_cores.instance_count = _anchors.size()

	var shell_instance := MultiMeshInstance3D.new()
	shell_instance.name = "AmberFlameShells"
	shell_instance.multimesh = _shells
	shell_instance.material_override = _emissive_material(Color(1.0, 0.36, 0.075), 0.72)
	shell_instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(shell_instance)

	var core_instance := MultiMeshInstance3D.new()
	core_instance.name = "WarmFlameCores"
	core_instance.multimesh = _cores
	core_instance.material_override = _emissive_material(Color(1.0, 0.82, 0.43), 1.35)
	core_instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(core_instance)

	for index in range(_anchors.size()):
		_set_instance_transform(index, 1.0, true)

	# Two small, shadowless sources are embedded in the actual outer cup bowls;
	# their short reach pools light locally across the seven-cup fixture.
	for index in [5, 6]:
		var cup: Vector2 = CUP_SOURCE_XZ[index]
		var practical := OmniLight3D.new()
		practical.name = "SevenLampCupPractical_%d" % index
		practical.position = Vector3(cup.x, cup.y + CUP_LIGHT_HEIGHT_OFFSET, SOURCE_DEPTH_GODOT)
		practical.light_color = Color(1.0, 0.62, 0.31)
		practical.light_energy = LIGHT_BASE_ENERGY
		practical.omni_range = LIGHT_RANGE_METERS
		practical.shadow_enabled = false
		practical.set_meta("practical_source", "intake_seven_lamp_cup")
		practical.set_meta("source_cup_index", index)
		add_child(practical)
		_lights.append(practical)

	_apply_flicker(0.0, true)


func _apply_flicker(time_seconds: float, force_steady: bool) -> void:
	var steady: bool = reduced_effects or force_steady
	for index in range(_anchors.size()):
		var flicker: float = 0.0 if steady else _flicker_wave(time_seconds, PHASES[index])
		_set_instance_transform(index, 1.0 + FLAME_SCALE_AMPLITUDE * flicker, false)
	for light_index in range(_lights.size()):
		var wave: float = 0.0
		if not steady:
			var flame_index: int = _light_flame_indices[light_index]
			wave = _flicker_wave(time_seconds, PHASES[flame_index])
		_lights[light_index].light_energy = LIGHT_BASE_ENERGY * maxf(
			LIGHT_MIN_ENERGY_FACTOR, 1.0 + LIGHT_FLICKER_AMPLITUDE * wave)


func _set_instance_transform(index: int, y_scale: float, force_steady: bool) -> void:
	var shell_position: Vector3 = _anchors[index] + Vector3(0.0, 0.0, FRONT_OFFSET)
	var core_position: Vector3 = shell_position + Vector3(0.0, 0.0, FRONT_OFFSET)
	var scale_y: float = 1.0 if force_steady else y_scale
	_shells.set_instance_transform(index, Transform3D(
		Basis().scaled(Vector3(1.0, scale_y, 1.0)), shell_position))
	_cores.set_instance_transform(index, Transform3D(
		Basis().scaled(Vector3(1.0, scale_y, 1.0)), core_position))


func _flicker_wave(time_seconds: float, phase: float) -> float:
	# Three slow, incommensurate waves make a gentle irregular pulse without
	# random jumps, dark intervals, or a strobing cadence.
	return (0.52 * sin(time_seconds * 1.35 + phase)
		+ 0.30 * sin(time_seconds * 2.03 + phase * 1.71)
		+ 0.18 * sin(time_seconds * 0.71 + phase * 0.67))


func _flame_mesh(profile: Array[Vector3]) -> ArrayMesh:
	var vertices := PackedVector3Array()
	var indices := PackedInt32Array()
	for ring in profile:
		for segment in range(RADIAL_SEGMENTS):
			var angle: float = TAU * float(segment) / float(RADIAL_SEGMENTS)
			vertices.append(Vector3(
				ring.x + cos(angle) * ring.z,
				ring.y,
				sin(angle) * ring.z))
	for layer in range(profile.size() - 1):
		var lower: int = layer * RADIAL_SEGMENTS
		var upper: int = (layer + 1) * RADIAL_SEGMENTS
		for segment in range(RADIAL_SEGMENTS):
			var next: int = (segment + 1) % RADIAL_SEGMENTS
			indices.append_array(PackedInt32Array([
				lower + segment, upper + segment, lower + next,
				lower + next, upper + segment, upper + next,
			]))
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_INDEX] = indices
	var result := ArrayMesh.new()
	result.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return result


func _emissive_material(albedo: Color, energy: float) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = albedo
	material.roughness = 0.92
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	material.emission_enabled = true
	material.emission = albedo
	material.emission_energy_multiplier = energy
	return material
