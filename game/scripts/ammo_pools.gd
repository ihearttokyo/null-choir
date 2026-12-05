extends RefCounted
## Weapons keep their IDs; reserves use the existing six-slot save shape.
## Rivet Pistol (1) and Sawtooth Repeater (3) share the old slot-1 pool.
const SLOTS := [0, 1, 2, 1, 4, 5]
const CAPACITIES := [0, 240, 32, 0, 24, 120]
const LABELS := ["TOOL", "RIVETS", "SHELLS", "RIVETS", "MARROW", "CHOIR"]

static func pool_for(weapon: int) -> int:
	return int(SLOTS[weapon]) if weapon >= 0 and weapon < SLOTS.size() else 0

static func capacity_for(weapon: int) -> int:
	return int(CAPACITIES[pool_for(weapon)])

static func label_for(weapon: int) -> String:
	return str(LABELS[weapon]) if weapon >= 0 and weapon < LABELS.size() else ""

static func canonical_reserves(ammo: Array) -> Array:
	# Call only after the campaign's existing strict six-number check.
	# Folding before saving makes this safe to apply again on Continue.
	var result: Array = ammo.duplicate()
	# Preserve valid legacy over-cap stock. Gameplay capacity governs new pickups;
	# the existing save schema's 9999 ceiling is the migration cap.
	result[1] = mini(9999, int(ammo[1]) + int(ammo[3]))
	result[3] = 0
	return result
