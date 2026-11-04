extends SceneTree
## Requires a real renderer: Dummy does not retain/query MultiMesh transforms.
## Run hidden Mobile/Metal; no human, imported-GLB or performance claim.

const Practicals = preload("res://scripts/intake_practicals.gd")

var _failures: int = 0


func _initialize() -> void:
	root.hide() # New native test window stays hidden; no OS input/capture.
	call_deferred("run")


func run() -> void:
	if DisplayServer.get_name() == "headless":
		print("NOT RUN: actual renderer required for native MultiMesh transform witnesses")
		quit(2)
		return
	var asset_root := Node3D.new()
	asset_root.name = "FixtureIntakeSevenLamps"
	asset_root.process_mode = Node.PROCESS_MODE_PAUSABLE
	asset_root.position = Vector3(12.0, 1.5, -8.0)
	asset_root.rotation.y = deg_to_rad(90.0)
	asset_root.scale = Vector3(0.68, 0.68, 0.68)
	root.add_child(asset_root)

	var rig: Node3D = Practicals.attach_seven_lamp_flames(asset_root, false)
	if not expect(rig != null and rig.get_parent() == asset_root,
			"Practical rig attaches only below the real imported lamp root"):
		return
	if not expect(rig.name == "IntakeSevenLampPracticals",
			"Runtime integration receives the named child rig"):
		return

	var shell_node := rig.get_node_or_null("AmberFlameShells") as MultiMeshInstance3D
	var core_node := rig.get_node_or_null("WarmFlameCores") as MultiMeshInstance3D
	if not expect(shell_node != null and core_node != null,
			"Seven emissive flame shells and bright cores are built as batched meshes"):
		return
	if not expect(shell_node.multimesh.instance_count == 7 and core_node.multimesh.instance_count == 7,
			"Exactly seven source-bound flame instances are present in both material layers"):
		return

	var expected_tips: Array[Vector3] = [
		Vector3(0.05, 8.13, -0.10),
		Vector3(-0.99, 8.08, -0.10), Vector3(1.09, 8.08, -0.10),
		Vector3(-1.88, 7.93, -0.10), Vector3(1.98, 7.93, -0.10),
		Vector3(-2.77, 7.78, -0.10), Vector3(2.87, 7.78, -0.10),
	]
	for index in range(expected_tips.size()):
		var tip: Vector3 = expected_tips[index]
		var shell_transform: Transform3D = shell_node.multimesh.get_instance_transform(index)
		var core_transform: Transform3D = core_node.multimesh.get_instance_transform(index)
		print("ANCHOR ",index," actual=",shell_transform.origin," expected=",tip + Vector3(0,0,.025))
		if not expect(shell_transform.origin.is_equal_approx(tip + Vector3(0, 0, 0.025)),
				"Flame shell follows exact authored tip %d" % index):
			return
		if not expect(core_transform.origin.is_equal_approx(tip + Vector3(0, 0, 0.05)),
				"Flame core stays inset and front-readable at authored tip %d" % index):
			return
		var expected_world: Vector3 = asset_root.global_transform * (tip + Vector3(0, 0, 0.025))
		var actual_world: Vector3 = shell_node.global_transform * shell_transform.origin
		if not expect(actual_world.is_equal_approx(expected_world),
				"Lamp-root yaw and scale transform the flame anchor exactly once %d" % index):
			return

	var shell_material := shell_node.material_override as StandardMaterial3D
	var core_material := core_node.material_override as StandardMaterial3D
	if not expect(shell_material != null and shell_material.emission_enabled and
			shell_material.shading_mode == BaseMaterial3D.SHADING_MODE_UNSHADED,
			"Amber shell remains visibly emissive without ambient fill"):
		return
	if not expect(core_material != null and core_material.emission_enabled and
			core_material.emission_energy_multiplier > shell_material.emission_energy_multiplier,
			"Warm inner core is brighter than the restrained shell"):
		return

	var lights: Array[OmniLight3D] = []
	for child in rig.get_children():
		if child is OmniLight3D:
			lights.append(child)
		if not expect(not child is CollisionObject3D,
				"Practical rig adds no collision or navigation geometry"):
			return
	if not expect(lights.size() == 2,
			"Lighting is pooled to two actual local OmniLights, not seven shadowed sources"):
		return
	var expected_cups: Array[Vector3] = [Vector3(-2.82, 6.77, -0.10), Vector3(2.82, 6.77, -0.10)]
	for index in range(lights.size()):
		var practical: OmniLight3D = lights[index]
		if not expect(practical.position.is_equal_approx(expected_cups[index]),
				"OmniLight is source-bound inside actual outer cup %d" % index):
			return
		if not expect(not practical.shadow_enabled and practical.omni_range <= 5.5 and
				practical.omni_range > 0.0 and practical.light_energy >= 0.5,
				"OmniLight has bounded reach, no extra shadow map, and stable minimum energy"):
			return
		if not expect(practical.get_meta("practical_source", "") == "intake_seven_lamp_cup",
				"OmniLight retains an explicit fixture-source tag"):
			return

	if not expect(rig.has_method("set_reduced_effects"),
			"Caller can dynamically synchronize accessibility preferences"):
		return
	# Observe the native process callback and inherited pause boundary rather
	# than accepting only a setter/property assertion.
	var normal_start: float = float(rig.get("_elapsed"))
	for frame in range(4): await process_frame
	if not expect(float(rig.get("_elapsed")) > normal_start, "Normal native processing advances flame phase"):
		return
	var moving_transform: Transform3D = shell_node.multimesh.get_instance_transform(0)
	rig.call("_process", 0.5) # Deterministic waveform witness, not physical playback.
	if not expect(not shell_node.multimesh.get_instance_transform(0).is_equal_approx(moving_transform), "Normal phase produces an observable flame transform change"):
		return
	for practical in lights:
		if not expect(is_finite(practical.light_energy) and practical.light_energy >= 0.55*0.94 and practical.light_energy <= 0.55*1.06, "Normal light energy stays within its declared non-strobing range"):
			return
	paused = true
	var paused_phase: float = float(rig.get("_elapsed"))
	for frame in range(4): await process_frame
	paused = false
	if not expect(float(rig.get("_elapsed")) == paused_phase, "Paused native tree does not advance inherited flame processing"):
		return
	rig.call("set_reduced_effects", true)
	var reduced_phase: float = float(rig.get("_elapsed"))
	var reduced_transform: Transform3D = shell_node.multimesh.get_instance_transform(0)
	for frame in range(4): await process_frame
	if not expect(float(rig.get("_elapsed")) == reduced_phase and shell_node.multimesh.get_instance_transform(0).is_equal_approx(reduced_transform), "Reduced state is actually still across native process frames"):
		return
	if not expect(bool(rig.get("reduced_effects")) and not rig.is_processing(),
			"Reduced-effects state stops all visual flicker"):
		return
	for practical in lights:
		if not expect(is_equal_approx(practical.light_energy, 0.55),
				"Reduced-effects state keeps a stable, readable practical baseline"):
			return
	rig.call("set_reduced_effects", false)
	if not expect(not bool(rig.get("reduced_effects")) and rig.is_processing(),
			"Normal-effects state restores only low-amplitude animation"):
		return

	asset_root.queue_free()
	await process_frame
	if _failures == 0:
		print("PASS Intake seven-lamp source anchors, emissive layers, two local lights, reduced-effects stability, and no collision")
		quit()
	else:
		quit(1)


func expect(condition: bool, detail: String) -> bool:
	if condition:
		return true
	_failures += 1
	push_error(detail)
	quit(1) # Failed assertions terminate deterministically, never rely on timeout.
	return false
