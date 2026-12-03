"""Reproduce the scoped Intake derivative; never repin the other seven chapters.

The contract binds a separately rendered native8K master and its editable source.
This encoder checks identity, not artistic quality or proof of native rendering.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import struct

from PIL import Image, __version__

ROOT = Path(__file__).resolve().parents[1]


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(master, contract, root=ROOT):
    if contract['schema'] != 'null-choir-intake-native-chapter-v1':
        raise ValueError('Unknown Intake derivative contract')
    if __version__ != contract['pillow_version']:
        raise ValueError('Pinned Pillow version required')
    for row in contract['editable_inputs']:
        relative = Path(row['path'])
        if relative.is_absolute() or '..' in relative.parts:
            raise ValueError('Editable input must be repository-relative')
        path = root / relative
        if path.is_symlink() or digest(path.read_bytes()) != row['sha256']:
            raise ValueError('Changed editable input: ' + row['path'])
    raw = Path(master).read_bytes()
    if digest(raw) != contract['master_sha256']:
        raise ValueError('Changed native master')
    # PNG IHDR is authoritative for channel depth; Pillow exposes RGB16 as RGB8.
    if (raw[:16] != b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR'
            or len(raw) < 33 or struct.unpack('>II', raw[16:24]) != (8192, 4608)
            or raw[24] != 16 or raw[25] not in (2, 6)):
        raise ValueError('Expected original 16-bit RGB/RGBA 8192x4608 PNG')
    with Image.open(io.BytesIO(raw)) as image:
        image.load()
        if image.size != (8192, 4608) or image.format != 'PNG':
            raise ValueError('Invalid native master image')
        output = io.BytesIO()
        image.convert('RGB').resize((1280, 720), Image.Resampling.LANCZOS).save(
            output, format='PNG', optimize=False, compress_level=9)
    result = output.getvalue()
    if digest(result) != contract['runtime_sha256']:
        raise ValueError('Runtime encoder/contract mismatch')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--master', type=Path, required=True)
    parser.add_argument('--contract', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    contract = json.loads(args.contract.read_text())
    result = encode(args.master, contract)
    # Validate everything first; never replace an accepted or raced-in consumer.
    with args.output.open('xb') as stream:
        stream.write(result)
    print('PASS exact scoped Intake1280x720 derivative; historical chapters untouched')


if __name__ == '__main__':
    main()
