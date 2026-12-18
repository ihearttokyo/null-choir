extends SceneTree
## Exercise actual JSON on disk, not just dictionaries containing integer keycodes.
const Prefs = preload("res://scripts/preferences.gd")
var failures := 0
var checks := 0
var path := "user://binding_upgrade_%d.json" % OS.get_process_id()

func check(ok: bool, subject: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		push_error(subject)

func legacy(version: int) -> Dictionary:
	var d := Prefs.new().to_dict()
	d.version = version
	d.bindings.survey[0] = Prefs._key(KEY_M)
	d.bindings.weapon_next[0] = Prefs._key(KEY_TAB)
	if version < 5: d.bindings.erase("records")
	if version < 4:
		d.bindings.erase("run")
		d.bindings.erase("use_asset")
	if version < 3: d.values.erase("sound_test_reduced_motion")
	if version < 2: d.values.erase("reduced_damage_flashes")
	return d

func disk(d: Dictionary) -> RefCounted:
	var file := FileAccess.open(path,FileAccess.WRITE)
	file.store_string(JSON.stringify(d))
	file.close()
	var p := Prefs.new()
	check(p.load_file(path),"load v%d" % d.version)
	return p

func key_matches(code: int, action: String, ctrl := false) -> bool:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.ctrl_pressed = ctrl
	event.pressed = true
	return event.is_action_pressed(action)

func _initialize() -> void:
	for version in [1,2,3,4,5]:
		for missing in ([true,false] if version == 1 else [false]):
			var d := legacy(version)
			if missing: d.bindings.erase("survey")
			var p = disk(d)
			p.apply_bindings()
			for action in Prefs.ACTIONS:
				check(p.bindings[action] == Prefs.default_bindings()[action],"v%d %s normalized defaults" % [version,action])
			var actions := {KEY_TAB:"survey",KEY_Q:"weapon_previous",KEY_R:"weapon_next",KEY_J:"records",KEY_M:""}
			for k in actions:
				var event := InputEventKey.new()
				event.physical_keycode = k
				event.pressed = true
				for action in Prefs.ACTIONS:
					var expected: String = actions[k]
					check(InputMap.event_is_action(event,action,true) == (action == expected),"v%d event %s -> %s" % [version,k,action])
			check(p.save(path) == OK,"save migrated")
			var again := Prefs.new()
			check(again.load_file(path) and again.bindings == p.bindings,"stable second launch")
	var occupied := legacy(4)
	occupied.bindings.interact[0] = Prefs._key(KEY_J)
	occupied.bindings.weapon_1[0] = Prefs._key(KEY_R)
	occupied.bindings.weapon_2[0] = Prefs._key(KEY_F)
	var reserved = disk(occupied)
	check(reserved.bindings.weapon_next[0].code == KEY_G and reserved.bindings.records[0].code == KEY_H,"skip occupied R, J and F")
	var custom := legacy(4)
	custom.bindings.interact[0] = Prefs._key(KEY_TAB)
	custom.bindings.weapon_next[0] = Prefs._key(KEY_N)
	check(disk(custom).bindings.survey[0].code == KEY_M,"custom Tab owner wins")
	var chord := legacy(4)
	chord.bindings.survey[0].ctrl = true
	chord.bindings.weapon_next[0].shift = true
	var user = disk(chord)
	check(user.bindings.survey == chord.bindings.survey and user.bindings.weapon_next == chord.bindings.weapon_next,"keep chords")
	var deliberate := legacy(5)
	for action in ["survey","weapon_next"]: deliberate.bindings[action].reverse()
	check(disk(deliberate).bindings == deliberate.bindings,"preserve desktop rebinds made in controls")
	var mixed := legacy(5)
	mixed.bindings.weapon_next = [mixed.bindings.weapon_next[1],Prefs._key(KEY_N)]
	var migrated = disk(mixed)
	migrated.apply_bindings()
	check(key_matches(KEY_TAB,"survey") and key_matches(KEY_N,"weapon_next"),"v0.100 resave: repair map only")
	var other := legacy(5)
	other.bindings.survey = [other.bindings.survey[1],Prefs._key(KEY_N)]
	disk(other).apply_bindings()
	check(key_matches(KEY_N,"survey") and key_matches(KEY_R,"weapon_next") and not key_matches(KEY_TAB,"weapon_next"),"v0.100 resave: repair next only")
	var pads := legacy(1)
	pads.bindings.erase("survey")
	pads.bindings.interact[1].code = JOY_BUTTON_X
	pads.bindings.pause[1].code = JOY_BUTTON_BACK
	pads.bindings.weapon_next[1].code = JOY_BUTTON_LEFT_STICK
	disk(pads).apply_bindings()
	for pair in [[JOY_BUTTON_X,"interact","use_asset"],[JOY_BUTTON_BACK,"pause","survey"],[JOY_BUTTON_LEFT_STICK,"weapon_next","run"]]:
		var button := InputEventJoypadButton.new()
		button.button_index = pair[0]
		button.pressed = true
		check(button.is_action_pressed(pair[1]) and not button.is_action_pressed(pair[2]),"keep existing pad button "+str(pair[0]))
	var chords := legacy(4)
	for pair in [["interact",KEY_J],["weapon_1",KEY_R],["weapon_2",KEY_TAB]]:
		var binding := Prefs._key(pair[1])
		binding.ctrl = true
		chords.bindings[pair[0]][0] = binding
	disk(chords).apply_bindings()
	for pair in [[KEY_J,"interact","records"],[KEY_R,"weapon_1","weapon_next"],[KEY_TAB,"weapon_2","survey"]]:
		check(key_matches(pair[0],pair[1],true) and not key_matches(pair[0],pair[2],true),"preserve chord "+str(pair[0]))
	var current := Prefs.new().to_dict()
	current.bindings.survey[0] = Prefs._key(KEY_M)
	check(disk(current).bindings == current.bindings,"preserve modern custom M")
	var early := legacy(1)
	early.bindings.erase("survey")
	for pair in [["weapon_1",KEY_SPACE],["weapon_2",KEY_SHIFT],["weapon_3",KEY_TAB],["weapon_4",KEY_M]]:
		early.bindings[pair[0]][0] = Prefs._key(pair[1])
	var extra = disk(early)
	check(extra.bindings.run[0].code == KEY_F and extra.bindings.use_asset[0].code == KEY_G and extra.bindings.survey[0].code == KEY_H,"new keyboard actions never shadow older remaps")
	var saved := legacy(5)
	saved.bindings.interact[0] = Prefs._key(KEY_J)
	check(disk(saved).bindings.records[0].code == KEY_F,"repair duplicate J after a v0.100 resave")
	var rebound := Prefs.new()
	var key := InputEventKey.new()
	key.pressed = true
	key.physical_keycode = KEY_M
	var pad := InputEventJoypadButton.new()
	pad.button_index = JOY_BUTTON_Y
	pad.pressed = true
	check(rebound.bind_event("survey",key) and rebound.bind_event("survey",pad),"desktop then pad rebind")
	var resaved := rebound.to_dict()
	resaved.version = 5
	check(disk(resaved).bindings == rebound.bindings,"v0.100 explicit M + custom pad is not a stock map")
	var bad := legacy(4)
	bad.bindings.survey[0].code = 77.5
	var original := Prefs.new()
	var before := original.to_dict()
	check(not original.from_dict(bad) and original.to_dict() == before,"fractional code not rounded")
	DirAccess.remove_absolute(path)
	print("BINDING_UPGRADE checks=",checks," failures=",failures)
	quit(1 if failures else 0)
