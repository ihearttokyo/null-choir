extends SceneTree
## Campaign state/schema contract for the Intake-only finite machines.
## Uses unique isolated user:// files; never loads or overwrites the player's save.
const Campaign = preload("res://scripts/campaign.gd")
const Machinery = preload("res://scripts/intake_machinery.gd")
var failures: int = 0

func _initialize() -> void:
	call_deferred("run")

func check(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		push_error(message)

func _machine_rows(document: Dictionary) -> Array:
	return [document,document.get("checkpoint",{}),document.get("level_start",{})]

func _set_all_machine_rows(document: Dictionary, value: Dictionary) -> void:
	for row in _machine_rows(document):
		row["intake_machinery"] = value.duplicate(true)

func _erase_all_machine_rows(document: Dictionary) -> void:
	for row in _machine_rows(document):
		row.erase("intake_machinery")

func _write_bytes(path: String, bytes: PackedByteArray) -> bool:
	var file := FileAccess.open(path,FileAccess.WRITE)
	if file == null:
		return false
	file.store_buffer(bytes)
	file.flush()
	var ok: bool = file.get_error() == OK
	file.close()
	return ok

func _read_bytes(path: String) -> PackedByteArray:
	var file := FileAccess.open(path,FileAccess.READ)
	if file == null:
		return PackedByteArray()
	var value := file.get_buffer(file.get_length())
	file.close()
	return value

func _cleanup(path: String) -> void:
	var global: String = ProjectSettings.globalize_path(path)
	var backup: String = global+".pre-intake-v3"
	for file_name in DirAccess.get_files_at(backup):
		DirAccess.remove_absolute(backup.path_join(file_name))
	if DirAccess.dir_exists_absolute(backup):
		DirAccess.remove_absolute(backup)
	if FileAccess.file_exists(global):
		DirAccess.remove_absolute(global)
	if FileAccess.file_exists(global+".tmp"):
		DirAccess.remove_absolute(global+".tmp")

func run() -> void:
	var fresh_state = Campaign.new()
	fresh_state.new_campaign(1)
	var fresh: Dictionary = fresh_state.to_dict()
	check(fresh.get("version") == 3, "New Campaign writes the current machine-aware schema")
	for index in _machine_rows(fresh).size():
		var row: Dictionary = _machine_rows(fresh)[index]
		check(Machinery.valid(row.get("intake_machinery")), "Current/checkpoint/level-start each have valid machine state: "+str(index))
	check(fresh.intake_machinery == fresh.checkpoint.intake_machinery and fresh.intake_machinery == fresh.level_start.intake_machinery,"Fresh Intake state is copied into all three envelopes")

	var serialized: String = JSON.stringify(fresh)
	var parsed: Variant = JSON.parse_string(serialized)
	var json_roundtrip := Campaign.new()
	var roundtrip_loaded: bool = parsed is Dictionary and json_roundtrip.from_dict(parsed)
	var roundtrip_image: Dictionary = json_roundtrip.to_dict() if roundtrip_loaded else {}
	var json_machines: Array = _machine_rows(roundtrip_image) if roundtrip_loaded else []
	check(roundtrip_loaded and roundtrip_image.get("version") == 3 and json_machines.all(func(row): return row.get("intake_machinery") == Machinery.fresh()),"Current Campaign survives native JSON stringify/parse with canonical machine versions in every envelope")

	# RED-before-integration legacy fixtures: true v1/v2 images have no machine field
	# in any of their three resource envelopes.
	var v1: Dictionary = fresh.duplicate(true)
	_erase_all_machine_rows(v1)
	for row in _machine_rows(v1): row.erase("floor_revision")
	v1.erase("floor_revision")
	v1.version = 1
	var v1_before: Dictionary = v1.duplicate(true)
	var migrated_v1 := Campaign.new()
	check(migrated_v1.from_dict(v1),"Recognized version1 legacy image migrates")
	check(v1 == v1_before,"Version1 migration does not mutate caller-owned save")
	for index in _machine_rows(migrated_v1.to_dict()).size():
		check(Machinery.valid(_machine_rows(migrated_v1.to_dict())[index].get("intake_machinery")),"Version1 migration independently initializes envelope: "+str(index))
	check(migrated_v1.to_dict().checkpoint.intake_machinery == Machinery.fresh() and migrated_v1.to_dict().level_start.intake_machinery == Machinery.fresh(),"Legacy checkpoint/start do not inherit current machine mode")

	var v2: Dictionary = fresh.duplicate(true)
	_erase_all_machine_rows(v2)
	v2.version = 2
	var migrated_v2 := Campaign.new()
	check(migrated_v2.from_dict(v2),"Recognized version2 terrain image migrates without losing floor revision")
	check(migrated_v2.floor_revision == fresh.floor_revision and migrated_v2.to_dict().checkpoint.floor_revision == fresh.checkpoint.floor_revision,"Version2 floor-revision semantics survive machine migration")
	for row in _machine_rows(migrated_v2.to_dict()):
		check(row.intake_machinery == Machinery.fresh(),"Version2 migration independently initializes every envelope")

	var invalid: Array[Dictionary] = []
	var candidate: Dictionary = fresh.duplicate(true)
	candidate.level_start.erase("intake_machinery"); invalid.append(candidate)
	candidate = v1.duplicate(true); candidate.checkpoint.intake_machinery = Machinery.fresh(); invalid.append(candidate)
	candidate = v2.duplicate(true); candidate.intake_machinery = Machinery.fresh(); invalid.append(candidate)
	candidate = fresh.duplicate(true); candidate.checkpoint.intake_machinery.machines.skin_bell.operated = 1; invalid.append(candidate)
	candidate = fresh.duplicate(true); candidate.level_start.intake_machinery.machines.siphon_heart.mode = "foreign"; invalid.append(candidate)
	candidate = fresh.duplicate(true); candidate.version = 4; invalid.append(candidate)
	var live_before: Dictionary = json_roundtrip.to_dict()
	for index in invalid.size():
		check(not json_roundtrip.from_dict(invalid[index]) and json_roundtrip.to_dict() == live_before,"Malformed, mixed or unknown schema rejects atomically: "+str(index))

	# Current, checkpoint and level-start state are intentionally independent.
	var staged: Dictionary = fresh.duplicate(true)
	var neutral: Dictionary = Machinery.fresh()
	staged.intake_machinery = Machinery.set_mode(neutral,"skin_bell","damped")
	staged.checkpoint.intake_machinery = neutral.duplicate(true)
	staged.level_start.intake_machinery = neutral.duplicate(true)
	var recovery := Campaign.new()
	check(recovery.from_dict(staged),"Current operation and neutral saved recovery images validate together")
	check(recovery.get("intake_machinery").machines.skin_bell.mode == "damped","Continue restores current finite setting")
	recovery.restore_checkpoint()
	check(recovery.get("intake_machinery").machines.skin_bell == neutral.machines.skin_bell,"Checkpoint restores its own neutral machine state")
	recovery.restore_level_start()
	check(recovery.get("intake_machinery").machines.skin_bell == neutral.machines.skin_bell,"Restart restores its own neutral machine state")

	var completed := Campaign.new()
	completed.new_campaign(0)
	completed.set_intake_machinery(Machinery.set_mode(Machinery.fresh(),"skin_bell","damped"))
	completed.complete_level()
	check(completed.intake_machinery == Machinery.fresh() and completed.checkpoint.intake_machinery == Machinery.fresh() and completed.level_start.intake_machinery == Machinery.fresh(),"Leaving Intake resets all finite machinery envelopes to neutral")
	for _step in 7: completed.complete_level()
	var completed_document: Dictionary = completed.to_dict()
	check(completed_document.version == 3 and completed_document.level_index == 8,"Completed machine-aware campaign remains current schema")
	for row in _machine_rows(completed_document): check(not row.has("floor_revision"),"Completed level v3 omits retired terrain revision")
	var completed_roundtrip := Campaign.new()
	check(completed_roundtrip.from_dict(completed_document),"Completed v3 campaign allows consistent absent floor tags")
	var non_intake := Campaign.new()
	non_intake.new_campaign(0)
	non_intake.complete_level()
	var foreign_state: Dictionary = non_intake.to_dict()
	_set_all_machine_rows(foreign_state,Machinery.set_mode(Machinery.fresh(),"siphon_heart","shunted"))
	var neutral_guard := Campaign.new()
	neutral_guard.new_campaign(0)
	neutral_guard.complete_level()
	var before_foreign: Dictionary = neutral_guard.to_dict()
	check(not neutral_guard.from_dict(foreign_state) and neutral_guard.to_dict() == before_foreign,"Foreign-chapter machine state is rejected atomically in all envelopes")
	check(not non_intake.set_intake_machinery(Machinery.set_mode(Machinery.fresh(),"siphon_heart","shunted")) and non_intake.to_dict().intake_machinery == Machinery.fresh(),"Setter cannot persist non-neutral state outside Intake")
	_erase_all_machine_rows(completed_document)
	completed_document.version = 1
	var migrated_completed := Campaign.new()
	check(migrated_completed.from_dict(completed_document) and migrated_completed.level_index == 8,"Recognized completed v1 campaign migrates without inventing floor revision")

	var path: String = "user://intake_machinery_campaign_"+str(OS.get_process_id())+"_"+str(Time.get_ticks_usec())+".json"
	var backup_directory: String = ProjectSettings.globalize_path(path)+".pre-intake-v3"
	var legacy_bytes: PackedByteArray = (" { \"version\":1, \"retained\":\"exact bytes\" } ".to_utf8_buffer())
	# Use a known-valid v1 document but preserve noncanonical whitespace as exact raw evidence.
	var disk_legacy: Dictionary = v1_before.duplicate(true)
	disk_legacy.erase("floor_revision")
	legacy_bytes = ("  "+JSON.stringify(disk_legacy)+"\n").to_utf8_buffer()
	check(_write_bytes(path,legacy_bytes),"Write only the unique isolated legacy fixture")
	var writer := Campaign.new()
	writer.new_campaign(1)
	var write_error: Error = writer.save_progress(path)
	check(write_error == OK,"Saving over recognized legacy schema succeeds after preserve step")
	check(_read_bytes(backup_directory.path_join("original.bytes")) == legacy_bytes,"Exact legacy bytes survive in deterministic exclusive backup sibling")
	var saved_parser := JSON.new()
	var saved_text: String = _read_bytes(path).get_string_from_utf8()
	check(saved_parser.parse(saved_text) == OK and saved_parser.data.version == 3,"Durable replacement is current schema")
	_cleanup(path)

	# Existing mismatching recovery is preserved, and the old save is not overwritten.
	var mismatch_path: String = "user://intake_machinery_mismatch_"+str(OS.get_process_id())+"_"+str(Time.get_ticks_usec())+".json"
	var mismatch_bytes: PackedByteArray = ("mismatch").to_utf8_buffer()
	check(_write_bytes(mismatch_path,legacy_bytes),"Write second isolated legacy fixture")
	var mismatch_directory: String = ProjectSettings.globalize_path(mismatch_path)+".pre-intake-v3"
	check(DirAccess.make_dir_absolute(mismatch_directory) == OK,"Create isolated preexisting backup directory")
	check(_write_bytes(mismatch_path+".pre-intake-v3/original.bytes",mismatch_bytes),"Write mismatch sentinel only in isolated backup")
	var before_failed_save: PackedByteArray = _read_bytes(mismatch_path)
	var mismatch_error: Error = writer.save_progress(mismatch_path)
	check(mismatch_error != OK and _read_bytes(mismatch_path) == before_failed_save,"Existing mismatching backup blocks overwrite without changing source save")
	_cleanup(mismatch_path)

	print("Campaign Intake machine contract failures=",failures,"; isolated save path; native codec only, no Level/Main interaction or traversal claim")
	quit(0 if failures == 0 else 1)
