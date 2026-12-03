"""Scoped encoder refusal tests, not native8K/artistic acceptance."""
import hashlib
import importlib.util
import io
from pathlib import Path
import tempfile
import struct
import zlib
import unittest

from PIL import Image, __version__

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('intake_runtime_builder', ROOT / 'tools/build_intake_chapter_runtime.py')
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


class IntakeChapterEncoder(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.scene = self.root / 'scene.blend'
        self.scene.write_bytes(b'fixture scene identity, not a Blender master')
        self.master = self.root / 'preview.png'
        stream = io.BytesIO()
        Image.new('RGB', (16, 9)).save(stream, format='PNG')
        self.master.write_bytes(stream.getvalue())
        self.contract = {
            'schema': 'null-choir-intake-native-chapter-v1',
            'pillow_version': __version__,
            'editable_inputs': [{'path': 'scene.blend', 'sha256': sha(self.scene.read_bytes())}],
            'master_sha256': sha(self.master.read_bytes()),
            'runtime_sha256': '0' * 64,
        }

    def test_synthetic_8k_16bit_positive_encoder(self):
        # A uniform generated test fixture, NOT a rendered/native-art receipt.
        def chunk(name, payload):
            return (struct.pack('>I', len(payload)) + name + payload
                    + struct.pack('>I', zlib.crc32(name + payload)))
        compressor = zlib.compressobj(9)
        row = b'\x00' + bytes.fromhex('40008000c000') * 8192
        compressed = b''.join(compressor.compress(row) for _ in range(4608)) + compressor.flush()
        self.master.write_bytes(b'\x89PNG\r\n\x1a\n'
            + chunk(b'IHDR', struct.pack('>IIBBBBB', 8192, 4608, 16, 2, 0, 0, 0))
            + chunk(b'IDAT', compressed) + chunk(b'IEND', b''))
        self.contract['master_sha256'] = sha(self.master.read_bytes())
        expected = io.BytesIO()
        Image.new('RGB', (1280, 720), (64, 128, 192)).save(
            expected, format='PNG', optimize=False, compress_level=9)
        self.contract['runtime_sha256'] = sha(expected.getvalue())
        result = builder.encode(self.master, self.contract, self.root)
        self.assertEqual(result, expected.getvalue())
        with Image.open(io.BytesIO(result)) as consumer:
            self.assertEqual(consumer.size, (1280, 720))
            self.assertFalse(consumer.getexif())

    def test_preview_cannot_be_native_master(self):
        with self.assertRaisesRegex(ValueError, '16-bit.*8192x4608'):
            builder.encode(self.master, self.contract, self.root)

    def test_changed_master_refused_before_decode(self):
        self.master.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'Changed native master'):
            builder.encode(self.master, self.contract, self.root)

    def test_changed_editable_scene_refused(self):
        self.scene.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'Changed editable input'):
            builder.encode(self.master, self.contract, self.root)

    def test_wrong_encoder_refused(self):
        self.contract['pillow_version'] = 'wrong'
        with self.assertRaisesRegex(ValueError, 'Pinned Pillow'):
            builder.encode(self.master, self.contract, self.root)

    def test_unknown_schema_refused(self):
        self.contract['schema'] = 'other'
        with self.assertRaisesRegex(ValueError, 'Unknown Intake'):
            builder.encode(self.master, self.contract, self.root)

    def test_external_editable_input_refused(self):
        for path in ('../scene.blend', '/scene.blend'):
            with self.subTest(path=path):
                self.contract['editable_inputs'][0]['path'] = path
                with self.assertRaisesRegex(ValueError, 'repository-relative'):
                    builder.encode(self.master, self.contract, self.root)


if __name__ == '__main__':
    unittest.main()
