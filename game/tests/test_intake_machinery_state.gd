extends SceneTree
## Native GDScript contract tests for finite Intake settings only.
## These tests do not establish Main/Level binding, interaction, traversal, art or saves.
const Machinery = preload("res://scripts/intake_machinery.gd")
var failures: int = 0

func _initialize() -> void:
	call_deferred("run")

func check(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		push_error(message)

func run() -> void:
	var neutral: Dictionary = Machinery.fresh()
	check(Machinery.valid(neutral), "Actual stable hero IDs have a valid neutral state")
	check(neutral.machines.skin_bell == {"mode":"coupled", "operated":false}, "Bell defaults to coupled and unoperated")
	check(neutral.machines.siphon_heart == {"mode":"recirculate", "operated":false}, "Heart defaults to recirculate and unoperated")
	check(neutral.size() == 2 and neutral.machines.size() == 2, "State contains only version and the two registered machines")
	var parsed: Variant = JSON.parse_string(JSON.stringify(neutral))
	check(parsed is Dictionary and Machinery.valid(parsed), "Native JSON numeric-version representation validates")
	check(Machinery.copy_valid(parsed).version == 1, "JSON version canonicalizes to integer in detached copy")

	var detached: Dictionary = Machinery.copy_valid(neutral)
	detached.machines.skin_bell.mode = "damped"
	check(neutral.machines.skin_bell.mode == "coupled", "Detached state copy cannot alias campaign-owned input")

	var damped: Dictionary = Machinery.set_mode(neutral, "skin_bell", "damped")
	check(Machinery.valid(damped) and damped.machines.skin_bell == {"mode":"damped", "operated":true}, "Valid bell setting latches operated")
	check(neutral.machines.skin_bell == {"mode":"coupled", "operated":false}, "Setting does not mutate the source state")
	check(Machinery.set_mode(damped, "skin_bell", "damped") == damped, "Repeated identical setting is idempotent")
	var restored: Dictionary = Machinery.set_mode(damped, "skin_bell", "coupled")
	check(restored.machines.skin_bell == {"mode":"coupled", "operated":true}, "Reversal preserves operated fact")
	check(restored.machines.siphon_heart == neutral.machines.siphon_heart, "Bell setting leaves heart unchanged")

	var shunted: Dictionary = Machinery.set_mode(neutral, "siphon_heart", "shunted")
	check(shunted.machines.siphon_heart == {"mode":"shunted", "operated":true}, "Valid heart setting latches operated")
	var returned: Dictionary = Machinery.toggle(shunted, "siphon_heart")
	check(returned.machines.siphon_heart == {"mode":"recirculate", "operated":true}, "Heart toggle returns to neutral mode but keeps operated history")
	check(Machinery.toggle(Machinery.toggle(neutral, "skin_bell"), "skin_bell").machines.skin_bell.operated, "Toggle reversal retains operated history")
	check(Machinery.toggle(neutral, "not_a_hero").is_empty(), "Unknown hero cannot produce a transition")
	check(Machinery.set_mode(neutral, "skin_bell", "unknown").is_empty(), "Unknown mode cannot produce a transition")
	check(Machinery.presentation(shunted, "siphon_heart") == shunted.machines.siphon_heart, "Level presentation is a detached finite value")
	var presentation: Dictionary = Machinery.presentation(shunted, "siphon_heart")
	presentation.mode = "recirculate"
	check(shunted.machines.siphon_heart.mode == "shunted", "Presentation copy cannot mutate saved state")

	var malformed: Array[Dictionary] = []
	var item: Dictionary = neutral.duplicate(true); item["unexpected"] = 0; malformed.append(item)
	item = neutral.duplicate(true); item.version = true; malformed.append(item)
	item = neutral.duplicate(true); item.machines["foreign"] = {"mode":"coupled", "operated":false}; malformed.append(item)
	item = neutral.duplicate(true); item.machines.skin_bell.mode = "damped"; malformed.append(item)
	item = neutral.duplicate(true); item.machines.siphon_heart.operated = 1; malformed.append(item)
	item = neutral.duplicate(true); item.machines.skin_bell.extra = false; malformed.append(item)
	for index in malformed.size():
		check(not Machinery.valid(malformed[index]), "Malformed strict state rejected: "+str(index))

	print("Intake machine state contract failures=", failures, "; state-only GDScript test, no engine integration/traversal/save evidence")
	quit(0 if failures == 0 else 1)
