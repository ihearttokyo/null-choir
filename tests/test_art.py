"""Direct, stdlib-only authored art contract: python3 tests/test_art.py."""
import hashlib
import json
import math
import runpy
from pathlib import Path
import struct
import zlib

ROOT = Path(__file__).resolve().parents[1]
recipe_guard = runpy.run_path(str(ROOT / 'tools/art_recipe.py'))
resolve_recipe, validate_recipe = recipe_guard['resolve_recipe'], recipe_guard['validate_recipe']
EXPECTED = {'crawler', 'worker', 'impact_tool', 'rivet_pistol', 'skin_bell',
            'siphon_heart', 'ribbed_wall', 'conduit', 'arch', 'floor', 'grate', 'wall',
            'vault_span', 'lumen_sconce', 'witness_relief', 'suspended_cadaver',
            'containment_capsule', 'drain_altar', 'vertebral_furnace', 'marrow_crucible',
            'walking_bone_organ', 'ossified_palanquin', 'caster', 'scattergun'}
SCENERY = {'vault_span': (8, 1.2, 6), 'lumen_sconce': (1, .6, 2),
           'witness_relief': (3.5, .8, 4.8), 'suspended_cadaver': (2, 2, 3),
           'containment_capsule': (2.2, 1.8, 5), 'drain_altar': (3, 2.2, 1.7),
           'skin_bell': (7, 7, 9), 'siphon_heart': (6, 6, 5),
           'vertebral_furnace': (8, 6, 9), 'marrow_crucible': (8, 6, 5),
           'walking_bone_organ': (8, 6, 9), 'ossified_palanquin': (8, 6, 6)}
FOUNDRY = {'vertebral_furnace', 'marrow_crucible'}
PROCESSIONAL = {'walking_bone_organ', 'ossified_palanquin'}
PROCESSIONAL_ASSETS = PROCESSIONAL | {'caster', 'scattergun'}
RELIGIOUS_INTAKE = dict(zip(
    ('intake_throat_frame', 'intake_wheel_reservoir', 'intake_bound_gate',
     'intake_pressure_screen', 'intake_ascending_engine', 'intake_seven_lamps', 'intake_solar_seal'),
    ('Christian', 'Buddhist', 'Shinto', 'Islamic', 'Hindu', 'Jewish', 'ancient Egyptian')))
EXPECTED.update(RELIGIOUS_INTAKE)
SCENERY.update(dict.fromkeys(RELIGIOUS_INTAKE, (8, 6, 9)))
RELIGIOUS_FOUNDRY = dict(zip(
    ('foundry_cross_spine', 'foundry_slag_wheel', 'foundry_bound_furnace',
     'foundry_pressure_canopy', 'foundry_tower_cluster', 'foundry_lamp_manifold', 'foundry_solar_crucible'),
    ('Christian', 'Buddhist', 'Shinto', 'Islamic', 'Hindu', 'Jewish', 'ancient Egyptian')))
EXPECTED.update(RELIGIOUS_FOUNDRY)
SCENERY.update(dict.fromkeys(RELIGIOUS_FOUNDRY, (8, 6, 9)))
RELIGIOUS_PROCESSIONAL = dict(zip(
    ('processional_pipe_choir', 'processional_gong_carousel', 'processional_bound_drums',
     'processional_acoustic_canopy', 'processional_reed_chariot', 'processional_seven_reeds', 'processional_winged_sarcophagus'),
    ('Christian', 'Buddhist', 'Shinto', 'Islamic', 'Hindu', 'Jewish', 'ancient Egyptian')))
EXPECTED.update(RELIGIOUS_PROCESSIONAL)
SCENERY.update(dict.fromkeys(RELIGIOUS_PROCESSIONAL, (8, 6, 9)))
RELIGIOUS_RELIQUARY = dict(zip(
    ('reliquary_face_halo', 'reliquary_memory_wheel', 'reliquary_bound_gate', 'reliquary_cell_vault',
     'reliquary_tower_cluster', 'reliquary_seven_vessels', 'reliquary_winged_seal'),
    ('Christian', 'Buddhist', 'Shinto', 'Islamic', 'Hindu', 'Jewish', 'ancient Egyptian')))
EXPECTED.update(RELIGIOUS_RELIQUARY)
SCENERY.update(dict.fromkeys(RELIGIOUS_RELIQUARY, (8, 6, 9)))
RELIGIOUS_SETS = {'intake': RELIGIOUS_INTAKE, 'foundry': RELIGIOUS_FOUNDRY,
                  'processional': RELIGIOUS_PROCESSIONAL, 'reliquary': RELIGIOUS_RELIQUARY}
for level, suffixes in {
    'nursery': ('gestation_engine', 'seed_orrery', 'bound_gate', 'cell_canopy', 'tower_cluster', 'seven_vessels', 'winged_cradle'),
    'ossuary': ('rib_bridge', 'bone_mandala', 'bound_gate', 'cell_archive', 'tower_cluster', 'seven_reservoirs', 'winged_sarcophagus'),
    'inversion': ('surgical_cradle', 'tilted_gyroscope', 'bound_gate', 'cell_prism', 'tower_cluster', 'seven_vessels', 'winged_cradle'),
    'heart': ('mouth_restraint', 'pulse_mandala', 'bound_gate', 'cell_crown', 'tower_cluster', 'seven_reservoirs', 'winged_seal'),
}.items():
    RELIGIOUS_SETS[level] = dict(zip((level+'_'+s for s in suffixes), RELIGIOUS_INTAKE.values()))
    EXPECTED.update(RELIGIOUS_SETS[level])
    SCENERY.update(dict.fromkeys(RELIGIOUS_SETS[level], (8, 6, 9)))
LATE_WEAPONS = {'sawtooth_repeater', 'marrow_launcher', 'choir_disruptor'}
LATE_ROLES = {'brute', 'guardian', 'summoner'}
LATE_BOSSES = {'nursery_warden', 'choir_avatar'}
LATE_COMBAT = LATE_WEAPONS | LATE_ROLES | LATE_BOSSES
EXPECTED.update(LATE_COMBAT)
ATMOSPHERE = {'nursery_growth_vault', 'ossuary_sorting_vault', 'inversion_cosmic_membrane', 'heart_arterial_vault'}
EXPECTED.update(ATMOSPHERE)
EXPECTED.update(('ammo_vfx','shot_travel'))
CATHEDRAL = {'cathedral_vault_6m','cathedral_vault_9m','cathedral_cluster_pier',
             'cathedral_lancet_bay','cathedral_corner_rib','cathedral_skeletal_dado',
             'cathedral_brass_lamp','cathedral_inlay_tile','cathedral_kit_atlas'}
EXPECTED.update(CATHEDRAL)
EXPECTED.add('hud_kit')
SCENERY.update(dict.fromkeys(ATMOSPHERE, (12, 12, 4.2)))
MARKERS = {'marker_' + kind for kind in ('ammo', 'health', 'armor', 'key', 'weapon', 'story', 'checkpoint', 'exit')}
EXPECTED.update(MARKERS)
EXPECTED.add('marker_glyphs')
MARKER_IDENTITIES = {'marker_ivorykey', 'marker_ammo_shells', 'marker_ammo_sawtooth', 'marker_ammo_marrow', 'marker_ammo_choir'}
EXPECTED.update(MARKER_IDENTITIES)
EXPECTED.add('ossuary_living_buttress')

# Exact art-owner additions outside the original Blender catalog. These pins
# keep current chapter/runtime and separate service-bay outputs explicit; they
# are not broad directory allowances and do not establish current99 gameplay.
INTAKE_COMPONENT_OWNERS = {
    'bell_service_v3': {
        'source': 'source/art/intake_bell_service_v3.blend',
        'source_sha256': '85c2801120cf2192584fa0a983e6184fc42fd0cf3d86a7549cd663e14615b184',
        'recipe': 'tools/build_intake_bell_service_v3.py',
        'recipe_sha256': '7ef6678bfd05ec85788f0b98f2c81394fc326242d45c2966a45a7a3cc14bca90',
        'output': 'game/assets/art/world/intake_bell_service_v3.glb',
        'output_sha256': 'f16bceb3d7395f8fd7a9a1e499ead8a418dffbd26d736cee5e8316dca45c30e6',
        'scene_name': 'Intake Bell Service v3',
        'family': 'intake_bell_service_v3',
    },
    'heart_frame_v2': {
        'source': 'source/art/intake_heart_frame_v2.blend',
        'source_sha256': 'a2b198c36e8586b5311ed65bb232f5854acc42bb6f4a9cc88061592771b5965d',
        'recipe': 'tools/build_intake_heart_frame_v2.py',
        'recipe_sha256': '7c55809cfe3e9b07f657d6cf0e6c59d34c310534d0d62e7b8932399972e02dd5',
        'output': 'game/assets/art/world/intake_heart_frame_v2.glb',
        'output_sha256': '6b3c03b0349fa72776312711f506990cf8d234a4d003ddcfd6d30f53e09bc444',
        'scene_name': 'Intake Heart Frame Runtime Export',
        'family': None,
    },
    'heart_service_v3': {
        'source': 'source/art/intake_heart_service_v3.blend',
        'source_sha256': '56227d87627ec45bc3b03e06bc2a1cb7056f6f840a240c02268e9c2275a8fc64',
        'recipe': 'tools/build_intake_heart_service_v3.py',
        'recipe_sha256': '62dcf6394ae4401efd92bccc550838380e1bedd22540e494165fee32ff8bd269',
        'output': 'game/assets/art/world/intake_heart_service_v3.glb',
        'output_sha256': 'de898f348a8038905b74b693b5625ac6fcacbba957b000476def9921037b7b26',
        'scene_name': 'Intake Heart Service v3',
        'family': 'intake_heart_service_v3',
    },
}
INTAKE_RUNTIME_CONTRACT = 'source/art/chapter-native-v1/intake/RUNTIME-CONTRACT.json'
INTAKE_RUNTIME_CONTRACT_SHA256 = '8008213a7fdc71ef1254cc801951163f841cdd18fffb40026525c55ca78f8969'
INTAKE_RUNTIME_OUTPUT = 'game/assets/art/descent/intake-native-v16.png'
RED_DOOR_V8_PROVENANCE = 'source/art/red-door/provenance-v8.json'
RED_DOOR_V8_PROVENANCE_SHA256 = '063ad74a856c9fe61bffdc94efd9979d0733101965f70c9ecabe7165bed62ed6'
RED_DOOR_V8_SOURCE = 'source/art/red-door/red_door_service_bay_v8.blend'
RED_DOOR_V8_SOURCE_SHA256 = '78e3b208d6c8e19330d02e14ee2ba655c571409ce574f6f1c178ba0bd0196e76'
RED_DOOR_V8_RECIPE = 'tools/build_red_door_service_bay_v8.py'
RED_DOOR_V8_RECIPE_SHA256 = 'f22ae690d17df8bb768a1977a773d684d851325bdbbf391bc68ab53c1a909f31'
RED_DOOR_V8_OUTPUT = 'game/assets/art/world/red_door_bay_v8.glb'
RED_DOOR_V8_OUTPUT_SHA256 = 'e2abf1f79155c5421866d0955607961c2f1fcf0850c6453f139225794b67dc5f'
RED_DOOR_V8_TEXTURES = {
    'RedDoor_WornSteel_TiledSurface_128': {
        'path': 'game/assets/art/world/red_door_bay_v8_RedDoor_WornSteel_TiledSurface_128.png',
        'sha256': 'b959b6b318c6d146a11e1d7973fda0d1a0cfafdbc0e97446ef7ac8ca9aa93b88',
    },
    'RedDoor_ColdEnamel_TiledSurface_128': {
        'path': 'game/assets/art/world/red_door_bay_v8_RedDoor_ColdEnamel_TiledSurface_128.png',
        'sha256': '10f4604a03becc4294b4d49a93f17457f190c49f0ab131369239b4ec863fdae0',
    },
    'RedDoor_MachineGreen_TiledSurface_128': {
        'path': 'game/assets/art/world/red_door_bay_v8_RedDoor_MachineGreen_TiledSurface_128.png',
        'sha256': '04e6e5af687ad124bcade72af6cbca06dd3ad4806e10b54f631faaf3981e404d',
    },
}


def parse_glb(data):
    assert len(data) >= 28
    magic, version, total = struct.unpack_from('<4sII', data)
    assert (magic, version, total) == (b'glTF', 2, len(data))
    json_bytes, json_kind = struct.unpack_from('<I4s', data, 12)
    assert json_kind == b'JSON' and 20 + json_bytes + 8 <= len(data)
    gltf = json.loads(data[20:20 + json_bytes])
    binary_bytes, binary_kind = struct.unpack_from('<I4s', data, 20 + json_bytes)
    binary_start = 28 + json_bytes
    assert binary_kind == b'BIN\x00' and binary_start + binary_bytes == len(data)
    return gltf, data[binary_start:]


def add_owner_output(owned_outputs, relative, expected_sha256):
    path = ROOT / relative
    assert path.is_relative_to(ROOT / 'game/assets/art')
    assert path.is_file() and not path.is_symlink()
    assert hashlib.sha256(path.read_bytes()).hexdigest() == expected_sha256, relative
    assert path not in owned_outputs, 'duplicate exact art-owner output ownership: ' + relative
    owned_outputs.add(path)
    return path


def validate_intake_runtime_owner(owned_outputs):
    contract_path = ROOT / INTAKE_RUNTIME_CONTRACT
    contract_bytes = contract_path.read_bytes()
    assert hashlib.sha256(contract_bytes).hexdigest() == INTAKE_RUNTIME_CONTRACT_SHA256
    contract = json.loads(contract_bytes)
    assert contract['schema'] == 'null-choir-intake-native-chapter-v1'
    assert contract['runtime_file'] == INTAKE_RUNTIME_OUTPUT
    assert contract['runtime_dimensions'] == [1280, 720]
    assert contract['runtime_sha256'] == '53aa3e20713d71852e7865c7522e0ed2c25b2f733817a057419f29e11b4fecff'
    assert contract['master_dimensions'] == [8192, 4608] and contract['master_png_depth'] == 16
    assert contract['scope'].startswith('Only Intake chapter consumer;')
    receipt_path = ROOT / 'source/art/chapter-native-v1/intake/NATIVE-RENDER-RECEIPT.json'
    assert hashlib.sha256(receipt_path.read_bytes()).hexdigest() == 'bf2894f50d030e7e29e981cf292f0b04a57fc3052bc7dd2d0853cf15cda5406f'
    receipt = json.loads(receipt_path.read_text())
    assert receipt['schema'] == 'null-choir-intake-native-tiled-render-v1'
    assert receipt['status'] == 'NATIVE_TILES_RENDERED_AND_STITCHED'
    assert receipt['scene_file'] == 'intake-master-v16.blend'
    assert receipt['scene_sha256'] == contract['editable_inputs'][0]['sha256']
    assert receipt['render_recipe_sha256'] == contract['editable_inputs'][1]['sha256']
    assert receipt['render_size'] == [8192, 4608] and receipt['tile_count'] == 16
    assert receipt['each_final_pixel_copied_exactly_once'] is True
    assert receipt['core_coverage_proof']['every_final_pixel_copied_exactly_once'] is True
    assert receipt['no_resize_or_resample'] is True
    assert receipt['stitched_images'][0] == {
        'file': 'intake-native-8192x4608.png', 'bytes': 137468043,
        'sha256': contract['master_sha256']}
    expected_inputs = [
        ('source/art/chapter-native-v1/intake/intake-master-v16.blend', 'a808d3f5c7d96615752500eb891af469f35bb72d01d0b260ce8e00c2a227ae9b'),
        ('tools/render_intake_chapter_tiled_v16.py', '02e88bbb2a8f9cb42088d44c4b6c9da0d134858f9b89c4c7657d8c308d49fa24'),
        ('tools/build_intake_chapter_runtime.py', '9827c6e14b340ec044ec8480b8cb7e8b4e92ae84805387d101f197b5d0e90f06'),
        ('source/art/chapter-native-v1/intake/materials-v12/myocardium-albedo-v1.png', '2d4126412fd5ce742567571ea9c0d0c0e05930fce752ef46906866d34e7279cb'),
        ('source/art/chapter-native-v1/intake/materials-v12/membrane-albedo-v1.png', 'fc912523c0f2991a1a3ae111b02ee4c9184811263f2a7e0ba19cfa1886bcd23b'),
        ('source/art/chapter-native-v1/intake/NATIVE-RENDER-RECEIPT.json', 'bf2894f50d030e7e29e981cf292f0b04a57fc3052bc7dd2d0853cf15cda5406f'),
    ]
    # Preserve the published contract's exact scene, producer and texture inputs.
    assert [(row['path'], row['sha256']) for row in contract['editable_inputs']] == expected_inputs
    for relative, digest in expected_inputs:
        assert hashlib.sha256((ROOT / relative).read_bytes()).hexdigest() == digest, relative
    runtime = add_owner_output(owned_outputs, INTAKE_RUNTIME_OUTPUT, contract['runtime_sha256'])
    raw = runtime.read_bytes()
    assert raw[:8] == b'\x89PNG\r\n\x1a\n' and raw[12:16] == b'IHDR'
    assert struct.unpack('>II', raw[16:24]) == (1280, 720) and raw[24] == 8 and raw[25] == 2


def validate_intake_component_owners(owned_outputs):
    for component in INTAKE_COMPONENT_OWNERS.values():
        source = ROOT / component['source']
        recipe = ROOT / component['recipe']
        source_bytes, recipe_bytes = source.read_bytes(), recipe.read_bytes()
        assert source_bytes[:7] == b'BLENDER' and not source.is_symlink()
        assert hashlib.sha256(source_bytes).hexdigest() == component['source_sha256'], component['source']
        assert hashlib.sha256(recipe_bytes).hexdigest() == component['recipe_sha256'], component['recipe']
        recipe_text = recipe_bytes.decode('utf-8')
        assert component['source'] in recipe_text and component['output'] in recipe_text
        output = add_owner_output(owned_outputs, component['output'], component['output_sha256'])
        gltf, binary = parse_glb(output.read_bytes())
        assert gltf['asset']['version'] == '2.0' and gltf.get('meshes') and gltf.get('materials')
        assert gltf.get('buffers') and all('uri' not in row for row in gltf['buffers'])
        assert not gltf.get('images'), 'these Intake service GLBs are geometry/material-only'
        scene = gltf['scenes'][gltf.get('scene', 0)]
        assert scene['name'] == component['scene_name']
        extras = scene.get('extras', {})
        if component['family'] is not None:
            assert extras.get('nc_asset_family') == component['family']
            assert extras.get('nc_source_recipe') == component['recipe']
        assert binary and all('POSITION' in primitive['attributes']
                              for mesh in gltf['meshes'] for primitive in mesh['primitives'])


def validate_red_door_v8_owner(owned_outputs):
    provenance_path = ROOT / RED_DOOR_V8_PROVENANCE
    provenance_bytes = provenance_path.read_bytes()
    assert hashlib.sha256(provenance_bytes).hexdigest() == RED_DOOR_V8_PROVENANCE_SHA256
    provenance = json.loads(provenance_bytes)
    assert provenance['asset_id'] == 'red_door_bay_v8'
    assert provenance['builder'] == RED_DOOR_V8_RECIPE
    assert provenance['editable_source'] == RED_DOOR_V8_SOURCE
    assert provenance['runtime_asset'] == RED_DOOR_V8_OUTPUT
    assert provenance['source_sha256'] == RED_DOOR_V8_SOURCE_SHA256
    assert provenance['runtime_sha256'] == RED_DOOR_V8_OUTPUT_SHA256
    assert provenance['reference_role'] == 'visual design reference only; no projected image or copied full-scene geometry'
    assert provenance['opaque_only'] is True
    assert provenance['lights_cameras_collisions_animations'] == 'none'
    assert provenance['embedded_surface_images'] == [
        {'name': 'WornSteel', 'size_px': [128, 128], 'packed': True},
        {'name': 'ColdEnamel', 'size_px': [128, 128], 'packed': True},
        {'name': 'MachineGreen', 'size_px': [128, 128], 'packed': True},
    ]
    recipe = ROOT / RED_DOOR_V8_RECIPE
    source = ROOT / RED_DOOR_V8_SOURCE
    assert hashlib.sha256(recipe.read_bytes()).hexdigest() == RED_DOOR_V8_RECIPE_SHA256
    recipe_text = recipe.read_text()
    assert 'SOURCE_BLEND = SOURCE / "red_door_service_bay_v8.blend"' in recipe_text
    assert RED_DOOR_V8_OUTPUT in recipe_text
    source_bytes = source.read_bytes()
    assert (source_bytes[:7] == b'BLENDER' or source_bytes[:4] == b'\x28\xb5\x2f\xfd')
    assert not source.is_symlink() and hashlib.sha256(source_bytes).hexdigest() == RED_DOOR_V8_SOURCE_SHA256
    glb = add_owner_output(owned_outputs, RED_DOOR_V8_OUTPUT, RED_DOOR_V8_OUTPUT_SHA256)
    gltf, binary = parse_glb(glb.read_bytes())
    assert gltf['asset']['version'] == '2.0' and gltf.get('materials')
    assert all('uri' not in row for row in gltf['buffers'])
    images = gltf.get('images', [])
    assert len(images) == 3 and {row.get('name') for row in images} == set(RED_DOOR_V8_TEXTURES)
    for image in images:
        name = image['name']
        texture = RED_DOOR_V8_TEXTURES[name]
        view = gltf['bufferViews'][image['bufferView']]
        start = view.get('byteOffset', 0)
        embedded = binary[start:start + view['byteLength']]
        assert image.get('mimeType') == 'image/png' and len(embedded) == view['byteLength']
        assert hashlib.sha256(embedded).hexdigest() == texture['sha256'], name
        output = add_owner_output(owned_outputs, texture['path'], texture['sha256'])
        raw = output.read_bytes()
        assert raw == embedded, 'extracted texture must exactly match the committed GLB image'
        assert raw[:8] == b'\x89PNG\r\n\x1a\n' and raw[12:16] == b'IHDR'
        width, height, depth, color, compression, filtering, interlace = struct.unpack('>IIBBBBB', raw[16:29])
        assert (width, height, depth, color, compression, filtering, interlace) == (128, 128, 8, 2, 0, 0, 0)


# Closed forward-repaired producers; retained pins are independent of current files.
FORWARD_GENERATIONS = {'tools/build_ammo_vfx.py': {'4988b1eab654935fd66dc8aeb143dcc33c01da4e633a8ec39df0112458edbd2d': {'tools/build_art.py': '285c99ece27a834e912e90f9c5d07ca4b2f8392a1045a1c089c7aa4fb5b8f581'}}, 'tools/build_cathedral_kit.py': {'efaa56020fac52f067ad295e64728cc794353242a3904ac0b5426dc6b19707c0': {'tools/build_art.py': '285c99ece27a834e912e90f9c5d07ca4b2f8392a1045a1c089c7aa4fb5b8f581', 'tools/share_cathedral_atlas.py': '8bb7efbc52b46d3b4ed7bb18ea9bb0204efff9fcdfe81ae1973219bdf28c65fa'}}, 'tools/build_hud_art.py': {'c224381a98b316b7d41d5c77d0f95f9f3bbea061a99eaa3d56d6bdce6ad25a26': {'tools/build_art.py': '285c99ece27a834e912e90f9c5d07ca4b2f8392a1045a1c089c7aa4fb5b8f581'}}, 'tools/build_shot_travel.py': {'38d64a2f322c929fa95c139b8ab5daa071af5748843eda0965f1e8ed38056df2': {'tools/build_art.py': '285c99ece27a834e912e90f9c5d07ca4b2f8392a1045a1c089c7aa4fb5b8f581', 'tools/build_ammo_vfx.py': '4988b1eab654935fd66dc8aeb143dcc33c01da4e633a8ec39df0112458edbd2d', 'tools/shot_atlas.py': 'f1c10eeac809d18e8eb6a8e4d5a96ec8d7b996286b8631a9779df4f377fe06e0'}}}


def validate_forward_recipe(root, entry):
    script = entry['provenance']['authoring_script']
    retained = FORWARD_GENERATIONS[script]
    inventory = next(iter(retained.values()))
    current = hashlib.sha256((ROOT / script).read_bytes()).hexdigest()
    dependencies = {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in inventory}
    generations = {**retained, current: dependencies}
    assert entry['recipe_sha256'] in generations, 'trusted forward recipe generation'
    assert entry['recipe_dependencies'] == generations[entry['recipe_sha256']], 'forward helper pins'
    validate_recipe(root, entry, script, inventory)


def world_geometry(gltf, binary):
    """Read the real exported vertices, not just the manifest's claimed bounds."""
    points, triangles, materials = [], 0, []
    seen = set()

    def walk(index, parent_scale, parent_offset):
        nonlocal triangles
        assert type(index) is int and 0 <= index < len(gltf['nodes']) and index not in seen
        seen.add(index)
        node = gltf['nodes'][index]
        assert 'matrix' not in node
        assert node.get('rotation', [0, 0, 0, 1]) == [0, 0, 0, 1]
        scale, offset = node.get('scale', [1] * 3), node.get('translation', [0] * 3)
        assert len(scale) == len(offset) == 3
        assert all(type(v) in (int, float) and math.isfinite(v) for v in (*scale, *offset))
        offset = [parent_offset[i] + parent_scale[i] * offset[i] for i in range(3)]
        scale = [parent_scale[i] * scale[i] for i in range(3)]
        for child in node.get('children', []):
            walk(child, scale, offset)
        if 'mesh' not in node:
            return
        assert not node.get('children')
        primitives = gltf['meshes'][node['mesh']]['primitives']
        assert len(primitives) == 1, 'runtime mesh must be merged by material'
        for primitive in primitives:
            a = gltf['accessors'][primitive['attributes']['POSITION']]
            view = gltf['bufferViews'][a['bufferView']]
            assert a['componentType'] == 5126 and a['type'] == 'VEC3'
            start = view.get('byteOffset', 0) + a.get('byteOffset', 0)
            for i in range(a['count']):
                p = struct.unpack_from('<3f', binary, start + i * view.get('byteStride', 12))
                points.append(tuple(p[j] * scale[j] + offset[j] for j in range(3)))
            triangles += gltf['accessors'][primitive['indices']]['count'] // 3
            materials.append(primitive['material'])
    for index in gltf['scenes'][gltf.get('scene', 0)].get('nodes', []):
        walk(index, [1] * 3, [0] * 3)
    assert seen == set(range(len(gltf['nodes']))), 'inactive exported nodes'
    assert len(materials) == len(set(materials)), 'one runtime mesh per material'
    return points, triangles


def png(path):
    data = path.read_bytes()
    assert data[:8] == b'\x89PNG\r\n\x1a\n', path
    pos, compressed, size = 8, bytearray(), None
    while pos < len(data):
        length = struct.unpack_from('>I', data, pos)[0]
        kind, payload = data[pos + 4:pos + 8], data[pos + 8:pos + 8 + length]
        crc = struct.unpack_from('>I', data, pos + 8 + length)[0]
        assert zlib.crc32(kind + payload) & 0xffffffff == crc, path
        if kind == b'IHDR':
            w, h, depth, color, compression, filtering, interlace = struct.unpack('>IIBBBBB', payload)
            assert (depth, color, compression, filtering, interlace) == (8, 6, 0, 0, 0), path
            size = (w, h)
        elif kind == b'IDAT':
            compressed.extend(payload)
        pos += 12 + length
        if kind == b'IEND':
            assert length == 0 and pos == len(data), 'PNG closure'
            break
    assert size, path
    w, h = size
    raw, stride = zlib.decompress(compressed), w * 4
    assert len(raw) == h * (stride + 1), path
    # The source-owned PNG writer emits unfiltered RGBA rows.
    assert all(raw[y * (stride + 1)] == 0 for y in range(h)), path
    rows = [raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)] for y in range(h)]
    return size, b''.join(rows)


def check_skin_bell_dimensions(declared, measured):
    assert len(declared) == len(measured) == 3
    assert all(type(v) in (int, float) and 0 < v <= cap + .003
               for v, cap in zip(measured, (6.48, 6.48, 8.2)))
    assert all(type(v) in (int, float) and abs(v - w) <= .002
               for v, w in zip(declared, measured))


def check_skin_bell_v2(a):
    assert a['id'] == 'skin_bell', 'v2 bell contract is identity-specific'
    script = 'tools/build_skin_bell_v2.py'
    dependencies = ['tools/art_recipe.py']
    if a['recipe_sha256'] != 'e3e577b19a0e5dd34648511c639b79e664c66c23ce15329c66b9b8b8103c146e':
        assert a['recipe_sha256'] == hashlib.sha256((ROOT / script).read_bytes()).hexdigest(), 'trusted bell generation'
        dependencies.append('tools/build_art.py')
    validate_recipe(ROOT, a, script, dependencies)
    assert a['provenance']['method'] == 'original image-derived editable geometry and authored opaque pixel atlas'
    assert a['source'] == 'source/art/skin_bell_v2.blend'
    source = ROOT / a['source']
    data = source.read_bytes()
    assert hashlib.sha256(data).hexdigest() == a['source_sha256']
    assert data[:7] == b'BLENDER'
    assert a['loop_id'] == 'intake_loop_bell'
    assert a['origin'] == 'ground-centered at Blender (0,0,0); GLB Y up'
    size = a['physical_bounds_m']['size']
    check_skin_bell_dimensions(size, size)
    references = [
        {'path': 'source/art/references/skin-bell-v2.png',
         'sha256': '93a7a08843e1cf8414c93513892f5ac621c4469095fd0a86f468adb0987d43be'},
        {'path': 'source/art/references/skin-bell-material-v3.png',
         'sha256': 'eed15e41ba0bf85de489dbe4e25364324e8ead8e33a333182edeca89077b6ac7'}]
    assert a['provenance']['references'] == references
    assert a['provenance']['reference_sha256'] == references[0]['sha256']
    assert a['provenance']['material_reference_sha256'] == references[1]['sha256']
    assert a['provenance']['reference_is_not_runtime_texture'] is True
    for reference in references:
        assert hashlib.sha256((ROOT / reference['path']).read_bytes()).hexdigest() == reference['sha256']
    assert len(a['outputs']) == 1 and a['outputs'][0]['path'] == 'game/assets/art/world/skin_bell.glb'
    output = a['outputs'][0]
    data = (ROOT / output['path']).read_bytes()
    assert len(data) == output['bytes'] and hashlib.sha256(data).hexdigest() == output['sha256']



def check_nursery_v2(a, blob):
    assert a['id'] == 'nursery_gestation_engine'
    assert all(type(a[key]) is int for key in ['source_mesh_count', 'source_hierarchy_groups', 'triangles', 'runtime_mesh_nodes', 'material_count'])
    script = 'tools/build_nursery_gestation_v2.py'
    validate_recipe(ROOT, a, script, ['tools/build_art.py', 'tools/art_recipe.py'])
    recipe = runpy.run_path(str(ROOT / script))  # Current trusted pure geometry only; no archive execution.
    current_dependencies = {key: recipe['PINS'][key] for key in ['tools/build_art.py', 'tools/art_recipe.py']}
    generations = {'21431dbcef8a2105844aed82c24f8e9a7b65d14b2208dbb3cae815f6f410d883': {'tools/build_art.py': '285c99ece27a834e912e90f9c5d07ca4b2f8392a1045a1c089c7aa4fb5b8f581', 'tools/art_recipe.py': '32af173a8db24be0068ba3043990e3cc950de546bc1079dc635dc1af0cedcbf6'},
                   hashlib.sha256((ROOT / script).read_bytes()).hexdigest(): current_dependencies}
    generations['42e03bc2565796cc4fbaba395190a5d74e6dcc0b624b4fd2eae2d177b00d7bec'] = generations['21431dbcef8a2105844aed82c24f8e9a7b65d14b2208dbb3cae815f6f410d883']
    assert a['recipe_sha256'] in generations, 'trusted nursery generation'
    assert a['recipe_dependencies'] == generations[a['recipe_sha256']], 'nursery helper pins'
    for logical, digest in recipe['PINS'].items():
        if logical in current_dependencies:
            resolve_recipe(ROOT, logical, a['recipe_dependencies'][logical])
        elif logical.startswith('tools/'):
            resolve_recipe(ROOT, logical, digest)
        else:
            assert hashlib.sha256((ROOT / logical).read_bytes()).hexdigest() == digest
    assert a['source'] == 'source/art/nursery_gestation_engine_v2.blend'
    assert a['provenance']['image_derived'] is True
    original = {'path': 'source/art/nursery_gestation_engine.blend',
                'sha256': recipe['PINS']['source/art/nursery_gestation_engine.blend']}
    assert a['provenance']['original_source'] == original
    refs = [
        {'path': 'source/art/references/nursery-transparent-v2.png', 'sha256': recipe['REFERENCE_SHA']},
        {'path': 'source/art/references/nursery-membrane-wrap-v1.png', 'sha256': 'bd32fcb9a7019745663536466fa16d5daa6b74b55a62829175962f219f8bdfe0'},
        {'path': 'source/art/references/nursery-material-atlas-v2.png', 'sha256': recipe['MATERIAL_SHA']}]
    assert a['provenance']['references'] == refs
    assert a['provenance']['geometry_reference_sha256'] == refs[1]['sha256']
    assert a['provenance']['material_reference_sha256'] == refs[2]['sha256']
    for ref in refs:
        assert hashlib.sha256((ROOT / ref['path']).read_bytes()).hexdigest() == ref['sha256']
    geometry = recipe['geometry_report'](recipe['build_parts']())
    assert a['source_mesh_count'] == geometry['editable_meshes'] == 231
    assert a['source_hierarchy_groups'] == 4
    assert a['assembly_names'] == ['Editable architecture', 'Editable vessel', 'Editable anatomy', 'Editable controls']
    assert len(a['outputs']) == 1 and a['outputs'][0]['path'] == 'game/assets/art/world/nursery_gestation_engine.glb'
    output = a['outputs'][0]
    assert len(blob) == output['bytes'] < 1813732 and hashlib.sha256(blob).hexdigest() == output['sha256']
    low, high = geometry['bounds']
    for key, expected in [('min', low), ('max', high), ('size', [high[i]-low[i] for i in range(3)])]:
        declared = a['physical_bounds_m'][key]
        assert type(declared) is list and len(declared) == 3
        assert all(type(v) in (int, float) and abs(v-w) <= .002 for v, w in zip(declared, expected))
    y_up = [[low[0], low[2], -high[1]], [high[0], high[2], -low[1]]]
    report = recipe['inspect_glb'](blob, y_up)
    assert report['triangles'] == a['triangles'] == geometry['triangles'] <= 20000
    assert report['groups'] == a['runtime_mesh_nodes'] == a['material_count'] == 5
    assert a['texture_dependencies'] == {}, 'runtime atlas is embedded, not duplicated'
    doc, binary = recipe['unpack_glb'](blob)
    view = doc['bufferViews'][doc['images'][0]['bufferView']]
    offset = view.get('byteOffset', 0)
    atlas = binary[offset:offset + view['byteLength']]
    assert a['atlas']['embedded'] is True
    assert a['atlas'] == {'embedded': True, 'size': [512, 512],
                          'sha256': hashlib.sha256(atlas).hexdigest(), 'sampling': 'nearest/no-mip'}


def check():
    path = ROOT / 'source/art/manifest.json'
    assert path.is_file(), 'required art manifest absent (intended RED)'
    manifest = json.loads(path.read_text())
    assert manifest['schema_version'] == 1
    assets = manifest['assets']
    assert {a['id'] for a in assets} == EXPECTED, 'eight markers, original assets, all56 religious pieces, eight native late combat identities and four atmosphere modules required (intended RED)'
    assert len(assets) == len(EXPECTED)
    import test_marker_art as marker
    marker.validate_main_entries(assets)
    import test_marker_identity_artifact as identities
    identities.check(ROOT)
    assert len(manifest['palette']) >= 4
    owned_outputs = set()
    scenery_bytes = foundry_bytes = processional_bytes = atmosphere_bytes = 0
    religious_bytes = dict.fromkeys(RELIGIOUS_SETS, 0)
    for a in assets:
        nursery_v2 = a['id'] == 'nursery_gestation_engine' and a['provenance']['authoring_script'] == 'tools/build_nursery_gestation_v2.py'
        skin_bell_v2 = a['id'] == 'skin_bell' and a['provenance']['authoring_script'] == 'tools/build_skin_bell_v2.py'
        if a['id'] in MARKERS:
            marker.validate_lineage(a)
        elif a['id'] in MARKER_IDENTITIES:
            pass  # The complete identity family was checked above.
        elif a['id'] == 'marker_glyphs':
            from test_marker_glyph_artifact import validate_entry
            validate_entry(a, ROOT, ROOT)
        elif skin_bell_v2:
            check_skin_bell_v2(a)
        else:
            assert a['provenance']['method'] == ('original primitive Blender geometry and editable procedural material nodes' if a['id']=='rivet_pistol' and a['provenance']['authoring_script']=='tools/build_rivet_pistol_v2.py' else 'Original modeled geometry and deterministic authored texture atlas' if a['id'] in CATHEDRAL else 'original sculpted Blender geometry, native CPU orthographic render' if a['id']=='hud_kit' else 'original editable Blender geometry and packed authored PBR textures' if a['id']=='conduit' else 'original Blender geometry and authored pixel textures')
        resolve_recipe(ROOT, a['provenance']['authoring_script'], a['recipe_sha256'])
        for helper, digest in a.get('recipe_dependencies', {}).items():
            resolve_recipe(ROOT, helper, digest)
        if a['id']=='rivet_pistol' and a['provenance']['authoring_script']=='tools/build_rivet_pistol_v2.py':
            validate_recipe(ROOT, a, 'tools/build_rivet_pistol_v2.py', ['tools/build_art.py'])
            assert a['source']=='source/art/rivet_pistol_v2.blend' and a['frames']==['idle','fire','recover']
            assert a['provenance']['references']==[{'path':'source/art/references/rivet-pistol-reference-v2.png', 'sha256':'246d6f6b39d252115465feac28832664285686567f1612db9df9301cfeff8e15'}]
            for reference in a['provenance']['references']:
                assert hashlib.sha256((ROOT/reference['path']).read_bytes()).hexdigest()==reference['sha256']
        if a['id'] == 'conduit':
            validate_recipe(ROOT, a, 'tools/build_conduit_art.py', ['tools/build_art.py'])
            references = runpy.run_path(str(ROOT / 'tools/build_conduit_art.py'))['REFERENCE_PINS']
            assert a['provenance']['references'] == [{'path': 'source/art/references/' + name, 'sha256': pin}
                                                    for name, pin in references.items()]
            for reference in a['provenance']['references']:
                assert hashlib.sha256((ROOT / reference['path']).read_bytes()).hexdigest() == reference['sha256']
        source = ROOT / a['source']
        assert source.is_relative_to(ROOT / 'source/art') and source.suffix == '.blend'
        assert source.is_file() and (skin_bell_v2 or source.read_bytes()[:7] == b'BLENDER'), a['id']
        assert hashlib.sha256(source.read_bytes()).hexdigest() == a['source_sha256'], a['id']
        if a['id'] in LATE_COMBAT:
            recipe = 'tools/build_late_combat_art.py'
            assert a['provenance']['authoring_script'] == recipe
            assert set(a['recipe_dependencies']) == set(('tools/build_art.py', 'tools/build_foundry_art.py', 'tools/build_processional_art.py', 'tools/build_religious_art.py'))
            assert len(a['reference_images']) == 1
            reference = a['reference_images'][0]
            assert (ROOT / reference['path']).resolve().is_relative_to((ROOT / 'source/art/references').resolve())
            assert hashlib.sha256((ROOT / reference['path']).read_bytes()).hexdigest() == reference['sha256']
            assert a['pose_collections'] == a['frames'] and set(a['pose_mesh_counts']) == set(a['frames'])
            assert all(count >= 50 for count in a['pose_mesh_counts'].values())
            cap = 18000 if a['id'] in LATE_WEAPONS else 24000 if a['id'] in LATE_BOSSES else 16000
            assert set(a['pose_triangles']) == set(a['frames']) and all(0 < count <= cap for count in a['pose_triangles'].values())
        if a['id'] in PROCESSIONAL_ASSETS:
            recipe = 'tools/build_processional_art.py'
            assert a['provenance']['authoring_script'] == recipe
            assert set(a['recipe_dependencies']) == set(('tools/build_art.py', 'tools/build_foundry_art.py'))
        for output in a['outputs']:
            file = ROOT / output['path']
            assert file.is_relative_to(ROOT / 'game/assets/art')
            assert file.is_file(), file
            assert file not in owned_outputs, file
            owned_outputs.add(file)
            assert hashlib.sha256(file.read_bytes()).hexdigest() == output['sha256'], file
            if file.suffix == '.png':
                size, pixels = png(file)
                assert list(size) == output['dimensions'], file
                if a['id'] in ('crawler', 'worker', 'impact_tool', 'rivet_pistol', 'caster', 'scattergun') or a['id'] in LATE_COMBAT:
                    assert 0 in pixels[3::4] and 255 in pixels[3::4], file
                    assert set(pixels[3::4]) == {0, 255}, 'sprite edges must be pixel-crisp'
                    cw, ch = a['cell_size']
                    enemy = a['id'] in ('crawler', 'worker', 'caster') or a['id'] in LATE_ROLES | LATE_BOSSES
                    rows = len(a['frames']) if enemy else 1
                    assert size == (a['columns'] * cw, rows * ch)
                    assert a['filter'] == 'nearest'
                    assert a['origin_px'] == ([cw // 2, ch - 8] if enemy else [160, 200])
                    cells = []
                    for frame in range(rows):
                        for column in range(a['columns']):
                            cell = b''.join(pixels[((frame * ch + y) * size[0] + column * cw) * 4:((frame * ch + y) * size[0] + (column + 1) * cw) * 4] for y in range(ch))
                            assert sum(v != 0 for v in cell[3::4]) >= 80, (a['id'], column, frame)
                            if enemy:
                                bottom = max(y for y in range(ch) if any(cell[(y * cw + x) * 4 + 3] for x in range(cw)))
                                assert bottom == (247 if a['id'] in LATE_BOSSES else 119), 'every enemy pose must meet its documented baseline'
                            cells.append(cell)
                    if enemy:
                        for column in range(a['columns']):
                            assert len(set(cells[column::a['columns']])) == rows, 'enemy poses cannot be duplicate cells'
                        if a['id'] == 'caster' or a['id'] in LATE_ROLES | LATE_BOSSES:
                            assert len(set(cells)) == 40, 'all caster directions and poses must be distinct'
                            for cell in cells[-8:]:
                                top = min(y for y in range(ch) if any(cell[(y * cw + x) * 4 + 3] for x in range(cw)))
                                assert top >= ch // 2, 'dead character must visibly collapse'
                    else:
                        if a['id'] == 'scattergun' or a['id'] in LATE_WEAPONS:
                            assert not any(pixels[3:24 * size[0] * 4:4]), 'scattergun must stay below central aim'
                        assert len(set(cells)) == len(a['frames']), 'weapon poses cannot be duplicate cells'
                    if a['id'] in LATE_COMBAT:
                        byte_cap = 256*1024 if a['id'] in LATE_WEAPONS else 2*1024*1024 if a['id'] in LATE_BOSSES else 512*1024
                        assert file.stat().st_size == output['bytes'] <= byte_cap
            elif file.suffix == '.glb':
                assert 'gltf/embedded_image_handling=3' in file.with_suffix('.glb.import').read_text(), 'Godot must keep authored images embedded'
                data = file.read_bytes()
                magic, version, length = struct.unpack_from('<4sII', data)
                assert (magic, version, length) == (b'glTF', 2, len(data)), file
                n, kind = struct.unpack_from('<I4s', data, 12)
                assert kind == b'JSON'
                gltf = json.loads(data[20:20 + n])
                assert gltf['asset']['version'] == '2.0' and gltf.get('meshes') and gltf.get('nodes'), file
                assert gltf.get('materials') and gltf.get('buffers'), file
                assert all('uri' not in buf for buf in gltf['buffers']), 'GLB must be self-contained'
                for mesh in gltf['meshes']:
                    for primitive in mesh['primitives']:
                        assert 'POSITION' in primitive['attributes']
                assert a['triangles'] < 50000 and a['physical_bounds_m']['size'][2] > 0, a['id']
                if a['id'] == 'ossuary_living_buttress':
                    import sys
                    sys.path.insert(0, str(ROOT))
                    from tools.ossuary_buttress_contract import validate_entry
                    validate_entry(ROOT, a)
                if a['id'] in MARKERS | MARKER_IDENTITIES:
                    marker.validate_model(*marker.read_model(data), a)
                if a['id'] in SCENERY:
                    if any(a['id'] in pieces for pieces in RELIGIOUS_SETS.values()):
                        level = a['level_id']
                        assert level in RELIGIOUS_SETS and a['id'] in RELIGIOUS_SETS[level]
                        traditions = RELIGIOUS_SETS[level]
                        religious_bytes[level] += len(data)
                        recipe = {'intake': 'tools/build_religious_art.py', 'foundry': 'tools/build_religious_foundry_art.py',
                                  'processional': 'tools/build_religious_processional_art.py',
                                  **dict.fromkeys(('reliquary', 'nursery', 'ossuary', 'inversion', 'heart'), 'tools/build_religious_late_art.py')}[level]
                        if nursery_v2:
                            check_nursery_v2(a, data)
                            recipe = 'tools/build_nursery_gestation_v2.py'
                        assert a['provenance']['authoring_script'] == recipe
                        helpers = ['tools/build_art.py', 'tools/build_foundry_art.py']
                        if level != 'intake':
                            helpers.append('tools/build_religious_art.py')
                        if level not in ('intake', 'foundry'):
                            helpers.extend(['tools/build_processional_art.py', 'tools/build_religious_foundry_art.py'])
                        if nursery_v2: helpers = ['tools/build_art.py', 'tools/art_recipe.py']
                        assert set(a['recipe_dependencies']) == set(helpers)
                        assert a['tradition_aesthetic'] == traditions[a['id']] and a['level_id'] == level
                        assert a['loop_id'] == {'reliquary_face_halo': 'reliquary_loop_halo',
                                                'reliquary_memory_wheel': 'reliquary_loop_wheel',
                                                'nursery_gestation_engine': 'nursery_loop_gestation', 'nursery_seed_orrery': 'nursery_loop_seeds',
                                                'ossuary_rib_bridge': 'ossuary_loop_transport', 'ossuary_bone_mandala': 'ossuary_loop_mandala',
                                                'inversion_surgical_cradle': 'inversion_loop_clamps', 'inversion_tilted_gyroscope': 'inversion_loop_gyroscope',
                                                'heart_mouth_restraint': 'heart_loop_restraint', 'heart_pulse_mandala': 'heart_loop_pulse'}.get(a['id'])
                        assert a['triangles'] <= 30000 and a['source_hierarchy_groups'] >= 4
                        assert len(set(a['assembly_names'])) == a['source_hierarchy_groups']
                        assert a['facing'] == 'front Blender -Y; exported Godot +Z'
                        assert a['reference_images']
                        for reference in a['reference_images']:
                            path = ROOT / reference['path']
                            assert path.resolve().is_relative_to((ROOT / 'source/art/references').resolve())
                            assert hashlib.sha256(path.read_bytes()).hexdigest() == reference['sha256']
                        assert gltf.get('images') and all('bufferView' in im and 'uri' not in im for im in gltf['images'])
                    elif a['id'] in ATMOSPHERE:
                        atmosphere_bytes += len(data)
                        recipe = 'tools/build_world_atmosphere_art.py'
                        assert a['provenance']['authoring_script'] == recipe
                        assert set(a['recipe_dependencies']) == set(('tools/build_art.py', 'tools/build_foundry_art.py', 'tools/build_religious_art.py'))
                        assert a['level_id'] == a['id'].split('_', 1)[0] and a['loop_id'] is None
                        assert a['triangles'] <= 22000 and a['runtime_mesh_nodes'] <= 5 and a['material_count'] <= 5
                        assert a['source_hierarchy_groups'] >= 4 and len(set(a['assembly_names'])) == a['source_hierarchy_groups']
                        assert len(data) == output['bytes'] < 2 * 1024 * 1024
                        assert a['facing'] == 'front Blender -Y; exported Godot +Z' and a['collision'].startswith('none;')
                        expected_reference = ('source/art/references/inversion-cavity-02.png',
                                              '8f3363b3643660733b13e4b76ee9029ccdfa088a97191a106c68248ce7da125e') if a['id'] == 'inversion_cosmic_membrane' else (
                                              'source/art/references/world-polish-late-01.png',
                                              'f779257d54a32b0d702193b79beceee63df0d96b54f2988a5899e457670dc9a7')
                        assert a['reference_images'] == [{'path': expected_reference[0], 'sha256': expected_reference[1]}]
                        for reference in a['reference_images']:
                            assert hashlib.sha256((ROOT / reference['path']).read_bytes()).hexdigest() == reference['sha256']
                        assert gltf.get('images') and all('bufferView' in im and 'uri' not in im for im in gltf['images'])
                        assert not gltf.get('cameras') and not gltf.get('animations') and not gltf.get('skins')
                        assert 'KHR_lights_punctual' not in gltf.get('extensionsUsed', [])
                        assert all(s.get('magFilter') == 9728 and s.get('minFilter') in (9728, 9984) for s in gltf['samplers'])
                    elif a['id'] in FOUNDRY:
                        foundry_bytes += len(data)
                        recipe = 'tools/build_foundry_art.py'
                        assert a['provenance']['authoring_script'] == recipe
                        assert set(a['recipe_dependencies']) == {'tools/build_art.py'}
                        assert a['triangles'] <= 30000 and a['source_mesh_count'] >= 100
                        assert a['loop_id'] == ('foundry_loop_furnace' if a['id'] == 'vertebral_furnace' else 'foundry_loop_crucible')
                        assert gltf.get('images') and all('bufferView' in im and 'uri' not in im for im in gltf['images'])
                    elif a['id'] in PROCESSIONAL:
                        processional_bytes += len(data)
                        assert a['triangles'] <= 30000 and a['source_mesh_count'] >= 100
                        assert a['source_hierarchy_groups'] >= 4, 'editable hero assemblies required'
                        assert a['loop_id'] == ('processional_loop_organ' if a['id'] == 'walking_bone_organ' else 'processional_loop_palanquin')
                        assert a['facing'] == 'front Blender -Y; exported Godot +Z'
                        assert gltf.get('images') and all('bufferView' in im and 'uri' not in im for im in gltf['images'])
                    else:
                        scenery_bytes += len(data)
                        assert a['provenance']['authoring_script'] == ('tools/build_skin_bell_v2.py' if skin_bell_v2 else 'tools/build_art.py')
                    binary_size, binary_kind = struct.unpack_from('<I4s', data, 20 + n)
                    assert binary_kind == b'BIN\x00'
                    points, triangles = world_geometry(gltf, data[28 + n:28 + n + binary_size])
                    assert triangles == a['triangles'] and triangles < 50000, a['id']
                    assert len(gltf['meshes']) == a['runtime_mesh_nodes'] <= 7
                    assert len(gltf['materials']) == a['material_count']
                    lo = [min(p[i] for p in points) for i in range(3)]
                    hi = [max(p[i] for p in points) for i in range(3)]
                    # Convert Y-up GLB bounds back to Blender XYZ for manifest parity.
                    actual_lo, actual_hi = [lo[0], -hi[2], lo[1]], [hi[0], -lo[2], hi[1]]
                    for key, values in [('min', actual_lo), ('max', actual_hi)]:
                        assert all(abs(v - w) <= .002 for v, w in zip(values, a['physical_bounds_m'][key])), (a['id'], key)
                    size = [actual_hi[i] - actual_lo[i] for i in range(3)]
                    if skin_bell_v2: check_skin_bell_dimensions(a['physical_bounds_m']['size'], size)
                    assert all(v <= cap + .003 for v, cap in zip(size, SCENERY[a['id']])), (a['id'], size)
                    assert -.002 <= lo[1] <= .002, 'scenery must have a true ground origin'
                    assert any(any(v > 0 for v in m.get('emissiveFactor', [])) for m in gltf['materials']), a['id']
                    if a['id'] == 'vertebral_furnace':
                        assert size[2] >= 7.5 and size[2] > size[0], 'furnace needs a vertical spinal silhouette'
                    if a['id'] == 'marrow_crucible':
                        assert size[0] >= 6 and size[0] > size[2] * 1.4, 'crucible needs a broad pelvic silhouette'
                    if a['id'] == 'walking_bone_organ':
                        assert size[2] >= 7.2 and size[2] > size[0], 'organ needs tall staggered pipe silhouette'
                        assert a['features']['hollow_pipes'] >= 12 and a['features']['walking_legs'] == 6
                        assert a['features']['pedals'] >= 12 and a['features']['bellows_folds'] >= 12
                    if a['id'] == 'ossified_palanquin':
                        assert size[0] >= 6.6 and size[0] > size[2] * 1.25, 'palanquin needs broad conveyance silhouette'
                        assert a['features']['canopy_ribs'] >= 8 and a['features']['carrying_limbs'] == 6
                        assert a['features']['casket_leaves'] == 2 and a['features']['restraint_bands'] >= 6
                    if a['id'] == 'vault_span':
                        assert size[0] >= 7.95 and size[2] >= 5.95
                        assert all(abs(p[0]) >= 3.7 - .002 or p[1] >= 3.6 for p in points), 'vault hangs into capsule route'
                        assert all(abs(p[0]) >= 3.5 or p[1] >= 4 for p in points), 'vault must preserve the open 7m interior'
        if a['id'] in ('crawler', 'worker', 'caster') or a['id'] in LATE_ROLES | LATE_BOSSES:
            cell = 256 if a['id'] in LATE_BOSSES else 128
            assert a['columns'] == 8 and a['cell_size'] == [cell, cell]
            assert a['frames'] == ['idle', 'walk_a', 'walk_b', 'attack', 'dead']
            assert a['yaw_degrees'] == list(range(0, 360, 45))
        if a['id'] in ('caster', 'scattergun'):
            assert a['pose_collections'] == a['frames']
            assert set(a['pose_mesh_counts']) == set(a['frames'])
            assert all(n >= (70 if a['id'] == 'caster' else 80) for n in a['pose_mesh_counts'].values())
            if a['id'] == 'caster':
                assert a['runtime_quad_height_m'] == 3.65
        if a['id'] in ('impact_tool', 'rivet_pistol', 'scattergun') or a['id'] in LATE_WEAPONS:
            assert a['columns'] == 3 and a['cell_size'] == [320, 200]
            assert a['frames'] == ['idle', 'fire', 'recover']
    # Raster chapter paintings have truthful separate provenance, not fabricated
    # Blender/mesh entries. Keep full ownership parity: no blanket directory skip.
    chapter = json.loads((ROOT / 'source/art/chapter-illustrations-builtin-20261026.json').read_text())
    chapter_names = {'intake-builtin-v4.png', 'reliquary-builtin-v3.png', 'nursery-builtin-v3.png'}
    assert {r['runtime_path'] for r in chapter['assets']} == {'res://assets/art/descent/' + n for n in chapter_names}
    assert chapter['native_dimensions'] == [1672, 941] and chapter['native8k'] is False and chapter['editable_blender'] is False
    for row in chapter['assets']:
        file = ROOT / 'game' / row['runtime_path'].removeprefix('res://')
        data = file.read_bytes()
        assert len(data) == row['bytes'] and hashlib.sha256(data).hexdigest() == row['sha256'], file
        assert data[:8] == b'\x89PNG\r\n\x1a\n' and data[12:16] == b'IHDR', file
        assert list(struct.unpack('>II', data[16:24])) == chapter['native_dimensions'], file
        assert file not in owned_outputs
        owned_outputs.add(file)
    # Registered raster weapons have separate truthful source/export provenance.
    # Validate all six explicitly, retaining every legacy Blender/catalog guard.
    raster_guard = runpy.run_path(str(ROOT / 'source/art/weapon-raster-v3/validate_ledger.py'))
    raster = raster_guard['validate_ledger'](ROOT, 'source/art/weapon-raster-v3.json')
    for relative in raster['runtime_outputs']:
        file = ROOT / relative
        assert file not in owned_outputs, 'duplicate raster output ownership'
        owned_outputs.add(file)
    # One accepted native Rivet owner is separate from all six retained rasters.
    native_guard = runpy.run_path(str(ROOT / 'tools/rivet_forward_art_ledger.py'))
    native = native_guard['validate_ledger'](ROOT, 'source/art/rivet-forward-v4/ledger.json')
    assert native['status'] == 'STRUCTURAL_SINGLE_NATIVE_RIVET_VALID' and native['entries'] == 1
    for relative in native['runtime_outputs']:
        file = ROOT / relative
        assert file not in owned_outputs, 'duplicate native Rivet output ownership'
        owned_outputs.add(file)
    # Authored threshold scenes have their own strict eight-ID ledger. Keep this
    # separate from the immutable legacy Blender catalog and add only paths the
    # validator binds to GateArt plus actual game/data dimensions.
    threshold_guard = runpy.run_path(str(ROOT / 'tools/threshold_art_ledger.py'))
    thresholds = threshold_guard['validate_ledger'](ROOT, 'source/art/living-thresholds-v3/ledger.json')
    assert thresholds['status'] == 'STRUCTURAL_EIGHT_THRESHOLD_LEDGER_VALID'
    assert thresholds['assets'] == 8 and thresholds['complete_registry'] is True
    assert len(thresholds['runtime_assets']) == 8
    for row in thresholds['runtime_assets']:
        file = ROOT / row['runtime_path']
        assert file not in owned_outputs, 'duplicate threshold runtime output ownership'
        owned_outputs.add(file)
    # Exact eight-role ledger is an actual gate, not an existence/partial check.
    actor_guard = runpy.run_path(str(ROOT / 'tools/actor_body_art_ledger.py'))
    actors = actor_guard['validate_ledger'](ROOT)
    assert actors['status'] == 'STRUCTURAL_EIGHT_ACTOR_LEDGER_VALID'
    assert actors['actors'] == 8 and actors['cells'] == 328
    assert actors['legacy_catalog_entries'] == 119 and actors['retained_preexisting_exports'] == 140
    assert len(actors['runtime_outputs']) == 10
    for relative in actors['runtime_outputs']:
        file = ROOT / relative
        assert file not in owned_outputs, 'duplicate replacement actor ownership'
        owned_outputs.add(file)
    # These exact current art outputs have independent source/provenance owners;
    # do not admit a directory or fold the chapter image into the Blender catalog.
    validate_intake_runtime_owner(owned_outputs)
    validate_intake_component_owners(owned_outputs)
    validate_red_door_v8_owner(owned_outputs)
    # New96 consumer outputs retain their existing exact source/current-consumer
    # owner. Keep this distinct from the new art-owner pins above.
    compat = native_guard['consumer_compatibility'](ROOT)
    current_consumers = compat['qualify'](ROOT)
    assert (compat['qualified96_generation96'](current_consumers)
            or compat['qualified97_generation97'](current_consumers)
            or compat['qualified98_generation98'](current_consumers)
            or compat['qualified99_generation99'](current_consumers)), 'Exact96/97/98/99 consumption generation required'
    registry_path = 'game/data/healing_machinery_registry.json'
    registry = json.loads(compat['record'](ROOT, current_consumers['current_sources'][registry_path]))
    families = registry['families']
    assert len(families) == 8
    new96 = {f'game/assets/art/healing_machinery/models/{family}.glb' for family in families}
    new96.update({'game/assets/art/healing_machinery/raw/texture-atlas.png',
                  'game/assets/art/regions/nursery-warden-node-v1.json'})
    assert len(new96) == 10
    for relative in new96:
        # Older receipts classified the region JSON as a source; current99
        # classifies it as runtime art. Require one exact owner in either schema.
        rows = [current_consumers[group][relative]
                for group in ('current_sources', 'current_art_resources')
                if relative in current_consumers[group]]
        assert len(rows) == 1, relative
        row = rows[0]
        assert row['path'] == relative
        compat['record'](ROOT, row)  # Full bytes/hash, not mere path existence.
        file = ROOT / relative
        assert file not in owned_outputs, 'duplicate generation96 runtime output ownership'
        owned_outputs.add(file)
    actual = {p for p in (ROOT / 'game/assets/art').rglob('*') if p.suffix in ('.png', '.glb', '.json', '.regions')}
    actual.add(ROOT / 'game/assets/art/hud/hud_kit.json')
    assert actual == owned_outputs, ('manifest/output parity', sorted(str(p.relative_to(ROOT)) for p in actual-owned_outputs), sorted(str(p.relative_to(ROOT)) for p in owned_outputs-actual))
    assert foundry_bytes < 4 * 1024 * 1024, 'two Foundry GLBs exceed their runtime budget'
    assert processional_bytes < 4 * 1024 * 1024, 'two Processional GLBs exceed their runtime budget'
    assert all(total < 8 * 1024 * 1024 for total in religious_bytes.values()), 'seven religious-aesthetic GLBs in a level exceed their runtime budget'
    assert atmosphere_bytes < 6 * 1024 * 1024, 'four atmosphere GLBs exceed their independent runtime budget'
    assert scenery_bytes < 8 * 1024 * 1024, 'eight scenery GLBs exceed their runtime budget'
    assert hashlib.sha256((ROOT / 'tools/build_art.py').read_bytes()).hexdigest() == manifest['build']['script_sha256']
    print(f'PASS: {len(assets)} assets; {len(owned_outputs)} exports; PNG alpha/pose/dimensions, GLB structure, blend provenance and SHA-256 parity')


if __name__ == '__main__':
    check()
