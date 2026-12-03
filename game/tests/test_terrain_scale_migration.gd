extends "res://tests/test_actor_snapshot_trust.gd"

const REVISIONLESS_SAVE_VERSION = 1
const NEUTRAL_INTAKE_MACHINERY = {"version":1,"machines":{"skin_bell":{"mode":"coupled","operated":false},"siphon_heart":{"mode":"recirculate","operated":false}}}

func run() -> void:
    var fixture = OS.get_environment("NULL_CHOIR_TERRAIN_FIXTURE_ROOT")
    var home = fixture.get_base_dir().get_base_dir()+"/home"
    var home_override: String = OS.get_environment("NULL_CHOIR_TERRAIN_FIXTURE_HOME")
    var user: String = OS.get_environment("USER")
    var override_safe: bool = home_override.is_empty() or (home_override.is_absolute_path() and home_override == home_override.simplify_path() and home_override.get_file() in ["home","validation-home"] and home_override.get_base_dir() != "/" and not home_override in ["/root","/var/root","/Users/"+user,"/home/"+user])
    if not home_override.is_empty(): home = home_override
    if not override_safe or fixture.is_empty() or ProjectSettings.globalize_path("res://").trim_suffix("/")!=fixture or OS.get_environment("HOME")!=home or not OS.get_user_data_dir().begins_with(home+"/"):
        print("REFUSED TERRAIN SCALE FIXTURE: disposable project and private HOME required")
        quit(2)
        return
    AudioServer.set_bus_mute(0,true)
    var path = "res://data/01_intake.json"
    var source_text = FileAccess.get_file_as_string(path)
    var old_layout = Layout.new()
    if not old_layout.load_level(0):
        push_error(old_layout.load_error)
        quit(2)
        return
    old_layout = old_layout.original_floor(0)
    old_layout.data.erase("floor_revision")
    var original = JSON.stringify(old_layout.data)
    write_map(path,original)
    var documents: Array = []
    for mode in range(3):
        var document = fresh_document(0,mode)
        var kept = document.actors[0].duplicate(true)
        var point = old_layout.world_position([18.0,8.5])+Vector3.UP*.03
        kept.position = [point.x,point.y,point.z]
        document.actors = [kept]
        document.removed = old_layout.data.enemies.filter(func(spec): return spec.id!=kept.id).map(func(spec): return spec.id)
        # Old seal/floor format, with explicitly already-collected equipment
        # from the removed carriers. Never leave a fresh living-carrier book
        # beside authored deaths or create drops on deliberately shrunken geometry.
        document.erase("seal_drops")
        document.erase("legacy_exit_wardens")
        document.keys = []
        for key in old_layout.data.interactions:
            if key.kind == "key":
                document.keys.append(key.key)
                document.removed.append(key.id)
        if not arrange_collected_removed_equipment(document,old_layout,mode):
            write_map(path,source_text)
            quit(1)
            return
        encode_revisionless_save(document)
        var state = Campaign.new()
        var prepared: bool = state.from_dict(document)
        expect(prepared,"Legacy actor-bearing staged document is valid before scale edit")
        if not prepared:
            write_map(path,source_text)
            quit(1)
            return
        state.position = old_layout.world_position([18.25,8.75])+Vector3.UP*.04
        state.health = 73
        state.ammo[1] = 37
        state.mark_checkpoint("entry",state.position)
        document = state.to_dict()
        encode_revisionless_save(document)
        document.checkpoint.health = 81
        document.checkpoint.ammo[1] = 44
        document.level_start.health = 97
        document.level_start.ammo[1] = 88
        point = old_layout.world_position([18.5,8.75])+Vector3.UP*.04
        document.checkpoint.position = [point.x,point.y,point.z]
        point = old_layout.world_position([18.75,8.75])+Vector3.UP*.04
        document.level_start.position = [point.x,point.y,point.z]
        var prepared_envelopes: bool = Campaign.new().from_dict(document)
        expect(prepared_envelopes,"All three native old-floor envelopes validate")
        if not prepared_envelopes:
            write_map(path,source_text)
            quit(1)
            return
        for snapshot in [document,document.checkpoint,document.level_start]:
            expect(snapshot.actors.size()==1 and snapshot.earned_supply==document.earned_supply and snapshot.earned_supply.loot_drops.is_empty(),"Every scale envelope owns one actor and the exact already-collected equipment book")
        documents.append(document)
    var changed: Dictionary = JSON.parse_string(original)
    changed.floor_revision = 1
    changed.cell_size = 3
    for region in changed.elevations: region.height *= 1.25
    write_map(path,JSON.stringify(changed))
    var layout = Layout.new()
    expect(layout.load_level(0),"Rescaled revision1 real map loads")
    var level = load("res://scripts/level.gd").new()
    root.add_child(level)
    level.layout = layout
    level._build_geometry()
    await physics_frame
    await physics_frame
    var rays = 0
    for mode in range(3):
        var document: Dictionary = documents[mode]
        var before = document.duplicate(true)
        var state = Campaign.new()
        var accepted = state.from_dict(document)
        expect(accepted,"INTENDED RED: current cell scale must sample new floor at preserved world XZ")
        if not accepted: continue
        var migrated = state.to_dict()
        expect(document==before,"Scale migration leaves input dictionary untouched")
        for envelope in ["current","checkpoint","level_start"]:
            var a: Dictionary = document if envelope=="current" else document[envelope]
            var b: Dictionary = migrated if envelope=="current" else migrated[envelope]
            for field in a:
                if field in ["version","position","actors","checkpoint","level_start"]: continue
                expect(a[field]==b[field],"Rescale preserves original resource "+envelope+" "+field)
            expect(b.floor_revision==1,"Rescale labels every migrated envelope")
            expect(b.intake_machinery==NEUTRAL_INTAKE_MACHINERY,"Revisionless save initializes neutral Intake machinery in every envelope")
            for pair_index in range(2):
                var pair = [a.position,b.position] if pair_index==0 else [a.actors[0].position,b.actors[0].position]
                var old_cell = [pair[0][0]/old_layout.data.cell_size,pair[0][2]/old_layout.data.cell_size]
                var new_cell = [pair[0][0]/layout.data.cell_size,pair[0][2]/layout.data.cell_size]
                var old_floor = old_layout.world_position(old_cell).y
                var new_floor = layout.world_position(new_cell).y
                var delta = new_floor-old_floor
                if pair_index==1:
                    var center = Vector2(pair[0][0],pair[0][2])
                    var radius = Enemy.capsule_radius(Campaign.actor_specs(old_layout)[a.actors[0].id].kind)
                    delta = layout.capsule_floor_support(center,radius)-old_layout.capsule_floor_support(center,radius)
                expect(pair[0][0]==pair[1][0] and pair[0][2]==pair[1][2] and absf(pair[1][1]-pair[0][1]-delta)<.00002,"Actual world XZ preserved with independently scaled player floor / actor capsule support delta")
                expect(absf(new_floor-layout.world_position(old_cell).y)>1.0,"Counterexample distinguishes old/new cell coordinates")
                var p = Vector3(pair[1][0],new_floor,pair[1][2])
                var hit = level.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(p+Vector3.UP*.1,p-Vector3.UP*.1,1))
                expect(not hit.is_empty() and absf(hit.position.y-new_floor)<.003,"Rescaled production floor agrees with actual native collision")
                rays += 1
            expect(a.actors[0].id==b.actors[0].id and a.actors[0].hp==b.actors[0].hp and a.actors[0].yaw==b.actors[0].yaw and a.actors[0].alerted==b.actors[0].alerted,"Rescale preserves original actor identity/state")
        var again = Campaign.new()
        expect(again.from_dict(migrated) and again.to_dict()==migrated,"Rescaled load is exactly idempotent")
    write_map(path,source_text)
    level.free()
    await physics_frame
    print("TERRAIN_SCALE_RESULT ",JSON.stringify({"difficulties":3,"envelopes_each":3,"native_floor_rays":rays,"old_cell_size":4,"new_cell_size":3,"failures":failures}))
    if failures==0: print("PASS terrain scale migration native codec and floor collision; not traversal/GPU/packed acceptance")
    quit(0 if failures==0 else 1)

func encode_revisionless_save(document: Dictionary) -> void:
    # A revisionless floor is schema 1, even when production actor setup and
    # resource normalization use today's writer. That writer now emits schema 3
    # and includes a machine book that a legitimate historical image cannot own.
    document.version = REVISIONLESS_SAVE_VERSION
    for snapshot in [document,document.checkpoint,document.level_start]:
        snapshot.erase("intake_machinery")

func write_map(path: String, text: String) -> void:
    var file = FileAccess.open(path,FileAccess.WRITE)
    expect(file!=null,"Disposable map output opens")
    if file==null: return
    file.store_string(text)
    file.close()
