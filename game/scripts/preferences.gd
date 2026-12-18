extends RefCounted

# v6 has the v5 layout, but any old keyboard defaults have been considered.
# Never reinterpret an explicit remap made after this upgrade.
const FORMAT_VERSION = 6
# A rollback to v0.100 must not encounter (or overwrite) a v6 profile.
const LEGACY_PATH = "user://preferences.json"
const SAVE_PATH = "user://preferences-v6.json"
const DEFAULTS = {"sensitivity":1.0,"invert_y":false,"head_bob":true,"camera_shake":true,"reduced_damage_flashes":false,"auto_aim":false,"music_volume":0.65,"effects_volume":0.8,"sound_test_reduced_motion":false}
const ACTIONS = ["move_forward","move_back","move_left","move_right","interact","pause","fire","weapon_previous","weapon_next","look_left","look_right","look_up","look_down","weapon_1","weapon_2","weapon_3","weapon_4","weapon_5","weapon_6","survey","records","run","use_asset"]
const V4_ADDITIONS = ["run","use_asset"] # One joint v4 transition.
const V5_ADDITIONS = ["records"] # Rebindable recovered-record reader.
const BINDING_FALLBACK_KEYS = [KEY_F,KEY_G,KEY_H,KEY_K,KEY_L,KEY_N,KEY_P,KEY_T,KEY_Y,KEY_U,KEY_I,KEY_O,KEY_B,KEY_V,KEY_C,KEY_X,KEY_Z,KEY_F1,KEY_F2,KEY_F3,KEY_F4,KEY_F5,KEY_F6,KEY_F7,KEY_F8,KEY_F9,KEY_F10,KEY_F11,KEY_F12]
var values: Dictionary = DEFAULTS.duplicate()
var bindings: Dictionary = default_bindings()

static func default_bindings() -> Dictionary:
	var result: Dictionary = {}
	for action in ACTIONS: result[action] = []
	var keys = [KEY_W,KEY_S,KEY_A,KEY_D,KEY_E,KEY_ESCAPE]
	for i in keys.size(): result[ACTIONS[i]].append(_key(keys[i]))
	result.weapon_previous.append(_key(KEY_Q))
	result.weapon_next.append(_key(KEY_R))
	result.survey.append(_key(KEY_TAB))
	result.records.append(_key(KEY_J))
	result.run.append(_key(KEY_SHIFT))
	result.run.append({"kind":"joy","code":JOY_BUTTON_LEFT_STICK})
	result.use_asset.append(_key(KEY_SPACE))
	result.use_asset.append({"kind":"joy","code":JOY_BUTTON_X})
	for i in 6: result["weapon_"+str(i+1)].append(_key(KEY_1+i))
	result.fire.append({"kind":"mouse","code":MOUSE_BUTTON_LEFT})
	for bind in [["move_left",0,-1],["move_right",0,1],["move_forward",1,-1],["move_back",1,1],["look_left",2,-1],["look_right",2,1],["look_up",3,-1],["look_down",3,1],["fire",5,1]]:
		result[bind[0]].append({"kind":"axis","code":bind[1],"sign":bind[2]})
	for bind in [["interact",JOY_BUTTON_A],["pause",JOY_BUTTON_START],["weapon_previous",JOY_BUTTON_LEFT_SHOULDER],["weapon_next",JOY_BUTTON_RIGHT_SHOULDER],["survey",JOY_BUTTON_BACK]]:
		result[bind[0]].append({"kind":"joy","code":bind[1]})
	return result

static func _key(code: int) -> Dictionary:
	return {"kind":"key","code":code,"shift":false,"alt":false,"ctrl":false,"meta":false}

func reset() -> void:
	values = DEFAULTS.duplicate()
	bindings = default_bindings()
	apply_bindings()

func apply_bindings() -> void:
	for action in ACTIONS:
		if not InputMap.has_action(action): InputMap.add_action(action,0.2)
		InputMap.action_erase_events(action)
		for binding in bindings[action]: InputMap.action_add_event(action,_event(binding))

func bind_event(action: String, event: InputEvent) -> bool:
	if not action in ACTIONS: return false
	var binding: Dictionary = {}
	if event is InputEventKey and event.pressed and not event.echo:
		binding = _key(event.physical_keycode if event.physical_keycode else event.keycode)
		for modifier in ["shift","alt","ctrl","meta"]: binding[modifier] = event.get(modifier+"_pressed")
	elif event is InputEventMouseButton and event.pressed:
		binding = {"kind":"mouse","code":event.button_index}
	elif event is InputEventJoypadButton and event.pressed:
		binding = {"kind":"joy","code":event.button_index}
	elif event is InputEventJoypadMotion and absf(event.axis_value) >= 0.65:
		binding = {"kind":"axis","code":event.axis,"sign":1 if event.axis_value > 0 else -1}
	if not _valid_binding(binding): return false
	var desktop = binding.kind in ["key","mouse"]
	bindings[action] = bindings[action].filter(func(old): return (old.kind in ["key","mouse"]) != desktop)
	bindings[action].append(binding)
	apply_bindings()
	return true

func binding_text(action: String) -> String:
	var labels: PackedStringArray = []
	for binding in bindings[action]:
		match binding.kind:
			"key": labels.append(_event(binding).as_text().replace(" (Physical)",""))
			"mouse": labels.append("Mouse "+str(binding.code))
			"joy": labels.append("Pad "+str(binding.code))
			"axis": labels.append("Axis %d%s" % [binding.code,"+" if binding.sign > 0 else "−"])
	return " / ".join(labels)

func opening_binding_text(action: String) -> String:
	# Present the real remaps without engine names such as "E - Physical"
	# or implying every controller labels its bottom button "A".
	var labels := PackedStringArray()
	var faces := {JOY_BUTTON_A:"bottom",JOY_BUTTON_B:"right",JOY_BUTTON_X:"left",JOY_BUTTON_Y:"top"}
	for binding in bindings[action]:
		match binding.kind:
			"key":
				var event := _event(binding) as InputEventKey
				event.keycode = event.physical_keycode
				if DisplayServer.get_name() != "headless":
					var layout_key := DisplayServer.keyboard_get_keycode_from_physical(event.physical_keycode)
					if layout_key != KEY_NONE: event.keycode = layout_key
				labels.append(event.as_text_keycode())
			"mouse": labels.append("Mouse "+str(binding.code))
			"joy": labels.append("Gamepad "+faces[binding.code] if faces.has(binding.code) else "Gamepad button "+str(binding.code))
			"axis": labels.append("Gamepad axis %d%s" % [binding.code,"+" if binding.sign > 0 else "−"])
	return " or ".join(labels)

func _event(binding: Dictionary) -> InputEvent:
	var event: InputEvent
	match binding.kind:
		"key":
			event = InputEventKey.new()
			event.physical_keycode = int(binding.code)
			for modifier in ["shift","alt","ctrl","meta"]: event.set(modifier+"_pressed",binding[modifier])
		"mouse":
			event = InputEventMouseButton.new()
			event.button_index = int(binding.code)
		"joy":
			event = InputEventJoypadButton.new()
			event.button_index = int(binding.code)
			event.device = -1
		"axis":
			event = InputEventJoypadMotion.new()
			event.axis = int(binding.code)
			event.axis_value = binding.sign
			event.device = -1
	return event

func to_dict() -> Dictionary:
	return {"version":FORMAT_VERSION,"values":values.duplicate(),"bindings":bindings.duplicate(true)}

func from_dict(data: Dictionary) -> bool:
	if data.size() != 3 or not _integer(data.get("version"),1,FORMAT_VERSION): return false
	var options = data.get("values")
	var controls = data.get("bindings")
	# Godot JSON parses numeric codes as floats. Dictionary equality (including
	# Array.find) distinguishes those from native integer keycodes. Validate
	# before converting so a fractional code can never become a valid key.
	if not controls is Dictionary: return false
	controls = controls.duplicate(true)
	for events in controls.values():
		if not events is Array or events.is_empty() or events.size() > 2: return false
		var families: Array = []
		for binding in events:
			if not binding is Dictionary or not _valid_binding(binding): return false
			var desktop: bool = binding.kind in ["key","mouse"]
			if desktop in families: return false
			families.append(desktop)
			binding.code = int(binding.code)
			if binding.kind == "axis": binding.sign = int(binding.sign)
	var added_v1_survey := false
	if not options is Dictionary: return false
	if data.version == 1:
		if options.size() != 7 or options.has("reduced_damage_flashes") or options.has("sound_test_reduced_motion"): return false
		options = options.duplicate()
		options.reduced_damage_flashes = DEFAULTS.reduced_damage_flashes
	if data.version <= 2:
		# Historical v2 is exactly eight options; never accept a v3 field in it.
		if options.size() != 8 or options.has("sound_test_reduced_motion"): return false
		options = options.duplicate()
		options.sound_test_reduced_motion = DEFAULTS.sound_test_reduced_motion
	# V4 jointly added run/use_asset. V1 also predates survey; reject injected
	# newer actions in old envelopes before adding defaults to a private copy.
	if data.version <= 3:
		var old_count: int = ACTIONS.size()-V4_ADDITIONS.size()-V5_ADDITIONS.size()
		if data.version==1:
			# Historical v1 legitimately exists both before and after survey.
			if controls.size()!=old_count and (controls.size()!=old_count-1 or controls.has("survey")): return false
		elif controls.size()!=old_count: return false
		for action in V4_ADDITIONS+V5_ADDITIONS:
			if controls.has(action): return false
		for action in V4_ADDITIONS:
			var defaults: Array = default_bindings()[action]
			if _binding_used_elsewhere(controls,action,defaults[0]):
				defaults[0] = _unused_keyboard_binding(controls,action)
				if defaults[0].is_empty(): return false
			# An old controller action (e.g. interact on X) must still get the edge.
			if _binding_used_elsewhere(controls,action,defaults[1]): defaults.pop_back()
			controls[action] = defaults
	# V1 without survey keeps every old binding and receives its current default.
	if data.version == 1 and controls.size() == ACTIONS.size()-V5_ADDITIONS.size()-1 and not controls.has("survey"):
		controls.survey = default_bindings().survey
		if _binding_used_elsewhere(controls,"survey",controls.survey[1]): controls.survey.pop_back()
		added_v1_survey = true
	var old_format: bool = data.version <= 4
	if old_format and (controls.size() != ACTIONS.size()-V5_ADDITIONS.size() or controls.has("records")): return false
	if data.version <= 5:
		# v0.100 could re-save either old default on an unrelated settings edit.
		# Its controls screen appends a desktop rebind AFTER the gamepad.
		# Migrate each untouched desktop slot independently; v6 is never inferred.
		var legacy_map := _legacy_key(controls,"survey",KEY_M,old_format)
		var legacy_cycle := _legacy_key(controls,"weapon_next",KEY_TAB,old_format)
		# Preserve a custom R; move only stock weapon-cycle Tab, choosing a free
		# explicit fallback key if R already belongs to another action.
		var stock_cycle_tab := _key(KEY_TAB)
		if legacy_cycle:
			var cycle_key := _key(KEY_R)
			if _binding_used_elsewhere(controls,"weapon_next",cycle_key):
				cycle_key = _unused_keyboard_binding(controls,"weapon_next")
			if cycle_key.is_empty(): return false
			_replace_legacy_default(controls,"weapon_next",stock_cycle_tab,cycle_key)
		# J is the normal records key; preserve a custom J and choose an unused
		# fallback only for this newly introduced action when necessary.
		var records_key := _key(KEY_J)
		if old_format: controls.records = [records_key]
		if (old_format or legacy_map or legacy_cycle) and _has_binding(controls,"records",records_key) and _binding_used_elsewhere(controls,"records",records_key):
			var free_key := _unused_keyboard_binding(controls,"records")
			if free_key.is_empty(): return false
			_replace_legacy_default(controls,"records",records_key,free_key)
		var tab_binding := _key(KEY_TAB)
		if added_v1_survey and _binding_used_elsewhere(controls,"survey",tab_binding):
			# Preserve an existing custom Tab action instead of adding a duplicate.
			var map_key := _key(KEY_M)
			if _binding_used_elsewhere(controls,"survey",map_key): map_key = _unused_keyboard_binding(controls,"survey")
			if map_key.is_empty(): return false
			_replace_legacy_default(controls,"survey",tab_binding,map_key)
		elif legacy_map and not _binding_used_elsewhere(controls,"survey",tab_binding):
			_replace_legacy_default(controls,"survey",_key(KEY_M),tab_binding)
	if options.size() != DEFAULTS.size(): return false
	for key in DEFAULTS:
		var value = options.get(key)
		if DEFAULTS[key] is bool:
			if not value is bool: return false
		elif not (value is int or value is float) or not is_finite(float(value)) or value < (0.1 if key == "sensitivity" else 0.0) or value > (4.0 if key == "sensitivity" else 1.0): return false
	if controls.size() != ACTIONS.size(): return false
	for action in ACTIONS:
		if not controls.has(action): return false
	# Commit only after validating the complete primitive document; never deserialize objects.
	values = options.duplicate()
	bindings = controls
	return true

func _replace_legacy_default(controls: Dictionary, action: String, old_binding: Dictionary, new_binding: Dictionary) -> void:
	var events: Variant = controls.get(action,[])
	if not events is Array: return
	var old_index: int = events.find(old_binding)
	if old_index < 0: return
	var migrated: Array = events.duplicate(true)
	migrated[old_index] = new_binding.duplicate(true)
	controls[action] = migrated

func _legacy_key(controls: Dictionary, action: String, code: int, old_format: bool) -> bool:
	var events: Array = controls.get(action,[])
	if old_format: return _key(code) in events
	# A second, controller rebind can put a deliberate M back in slot 0.
	# Require the complete old default, not just the keyboard position.
	return events == [_key(code),default_bindings()[action][1]]

func _has_binding(controls: Dictionary, action: String, binding: Dictionary) -> bool:
	var events: Variant = controls.get(action,[])
	return events is Array and binding in events

func _binding_used_elsewhere(controls: Dictionary, action: String, binding: Dictionary) -> bool:
	for other_action in controls:
		if str(other_action) == action: continue
		var events: Variant = controls[other_action]
		if not events is Array: continue
		for event in events:
			# The live action handler accepts extra modifiers. A new bare J,
			# for example, would also fire when an existing Ctrl+J is pressed.
			if binding.kind == "key" and event.kind == "key" and event.code == binding.code: return true
			if event == binding: return true
	return false

func _unused_keyboard_binding(controls: Dictionary, action: String) -> Dictionary:
	for code in BINDING_FALLBACK_KEYS:
		var candidate := _key(int(code))
		if not _binding_used_elsewhere(controls,action,candidate): return candidate
	return {}

func _integer(value: Variant, low: int, high: int) -> bool:
	return (value is int or value is float) and is_finite(float(value)) and value == floor(value) and value >= low and value <= high

func _valid_binding(binding: Dictionary) -> bool:
	match binding.get("kind"):
		"key":
			if binding.size() != 6 or not _integer(binding.get("code"),1,0xFFFFFF): return false
			for modifier in ["shift","alt","ctrl","meta"]:
				if not binding.get(modifier) is bool: return false
			return true
		"mouse": return binding.size() == 2 and _integer(binding.get("code"),1,MOUSE_BUTTON_XBUTTON2)
		"joy": return binding.size() == 2 and _integer(binding.get("code"),0,JOY_BUTTON_MAX-1)
		"axis": return binding.size() == 3 and _integer(binding.get("code"),0,JOY_AXIS_MAX-1) and _integer(binding.get("sign"),-1,1) and binding.sign != 0
	return false

func save(path: String = SAVE_PATH) -> Error:
	var file = FileAccess.open(path+".tmp",FileAccess.WRITE)
	if file == null: return FileAccess.get_open_error()
	file.store_string(JSON.stringify(to_dict()))
	file.flush()
	var error = file.get_error()
	file.close()
	if error != OK: return error
	return DirAccess.rename_absolute(path+".tmp",path)

static func read_path(path: String) -> String:
	if path == SAVE_PATH and not FileAccess.file_exists(path): return LEGACY_PATH
	return path

func load_file(path: String = SAVE_PATH) -> bool:
	path = read_path(path)
	var file = FileAccess.open(path,FileAccess.READ)
	if file == null or file.get_length() > 1048576: return false
	var parser = JSON.new()
	return parser.parse(file.get_as_text()) == OK and parser.data is Dictionary and from_dict(parser.data)
