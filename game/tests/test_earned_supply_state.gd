extends SceneTree
## Prepared future fixture, UNRUN until independently reviewed and root-granted.
const Supply = preload("res://scripts/earned_supplies.gd")
const Campaign = preload("res://scripts/campaign.gd")
const Layout = preload("res://scripts/level_data.gd")
const Preferences = preload("res://scripts/preferences.gd")
const AmmoPools = preload("res://scripts/ammo_pools.gd")
const EarnedRuntime = preload("res://scripts/earned_supply_runtime.gd")
var failures: int = 0
var checks: int = 0

class ReceiptGame extends RefCounted:
	const Player = preload("res://scripts/player.gd")
	var level: Node3D
	var player: CharacterBody3D
	var state: Dictionary = {"ammo":[0,0,0,0,0,0],"armor":0}

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, name: String) -> bool:
	checks+=1
	if not ok:
		failures+=1
		push_error("Earned supply: "+name)
	return ok

func campaign(index: int) -> Campaign:
	var value = Campaign.new()
	value.new_campaign(1)
	value.level_index=index
	value._label_floor()
	value._reset_earned_supply()
	value.mark_checkpoint("entry",Vector3.ZERO)
	return value

func _run() -> void:
	var count: int = 0
	for index in range(8):
		var layout = Layout.new()
		if not check(layout.load_level(index),"load chapter"): quit(1);return
		var content: Dictionary = Supply.chapter(layout)
		if not check(not content.is_empty(),"exact registry available"): quit(1);return
		count+=content.legacy_pickups.size()
		check(layout.data.pickups.is_empty(),"all old floor supplies including armor removed")
		check(content.stations.size()==4,"four finite reservoirs")
		var baseline = campaign(index)
		var document: Dictionary = baseline.to_dict()
		check(Campaign.new().from_dict(document),"all3 modern envelopes roundtrip")
		for field in ["current","checkpoint","level_start"]:
			var bad: Dictionary = document.duplicate(true)
			var envelope: Dictionary = bad if field=="current" else bad[field]
			envelope.earned_supply["foreign"]=true
			var before: Dictionary = baseline.to_dict()
			check(not baseline.from_dict(bad),"reject malformed "+field)
			check(baseline.to_dict()==before,"atomic no live mutation "+field)
		var grant: Dictionary = {}
		for row in content.grants:
			if row.kind=="ammo" and int(row.weapon)==1:
				grant=row;break
		if not check(not grant.is_empty(),"authored ordinary Rivet carrier"): quit(1);return
		# Legacy absence is sole migration branch: dead/uncollected becomes finite.
		var old: Dictionary = document.duplicate(true)
		for envelope in [old,old.checkpoint,old.level_start]: envelope.erase("earned_supply")
		old.removed.append(grant.carrier)
		var recovered = Campaign.new()
		if check(recovered.from_dict(old),"legacy dead carrier materializes once"):
			var modern: Dictionary = recovered.to_dict()
			check(Campaign.new().from_dict(modern),"resave idempotent")
			check(Supply.migrate(modern,layout,1)==modern.earned_supply,"no second materialization")
			var same: Dictionary = Supply.defeated(recovered._resources(),layout,1,grant.carrier,layout.world_position(grant.recovery_cell))
			check(same==recovered.earned_supply,"repeated death finite")
			var pending: Dictionary = {}
			for row in recovered.earned_supply.loot_drops:
				if row.grant_id==grant.id: pending=row
			if check(not pending.is_empty(),"sole pending reward retained"):
				var snapshot: Dictionary = recovered._resources()
				var capacity: int=AmmoPools.capacity_for(1)
				snapshot.ammo[1]=capacity-2
				# Existing baseline grants are >=10. Preserve exact partial remainder.
				var first: Dictionary = Supply.collect(snapshot,layout,1,grant.id)
				if check(not first.is_empty(),"partial transfer accepted"):
					check(first.ammo[1]==capacity,"capacity no overflow")
					var left: int = 0
					for row in first.earned_supply.loot_drops:
						if row.grant_id==grant.id: left=int(row.remaining)
					check(left==int(pending.remaining)-2,"exact remainder")
					var first_receipt: Dictionary=Supply.collection_receipt(snapshot,first,layout,grant.id)
					check(first_receipt.get("kind","")=="ammo" and int(first_receipt.get("amount",0))==2
						and first_receipt.get("label","")=="RIVETS" and int(first_receipt.get("remaining",-1))==left
						and bool(first_receipt.get("full",false)),"partial receipt reports exact RIVETS, remainder and full reserve")
					check(Supply.collect(first,layout,1,grant.id).is_empty(),"full cap leaves remainder")
					var spent: Dictionary=first.duplicate(true)
					spent.ammo[1]-=3
					var second: Dictionary = Supply.collect(spent,layout,1,grant.id)
					check(not second.is_empty() and second.ammo[1]==capacity,"spend then transfer3")
					var second_receipt: Dictionary=Supply.collection_receipt(spent,second,layout,grant.id)
					check(int(second_receipt.get("amount",0))==3 and int(second_receipt.get("remaining",-1))==left-3,
						"second partial receipt reports only the current remainder")
					var exact: Dictionary=snapshot.duplicate(true)
					exact.ammo[1]=capacity-int(pending.remaining)
					var complete: Dictionary=Supply.collect(exact,layout,1,grant.id)
					var full_receipt: Dictionary=Supply.collection_receipt(exact,complete,layout,grant.id)
					check(not complete.is_empty() and int(full_receipt.get("amount",0))==int(pending.remaining)
						and int(full_receipt.get("remaining",-1))==0 and bool(full_receipt.get("full",false)),
						"complete receipt reports full exact transfer")
					receipt_accumulator_cases(second,first_receipt,second_receipt,left-3)
		# Collected exact alias may preclaim a still-living new carrier, but
		# arbitrary removals and absent alias links never get this exception.
		var legacy: Dictionary = document.duplicate(true)
		for envelope in [legacy,legacy.checkpoint,legacy.level_start]: envelope.erase("earned_supply")
		legacy.removed.append(grant.legacy_alias)
		var linked = Campaign.new()
		check(linked.from_dict(legacy),"legacy living-carrier exact preclaim")
		check(grant.id in linked.earned_supply.loot_claimed,"exact linked entitlement claimed")
		var unknown: Dictionary = document.duplicate(true)
		unknown.removed.append("loot:forged")
		check(not Campaign.new().from_dict(unknown),"no prefix removal bypass")
		# Exact health tombstone consumes its historical entitlement, no refill.
		var station: Dictionary = content.stations[0]
		var alias: String = station.aliases[0]
		var old_units: int = 0
		for row in content.legacy_pickups:
			if row.id==alias: old_units=int(row.amount)
		var health_old: Dictionary = document.duplicate(true)
		for envelope in [health_old,health_old.checkpoint,health_old.level_start]: envelope.erase("earned_supply")
		health_old.removed.append(alias);health_old.health=95
		var healing = Campaign.new()
		check(healing.from_dict(health_old),"health alias migration")
		check(healing.health==95 and healing.earned_supply.healing_remaining[station.id]==int(station.capacity)-old_units,"no retrospective health/stock refill")
		var fresh: Dictionary = baseline._resources()
		fresh.health=95
		var healed: Dictionary = Supply.heal(fresh,layout,1,station.id)
		check(not healed.is_empty() and healed.health==100,"heal only missing5")
		check(healed.earned_supply.healing_remaining[station.id]==int(station.capacity)-5,"finite station decrement")
		check(Supply.heal(healed,layout,1,station.id).is_empty(),"full health consumes0")
		# Tombstones cannot be combined with restored full reservoir stock.
		var forged: Dictionary = healing.to_dict()
		forged.earned_supply.healing_remaining[station.id]=int(station.capacity)
		check(not Campaign.new().from_dict(forged),"legacy station refill contradiction rejected")
	unlock_receipt_case()
	check(count==145,"exact chapter-scoped145 legacy records")
	preferences_cases()
	failure_path_case()
	print("EARNED_SUPPLY_STATE checks=",checks," failures=",failures," native_physics_and_economy_not_claimed=true")
	quit(0 if failures==0 else 1)

func receipt_accumulator_cases(second: Dictionary, first_receipt: Dictionary, second_receipt: Dictionary, current_left: int) -> void:
	var game = ReceiptGame.new()
	game.level=Node3D.new();game.player=CharacterBody3D.new()
	game.state.ammo=second.ammo.duplicate()
	var runtime=EarnedRuntime.new()
	runtime._pickup_receipt_scene=game.level
	runtime._pickup_receipt_player=game.player
	runtime._record_collection_receipt(game,first_receipt)
	runtime._record_collection_receipt(game,second_receipt)
	var text: String=runtime.pickup_receipt(game)
	check(text.begins_with("RIVETS +5 / DROP "+str(current_left)+" LEFT"),"cumulative receipt updates the same partial grant remainder")
	check(text.split("\n",false).size()<=2 and text.length()<=50,"receipt line budget is two compact lines")
	game.state.ammo[1]=AmmoPools.capacity_for(1)-5
	check(not runtime.pickup_receipt(game).contains("RESERVE FULL"),"reserve-full indication follows current ammo after firing")
	# A new transaction after the old window expires starts a fresh receipt even
	# when the HUD did not poll the expired one.
	runtime._pickup_receipt_expires_msec=Time.get_ticks_msec()-1
	runtime._record_collection_receipt(game,{"kind":"ammo","grant_id":"new-grant","carrier":"new-carrier",
		"weapon":1,"pool":1,"label":"RIVETS","amount":3,"remaining":0})
	check(runtime.pickup_receipt(game)=="RIVETS +3","expired receipt is not accumulated when HUD did not poll")
	runtime._record_pickup_receipt(game,"armor",{"kind":"armor","source":"armor-grant","amount":2,"remaining":1})
	runtime._record_pickup_receipt(game,"health:station",{"kind":"health","amount":1,"station":"ENTRY RESERVOIR","remaining":4})
	var bounded: PackedStringArray=runtime.pickup_receipt(game).split("\n",false)
	check(bounded.size()==2 and bounded[0].begins_with("ARMOR +2") and bounded[1].begins_with("HEALTH +1"),
		"receipt retains only the two most recent transaction lines")
	var old_level=game.level
	var next_level=Node3D.new()
	game.level=next_level
	check(runtime.pickup_receipt(game).is_empty(),"receipt clears when scene identity changes")
	old_level.free();next_level.free();game.player.free()

func unlock_receipt_case() -> void:
	var layout=Layout.new()
	if not check(layout.load_level(2),"unlock receipt chapter loads"): return
	var content: Dictionary=Supply.chapter(layout)
	var grant: Dictionary={}
	for row in content.grants:
		if row.kind=="unlock": grant=row;break
	if not check(not grant.is_empty(),"authored chapter weapon unlock exists"): return
	var state: Dictionary=campaign(2)._resources()
	state.removed.append(grant.carrier)
	state.earned_supply=Supply.defeated(state,layout,1,grant.carrier,layout.world_position(grant.recovery_cell))
	var before: Dictionary=state.duplicate(true)
	var after: Dictionary=Supply.collect(before,layout,1,grant.id)
	unlock_save_case(after,grant)
	var receipt: Dictionary=Supply.collection_receipt(before,after,layout,grant.id)
	check(receipt.get("kind","")=="unlock" and int(receipt.get("weapon",-1))==int(grant.weapon)
		and bool(receipt.get("unlocked",false)),"collection receipt identifies the exact newly unlocked weapon")
	var game=ReceiptGame.new()
	game.level=Node3D.new();game.player=CharacterBody3D.new()
	var runtime=EarnedRuntime.new()
	runtime._pickup_receipt_scene=game.level;runtime._pickup_receipt_player=game.player
	runtime._record_collection_receipt(game,receipt)
	check(runtime.pickup_receipt(game)=="UNLOCKED: SCATTERGUN","unlock receipt displays the exact weapon name")
	game.level.free();game.player.free()
	bundled_unlock_receipt_case()

func unlock_save_case(after: Dictionary, grant: Dictionary) -> void:
	# Exercise actual JSON numbers in each envelope independently. The player
	# may switch back to the pistol before saving; ownership must still hold.
	for field in ["current","checkpoint","level_start"]:
		var doc: Dictionary = campaign(2).to_dict()
		var envelope: Dictionary = doc if field=="current" else doc[field]
		envelope.merge(after.duplicate(true),true)
		envelope.weapon=1
		var restored = Campaign.new()
		if not check(restored.from_dict(doc),"pre-serialization unlock "+field): continue
		var decoded: Dictionary = JSON.parse_string(JSON.stringify(doc,"",true,true))
		var previous := var_to_bytes(decoded)
		if not check(restored.from_dict(decoded),"JSON unlock membership "+field): continue
		check(previous==var_to_bytes(decoded),"loader leaves caller unmodified "+field)
		var saved: Dictionary = restored.to_dict()
		var target: Dictionary = saved if field=="current" else saved[field]
		check(int(grant.weapon) in target.owned_weapons and grant.id in target.earned_supply.loot_claimed,"unlock retained "+field)
		for invalid in [[0,1],[0,1,2.5],[0,1,"2"],[0,1,2,2.0]]:
			var copy: Dictionary = decoded.duplicate(true)
			var changed: Dictionary = copy if field=="current" else copy[field]
			changed.owned_weapons=invalid
			check(not restored.from_dict(copy) and restored.to_dict()==saved,"invalid claim rejected atomically "+field)

func bundled_unlock_receipt_case() -> void:
	var layout=Layout.new()
	if not check(layout.load_level(5),"Ossuary bundle chapter loads"): return
	var content: Dictionary=Supply.chapter(layout)
	var carrier: String="ossuary_enemy_07"
	var state: Dictionary=campaign(5)._resources()
	state.removed.append(carrier)
	state.earned_supply=Supply.defeated(state,layout,1,carrier,layout.world_position([3.5,12.5]))
	var game=ReceiptGame.new()
	game.level=Node3D.new();game.player=CharacterBody3D.new()
	var runtime=EarnedRuntime.new()
	runtime._pickup_receipt_scene=game.level;runtime._pickup_receipt_player=game.player
	var unlocks: int=0
	for grant in content.grants:
		if str(grant.carrier)!=carrier: continue
		var before: Dictionary=state.duplicate(true)
		var after: Dictionary=Supply.collect(before,layout,1,str(grant.id))
		if after.is_empty(): continue
		var receipt: Dictionary=Supply.collection_receipt(before,after,layout,str(grant.id))
		state=after
		game.state.ammo=state.ammo.duplicate()
		if receipt.get("kind","")=="unlock" and bool(receipt.get("unlocked",false)): unlocks+=1
		runtime._record_collection_receipt(game,receipt)
	var text: String=runtime.pickup_receipt(game)
	var lines: PackedStringArray=text.split("\n",false)
	check(unlocks==2,"Ossuary fixture contains both new weapon unlocks")
	check(lines.size()==2 and lines[0].contains("UNLOCKED: MARROW LAUNCHER")
		and lines[0].contains("MARROW") and lines[1].contains("UNLOCKED: SCATTERGUN")
		and lines[1].contains("SHELLS"),"two compact bundle lines retain both unlock names and matching ammo pools")
	check(Array(lines).all(func(line): return line.length()<=50),"bundled unlock lines remain within the HUD limit")
	game.level.free();game.player.free()

func preferences_cases() -> void:
	var current = Preferences.new()
	var modern: Dictionary = current.to_dict()
	check(modern.version==6 and modern.bindings.has("use_asset") and modern.bindings.has("records"),"v5 additions available")
	for version in [1,2,3]:
		var old: Dictionary = modern.duplicate(true)
		old.version=version
		# Preserve the source's staged v4/v5 migrations: old envelopes have neither set.
		for action in Preferences.V4_ADDITIONS+Preferences.V5_ADDITIONS: old.bindings.erase(action)
		if version==1:
			old.bindings.erase("survey")
			old.values.erase("reduced_damage_flashes")
		if version<=2: old.values.erase("sound_test_reduced_motion")
		old.bindings.interact[0].code=KEY_F
		var migrated = Preferences.new()
		check(migrated.from_dict(old),"legacy bindings migration v"+str(version))
		check(migrated.bindings.interact==old.bindings.interact,"custom interaction binding preserved")
		for action in Preferences.V4_ADDITIONS+Preferences.V5_ADDITIONS:
			var injected: Dictionary = old.duplicate(true)
			injected.bindings[action]=modern.bindings[action]
			check(not Preferences.new().from_dict(injected),"reject old envelope modern action injection")
	# Existing v1 also accepted the already-added survey action. Keep it.
	var v1_survey: Dictionary = modern.duplicate(true)
	v1_survey.version=1
	for action in Preferences.V4_ADDITIONS+Preferences.V5_ADDITIONS: v1_survey.bindings.erase(action)
	v1_survey.values.erase("reduced_damage_flashes")
	v1_survey.values.erase("sound_test_reduced_motion")
	check(Preferences.new().from_dict(v1_survey),"legitimate v1 with survey preserved")

class RecoveryMain:
	extends "res://scripts/main.gd"
	var captured_choices: Array = []
	func _ready() -> void: pass # No menus/audio/mouse capture on construction.
	func _show_menu(_heading: String, choices: Array) -> void:
		captured_choices=choices.map(func(row): return row[0])

class RecoveryLevel:
	extends Node3D
	var layout = preload("res://scripts/level_data.gd").new()
	var loaded: bool = false
	func _init() -> void: loaded=layout.load_level(0)

class FailedCarrier:
	extends CharacterBody3D
	var hp: int = 0
	var id: String = "intake_enemy_00"
	var owner_game
	func _current_map() -> bool:
		return get_parent()==owner_game.level

func failure_path_case() -> void:
	var paused_before: bool = paused
	var game = RecoveryMain.new()
	root.add_child(game)
	game.state.new_campaign(1)
	game.state.earned_supply={} # Causal invalid pre-commit invariant, no reward.
	game.level=RecoveryLevel.new()
	check(game.level.loaded,"failure fixture has actual loaded layout")
	game.add_child(game.level)
	var actor = FailedCarrier.new()
	actor.owner_game=game
	actor.collision_layer=4;actor.collision_mask=1
	actor.set_physics_process(true)
	game.level.add_child(actor)
	game.enemies=[actor]
	game.playing=true
	var before: Dictionary = game.state.to_dict()
	check(not game.earned_runtime.commit_defeat(game,actor),"failed lethal preparation refuses commit")
	check(game.earned_recovery_only and not game.playing and paused,"failure enters non-resumable recovery")
	check(actor.collision_layer==0 and actor.collision_mask==0 and not actor.is_physics_processing(),"half-death scene collider/physics inert")
	check(not "Resume" in game.captured_choices and "Restore checkpoint" in game.captured_choices and "Restart level" in game.captured_choices,"explicit healthy recovery choices, no Resume")
	game.resume_game()
	check(not game.playing and paused,"Escape/direct resume cannot revive poisoned scene")
	game.pause_game()
	check(not "Resume" in game.captured_choices,"ordinary pause cannot restore Resume")
	check(game._save()==ERR_INVALID_DATA,"poisoned scene never writes current save")
	game.save_and_title()
	check(not "Resume" in game.captured_choices,"save fallback has no resumable branch")
	check(not game.quit_game(),"window close requires explicit no-save/recovery choice")
	check(game.state.to_dict()==before,"no partial removed/grant/seal/state publication")
	game.free()
	paused=paused_before
