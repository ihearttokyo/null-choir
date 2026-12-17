"""Prepare the shipped v0.099 source view for art-receipt tests only.

The view uses candidate artwork, authoring tools, manifests, and tests. Only the
enumerated preview gameplay seams come from the immutable v0.099 checkout.
The v0.099 verifier must reject later sources. v0.100 has a separate native receipt.
"""
import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
# The shipped source used for the existing v0.099 evidence, not a moving ref.
RELEASE_COMMIT = "30c8eec7875d819a842ef9caaffc7bd51473c901"
# Only this reviewed preview can reuse the historical receipt fixture in CI.
# A future edit to one of these seams must not inherit silent admission.
PREVIEW_ADDITIONS = {"game/scripts/ammo_pools.gd", "game/scripts/pressure_fixtures.gd"}
PREVIEW_INPUT_SHA256 = {
    "game/audio/effects.gd": "6dc65edf17ca36957de3d2afef6b72e93746018edda50925cf83390c9e194b0d",
    "game/data/earned_supplies.json": "dbccffc56f5df61026a55f6e3131b4fb8ecb2fc4546af1e1318ab3863ba0e011",
    "game/scripts/ammo_pools.gd": "812b3fb5b620096ba978f864ea395a94b828690ec34dbca172b49862575a21b4",
    "game/scripts/campaign.gd": "e8099b8f2dde76290a37ca6c6fb2bf358bc1279dbbab8b2381e81c22d5d64225",
    "game/scripts/earned_supplies.gd": "1081ef9c8e2870c1a78e061f225ea9d15b3bf93028e5c93311202114db5d91c4",
    "game/scripts/earned_supply_runtime.gd": "f12e0c3f6e90790c15deca804bc8188ea2ba6830c70f27e8d3cc9d205660c101",
    "game/scripts/enemy.gd": "34b8cb2230dee780f57c4ee17ccaa584b48feb2253e1aeb743f66aca060060f8",
    "game/scripts/enemy_motion.gd": "b87def271b98917563894b4702f7fdf04bb1943171161a383bb69f98287ba24f",
    "game/scripts/enemy_telegraph.gd": "a3e7015428f49c78231fbad142c4ea9588eea00bd29f6792b7ccf5a03665377a",
    "game/scripts/hud.gd": "82eeb8e62fc7dd0b34328298992b76b81bafe36a83e699b51f00c33e7d667512",
    "game/scripts/main.gd": "973b186c1f654f11adc733d057b93f10a312b13ce53a83fcb9ba85e713639d3f",
    "game/scripts/player.gd": "8ba028114eab44a8902f25370d35586a51a2c6376d499a356fbbf4246dc237e5",
    "game/scripts/preferences.gd": "abf8d82b36e6af8e88c5b788cff786457f5888b374e178f5cd05ed43c9541fde",
    "game/scripts/pressure_fixtures.gd": "fbe57e1bd0743d0499408b3b8adcc8b4071db0a2295ded790f09360bbaa3b9c2",
    "game/scripts/projectile.gd": "1da9e6038db7366005b77b1929f96214ea7b5e3f82ca1fa2d200e53a39d58783",
    "game/scripts/seal_guardians.gd": "1b5c729d7b09267aa32330e07214ad1ffb3c6e2232b39fca6de98f830acfaca5",
    "game/scripts/survey.gd": "f8fcae41906ec0bae4a1a70c37b7191a9f649a7995352099e0293593f3664ec0",
}
PREVIEW_REPLACEMENTS = set(PREVIEW_INPUT_SHA256) - PREVIEW_ADDITIONS
EXCLUDED = {".git", ".godot", "__pycache__", ".v0099-release-inputs"}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def prepare(original, destination):
    import importlib.util
    spec = importlib.util.spec_from_file_location("art_verifier", ROOT / "tools/art_consumer_compatibility.py")
    verifier = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(verifier)
    contract = verifier.pinned_receipt(ROOT, verifier.SOURCE99, verifier.SOURCE99_SHA)
    expected = {path for path in contract["current_sources"] if re.fullmatch(r"game/scripts/[^/]+\.gd", path)}
    observed = {path.relative_to(ROOT).as_posix() for path in (ROOT / "game/scripts").glob("*.gd")}
    # This is not a generic way to turn any qualification failure into green.
    if observed == expected:
        verifier.qualify(ROOT)
        return ROOT
    generation100 = 'game/scripts/field_radio.gd' in observed
    additions = PREVIEW_ADDITIONS
    replacements = PREVIEW_REPLACEMENTS
    rejection = "Exact admitted current99 production runtime script membership required"
    if generation100:
        # Validate current consumers BEFORE building the independent historical fixture.
        from test_art_consumers_v0100 import verify
        verify(ROOT)
        additions = additions | {"game/scripts/field_radio.gd"}
        replacements = replacements | {
            "game/scripts/build_info.gd", "game/scripts/descent_map.gd",
            "game/scripts/narrative.gd", "game/project.godot", "game/export_presets.cfg",
        }
        rejection = "Unsupported or malformed art-consumer build generation"
        print("Verified current v0.100 runtime and 326-frame receipt. Testing v0.099 separately.")
    else:
        for path, expected_sha in PREVIEW_INPUT_SHA256.items():
            if digest(verifier.read_resident(ROOT, path)) != expected_sha:
                raise ValueError("Reviewed preview source drift; current art consumer review required: " + path)
    if observed - expected != additions or expected - observed:
        raise ValueError("New or missing art consumer scripts require a current source review")
    try:
        verifier.qualify(ROOT)
    except ValueError as error:
        if str(error) != rejection:
            raise
    else:
        raise ValueError("Release verifier unexpectedly qualified the gameplay preview")
    retained97 = verifier._public97_json(ROOT, verifier.PUBLIC97_BINDINGS["tracked_game"])
    historical = {}
    for path in replacements:
        if path in {"game/project.godot", "game/export_presets.cfg"}:
            # These two version-only changes aren't in the CI sparse checkout.
            # Reconstruct in memory and require an exact pinned v0.099 match below.
            qualified = verifier.read_resident(ROOT, path).replace(b'0.100', b'0.099')
            qualified = qualified.replace(b'application/version="100"', b'application/version="99"')
        else:
            qualified = verifier.read_resident(original, path)
        historical[path] = qualified
        row = contract["current_sources"].get(path) or retained97[path]
        if len(qualified) != row["bytes"] or digest(qualified) != row["sha256"]:
            raise ValueError("The named release input is not the original qualified source: " + path)
    candidates = sorted(ROOT.iterdir())
    destination.mkdir(parents=True, exist_ok=False)
    for entry in candidates:
        if entry.name in EXCLUDED:
            continue
        def ignore(directory, names):
            folder = Path(directory).relative_to(ROOT)
            return [name for name in names if name in EXCLUDED or
                    (folder / name).as_posix() in additions | replacements]
        if entry.is_dir():
            shutil.copytree(entry, destination / entry.name, symlinks=True, ignore=ignore)
        elif entry.is_symlink():
            (destination / entry.name).symlink_to(os.readlink(entry))
        else:
            shutil.copy2(entry, destination / entry.name)
    for path, data in historical.items():
        (destination / path).write_bytes(data)
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release_checkout", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    destination = args.destination.resolve()
    if destination.is_relative_to(ROOT):
        parser.error("Use a disposable destination outside the candidate worktree")
    view = prepare(args.release_checkout.resolve(), destination)
    if view == ROOT:
        print("Exact current-source art qualification applies; no historical view was needed.")
    else:
        print(f"Strict release qualification rejected the source preview. Frozen receipt view: {RELEASE_COMMIT}")
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            print(f"root={view}", file=output)


if __name__ == "__main__":
    main()
