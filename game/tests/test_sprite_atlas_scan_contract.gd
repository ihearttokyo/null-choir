extends SceneTree
const Query = preload("res://scripts/sprite_hit_query.gd")
const Enemy = preload("res://scripts/enemy.gd")
var failures := 0
var compared := 0
var old_us := 0
var new_us := 0

func _initialize() -> void:
	call_deferred("run")

# Reference is a straight-line y-major texel scan (pre-optimization semantics).
func reference(g: Dictionary) -> Array:
	var source: Rect2i = g.source
	var bins := []
	var distances := []
	for i in range(9):
		bins.append(null)
		distances.append(INF)
	for y in range(source.size.y):
		for x in range(source.size.x):
			var pixel := source.position+Vector2i(x,y)
			if not Query._opaque(g.cache,pixel,g.cutoff): continue
			var bx: int = mini(2,x*3/source.size.x)
			var by: int = mini(2,y*3/source.size.y)
			var bin_index := by*3+bx
			var target := Vector2((bx+0.5)*source.size.x/3.0,(by+0.5)*source.size.y/3.0)
			var distance := (Vector2(x+0.5,y+0.5)-target).length_squared()
			if distance < distances[bin_index]:
				distances[bin_index] = distance
				bins[bin_index] = pixel
	return bins.filter(func(pixel): return pixel != null)

func compare(image: Image, source: Rect2i, cutoff: float, real: bool) -> void:
	var geometry := {"source":source,"cutoff":cutoff,"cache":{"width":image.get_width(),"data":image.get_data(),"frames":{}}}
	var start := Time.get_ticks_usec()
	var expected := reference(geometry)
	var middle := Time.get_ticks_usec()
	var actual := Query._frame_pixels(geometry)
	var end := Time.get_ticks_usec()
	if real:
		old_us += middle-start
		new_us += end-middle
	compared += 1
	if actual != expected or Query._frame_pixels(geometry)!=actual:
		failures += 1
		push_error("Atlas bin/pixel/tie/cache mismatch: %s at %.12f" % [source,cutoff])

func run() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 12917
	for w in [1,2,3,4,5,8,11,17,31]:
		for h in [1,2,3,5,8,13]:
			var img := Image.create_empty(w+5,h+7,false,Image.FORMAT_RGBA8)
			for y in range(img.get_height()):
				for x in range(img.get_width()):
					img.set_pixel(x,y,Color8(12,90,33,rng.randi_range(0,255)))
			for cutoff in [0.0,1.0/255.0,127.0/255.0,127.0/255.0+0.00000001,254.0/255.0,1.0]:
				compare(img,Rect2i(3,4,w,h),cutoff,false)
	var atlas_count := 0
	for path in Enemy.BODY_ATLASES.values():
		var texture := load(path) as Texture2D
		var img := texture.get_image() if texture != null else null
		if img==null or img.is_empty() or (img.is_compressed() and img.decompress()!=OK):
			failures += 1;push_error("Actual runtime atlas missing: "+path);continue
		img.convert(Image.FORMAT_RGBA8)
		var rows := 6 if path == Enemy.WORKER_BEAUTY_PATH else 5
		var tile := Vector2i(img.get_width()/8,img.get_height()/rows)
		for frame in [0,5,11,22,31]:
			for cutoff in [0.0,0.5,1.0]:
				compare(img,Rect2i(Vector2i(frame%8,frame/8)*tile,tile),cutoff,true)
		atlas_count += 1
	if atlas_count!=8:
		failures += 1;push_error("Expected all eight ordinary/boss directional body atlases")
	if failures==0:
		print("PASS ",compared," exact atlas occupancy comparisons, ",atlas_count," real atlases; cold reference/optimized sampling CPU µs: ",old_us," / ",new_us)
	quit(0 if failures==0 else 1)
