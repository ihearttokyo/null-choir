extends Node2D

# Native editable instrument derived from inspected source/art/references/survey-02.png.
const Radio = preload("res://scripts/field_radio.gd")
const SealGuardians = preload("res://scripts/seal_guardians.gd")
const MARKER_ATLAS = preload("res://assets/art/hud/marker_glyphs.png")
const PANEL = Rect2(466,110,158,104)
const MAP_FRAME = Rect2(474,132,142,66)
const MAP_CELL_SIZE = 6.0
const MAP_ICON_SIZE = 6.0
const IVORY = Color(0.9,0.85,0.72)
const COPPER = Color(0.5,0.31,0.17)
const AMBER = Color(0.98,0.65,0.25)
var game: Node
var _level: Node
var _last_cell = Vector2i(-1,-1)
var heading: Label
var legend: Label
var marker_art: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/art/hud/marker_glyphs.json")).sprites

func _ready() -> void:
	hide()
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	for entry in [[Vector2(474,114),""],[Vector2(474,201),"CLOSE"]]:
		var label = Label.new()
		label.position = entry[0]
		label.text = entry[1]
		label.clip_text = true
		label.mouse_filter = Control.MOUSE_FILTER_IGNORE
		label.add_theme_font_size_override("font_size",9 if entry[1].is_empty() else 8)
		label.add_theme_color_override("font_color",IVORY)
		label.size = Vector2(142,12)
		add_child(label)
		if entry[1].is_empty(): heading = label
		else: legend = label

func toggle() -> void:
	if not game.playing: return
	visible = not visible
	if visible: queue_redraw()

func _physics_process(_delta: float) -> void:
	if not game.playing or not is_instance_valid(game.level):
		hide()
		return
	reveal()
	if visible: queue_redraw()

func reveal() -> void:
	if not game.playing or not is_instance_valid(game.level) or game.level.is_queued_for_deletion(): return
	if _level != game.level:
		_level = game.level
		_last_cell = Vector2i(-1,-1)
	var layout = game.level.layout
	var cell = Vector2i((Vector2(game.player.position.x,game.player.position.z)/layout.data.cell_size).floor())
	if cell == _last_cell or not layout.is_walkable(cell): return
	_last_cell = cell
	# At most25 native rays only when entering a new cell; never reveal through cover.
	var space = game.get_world_3d().direct_space_state
	for x in range(cell.x-2,cell.x+3):
		for z in range(cell.y-2,cell.y+3):
			var point = Vector2i(x,z)
			var saved = [x,z]
			if not layout.is_walkable(point) or saved in game.state.explored: continue
			var destination = layout.world_position([x+0.5,z+0.5])+Vector3.UP*1.55
			var ray = PhysicsRayQueryParameters3D.create(game.player.camera.global_position,destination,1)
			if point == cell or space.intersect_ray(ray).is_empty(): game.state.explored.append(saved)

func draw_state() -> Dictionary:
	if not game.playing or not is_instance_valid(game.level) or game.level.is_queued_for_deletion() or game.player == null: return {}
	var cells: Array[Vector2i] = []
	for point in game.state.explored:
		var cell = Vector2i(point[0],point[1])
		if game.level.layout.is_walkable(cell): cells.append(cell)
	var icons: Array = []
	for spec in game.level.layout.data.interactions+game.level.layout.data.doors:
		if not SealGuardians.available(game.state,spec): continue
		var location: Vector3 = SealGuardians.interaction_position(game,spec)
		var cell = Vector2i((Vector2(location.x,location.z)/game.level.layout.data.cell_size).floor())
		if not cell in cells or spec.id in game.state.removed: continue
		var symbol = "G" if spec.has("size") else {"key":"S","story":"R","checkpoint":"C","exit":">"}.get(spec.kind,"")
		if not symbol.is_empty():
			var glyph: String = "" if spec.has("size") else "seal_"+str(spec.get("key","")) if spec.kind == "key" else str(spec.kind)
			if not glyph.is_empty() and not marker_art.has(glyph): glyph = "key"
			icons.append({"cell":cell,"symbol":symbol,"glyph":glyph})
	return {"cells":cells,"icons":icons,"player":Vector2(game.player.position.x,game.player.position.z)/game.level.layout.data.cell_size,"yaw":game.player.rotation.y}

func _draw() -> void:
	var view = draw_state()
	if view.is_empty(): return
	var layout = game.level.layout
	heading.text = "N ↑   "+str(layout.data.title).to_upper()
	legend.text = game.preferences.binding_text("survey")+" CLOSE"
	# Do not reveal a record through walls. Once discovered, give it a bearing
	# even if the icon would sit underneath the player or beyond the map edge.
	for icon in view.icons:
		if icon.symbol == "R" and not game.state.level_index in game.state.discoveries:
			legend.text = "RECORD   "+Radio.bearing((Vector2(icon.cell)+Vector2(0.5,0.5)-view.player)*float(layout.data.cell_size))
			break
	draw_rect(PANEL,Color(0.015,0.018,0.021,0.88))
	draw_rect(PANEL,COPPER,false,1)
	draw_rect(MAP_FRAME,Color(0.025,0.029,0.032,0.94))
	draw_rect(MAP_FRAME,IVORY.darkened(0.55),false,1)
	var geometry = _map_geometry(view.player,view.cells)
	var scale_map: float = geometry.scale
	var origin: Vector2 = geometry.origin
	for cell in view.cells:
		var point = origin+Vector2(cell)*scale_map
		var tile_rect: Rect2 = _clip_map_rect(Rect2(point,Vector2.ONE*scale_map))
		if tile_rect.size.x <= 0.0 or tile_rect.size.y <= 0.0: continue
		draw_rect(tile_rect,Color(AMBER,0.48))
		for direction in [Vector2i.LEFT,Vector2i.RIGHT,Vector2i.UP,Vector2i.DOWN]:
			if layout.is_walkable(cell+direction): continue
			var a = point+Vector2(scale_map if direction.x > 0 else 0,scale_map if direction.y > 0 else 0)
			_draw_clipped_map_line(a,a+Vector2(0,scale_map) if direction.x else a+Vector2(scale_map,0),IVORY)
	for icon in _icon_placements(view,geometry):
		if icon.glyph.is_empty(): draw_rect(icon.rect,AMBER,false,1)
		else:
			_glyph_sprite(icon.glyph,icon.rect,AMBER)
	var center: Vector2 = geometry.player_center
	var forward = Vector2(-sin(view.yaw),-cos(view.yaw))
	var side = Vector2(-forward.y,forward.x)
	draw_circle(center,4.5,Color(0.015,0.018,0.021))
	draw_colored_polygon(PackedVector2Array([center+forward*5,center-forward*3+side*3,center-forward*3-side*3]),Color(0.56,1.0,0.85))

func _glyph_region(id: String) -> Rect2:
	var cell: Array = marker_art[id].region
	return Rect2(cell[0],cell[1],cell[2],cell[3])

func _glyph_sprite(id: String, rect: Rect2, tint: Color = IVORY) -> void:
	draw_texture_rect_region(MARKER_ATLAS,rect,_glyph_region(id),tint)

func _map_geometry(player: Vector2, cells: Array = []) -> Dictionary:
	# Fit the route already walked. Unknown rooms and living enemies stay off the map.
	var lo := player
	var hi := player
	for cell in cells:
		lo = lo.min(Vector2(cell))
		hi = hi.max(Vector2(cell)+Vector2.ONE)
	var room := MAP_FRAME.size-Vector2(12,12)
	var extent := (hi-lo).max(Vector2.ONE)
	var units := minf(MAP_CELL_SIZE,minf(room.x/extent.x,room.y/extent.y))
	var center := MAP_FRAME.get_center()
	var offset := center-player*units
	offset = offset.max(MAP_FRAME.position+Vector2(6,6)-lo*units)
	offset = offset.min(MAP_FRAME.end-Vector2(6,6)-hi*units)
	return {"scale":units,"origin":offset,"player_center":offset+player*units}

func _icon_placements(view: Dictionary, geometry: Dictionary) -> Array:
	var placed: Array = []
	var scale_map: float = float(geometry.scale)
	var origin: Vector2 = geometry.origin
	var player_center: Vector2 = geometry.player_center
	var player_bounds := Rect2(player_center-Vector2(5,5),Vector2(10,10))
	for icon in view.icons:
		var center: Vector2 = origin+(Vector2(icon.cell)+Vector2(0.5,0.5))*scale_map
		var rect := Rect2(center-Vector2.ONE*MAP_ICON_SIZE*0.5,Vector2.ONE*MAP_ICON_SIZE)
		if not _rect_inside_map(rect) or rect.intersects(player_bounds): continue
		placed.append({"rect":rect,"glyph":str(icon.glyph)})
	return placed

func _rect_inside_map(rect: Rect2) -> bool:
	return rect.position.x >= MAP_FRAME.position.x and rect.position.y >= MAP_FRAME.position.y and rect.end.x <= MAP_FRAME.end.x and rect.end.y <= MAP_FRAME.end.y

func _clip_map_rect(rect: Rect2) -> Rect2:
	var start: Vector2 = rect.position.max(MAP_FRAME.position)
	var finish: Vector2 = rect.end.min(MAP_FRAME.end)
	if finish.x <= start.x or finish.y <= start.y: return Rect2()
	return Rect2(start,finish-start)

func _draw_clipped_map_line(from: Vector2, to: Vector2, color: Color) -> void:
	if is_equal_approx(from.x,to.x):
		if from.x < MAP_FRAME.position.x or from.x > MAP_FRAME.end.x: return
		var first_y: float = maxf(minf(from.y,to.y),MAP_FRAME.position.y)
		var last_y: float = minf(maxf(from.y,to.y),MAP_FRAME.end.y)
		if last_y > first_y: draw_line(Vector2(from.x,first_y),Vector2(from.x,last_y),color,1)
	else:
		if from.y < MAP_FRAME.position.y or from.y > MAP_FRAME.end.y: return
		var first_x: float = maxf(minf(from.x,to.x),MAP_FRAME.position.x)
		var last_x: float = minf(maxf(from.x,to.x),MAP_FRAME.end.x)
		if last_x > first_x: draw_line(Vector2(first_x,from.y),Vector2(last_x,from.y),color,1)
