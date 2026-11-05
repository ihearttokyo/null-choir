# Intake — editable chapter master

## Selected scene

`intake-master-v16.blend` is the self-contained editable scene frozen after independent whole-preview and actual native-detail craft review. **Full-master pixel/provenance and actual compact-UI gates pass. This is the scoped Intake art master; overall game and release status remain in the major-feature register.** See the [major-feature register](../../../../docs/MAJOR-FEATURE-PRIORITIES.md).

- Scene SHA-256: `a808d3f5c7d96615752500eb891af469f35bb72d01d0b260ce8e00c2a227ae9b`.
- Blender **5.2.2**; editable geometry, materials, lights, camera and packed images; no linked libraries.
- Preserved original hero sources underpin the articulated bell and continuous anatomical heart. The architecture is a chapter illustration, not a claim that the gameplay map was replaced.
- Four packed **surface textures** are retained: two original64×64/512×512 atlases and two original generated1254×1254 flat albedos. These are **not8K textures**. [Material prompts and receipts](materials-v12/README.md) disclose actual dimensions and generation method.
- “Native8K” means genuine camera-sampled8192×4608 output from3D geometry. No concept/reference scene card, projection or raster upscale supplies the composition.

## Render the self-contained scene

Choose an absent external output directory. Supervise resource use and keep other heavy native jobs serialized:

```sh
blender --background --disable-autoexec --threads 2 --factory-startup \
  --python-exit-code 1 --python tools/render_intake_chapter_tiled_v16.py -- \
  --scene source/art/chapter-native-v1/intake/intake-master-v16.blend \
  --scene-sha256 a808d3f5c7d96615752500eb891af469f35bb72d01d0b260ce8e00c2a227ae9b \
  --samples 16 --output /absolute/new/output-directory
```

The renderer uses the full8192×4608 camera raster at100%, sixteen4×4 native-border tiles with128px overscan, and16 samples. Each native pixel is copied once into the final image—no resize, blend or upscale. Outputs are RGB16 PNG, separate scene-linear half-float EXR, original float32 tiles and a receipt. It never saves the input scene. A successful command alone does not prove artistic or release acceptance; decode and inspect the resulting full images and seams.

Historical assembly recipes retain earlier development dependencies. They are not needed to edit or render this packed scene. Rejected variants are not accepted masters.

## Runtime delivery

Only a compact derivative belongs in the game. `tools/build_intake_chapter_runtime.py` validates an original RGB16 native master plus frozen editable-input/encoder/Pillow/derivative pins, then reproduces1280×720 PNG bytes. It refuses previews, altered inputs or mismatched output and never overwrites an existing consumer.

The final runtime contract and consumed-UI checks must precede delivery. Preserve the old Intake painting and all seven other chapter mappings. Native master, actual consumer, signed package and source/Site identity are separate evidence gates.
