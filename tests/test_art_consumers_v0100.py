"""Bind the v0.100 observations to their own runtime, not the v0.099 pixels."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECEIPT = 'source/art/consumer-qualification-v0100/observations.json'
PIN = '6eff2d29ded7b17faa8da720000899a72c819295bc2acadcf7c7f26fd0bff2f6'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify(root):
    raw = (root / RECEIPT).read_bytes()
    if digest(raw) != PIN:
        raise ValueError('Unexpected v0.100 observation receipt')
    proof = json.loads(raw)
    inventory = {}
    for p in (root / 'game').rglob('*'):
        key = p.relative_to(root)
        if key.parts[1] in ('tests', '.godot', '__pycache__'):
            continue
        if p.is_symlink():
            raise ValueError(f'Symlink in runtime: {key}')
        if p.is_file():
            inventory[key.as_posix()] = digest(p.read_bytes())
    raw = (json.dumps(inventory, indent=1, sort_keys=True) + '\n').encode()
    if digest(raw) != proof['inventory_sha256']:
        raise ValueError('Runtime drift: new v0.100 art observations required')
    for name, expected in [('visibility', 214), ('supplement', 112)]:
        tag = 'visibility' if name == 'visibility' else 'visibility_supplement'
        run = proof['runs'][tag]
        # The same test, with versioned paths, output names and HUD version check.
        base = (root / f'game/tests/qualify_v0099_{tag}.gd').read_text()
        producer = base.replace('v0099', 'v0100').replace('v099', 'v100').replace('99', '100')
        if digest(producer.encode()) != run['producer_sha256']:
            raise ValueError('Visibility producer drift')
        # Use the predecessor as a required case list, never as evidence of new pixels.
        old = root / f'source/art/consumer-qualification-v0099/provenance/{name}-report.json'
        required = json.loads(old.read_bytes())['frames']
        fresh = run['frames']
        if len(fresh) != expected or set(fresh) != {f['file'] for f in required}:
            raise ValueError('Incomplete frame inventory')
        for f in required:
            key = f['file']
            if fresh[key] == f['sha256']:
                raise ValueError(f'Unexpected reuse of v0.099 pixels: {key}')
            if key.endswith('mid-current.png'):
                if any(fresh[key] == fresh[key.replace('current', c)]
                       for c in ('hidden-control', 'off-control')):
                    raise ValueError(f'Indistinguishable art control: {key}')
    return inventory


if __name__ == '__main__':
    print('v0.100: verified 326 arranged observations against', len(verify(ROOT)), 'runtime files')
