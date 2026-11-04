extends RefCounted
## Small, deterministic Intake-only machine-state contract.
## Campaign owns persistence; Level/Main own interaction and presentation.
## This module deliberately has no node, collision, timer, inventory, lore or I/O authority.

const VERSION: int = 1
const IDS: Array[String] = ["skin_bell", "siphon_heart"]
const DEFAULT_MODES: Dictionary = {
	"skin_bell": "coupled",
	"siphon_heart": "recirculate"
}
const MODES: Dictionary = {
	"skin_bell": ["coupled", "damped"],
	"siphon_heart": ["recirculate", "shunted"]
}

static func fresh() -> Dictionary:
	return {
		"version": VERSION,
		"machines": {
			"skin_bell": {"mode": DEFAULT_MODES.skin_bell, "operated": false},
			"siphon_heart": {"mode": DEFAULT_MODES.siphon_heart, "operated": false}
		}
	}

static func valid(payload: Variant) -> bool:
	if not payload is Dictionary or payload.size() != 2:
		return false
	var version: Variant = payload.get("version")
	# Godot's JSON parser may decode a JSON number as float; match Campaign's
	# integer-like numeric contract while still rejecting Boolean and fractions.
	if not (typeof(version) == TYPE_INT or typeof(version) == TYPE_FLOAT) or not is_finite(float(version)) or float(version) != VERSION:
		return false
	var machines: Variant = payload.get("machines")
	if not machines is Dictionary or machines.size() != IDS.size():
		return false
	for id in IDS:
		if not machines.has(id):
			return false
		var record: Variant = machines[id]
		if not record is Dictionary or record.size() != 2:
			return false
		var mode: Variant = record.get("mode")
		if typeof(mode) != TYPE_STRING or not mode in MODES[id]:
			return false
		var operated: Variant = record.get("operated")
		if typeof(operated) != TYPE_BOOL:
			return false
		if not operated and mode != DEFAULT_MODES[id]:
			return false
	return true

static func copy_valid(payload: Variant) -> Dictionary:
	if not valid(payload):
		return {}
	var staged: Dictionary = payload.duplicate(true)
	staged["version"] = VERSION
	return staged

## Explicit setting preserves same-command idempotence. A real interaction may
## reverse the setting; operated remains latched as historical state.
static func set_mode(payload: Variant, id: String, mode: String) -> Dictionary:
	var staged: Dictionary = copy_valid(payload)
	if staged.is_empty() or not MODES.has(id) or not mode in MODES[id]:
		return {}
	staged.machines[id] = {"mode": mode, "operated": true}
	return staged

static func toggle(payload: Variant, id: String) -> Dictionary:
	if not MODES.has(id):
		return {}
	var staged: Dictionary = copy_valid(payload)
	if staged.is_empty():
		return {}
	var current: String = staged.machines[id].mode
	var choices: Array = MODES[id]
	var next: String = choices[1] if current == choices[0] else choices[0]
	return set_mode(staged, id, next)

## A detached, read-only presentation value for the Level adapter. No runtime
## animation phase is persisted; art integration maps these finite settings to
## separately authored semantic parts only.
static func presentation(payload: Variant, id: String) -> Dictionary:
	if not MODES.has(id) or not valid(payload):
		return {}
	return payload.machines[id].duplicate(true)
