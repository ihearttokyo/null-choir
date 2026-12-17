extends RefCounted
## Broadcasts are available again after Continue. No record unlocks or future names.
const CALLS := [
	"MARA / SERVICE LIFT\nI got my leg loose. See the two with rings round their heads? Get both seals off them and open the gate for me.",
	"MARA / RADIO\nI'm in the lift. Somebody just used your voice to order the Foundry open. Take either seal first. Watch your back on the way out.",
	"MARA / RADIO\nI shut the radio off. I could still hear you breathing in the air pipe. Follow it down to the organ.",
	"ELLIS / FIELD LOG\nI said nothing for six minutes. The line thanked me twice. I want the address it's calling from.",
	"MARA / RADIO\nI'm looking at a Nursery chart. Every time you finish a repair, the line goes up. Can you find out what they're measuring?",
	"ELLIS / FIELD LOG\nMy name's on a freight bill. I'd like to know which way I was going. I want to see the driver's copy.",
	"MARA / RADIO\nEllis, that gauge on the lift ticks every time you swallow. Check the clamps against the marks in the bay.",
	"ELLIS / FIELD LOG\nMara's lift is clear. One line still runs down here. Before I open the last gate I want to know who asked them to close it."
]
const TASKS := [
	"RESCUE MARA AT THE SERVICE LIFT", "OVERRIDE THE FALSE ORDER",
	"FOLLOW THE AIR LINE", "TRACE THE CALLER",
	"REACH THE DELIVERY GALLERY", "TRACE THE CARRIER",
	"CHECK THE CLAMPS", "REACH THE LAST RESTRAINT"
]
const ROUTES := [
	["BELL","SIPHON","service lift"], ["FURNACE","CRUCIBLE","exit gate"],
	["ORGAN","PALANQUIN","exit gate"], ["FACE HALO","WHEEL","catalogue"],
	["GESTATION","SEED","delivery gallery"], ["RIB BRIDGE","BONE INDEX","transfer gallery"],
	["CRADLE","GYROSCOPE","upper bay"], ["MOUTH","PULSE","central restraint"]
]

static func briefing(index: int) -> String:
	return CALLS[index]

static func on_entry(state) -> String:
	if not state.seal_drops.is_empty():
		return "LOOSE SEAL\nFollow the bearing beside the seal. Walk over it to take it."
	if "blood" in state.keys and "ivory" in state.keys:
		return "You have both seals."
	if not state.keys.is_empty():
		return routes(state.level_index,state.keys)
	return briefing(state.level_index)

static func routes(index: int, keys: Array) -> String:
	var route: Array = ROUTES[index]
	if "blood" in keys and "ivory" in keys: return "Both seals recovered. Head for the "+route[2]+"."
	if "blood" in keys: return "Blood seal recovered. Look for the Ivory seal by the "+route[1].to_lower()+"."
	if "ivory" in keys: return "Ivory seal recovered. Look for the Blood seal by the "+route[0].to_lower()+"."
	return "Recover the Blood and Ivory seals. Blood: %s. Ivory: %s. Either route first." % [route[0].to_lower(),route[1].to_lower()]

static func seal_line(game: Node) -> String:
	var parts := PackedStringArray()
	for spec in game.level.layout.data.interactions:
		if spec.kind != "key": continue
		var key: String = spec.key
		var detail: String = ROUTES[game.state.level_index][0 if key == "blood" else 1]
		if key in game.state.keys:
			detail = "GOT IT"
		else:
			# A bearer may die a long way from its post. Only locate a fallen seal.
			for drop in game.state.seal_drops:
				if drop.guardian != spec.get("seal_bearer",""): continue
				var delta := Vector2(drop.position[0]-game.player.position.x,drop.position[2]-game.player.position.z)
				var elevation: float = drop.position[1]-game.player.position.y
				detail = bearing(delta)
				if absf(elevation)>1.25: detail += " UP" if elevation>0 else " LOW"
		parts.append(key.to_upper()+": "+detail)
	return "   /   ".join(parts)

static func bearing(delta: Vector2) -> String:
	if delta.length() < 1.5: return "HERE"
	var octant := posmod(roundi(atan2(delta.x,-delta.y)*4.0/PI),8)
	return ["N","NE","E","SE","S","SW","W","NW"][octant]+" %dm" % roundi(delta.length())
