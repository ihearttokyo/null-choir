extends RefCounted

# Presentation only. Progress remains the existing validated Campaign state.
const LEVEL_NAMES = ["The Intake", "The Foundry", "The Processional", "The Reliquary", "The Nursery", "The Ossuary", "The Inversion", "The Heart"]

static func overview(campaign) -> Dictionary:
	var depth: int = clampi(campaign.level_index, 0, LEVEL_NAMES.size())
	var rows: Array = []
	var recovered: int = 0
	for index in LEVEL_NAMES.size():
		var found: bool = index in campaign.discoveries
		if found: recovered += 1
		rows.append({"index": index, "name": LEVEL_NAMES[index] if index <= depth else "Uncharted descent",
			"status": "CLEARED" if index < depth else ("CURRENT" if index == depth else "UNREACHED"), "record_found": found})
	var blood: bool = "blood" in campaign.keys
	var ivory: bool = "ivory" in campaign.keys
	var objective: String = "The descent is complete. Recovered records remain available below."
	if depth < LEVEL_NAMES.size():
		var radio = preload("res://scripts/field_radio.gd")
		objective = radio.routes(depth,campaign.keys)
		if not campaign.seal_drops.is_empty():
			objective = "A bearer fell. Follow the compass bearing beside the seal on your HUD. Walk over it to take it."
		objective += "\n\nENTRY LOG / "+radio.briefing(depth)
	return {"rows": rows, "cleared": depth, "records": recovered, "blood": blood, "ivory": ivory, "objective": objective}
