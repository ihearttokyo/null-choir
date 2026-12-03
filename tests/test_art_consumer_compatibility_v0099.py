"""v0.099 current-consumer qualification and dispatch regression tests."""
import copy
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    'current_consumers_v099_test', ROOT / 'tools/art_consumer_compatibility.py')
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)


class Current99Protocol(unittest.TestCase):
    def test_dispatch_is_exact_and_does_not_fall_back(self):
        for version, error in ((b'99', 'unpinned'), (b'100', 'Unsupported'), (b'099', 'Unsupported')):
            data = b'const BUILD_ITERATION = ' + version + b'\n'
            with (patch.object(c, 'read_resident', return_value=data) as read,
                  patch.object(c, 'SOURCE99_SHA', None)):
                with self.assertRaisesRegex(ValueError, error):
                    c.qualify(ROOT)
                read.assert_called_once_with(ROOT, 'game/scripts/build_info.gd')

    def test_exact_current_observation_is_joined_to_runtime(self):
        value = c.qualify(ROOT)
        self.assertTrue(c.qualified99_generation99(value))
        self.assertEqual(value['native_observation']['build_iteration'], 99)
        self.assertEqual([len(run['frames']) for run in value['native_observation']['runs']], [214, 112])
        self.assertIn('game/scripts/red_door.gd', value['current_sources'])
        self.assertFalse(value['scope']['historical97_frames_or_pixels_are_current99'])
        self.assertFalse(value['scope']['earned_combat_or_performance_or_package_qualification'])
        for path, pin in ((c.SOURCE97, c.SOURCE97_SHA), (c.RECEIPT97, c.RECEIPT97_SHA)):
            self.assertEqual(c.sha(c.read_resident(ROOT, path)), pin)
        row = value['current_sources']['game/scripts/red_door.gd']
        resident = c.read_resident
        with patch.object(c, 'read_resident', side_effect=lambda root, path:
                          resident(root, path) + b'# byte drift' if path == row['path'] else resident(root, path)):
            with self.assertRaisesRegex(ValueError, 'drift'):
                c.qualify99(ROOT)

    def test_missing_frame_or_wrong_source_seam_does_not_qualify(self):
        source, parent, _, parent_row = c._source99_context(ROOT)
        source_raw = c.read_resident(ROOT, c.SOURCE99)
        source_row = {'path': c.SOURCE99, 'bytes': len(source_raw), 'sha256': c.sha(source_raw)}
        receipt = c.pinned_receipt(ROOT, c.RECEIPT99, c.RECEIPT99_SHA)
        for variant in ('missing_frame', 'wrong_seam'):
            v = copy.deepcopy(receipt)
            if variant == 'missing_frame':
                v['native_observation']['runs'][0]['frames'].pop()
            else:
                v['current_sources']['game/scripts/red_door.gd']['sha256'] = '0' * 64
            with self.subTest(variant=variant), self.assertRaises(ValueError):
                c.validate_receipt99_document(ROOT, v, source, parent, source_row, parent_row)


if __name__ == '__main__':
    unittest.main()
