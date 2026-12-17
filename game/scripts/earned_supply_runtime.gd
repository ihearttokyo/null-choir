extends RefCounted
## Main-thread runtime adapter. Authority is Campaign primitive state, not markers.
const Supply = preload("res://scripts/earned_supplies.gd")
const AmmoPools = preload("res://scripts/ammo_pools.gd")
const PICKUP_RECEIPT_MSEC: int = 2800
var _scene: Node3D
var _observer: CharacterBody3D
var _last: Vector3
var _markers: Dictionary = {}
var _drop_practicals: Dictionary = {} # Exact ephemeral marker-instance to light ownership.
var _equipment: Dictionary = {} # Ephemeral only; Level owns fixed machines/colliders.
var _raw: InputEvent
var _eligible: bool = false
var _down: bool = false
var _release_required: bool = true
var _intent: Dictionary = {}
var _display: Dictionary = {}
var _pickup_receipts: Dictionary = {}
var _pickup_receipt_order: Array[String] = []
var _pickup_receipt_scene: Node3D
var _pickup_receipt_player: CharacterBody3D
var _pickup_receipt_expires_msec: int = 0

func _clear_pickup_receipt() -> void:
	_pickup_receipts.clear()
	_pickup_receipt_order.clear()
	_pickup_receipt_expires_msec=0

func _ensure_pickup_window(game) -> int:
	if game.level!=_pickup_receipt_scene or game.player!=_pickup_receipt_player:
		_clear_pickup_receipt()
		_pickup_receipt_scene=game.level
		_pickup_receipt_player=game.player
	var now: int=Time.get_ticks_msec()
	if not _pickup_receipts.is_empty() and now>=_pickup_receipt_expires_msec:
		_clear_pickup_receipt()
	return now

func _short_receipt_line(line: String) -> String:
	return line.substr(0,47)+"..." if line.length()>50 else line

func _pending_sources(entry: Dictionary, field: String) -> int:
	var count: int=0
	var sources: Variant=entry.get(field,{})
	if not sources is Dictionary: return 0
	for source in sources:
		var row: Variant=sources[source]
		var remaining: int=int(row.get("remaining",0)) if row is Dictionary else int(row)
		if remaining>0: count+=1
	return count

func _ordinary_receipt_line(game, entry: Dictionary) -> String:
	var line: String=""
	match entry.get("kind",""):
		"ammo":
			line="%s +%d" % [entry.label,int(entry.amount)]
			var ammo_pending_count: int=_pending_sources(entry,"source_transactions")
			if int(entry.remaining)>0:
				line+=" / %s %d LEFT" % ["DROP" if ammo_pending_count==1 else "DROPS",int(entry.remaining)]
			var pool: int=int(entry.pool)
			if pool>=0 and pool<AmmoPools.CAPACITIES.size() and int(game.state.ammo[pool])>=int(AmmoPools.CAPACITIES[pool]):
				line+=" / RESERVE FULL"
		"armor":
			line="ARMOR +%d" % int(entry.amount)
			var armor_pending_count: int=_pending_sources(entry,"remaining_by_source")
			if int(entry.remaining)>0:
				line+=" / %s %d LEFT" % ["DROP" if armor_pending_count==1 else "DROPS",int(entry.remaining)]
			if int(game.state.armor)>=200: line+=" / ARMOR FULL"
		"health":
			line="HEALTH +%d / %s %d LEFT" % [int(entry.amount),entry.station,int(entry.remaining)]
			if int(entry.remaining)==0: line+=" / DEPLETED"
		"unlock":
			line=("UNLOCKED: " if bool(entry.unlocked) else "ALREADY OWNED: ")+str(entry.name)
	return _short_receipt_line(line)

func _bundle_receipt_lines(game, entry: Dictionary, include_detail: bool) -> PackedStringArray:
	var lines: PackedStringArray=[]
	var primary: String="UNLOCKED: "+str(entry.name)
	if int(entry.amount)>0: primary+=" / +%d %s" % [int(entry.amount),str(entry.label)]
	var pool: int=int(entry.pool)
	var reserve_full: bool=pool>=0 and pool<AmmoPools.CAPACITIES.size() and int(game.state.ammo[pool])>=int(AmmoPools.CAPACITIES[pool])
	var remaining: int=int(entry.remaining)
	var detail: String=""
	if remaining>0:
		var pending_count: int=_pending_sources(entry,"source_transactions")
		detail="%s %d LEFT" % ["DROP" if pending_count==1 else "DROPS",remaining]
		if reserve_full: detail+=" / RESERVE FULL"
	elif reserve_full:
		detail="RESERVE FULL"
	if include_detail:
		lines.append(_short_receipt_line(primary))
		if not detail.is_empty(): lines.append(_short_receipt_line(detail))
	else:
		var suffix: String=""
		if remaining>0: suffix=" / DROP %d LEFT" % remaining
		elif reserve_full: suffix=" / FULL"
		if reserve_full and remaining>0: suffix+=" / FULL"
		if primary.length()+suffix.length()<=50: primary+=suffix
		lines.append(_short_receipt_line(primary))
	return lines

func pickup_receipt(game) -> String:
	_ensure_pickup_window(game)
	if _pickup_receipts.is_empty(): return ""
	var lines: PackedStringArray=[]
	# A fresh weapon + its carrier's shared-ammo transfer is the high-value
	# transaction. Keep it intact instead of letting nearby drops displace it.
	var bundle_keys: Array[String]=[]
	for index in range(_pickup_receipt_order.size()-1,-1,-1):
		var candidate_key: String=_pickup_receipt_order[index]
		if _pickup_receipts.get(candidate_key,{}).get("kind","")=="bundle": bundle_keys.append(candidate_key)
	if not bundle_keys.is_empty():
		if bundle_keys.size()>=2:
			for bundle_key in bundle_keys.slice(0,2):
				lines.append_array(_bundle_receipt_lines(game,_pickup_receipts[bundle_key],false))
			return "\n".join(lines.slice(0,2))
		var bundle_key: String=bundle_keys[0]
		lines=_bundle_receipt_lines(game,_pickup_receipts[bundle_key],true)
		if lines.size()<2:
			for index in range(_pickup_receipt_order.size()-1,-1,-1):
				var other_key: String=_pickup_receipt_order[index]
				var other: Dictionary=_pickup_receipts.get(other_key,{})
				if other.get("kind","")=="bundle": continue
				var other_line: String=_ordinary_receipt_line(game,other)
				if not other_line.is_empty(): lines.append(other_line);break
		return "\n".join(lines.slice(0,2))
	for key in _pickup_receipt_order:
		if not _pickup_receipts.has(key): continue
		var line: String=_ordinary_receipt_line(game,_pickup_receipts[key])
		if not line.is_empty(): lines.append(line)
	return "\n".join(lines.slice(0,2))

func _record_pickup_receipt(game, key: String, entry: Dictionary) -> void:
	_ensure_pickup_window(game)
	if not _pickup_receipts.has(key):
		var fresh: Dictionary=entry.duplicate(true)
		if fresh.get("kind","")=="armor":
			fresh["remaining_by_source"]={str(fresh.get("source","")):int(fresh.get("remaining",0))}
		_pickup_receipts[key]=fresh
	else:
		var combined: Dictionary = _pickup_receipts[key]
		combined.amount=int(combined.get("amount",0))+int(entry.get("amount",0))
		if entry.get("kind","")=="health":
			combined.remaining=int(entry.get("remaining",0))
		elif entry.get("kind","")=="armor":
			var by_source: Dictionary=combined.get("remaining_by_source",{}).duplicate(true)
			by_source[str(entry.get("source",""))]=int(entry.get("remaining",0))
			combined.remaining_by_source=by_source
			var pending: int=0
			for source in by_source: pending+=int(by_source[source])
			combined.remaining=pending
		_pickup_receipts[key]=combined
	_touch_pickup_receipt(game,key,_pickup_receipts[key])

func _touch_pickup_receipt(game, key: String, entry: Dictionary) -> void:
	var now: int=_ensure_pickup_window(game)
	_pickup_receipts[key]=entry
	_pickup_receipt_order.erase(key)
	_pickup_receipt_order.append(key)
	while _pickup_receipt_order.size()>2:
		var retired_index: int=0
		for index in _pickup_receipt_order.size():
			var candidate: String=_pickup_receipt_order[index]
			if _pickup_receipts.get(candidate,{}).get("kind","")!="bundle": retired_index=index;break
		var retired: String=_pickup_receipt_order[retired_index]
		_pickup_receipt_order.remove_at(retired_index)
		_pickup_receipts.erase(retired)
	_pickup_receipt_expires_msec=now+PICKUP_RECEIPT_MSEC

func _recount_ammo_sources(entry: Dictionary) -> void:
	var sources: Dictionary=entry.get("source_transactions",{})
	var total: int=0
	var remaining: int=0
	for source in sources:
		var row: Dictionary=sources[source]
		total+=int(row.get("amount",0))
		remaining+=int(row.get("remaining",0))
	entry.amount=total
	entry.remaining=remaining
	entry.source_transactions=sources

func _merge_ammo_source(entry: Dictionary, receipt: Dictionary) -> void:
	var sources: Dictionary=entry.get("source_transactions",{}).duplicate(true)
	var source: String=str(receipt.get("grant_id",""))
	var row: Dictionary=sources.get(source,{"amount":0,"remaining":0,"carrier":str(receipt.get("carrier",""))})
	row.amount=int(row.get("amount",0))+int(receipt.get("amount",0))
	row.remaining=int(receipt.get("remaining",0))
	row.carrier=str(receipt.get("carrier",""))
	sources[source]=row
	entry.source_transactions=sources
	entry.label=str(receipt.get("label",entry.get("label","")))
	entry.pool=int(receipt.get("pool",entry.get("pool",-1)))
	_recount_ammo_sources(entry)

func _record_ammo_receipt(game, receipt: Dictionary) -> void:
	_ensure_pickup_window(game)
	var carrier: String=str(receipt.get("carrier",""))
	var pool: int=int(receipt.get("pool",-1))
	var bundle_key: String=""
	for key in _pickup_receipt_order:
		var candidate: Dictionary=_pickup_receipts.get(key,{})
		if candidate.get("kind","")=="bundle" and candidate.get("carrier","")==carrier and int(candidate.get("pool",-1))==pool:
			bundle_key=key
	if not bundle_key.is_empty():
		var bundle: Dictionary=_pickup_receipts[bundle_key]
		_merge_ammo_source(bundle,receipt)
		_touch_pickup_receipt(game,bundle_key,bundle)
		return
	var ammo_key: String="ammo:"+str(pool)
	var ammo_entry: Dictionary=_pickup_receipts.get(ammo_key,{"kind":"ammo","label":str(receipt.label),"pool":pool,
		"amount":0,"remaining":0,"source_transactions":{}})
	_merge_ammo_source(ammo_entry,receipt)
	_touch_pickup_receipt(game,ammo_key,ammo_entry)

func _record_new_unlock_receipt(game, receipt: Dictionary, name: String) -> void:
	var carrier: String=str(receipt.get("carrier",""))
	var weapon: int=int(receipt.weapon)
	var pool: int=AmmoPools.pool_for(weapon)
	var bundle_key: String="bundle:%s:%d" % [carrier,weapon]
	var bundle: Dictionary=_pickup_receipts.get(bundle_key,{"kind":"bundle","carrier":carrier,"weapon":weapon,
		"pool":pool,"name":name,"label":AmmoPools.label_for(weapon),"amount":0,"remaining":0,"source_transactions":{}})
	# If shared ammunition arrived first, move only this carrier's matching pool
	# transaction into the unlock bundle; other carriers remain in their summary.
	for ammo_key in _pickup_receipt_order.duplicate():
		var ammo_entry: Dictionary=_pickup_receipts.get(ammo_key,{})
		if ammo_entry.get("kind","")!="ammo" or int(ammo_entry.get("pool",-1))!=pool: continue
		var transactions: Dictionary=ammo_entry.get("source_transactions",{}).duplicate(true)
		var moved: Array[String]=[]
		for source in transactions:
			var source_row: Dictionary=transactions[source]
			if str(source_row.get("carrier",""))!=carrier: continue
			_merge_ammo_source(bundle,{"grant_id":source,"carrier":carrier,"pool":pool,"label":ammo_entry.label,
				"amount":int(source_row.amount),"remaining":int(source_row.remaining)})
			moved.append(str(source))
		for source in moved: transactions.erase(source)
		if moved.is_empty(): continue
		ammo_entry.source_transactions=transactions
		_recount_ammo_sources(ammo_entry)
		if transactions.is_empty():
			_pickup_receipts.erase(ammo_key)
			_pickup_receipt_order.erase(ammo_key)
		else:
			_pickup_receipts[ammo_key]=ammo_entry
	_touch_pickup_receipt(game,bundle_key,bundle)

func _record_collection_receipt(game, receipt: Dictionary) -> void:
	_ensure_pickup_window(game)
	match receipt.get("kind",""):
		"ammo":
			_record_ammo_receipt(game,receipt)
		"armor":
			_record_pickup_receipt(game,"armor",{"kind":"armor","amount":int(receipt.amount),
				"source":str(receipt.grant_id),"remaining":int(receipt.remaining)})
		"unlock":
			var weapon: int=int(receipt.weapon)
			if weapon<0 or weapon>=game.Player.WEAPONS.size(): return
			var name: String=str(game.Player.WEAPONS[weapon].name)
			var status: bool=bool(receipt.unlocked)
			if status:
				_record_new_unlock_receipt(game,receipt,name)
			else:
				var key: String="unlock:%d:owned" % weapon
				_record_pickup_receipt(game,key,{"kind":"unlock","name":name,"unlocked":false})

func _record_health_receipt(game, station: Dictionary, amount: int, remaining: int) -> void:
	if amount<=0: return
	_record_pickup_receipt(game,"health:"+str(station.id),{"kind":"health","amount":amount,
		"station":str(station.name),"remaining":remaining})

func reset(game) -> void:
	_scene=game.level
	_observer=game.player
	_last=game.player.position if is_instance_valid(game.player) else Vector3.ZERO
	_intent={}; _display={}; _raw=null; _eligible=false
	_clear_pickup_receipt()
	_pickup_receipt_scene=game.level
	_pickup_receipt_player=game.player
	_down=Input.is_action_pressed("use_asset")
	_release_required=_down

func cancel(game) -> void:
	reset(game)

func device_changed() -> void:
	_intent={}; _raw=null; _eligible=false; _down=true; _release_required=true

func record_input(game, event: InputEvent) -> void:
	_eligible=false
	_raw=event
	if event.is_action_released("use_asset"):
		_down=false; _release_required=false
		return
	if not event.is_action_pressed("use_asset") or event.is_echo(): return
	var rising: bool = not _down
	_down=true
	_eligible=rising and not _release_required and game.playing and not game.get_tree().paused and game.state.health>0

func queue_use(game, observer: CharacterBody3D, event: InputEvent) -> bool:
	if event!=_raw or not _eligible or not event.is_action_pressed("use_asset"): return false
	_eligible=false
	if observer!=game.player or not observer._current_map() or not game.playing: return false
	_intent={"scene":game.level,"player":observer,"tick":Engine.get_physics_frames()+1}
	# One deliberate action per physical edge, even if custom bindings overlap.
	# The use-asset action wins; default PadX leaves existing PadA/E untouched.
	game._cancel_interaction_input(observer)
	return true

func _clear(game, from: Vector3, to: Vector3) -> bool:
	if from.distance_squared_to(to)<.000001: return true
	var query := PhysicsRayQueryParameters3D.create(from,to,1)
	return game.get_world_3d().direct_space_state.intersect_ray(query).is_empty()

func _point(values: Array) -> Vector3:
	return Vector3(values[0],values[1],values[2])

func _station_use_target(game, station: Dictionary) -> MeshInstance3D:
	if not is_instance_valid(game.level) or not _markers.has(station.id): return null
	var row=game.level.healing_stations.get(station.id)
	if not row is Dictionary or _markers[station.id]!=row.get("root"): return null
	if row.get("capacity")!=int(station.capacity) or row.get("remaining")!=int(game.state.earned_supply.healing_remaining.get(station.id,-1)): return null
	return game.level.healing_machinery.use_target(station.id)

func station_use_target(game, station: Dictionary) -> MeshInstance3D:
	return _station_use_target(game,station)

func _find_station(game) -> Dictionary:
	if not is_instance_valid(game.player) or not game.player._current_map() or not game.playing or game.state.health<=0: return {}
	if not Engine.is_in_physics_frame(): return {}
	var closest: Dictionary = {}
	var distance: float = 2.8
	var machinery = game.level.healing_machinery
	var eye: Vector3 = game.player.camera.global_position
	var forward: Vector3 = -game.player.camera.global_basis.z
	for station in Supply.chapter(game.level.layout).get("stations",[]):
		if not game._has_keys(station.requires): continue
		var candidate: Vector3 = machinery.candidate_world_point(station.id)
		if not candidate.is_finite(): continue
		var point: Vector3 = game.level.to_local(candidate)
		# A small conservative pad leaves exact boundary decisions to the
		# validated live anchor, including authored transform tolerance.
		if game.player.position.distance_squared_to(point)>2.81*2.81: continue
		if absf(game.player.position.y-machinery.root_point(station.id).y)>.60: continue
		var target := _station_use_target(game,station)
		if not is_instance_valid(target): continue
		# use_target validated root binding, transforms, stock, material, shape,
		# and ownership synchronously; don't validate the same station again.
		var aim: Vector3 = machinery.bound_world_point(station.id)
		if not aim.is_finite(): continue
		point=game.level.to_local(aim)
		var d: float = game.player.position.distance_to(point)
		if d>=distance or forward.dot((aim-eye).normalized())<.45: continue
		if not _clear(game,eye,aim): continue
		closest={"station":station,"position":point};distance=d
	return closest

func nearest_station(game) -> Dictionary:
	return _find_station(game).get("station",{})

func _cache_display(game) -> void:
	_display={}
	var match_row := _find_station(game)
	if match_row.is_empty(): return
	var station: Dictionary = match_row.station
	var remaining: int = int(game.state.earned_supply.healing_remaining[station.id])
	_display={"id":station.id,"position":match_row.position,"remaining":remaining,
		"text":station.name+" / "+str(remaining)+" UNITS"+(" / DEPLETED" if remaining==0 else ""),
		"binding":game.preferences.binding_text("use_asset"),"scene":game.level,"player":game.player,
		"origin":game.player.camera.global_position,"direction":-game.player.camera.global_basis.z,"tick":Engine.get_physics_frames()}

func display(game) -> Dictionary:
	if _display.is_empty() or not is_instance_valid(game.player) or not game.player._current_map() or not game.playing or game.state.health<=0: return {}
	if game.get_tree().paused or _display.scene!=game.level or _display.player!=game.player: return {}
	if Engine.get_physics_frames()-int(_display.tick)>1 or _display.origin!=game.player.camera.global_position or _display.direction!=-game.player.camera.global_basis.z: return {}
	return _display

func _drop_clear(game, values: Array) -> bool:
	var shape := SphereShape3D.new()
	shape.radius=.08
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape=shape
	query.transform=Transform3D(Basis.IDENTITY,game.level.to_global(_point(values)+Vector3.UP*.08))
	query.collision_mask=1
	return game.get_world_3d().direct_space_state.intersect_shape(query,1).is_empty()

func commit_defeat(game, actor) -> bool:
	if not is_instance_valid(actor) or actor.hp!=0 or not actor._current_map(): return false
	var before: Dictionary = game.state._resources()
	if not actor.id in before.removed: before.removed.append(actor.id)
	var value: Dictionary = Supply.defeated(before,game.level.layout,game.state.difficulty,actor.id,actor.position)
	if value.is_empty():
		game.fail_earned_transaction("EARNED SUPPLY INVARIANT FAILED / SAVE PRESERVED")
		return false
	var grants := Supply.grant_map(Supply.chapter(game.level.layout))
	for drop in value.loot_drops:
		if grants[drop.grant_id].carrier!=actor.id: continue
		if not _drop_clear(game,drop.position):
			drop.position=Supply.recovery_position(grants[drop.grant_id],game.level.layout)
			if not Supply.position_valid(drop.position,game.level.layout,before.removed) or not _drop_clear(game,drop.position):
				game.fail_earned_transaction("CORPSE SUPPLY SUPPORT INVALID / SAVE PRESERVED")
				return false
	# No callbacks until actor defeat and every finite equipment grant coexist.
	game.state.removed=before.removed
	game.state.earned_supply=value
	refresh(game)
	return true

func tick(game, observer: CharacterBody3D) -> void:
	if not game._passive_scan_current(observer,game.level): return
	if _scene!=game.level or _observer!=observer:
		reset(game)
		return
	var point: Vector3 = observer.position
	var start: Vector3 = _last
	_last=point # Latch before any collection/notification callback.
	if not _intent.is_empty():
		var intent: Dictionary = _intent
		_intent={}
		if intent.scene==game.level and intent.player==observer and int(intent.tick)>=Engine.get_physics_frames():
			var station := nearest_station(game)
			if not station.is_empty():
				var before: Dictionary = game.state._resources()
				var next := Supply.heal(before,game.level.layout,game.state.difficulty,station.id)
				if not next.is_empty():
					var transferred: int=int(next.health)-int(before.health)
					var remaining: int=int(next.earned_supply.healing_remaining[station.id])
					game.state._apply_resources(next)
					_record_health_receipt(game,station,transferred,remaining)
					refresh(game)
	if not game._passive_scan_current(observer,game.level): return
	# Real movement only. Teleports/load/recovery call reset; defensive large
	# discontinuities also reset instead of creating a world-spanning magnet.
	if start.distance_to(point)>2.0 or not _clear(game,game.level.to_global(start+Vector3.UP*.55),game.level.to_global(point+Vector3.UP*.55)):
		_cache_display(game)
		return
	var drops: Array = game.state.earned_supply.loot_drops.duplicate(true)
	var changed: bool = false
	for drop in drops:
		if not game._passive_scan_current(observer,_scene): return
		var location := _point(drop.position)
		var near: Vector3 = Geometry3D.get_closest_point_to_segment(location,start,point)
		if near.distance_to(location)>.80 or absf(near.y-(location.y-.20))>.45: continue
		if not _clear(game,game.level.to_global(near+Vector3.UP*.45),game.level.to_global(location+Vector3.UP*.20)): continue
		var before: Dictionary = game.state._resources()
		var next := Supply.collect(before,game.level.layout,game.state.difficulty,drop.grant_id)
		if next.is_empty(): continue
		var receipt: Dictionary = Supply.collection_receipt(before,next,game.level.layout,drop.grant_id)
		game.state._apply_resources(next)
		if not receipt.is_empty(): _record_collection_receipt(game,receipt)
		changed=true
	# Keys use the SAME locality/visibility sweep but retain existing independent
	# SealGuardians availability, defeated requirements and one-life accounting.
	for key in game.level.layout.data.interactions:
		if not game._passive_scan_current(observer,_scene): return
		if key.get("kind")!="key" or key.id in game.state.removed: continue
		if not game.SealGuardians.available(game.state,key): continue
		var location: Vector3 = game.SealGuardians.interaction_position(game,key)
		var near: Vector3 = Geometry3D.get_closest_point_to_segment(location,start,point)
		if near.distance_to(location)>.80 or absf(near.y-(location.y-.20))>.45: continue
		if _clear(game,game.level.to_global(near+Vector3.UP*.45),game.level.to_global(location+Vector3.UP*.20)): game.collect_key(key.id)
	if changed and game._passive_scan_current(observer,_scene):
		refresh(game)
	if game._passive_scan_current(observer,_scene): _cache_display(game)

func _marker(parent: Node3D, point: Vector3, text: String) -> Node3D:
	var root := Node3D.new()
	root.name="CorpseEquipment"
	root.position=point
	parent.add_child(root)
	var mesh := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size=Vector3(.34,.12,.22)
	mesh.mesh=box
	mesh.position.y=.06
	var material := StandardMaterial3D.new()
	material.albedo_color=Color(.56,.36,.18)
	material.roughness=.9
	# The existing carried/drop case supplies the small steady practical source.
	material.emission_enabled=true
	material.emission=Color(.56,.36,.18)
	material.emission_energy_multiplier=.18
	mesh.material_override=material
	root.add_child(mesh)
	var label := Label3D.new()
	label.text=text
	label.font_size=18
	label.pixel_size=.008
	label.billboard=BaseMaterial3D.BILLBOARD_ENABLED
	label.position.y=.38
	root.add_child(label)
	if not parent is CharacterBody3D:
		var practical := OmniLight3D.new()
		practical.name="EarnedDropPractical"
		practical.position=Vector3(0,.32,0)
		practical.light_color=Color(.95,.8,.6)
		practical.light_energy=1.0
		practical.omni_range=2.0
		practical.shadow_enabled=true
		practical.set_meta("practical_source","earned_drop_case")
		practical.set_meta("source_role","earned_equipment_drop")
		root.add_child(practical)
		_drop_practicals[root.get_instance_id()]=practical
	return root

func refresh(game) -> void:
	for marker in _equipment.values():
		if is_instance_valid(marker): marker.visible=false;marker.queue_free()
	_equipment={}
	_drop_practicals={}
	_markers={}
	if not is_instance_valid(game.level): return
	for station in Supply.chapter(game.level.layout).get("stations",[]):
		var remaining: int = int(game.state.earned_supply.healing_remaining[station.id])
		if not game.level.healing_machinery.update_stock(station.id,remaining,int(station.capacity)):
			game.fail_earned_transaction("HEALING MACHINERY INVALID / SAVE PRESERVED")
			return
		_markers[station.id]=game.level.healing_stations[station.id].root
	var grants := Supply.grant_map(Supply.chapter(game.level.layout))
	for drop in game.state.earned_supply.get("loot_drops",[]):
		var grant: Dictionary = grants[drop.grant_id]
		var label: String = ""
		match grant.kind:
			"armor": label = "ARMOR x"+str(drop.remaining)
			"ammo": label = AmmoPools.label_for(int(grant.weapon))+" x"+str(drop.remaining)
			"unlock": label = game.Player.WEAPONS[int(grant.weapon)].name
		if not label.is_empty(): _markers[drop.grant_id]=_marker(game.level,_point(drop.position),label)

	for id in _markers:
		if not game.level.healing_stations.has(id): _equipment[id]=_markers[id]
