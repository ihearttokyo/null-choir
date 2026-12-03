"""v0.098 current-consumer protocol schema/refusal tests, including disabled pins."""
import copy
import importlib.util
import json
import re
import shutil
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    'current_consumers_v098_test', ROOT / 'tools/art_consumer_compatibility.py')
c = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(c)


class Current98Protocol(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent_raw = c.read_resident(ROOT, c.RECEIPT97)
        cls.parent = json.loads(cls.parent_raw)
        cls.parent_contract = json.loads(c.read_resident(ROOT, c.SOURCE97))
        cls.parent_row = {'path': c.RECEIPT97, 'bytes': len(cls.parent_raw),
                          'sha256': c.sha(cls.parent_raw)}

    def setUp(self):
        # Exercise the frozen 98 protocol against an explicit test projection,
        # never the newer live script directory (which correctly rejects 98).
        projection = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(projection.cleanup)
        self.projected98 = Path(projection.name)
        for path in c.REQUIRED98_RUNTIME_SCRIPTS:
            target = self.projected98 / path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / path, target)

    @staticmethod
    def _row(path, data):
        return {'path': path, 'bytes': len(data), 'sha256': c.sha(data)}

    def _contract(self):
        previous = {}
        for group in ('current_sources', 'current_art_resources',
                      'current_weapon_art_resources', 'unchanged_runtime_assets'):
            previous.update(self.parent[group])
        current_sources, current_art = {}, {}
        for path in previous:
            row = self._row(path, c.read_resident(ROOT, path))
            (current_art if path.startswith('game/assets/art/') else current_sources)[path] = row
        producer_paths = (
            'game/scripts/app_frame_trace.gd',
            'game/scripts/conduit_post_import.gd',
            'game/scripts/descent_chart.gd',
            'game/scripts/descent_map.gd',
            'game/scripts/intake_machinery.gd',
            'game/scripts/intake_practicals.gd',
            'game/tests/qualify_v0098_visibility.gd',
            'game/tests/qualify_v0098_visibility_supplement.gd',
            'game/tests/wall_clock_wait.gd')
        current_sources.update({path: self._row(path, c.read_resident(ROOT, path))
                                for path in producer_paths})
        current_art_paths = ('game/assets/art/world/intake_bell_service_v3.glb',
                             'game/assets/art/world/intake_heart_service_v3.glb',
                             'game/assets/art/world/intake_heart_frame_v2.glb')
        current_art.update({path: self._row(path, c.read_resident(ROOT, path))
                            for path in current_art_paths})
        changed, unchanged = {}, {}
        for path, row in {**current_sources, **current_art}.items():
            old = previous.get(path)
            if old is not None and c._strict_same98(row, old):
                unchanged[path] = {'row': row, 'v097_row': old,
                                   'scope': ('unchanged_runtime_art' if path.startswith('game/assets/art/')
                                             else 'unchanged_runtime_source')}
            else:
                changed[path] = row
        source_paths = ('source/art/intake_bell_service_v3.blend',
                        'source/art/intake_heart_service_v3.blend',
                        'source/art/intake_heart_frame_v2.blend',
                        'tools/build_intake_bell_service_v3.py',
                        'tools/build_intake_heart_service_v3.py',
                        'tools/build_intake_heart_frame_v2.py')
        source_art = {path: self._row(path, (ROOT / path).read_bytes())
                      for path in source_paths}
        visibility_roles = {0: ('worker', 'crawler'), 1: ('worker', 'crawler'),
                            2: ('worker', 'crawler', 'caster'), 3: ('worker', 'crawler', 'caster'),
                            4: ('worker', 'crawler', 'caster'),
                            5: ('worker', 'crawler', 'caster'),
                            6: ('worker', 'crawler', 'caster'),
                            7: ('worker', 'crawler', 'caster')}
        visibility_scopes, supplement_scopes = [], []
        for chapter in range(8):
            for role in visibility_roles[chapter]:
                prefix = f'chapter-{chapter}-{role}'
                visibility_scopes.extend(prefix + '-' + suffix + '.png' for suffix in
                    ('mid-off-control', 'mid-current', 'mid-hidden-control', 'mid-reduced'))
                visibility_scopes.append(prefix + '-near-current.png')
                if role == 'worker':
                    visibility_scopes.extend((prefix + '-occluded-present.png',
                                              prefix + '-occluded-hidden.png'))
                visibility_scopes.extend(prefix + f'-motion-{tick:02d}.png'
                                         for tick in (0, 11, 23, 35))
            for role in (('crawler',) if chapter < 2 else ('crawler', 'caster')):
                prefix = f'chapter-{chapter}-{role}-offcenter'
                supplement_scopes.extend(prefix + '-' + suffix + '.png' for suffix in
                    ('mid-off-control', 'mid-current', 'mid-hidden-control', 'mid-reduced'))
                supplement_scopes.extend(prefix + f'-motion-{tick:02d}.png'
                                         for tick in (0, 11, 23, 35))
        scopes = {'visibility': visibility_scopes, 'supplement': supplement_scopes}
        if len(visibility_scopes) != 214 or len(supplement_scopes) != 112:
            raise AssertionError('v098 expected scopes diverged from the producer chapter/role contract')
        producers = {
            'visibility': current_sources['game/tests/qualify_v0098_visibility.gd'],
            'supplement': current_sources['game/tests/qualify_v0098_visibility_supplement.gd'],
        }
        return {
            'schema': 'null-choir-v098-source-bound-current-consumers-v1',
            'status': 'SOURCE_BOUND_PENDING_CURRENT98_CAPTURE',
            'parent_qualification': self.parent_row,
            'current_sources': current_sources,
            'current_art_resources': current_art,
            'source_art_inventory': source_art,
            'changed_dependencies': changed,
            'unchanged_historical_scopes': unchanged,
            'historical_consumer_sources': c._history_sources97_for98(
                self.parent, self.parent_contract),
            'native_producers': producers,
            'required_native_scopes': scopes,
            'scope': c.SCOPE98_SOURCE,
        }

    def test_static_contract_partitions_changed_and_historical_inputs(self):
        contract = self._contract()
        self.assertIs(c.validate_source98_document(
            self.projected98, contract, self.parent, self.parent_contract, self.parent_row), contract)
        self.assertFalse(contract['scope']['qualification'])
        self.assertFalse(contract['scope']['new_native_observation'])
        self.assertEqual(set(contract['changed_dependencies']) |
                         set(contract['unchanged_historical_scopes']),
                         set(contract['current_sources']) | set(contract['current_art_resources']))
        for row in contract['source_art_inventory'].values():
            c._record_source98_inventory(ROOT, row)
        for relative, rows in contract['historical_consumer_sources'].items():
            current = self.parent['current_sources'][relative]
            retained = [item for item in rows if item['origin'] == 'v097_current']
            self.assertEqual(len(retained), 1)
            self.assertEqual(retained[0]['origin_row'], current)
            snap = retained[0]['snapshot']
            # Both generations name the same immutable v097 predecessor bytes
            # in generation-specific directories. Check the bytes, not an
            # untracked v098 working directory, in this synthetic schema test.
            current_snap = {**snap, 'path': snap['path'].replace(c.PREFIX98, c.PREFIX99, 1)}
            copied = c.record(ROOT, current_snap)
            self.assertEqual(len(copied), current['bytes'])
            self.assertEqual(c.sha(copied), current['sha256'])

    def test_static_contract_rejects_missing_unknown_reclassified_and_tampered_inputs(self):
        base = self._contract()
        cases = []
        missing = copy.deepcopy(base)
        missing['changed_dependencies'].pop('game/scripts/level.gd')
        cases.append(missing)
        unknown = copy.deepcopy(base)
        path = 'game/assets/art/world/foreign.glb'
        unknown['current_art_resources'][path] = {'path': path, 'bytes': 2, 'sha256': '1' * 64}
        cases.append(unknown)
        reclassified = copy.deepcopy(base)
        path = next(iter(reclassified['unchanged_historical_scopes']))
        reclassified['changed_dependencies'][path] = reclassified['unchanged_historical_scopes'][path]['row']
        reclassified['unchanged_historical_scopes'].pop(path)
        cases.append(reclassified)
        tampered = copy.deepcopy(base)
        next(iter(tampered['unchanged_historical_scopes'].values()))['v097_row']['sha256'] = '0' * 64
        cases.append(tampered)
        for contract in cases:
            with self.subTest(changed=sorted(contract['changed_dependencies'])), self.assertRaises(ValueError):
                c.validate_source98_document(
                    self.projected98, contract, self.parent, self.parent_contract, self.parent_row)
        omitted = copy.deepcopy(base)
        omitted_path = 'game/data/01_intake.json'
        omitted['current_sources'].pop(omitted_path)
        omitted['changed_dependencies'].pop(omitted_path)
        with self.assertRaisesRegex(ValueError, 'Missing inherited v097 runtime dependency'):
            c.validate_source98_document(
                self.projected98, omitted, self.parent, self.parent_contract, self.parent_row)

    def test_runtime_script_membership_is_exact_and_projection_bound(self):
        contract = self._contract()
        for mode in ('missing_contract_row', 'unknown_contract_row', 'missing_projection_script',
                     'foreign_projection_script'):
            with tempfile.TemporaryDirectory() as folder:
                projected = Path(folder)
                scripts = projected / 'game/scripts'
                scripts.mkdir(parents=True)
                for relative in c.REQUIRED98_RUNTIME_SCRIPTS:
                    if mode == 'missing_projection_script' and relative == 'game/scripts/intake_machinery.gd':
                        continue
                    shutil.copyfile(ROOT / relative, scripts / Path(relative).name)
                candidate = copy.deepcopy(contract)
                if mode == 'missing_contract_row':
                    path = 'game/scripts/intake_machinery.gd'
                    candidate['current_sources'].pop(path)
                    candidate['changed_dependencies'].pop(path)
                elif mode == 'unknown_contract_row':
                    path = 'game/scripts/prototype.gd'
                    row = {'path': path, 'bytes': 8, 'sha256': '1' * 64}
                    candidate['current_sources'][path] = row
                    candidate['changed_dependencies'][path] = row
                elif mode == 'foreign_projection_script':
                    (scripts / 'prototype.gd').write_text('# not admitted\n')
                with self.subTest(mode=mode), self.assertRaisesRegex(ValueError, 'runtime script membership'):
                    c.validate_source98_document(
                        projected, candidate, self.parent, self.parent_contract, self.parent_row)

    def test_capture_support_helper_is_required_and_content_bound(self):
        contract = self._contract()
        helper = c.REQUIRED98_CAPTURE_SUPPORT_SOURCES[0]
        missing = copy.deepcopy(contract)
        missing['current_sources'].pop(helper)
        missing['changed_dependencies'].pop(helper)
        with self.assertRaisesRegex(ValueError, 'support sources'):
            c.validate_source98_document(
                self.projected98, missing, self.parent, self.parent_contract, self.parent_row)
        row = copy.deepcopy(contract['current_sources'][helper])
        row['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'drift'):
            c.record(ROOT, row)

    def test_static_contract_rejects_unknown_fields_parent_mutation_and_claims(self):
        for mutation in ('extra', 'parent', 'claim'):
            contract = copy.deepcopy(self._contract())
            if mutation == 'extra':
                contract['qualified'] = True
            elif mutation == 'parent':
                contract['parent_qualification']['sha256'] = '0' * 64
            else:
                contract['scope']['qualification'] = True
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                c.validate_source98_document(
                    self.projected98, contract, self.parent, self.parent_contract, self.parent_row)

    def test_static_contract_rejects_duplicate_scope_inventory(self):
        contract = self._contract()
        contract['required_native_scopes']['visibility'].append(
            contract['required_native_scopes']['visibility'][0])
        with self.assertRaisesRegex(ValueError, 'Unique ordered'):
            c.validate_source98_document(
                self.projected98, contract, self.parent, self.parent_contract, self.parent_row)

    def _receipt_fixture(self, root):
        contract = self._contract()
        folder = root / c.PREFIX98
        (folder / 'provenance').mkdir(parents=True)
        (folder / 'frames').mkdir()
        (folder / 'source-contract.json').write_text('{}')
        (folder / 'current-consumers.json').write_text('{}')
        prior96_path = root / c.RECEIPT96
        prior96_path.parent.mkdir(parents=True, exist_ok=True)
        prior96_path.write_bytes(c.read_resident(ROOT, c.RECEIPT96))
        source_bytes = b'{"fixture_only":true}'
        (root / c.SOURCE98).write_bytes(source_bytes)
        source_row = self._row(c.SOURCE98, source_bytes)
        for rows in contract['historical_consumer_sources'].values():
            for item in rows:
                rel = item['snapshot']['path']
                if rel.startswith(c.PREFIX98):
                    history = root / rel
                    history.parent.mkdir(parents=True, exist_ok=True)
                    history.write_bytes(b'fixture history bytes only')
        runs = []
        for run_id in c.REQUIRED98_PRODUCERS:
            producer = contract['native_producers'][run_id]
            producer_path = root / producer['path']
            producer_path.parent.mkdir(parents=True, exist_ok=True)
            producer_path.write_bytes(c.read_resident(ROOT, producer['path']))
            frames, states = [], []
            for index, filename in enumerate(contract['required_native_scopes'][run_id]):
                image = Image.new('RGBA', (640, 360),
                                  ((20 + index) % 256, (70 + index) % 256,
                                   (110 + index) % 256, 255))
                output = BytesIO()
                image.save(output, format='PNG')
                data = output.getvalue()
                rel = c.PREFIX98 + f'frames/{run_id}/' + filename
                path = root / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
                digest, rgba = c.sha(data), c.sha(image.tobytes())
                frames.append({'path': rel, 'bytes': len(data), 'sha256': digest,
                               'rgba_sha256': rgba, 'width': 640, 'height': 360})
                chapter = int(filename.split('-')[1])
                role_match = re.match(r'^chapter-[0-7]-([a-z]+)', filename)
                role = role_match.group(1)
                states.append({'actor': f'{role}_{chapter:02d}', 'actor_position': [0, 0, 0],
                               'camera': 'arranged', 'chapter': chapter, 'file': filename,
                               'light_energy': 0.65, 'physics_tick': chapter + 1,
                               'player_foot': [0, 0, 0], 'reduced_effects': False,
                               'role': role, 'sha256': digest, 'sprite_corners': [[100, 100], [200, 200]],
                               'sprite_visible': True})
            report = {
                'arranged': True, 'arrangements': [], 'completed_chapters': list(range(8)),
                'earned_combat': False, 'events': [], 'failed': False, 'frames': states,
                'hardware_input': False, 'hidden_manual_draw': True, 'motion': [],
                'performance_claim': False, 'rendering_driver': 'metal',
                'rendering_method': 'mobile', 'required_chapters': list(range(8)),
                'resolution': [640, 360],
                'schema': ('null-choir-v098-ordinary-threat-native-context-v1'
                           if run_id == 'visibility' else 'null-choir-v098-offcenter-supplement-v1'),
                'source_contract_sha256': source_row['sha256'],
                'status': 'CAPTURED_PENDING_INDEPENDENT_REVIEW',
            }
            docs = {
                'report': report,
                'supervision': {'schema': 'null-choir-v098-supervision-v1', 'launcher_exit': 0,
                                'fault': None, 'native_report_exists': True,
                                'execution_authenticated': False},
                'native-identity': {'schema': 'null-choir-v098-native-engine-identity-v1',
                                    'engine': 'Godot', 'version': '4.7.2', 'executable_bytes': 4,
                                    'executable_sha256': 'a' * 64, 'rendering_method': 'mobile',
                                    'rendering_driver': 'metal', 'execution_authenticated': False},
            }
            rows = {}
            for kind, document in docs.items():
                rel = c.PREFIX98 + f'provenance/{run_id}-{kind}.json'
                raw = json.dumps(document, sort_keys=True).encode()
                path = root / rel
                path.write_bytes(raw)
                rows[kind] = self._row(rel, raw)
            runs.append({'id': run_id, 'producer': producer, 'report': rows['report'],
                         'supervision': rows['supervision'], 'native_identity': rows['native-identity'],
                         'frames': frames})
        receipt = {
            'schema': 'null-choir-exact-current-art-consumers-v0098-v1',
            'status': 'CAPTURED_PENDING_INDEPENDENT_REVIEW', 'source_contract': source_row,
            'parent_qualification': self.parent_row,
            'current_sources': contract['current_sources'],
            'current_art_resources': contract['current_art_resources'],
            'source_art_inventory': contract['source_art_inventory'],
            'changed_dependencies': contract['changed_dependencies'],
            'unchanged_historical_scopes': contract['unchanged_historical_scopes'],
            'historical_consumer_sources': contract['historical_consumer_sources'],
            'native_observation': {'mode': 'actual_arranged_current98_ordinary_threat_contexts',
                                   'resolution': [640, 360], 'build_iteration': 98,
                                   'rendering_method': 'mobile', 'rendering_driver': 'metal',
                                   'runs': runs},
            'scope': copy.deepcopy(c.SCOPE98_RECEIPT),
        }
        return contract, source_row, receipt

    def test_native_receipt_joins_reports_supervision_and_new_pngs(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            root = Path(temp)
            contract, source_row, receipt = self._receipt_fixture(root)
            c.validate_receipt98_document(root, receipt, contract, self.parent,
                                          source_row, self.parent_row)

    def test_native_receipt_rejects_old_pixels_missing_unknown_and_tampered_rows(self):
        for mode in ('v097_pixel', 'v096_pixel', 'missing_frame', 'unknown_scope',
                     'failed_supervision', 'float_dimensions', 'claim'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory(dir=ROOT) as temp:
                root = Path(temp)
                contract, source_row, receipt = self._receipt_fixture(root)
                run = receipt['native_observation']['runs'][0]
                if mode in ('v097_pixel', 'v096_pixel'):
                    if mode == 'v097_pixel':
                        old = self.parent['native_observation']['frames'][0]
                    else:
                        old_receipt = json.loads(c.read_resident(ROOT, c.RECEIPT96))
                        old = old_receipt['native_observation']['jobs'][0]['frames'][0]
                    old_bytes = c.read_resident(ROOT, old['path'])
                    frame = run['frames'][0]
                    (root / frame['path']).write_bytes(old_bytes)
                    frame.update({'bytes': len(old_bytes), 'sha256': c.sha(old_bytes),
                                  'rgba_sha256': old['rgba_sha256']})
                    report = json.loads((root / run['report']['path']).read_text())
                    report['frames'][0]['sha256'] = frame['sha256']
                    raw = json.dumps(report, sort_keys=True).encode()
                    Path(root / run['report']['path']).write_bytes(raw)
                    run['report'].update({'bytes': len(raw), 'sha256': c.sha(raw)})
                elif mode == 'missing_frame':
                    run['frames'].pop()
                elif mode == 'unknown_scope':
                    report = json.loads((root / run['report']['path']).read_text())
                    report['frames'][0]['file'] = 'foreign.png'
                    raw = json.dumps(report, sort_keys=True).encode()
                    Path(root / run['report']['path']).write_bytes(raw)
                    run['report'].update({'bytes': len(raw), 'sha256': c.sha(raw)})
                elif mode == 'failed_supervision':
                    supervision = json.loads((root / run['supervision']['path']).read_text())
                    supervision['launcher_exit'] = 1
                    raw = json.dumps(supervision, sort_keys=True).encode()
                    Path(root / run['supervision']['path']).write_bytes(raw)
                    run['supervision'].update({'bytes': len(raw), 'sha256': c.sha(raw)})
                elif mode == 'float_dimensions':
                    run['frames'][0]['width'] = 640.0
                else:
                    receipt['scope']['p02_p03_feature_acceptance'] = True
                with self.assertRaises(ValueError):
                    c.validate_receipt98_document(root, receipt, contract, self.parent,
                                                  source_row, self.parent_row)

    def test_disabled_pins_and_shape_only_data_never_qualify(self):
        fake = {'schema': 'null-choir-exact-current-art-consumers-v0098-v1',
                'status': 'CAPTURED_PENDING_INDEPENDENT_REVIEW',
                'source_contract': {'sha256': 'a' * 64}, 'scope': c.SCOPE98_RECEIPT}
        self.assertFalse(c.qualified98_generation98(fake))
        # Disabled-pin refusal is a protocol invariant, not a demand that the
        # real release remain permanently unqualified after collection.
        with patch.object(c, 'SOURCE98_SHA', None), patch.object(c, 'RECEIPT98_SHA', None):
            with self.assertRaisesRegex(ValueError, 'remains unpinned'):
                c.validate_source98(ROOT)
            with self.assertRaisesRegex(ValueError, 'remains unpinned'):
                c.qualify98(ROOT)
            build = c.read_resident(ROOT, 'game/scripts/build_info.gd')
            # Exercise the 98 dispatcher whether the checkout is still 97 or
            # has already allocated 98; a 97-only replacement becomes a no-op.
            dispatched_build, count = re.subn(rb'const BUILD_ITERATION = \d+',
                                             b'const BUILD_ITERATION = 98', build, count=1)
            self.assertEqual(count, 1)
            reader = c.read_resident
            with patch.object(c, 'read_resident', side_effect=lambda root, path:
                              dispatched_build if path == 'game/scripts/build_info.gd' else reader(root, path)):
                with self.assertRaisesRegex(ValueError, 'remains unpinned'):
                    c.qualify(ROOT)
        self.assertEqual(c.sha(c.read_resident(ROOT, c.SOURCE97)), c.SOURCE97_SHA)
        self.assertEqual(c.sha(c.read_resident(ROOT, c.RECEIPT97)), c.RECEIPT97_SHA)

    def test_producers_are_distinct_current98_runs_bound_to_source_pin(self):
        base = (ROOT / 'game/tests/qualify_v0098_visibility.gd').read_text()
        supplement = (ROOT / 'game/tests/qualify_v0098_visibility_supplement.gd').read_text()
        self.assertIn('BuildInfo.BUILD_ITERATION!=98', base)
        self.assertIn('NC98_SOURCE_CONTRACT_SHA256', base)
        self.assertIn('NC98_OUTPUT', base)
        self.assertIn('extends "res://tests/qualify_v0098_visibility.gd"', supplement)
        self.assertIn('NC98_OUTPUT', supplement)
        self.assertNotIn('NC97_', base + supplement)

    def test_rivet_player_bridge_is_additive_and_keeps_exact_current_player(self):
        player = c.read_resident(ROOT, 'game/scripts/player.gd')
        row = self._row('game/scripts/player.gd', player)
        value = {'schema': 'null-choir-exact-current-art-consumers-v0098-v1',
                 'status': 'CAPTURED_PENDING_INDEPENDENT_REVIEW',
                 'source_contract': {'sha256': 'a' * 64},
                 'scope': c.SCOPE98_RECEIPT,
                 'historical_consumer_sources': c._history_sources97_for98(
                     self.parent, self.parent_contract),
                 'current_sources': {
                     'game/scripts/main.gd': self._row('game/scripts/main.gd', c.read_resident(ROOT, 'game/scripts/main.gd')),
                     'game/scripts/level.gd': self._row('game/scripts/level.gd', c.read_resident(ROOT, 'game/scripts/level.gd')),
                     'game/scripts/player.gd': row}}
        with (patch.object(c, 'SOURCE98_SHA', 'a' * 64),
              patch.object(c, 'RECEIPT98_SHA', 'b' * 64),
              patch.object(c, 'qualify', return_value=value)):
            old = c.qualified_player_consumption96(ROOT, player)
            self.assertEqual(c.sha(old), c.PLAYER_V5_HISTORICAL['sha256'])
            with self.assertRaisesRegex(ValueError, 'Supplied Player'):
                c.qualified_player_consumption96(ROOT, player + b' foreign')


if __name__ == '__main__':
    unittest.main()
