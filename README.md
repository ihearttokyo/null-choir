# NULL CHOIR

Original single-player cosmic-horror FPS for Apple Silicon Macs. Godot presents original pixel-art weapon sprites inside a 3D containment cathedral; eight selected Suno instrumentals play offline through the native Music bus. Original MIDI compositions and their synth remain preserved.

## Playtest download

[Enter the NULL CHOIR download page](https://null-choir.jaymoney.chatgpt.site).

[![NULL CHOIR: an occupied cathedral-city held by vast restraints above an abyss](https://raw.githubusercontent.com/ihearttokyo/null-choir/73a9990096ae6dc0b9f0c4c81f2a856ae88d2601/game/assets/art/title/pro-series-v2.jpg)](https://null-choir.jaymoney.chatgpt.site)

[Download Null Choir v0.101 for Apple Silicon](https://github.com/ihearttokyo/null-choir/releases/download/v0.101/Null-Choir-v0.101.zip). Requires macOS 14 or newer. This is a work-in-progress preview. The Developer ID-signed, Apple-notarized and stapled app passed Gatekeeper and packed-resource checks. Keep system security protections enabled.

Archive size: **281,428,219 bytes** · SHA-256: `778fab11d60fd8cf5d00766f80538cdee0956c2616a9443596010f99ea96269d`

PCK SHA-256: `517d3c42e06a63f077f2498bbb95d3f046a0bb99c53bbdf6a9af6ee1c39f7247`

[Exact export source](https://github.com/ihearttokyo/null-choir/tree/166ccec1a1bf89821b176ce7125e21676b5356d4/game) · [v0.101 release details](docs/releases/v0.101.md)

### v0.101 — Tab opens the map

Upgrading from an older build? Tab used to switch weapons instead of opening the corner map. This update fixes the saved controls. Q and R cycle weapons. J opens your records. No reset required. If you use custom bindings, check Settings → Controls.

### v0.100 rollback and verification

[Download Null Choir v0.100 for Apple Silicon](https://github.com/ihearttokyo/null-choir/releases/download/v0.100/Null-Choir-v0.100.zip). Requires macOS 14 or newer. This is a work-in-progress preview. The Developer ID-signed, Apple-notarized and stapled app passed Gatekeeper and packed-resource checks. Keep system security protections enabled.

Archive size: **281,427,586 bytes** · SHA-256: `1ff5c19812e0a8aeeac3b6f10b4129003cd012afe4cbe6193326656707094d48`

PCK SHA-256: `93962a81dea03c31effe5c3d3cd17c3919d8c83f63dd07d1a7fe237fa5f89784`

[Exact export source](https://github.com/ihearttokyo/null-choir/tree/47f066fdb44e0e4d743226129a5b603ffc6e5990/game) · [v0.100 release details](docs/releases/v0.100.md)

### The Return Line

- Look for the rings on the two seal bearers. They're tougher now. If you kill one away from its post, the compass leads back to the fallen seal.
- The pistol and repeater share Rivets. Tap the Scattergun for one shell or hold through the next cycle for two. Pickup receipts distinguish rounds you took from rounds still on the floor.
- Tab opens the corner map. J pauses the action to read copied records. If the floor goes live when you take one, get clear first.
- Continue restores saved weapon unlocks and chapter handoffs. The exported game data reopened 78 test saves. The lowest 1% low in 18 short native opening and chapter-entry checks was 30.40 fps, not a sustained benchmark.

### v0.099 rollback and verification

[Download Null Choir v0.099 for Apple Silicon](https://github.com/ihearttokyo/null-choir/releases/download/v0.099/Null-Choir-v0.099.zip). **A work-in-progress update, not a completed campaign.** Requires macOS 14 or newer. Developer ID-signed, Apple-notarized and stapled; packed-resource checks and Gatekeeper passed on the release Mac. Keep system security protections enabled.

Archive size: **297,709,696 bytes** · SHA-256: `0d04b4c2a6f5cca3617bd1d80fcc1843c9cb28c78bfa058f64ea1a375d885b09`

PCK SHA-256: `15411dfdf9c7bea1b0489e7adace01200db66b1a17691a062227249c2445febd`

[Exact export source](https://github.com/ihearttokyo/null-choir/tree/77a80921c510e627f4abdf3825ae978234651c3b/game) · [v0.099 release details](docs/releases/v0.099.md)

### What changed in v0.099

- **The Red Door:** New Campaign starts with Mara's emergency call and a rescue. The service bay has a new editable Blender scene, an original score, localized work lights and captioned dialogue. Continue still goes to your saved game.
- **Closer, cheaper reservoirs:** Close inspections use less CPU work without changing finite stock or use distance. Wall and sprite hit checks preserve the intended collision and visible hit choices.
- **Fast by default:** No Shift sprint or slow-walk modifier. The short arranged native runs reached a minimum 42.72 fps 1% low; sustained play was not measured.

### v0.097 rollback and verification

[Download Null Choir v0.097 for Apple Silicon](https://github.com/ihearttokyo/null-choir/releases/download/v0.097/Null-Choir-v0.097.zip). **A work-in-progress update, not a completed campaign.** Requires macOS 14 or newer. Developer ID-signed and Apple-notarized; stapled, packed-resource qualified and verified by codesign, stapler and Gatekeeper on the release Mac. Keep system security protections enabled.

Archive size: **295,900,142 bytes** · SHA-256: `d673e789d85ae67ea0590f85843c6380bad497c919bc799874591dacd5ea22d8`

PCK SHA-256: `6b7c97179908fe0ff8d1640e0283dcae0ac38df107c90c8c562b023bbc6c4b8d`

[Shipping source snapshot before editor normalization](https://github.com/ihearttokyo/null-choir/tree/e8f2de5c4728938632552813de84703885145486/game) · [v0.097 release details and exact artifact](docs/releases/v0.097.md) · [Earlier builds](https://github.com/ihearttokyo/null-choir/releases).

### What changed in v0.097

- **Fast movement by default:** automatic fast Doom-inspired acceleration, friction and momentum. No slow-walk modifier. Shift and old saved run bindings cannot slow you down; analog input remains proportional.
- **Readable ordinary creatures:** bounded local actor lighting retains shaded artwork and dark architecture without global ambient fill. Critical bearers and wardens keep their existing stronger practicals.
- **Faster pursuit and committed lunges:** roles close distance more urgently; crawlers lunge with locked aim, wall collision, one contact and recovery. Brute/Warden charge admission follows finite reach rather than committing from across a room.
- **Preserved content:** the eight chapters, finite earned supplies, saves, original art, offline Suno soundtrack and Pixel Music Garden remain. This is a focused playability update, not eight new maps or a new art tranche.

Current-source arranged Mobile/Metal evidence covers all eight chapters, including ordinary near/mid views, motion, reduced effects and occluded controls. The signed package passes its own eight-chapter resource/combat/recovery diagnostics. Physical input, human listening and sustained FPS remain unverified. Genuine native8K/editable chapter masters remain unfinished.

[Immediate rollback: Null Choir v0.096](https://github.com/ihearttokyo/null-choir/releases/download/v0.096/Null-Choir-v0.096.zip) — 295,933,561 bytes; SHA-256 `c2870e2d5720b5670d75d03726772883f246b29d15687c326fb6bca24c0648e5`. Older release descriptions below remain historical; prior builds are not replaced.

### What changed in v0.096

- **Eight directional enemy and boss bodies:** original runtime atlases and role-specific attack tells distinguish the cathedral's creatures. Blood and Ivory seal bearers guard progression, and each chapter has an exit warden. Eight volumetric wall families add deep bays, ribs and returns to the existing routes.
- **Six weapons with distinct shot effects:** the Impact Tool, Rivet Pistol, Scattergun, Sawtooth Repeater, Marrow Launcher and Choir Disruptor keep their own firing character rather than sharing one generic effect. Defeat equipment carriers, then walk over their finite weapon, ammunition and armor drops. Full capacity leaves the unused remainder in the world for later; pending drops survive Save→Continue.
- **Eight healing-machine families, 32 service points:** floor-bolted textured 3D apparatus replaces loose healing pickups across the eight chapters. Face a usable nearby machine and press **Space** to draw from its finite stock; its live gauge tracks what remains. A machine is not an unlimited health reset.
- **Two specific precision opportunities:** the Worker's authored pressure clutch can trigger a finite vent response; the Nursery Warden briefly exposes its recessed pressure node for precise fire. These are scoped mechanics, not a general headshot or anatomical-damage system.
- **Momentum and moody practical light:** Doom-inspired movement and localized apparatus, critical-carrier and drop lighting sharpen the descent without turning the dark cathedral into a uniformly bright room. No Doom maps, sprites or songs are copied.

This release consolidates the earlier body/telegraph, seal-warden and volumetric-wall work with the earned-supply, healing, shot-effect and movement increment. Scoped arranged runtime/pixel evidence passed across 22 contexts and 244 frames, plus 12 shot-effect checks and 44 pending-drop/full-capacity/recovery checks. That is not a played eight-chapter campaign or a human-input, listening, balance or sustained-FPS certification. [Exact evidence and limits](docs/releases/v0.096.md#evidence-and-limits).

[Preview 06.1 immediate rollback](https://github.com/ihearttokyo/null-choir/releases/download/v0.2.3-alpha.4/NULL-CHOIR-0.2.3-alpha.4-major-features-preview-06-1-Apple-Silicon.zip) — 289,931,781 bytes; SHA-256 `b65e081ea4d81c8a49728d8f465990c0aa2318b3d7a778084f4f6d699fc8a95a`. [Verified Preview 06.1 details](docs/releases/major-features-preview-06-1.md) remain unchanged. Earlier release descriptions below are historical, not claims that their old packages contain v0.096 features.

### What changed in Major Features Preview 06.1

- **A forward-aiming Rivet Pistol:** the weapon now points down the firing axis instead of presenting an inspection angle. Idle, fire and recover are genuine Blender-rendered poses, registered to the existing HUD, muzzle flash and crosshair. The matching editable master and portable exporter reproduce the accepted atlas.
- **A live Pixel Music Garden:** an original beetle, spring blob and antenna bird animate in a crisp 16-color scene. Decorative motion follows owned playback time; low, mid and high responses use measured Music-bus frequency bands. No Tyrian code or assets are copied, and a concept image is not substituted for runtime animation.
- **The same combat and music controls:** weapon statistics and firing timing are unchanged. The other five weapon designs and all eight living thresholds remain frozen. Track selection, volume, pause, reduced motion and preview ownership controls stay intact.

[Preview 06 immediate rollback](https://github.com/ihearttokyo/null-choir/releases/download/v0.2.3-alpha.4/NULL-CHOIR-0.2.3-alpha.4-major-features-preview-06-Apple-Silicon.zip) — 289,894,541 bytes; SHA-256 `79f8e2e3e90a5a987344bbbb97be4bd032e060db385ac2717ee172ee4df6ee16`. [Verified Preview 06 details](docs/releases/major-features-preview-06.md) remain unchanged.

### What changed in Major Features Preview 06

- **Eight living thresholds:** the Intake’s pressure sutures, Foundry’s refractory lobes, Processional’s cast-web chambers, Reliquary’s mineral archive, Nursery’s clinical cradle, Ossuary’s bone carrier, Inversion’s opposed returns and Heart’s final valve now appear on the actual interactive gates.
- **Visible Blood and Ivory engagement:** separate keyed restraints withdraw independently. Opening clears the whole aperture immediately and leaves the authored released structure; Continue reconstructs an already-open gate without replaying an animation.
- **Retained editable sources:** each runtime rig has a matching Blender source, packed paintings and artifact-bound qualification record. The existing collider, key requirements, route authority, save format and weapon balance are unchanged. These are not native8K chapter masters, and this is not a whole-map rebuild.

[Preview 05 rollback](https://github.com/ihearttokyo/null-choir/releases/download/v0.2.3-alpha.4/NULL-CHOIR-0.2.3-alpha.4-major-features-preview-05-Apple-Silicon.zip) — 212,095,872 bytes; SHA-256 `2ae7ab195417635a8cb7f181c977e9611e791af67f918d3bdc9d4422d81742ff`.

### What changed in Major Features Preview 05

- **Six refreshed weapon sprites:** the Impact Tool, Rivet Pistol, Scattergun, Sawtooth Repeater, Marrow Launcher and Choir Disruptor now use the new original raster artwork in the runtime HUD. The six weapon identities, gameplay statistics, firing cadence and existing HUD placement are unchanged.
- **Artwork, not gameplay captures:** these images show weapon sprite atlases, not first-person screenshots, anatomical hit areas or new weapons. The original 960×200 three-frame atlases remain the game assets; the public page shows only the idle pose.
- **Earlier preview retained:** this package is built from the Alpha 4 Major Features Preview 04 release line; the exact Preview 04 download remains available below as an earlier rollback.

Gate assemblies first ship in Preview 06, not in Preview 05. The optional “cathedral remembers” return-room feature and broader environmental upgrades remain planned. Neither Preview 05 nor Preview 06 is a completed Alpha 4 milestone.

[Preview 04 rollback](https://github.com/ihearttokyo/null-choir/releases/download/v0.2.3-alpha.4/NULL-CHOIR-0.2.3-alpha.4-major-features-preview-04-Apple-Silicon.zip) — 211,454,661 bytes; SHA-256 `ad9ed7e8a822ed37c7b1624dc40363966423356edf7c198d556740aaace9728b`.

### What changed in Major Features Preview 04

- **Three new chapter paintings:** The Intake, The Reliquary and The Nursery now use new original illustrations in the full-size completed-chapter viewer. These are chapter illustrations, not gameplay screenshots.
- **A real Ossuary crossing:** the bone bridge now spans a carved marrow trench, with supported approaches and a walkable escape route below. The campaign retains its raised galleries, ramps and returning routes.
- **Improved Continue and checkpoint recovery:** saves preserve encounter state and receive placement checks when terrain has changed, including earlier terrain revisions.
- **Integer-scaled presentation:** the game retains its 640×360 composition with integer scaling for clear pixel edges.
- **Sound test unchanged:** this download retains the Preview 03 SoundTest. The experimental richer visualizer remains separate prototype source, not a shipped upgrade.

[Preview 03 rollback](https://github.com/ihearttokyo/null-choir/releases/download/v0.2.3-alpha.4/NULL-CHOIR-0.2.3-alpha.4-major-features-preview-03-Apple-Silicon.zip) — 204,674,603 bytes; SHA-256 `d953d8bbc8611a30fdeed46669c4f86bbf9a02157ce6eb64a20e637c71d2e247`.

### What changed in Major Features Preview 03

- **Shots follow the visible sprite:** manual and assisted aim, melee, pellets, repeater, piercing shots and swept projectiles use the current animation/facing frame’s nontransparent pixels. Transparent gaps are not enemy hits; visible pixels outside the movement capsule can be hit. Native walls still block shots.
- **Combat rules retained:** finite reach, ammunition, cooldowns, three-target piercing, guardian armor, blast cover/falloff and stale-map cancellation remain checked. This is sprite-image coverage—not anatomical regions, headshots or spatial boss weak points. Enemy/weapon artwork is unchanged in this preview.
- **Validation:** 14 native source-integration checks passed. A separate tiny synthetic Metal renderer produced zero coverage mismatches across eight cases. The actual exported package passed resource/art/audio/save/Continue/progression checks plus six real finite shots through the shipped hit module. A connected Heart Blood→Ivory/Return→checkpoint→disk Continue→finale→exit/ending run passed from arranged finite Heart-entry inventory; it is not an earned seven-map prefix or full-campaign acceptance. Physical controls, listening and sustained FPS remain unverified.

Preview 02’s terrain, six title/chapter paintings, illustrated progression/interludes and offline Suno selections remain included below.

### What changed in Major Features Preview 02

- **Eight revision-2 spatial routes:** all eight campaign maps add new elevation relationships with service galleries, ramps and bridge crossings. These are a new revision over Alpha 2's earlier terrain pass; they are not eight new levels.
- **Six new chapter/title illustrations:** the title, Foundry, Processional, Ossuary, Inversion and Heart artwork has been replaced with the new paintings. Intake, Reliquary and Nursery are not among these six image updates.
- **Full-size chapter interludes:** completed chapters open as paintings with a compact Descend/Descent chart control rail. Switch back to the connected eight-depth route map; future paintings stay locked. The ending now uses the Heart painting.
- **Soundtrack continuity:** the title screen reuses the Processional recording and the Heart interlude uses the existing Heart recording. They are selections from the same eight offline Suno tracks, not new compositions or extra tracks.
- **Enemy-spawn correction:** capsule/slope contact no longer produces the prior invalid spawn placement.
- **Resonance Chamber:** the existing track transport now has three procedural visual styles. The richer cathedral treatment remains in progress and has not cleared the strict visual acceptance bar.

### Still unfinished and known limits

This is a work-in-progress update, not a completed Alpha 4 or full-goal release. Further campaign and visual work remains. Physical keyboard/mouse/gamepad play, human listening, full played pacing and sustained FPS are not certified by automated checks. Gamepad support and fullscreen performance remain under development. Historical cathedral-style SoundTest experiments and unqualified concept studies remain separate from the runtime bodies and features described above.

### Previous downloads and rollback

[Major Features Preview 02](https://github.com/ihearttokyo/null-choir/releases/download/v0.2.3-alpha.4/NULL-CHOIR-0.2.3-alpha.4-major-features-preview-02-Apple-Silicon.zip) remains available for rollback. The previous Alpha 4 release also remains available: [Alpha 4 release](https://github.com/ihearttokyo/null-choir/releases/tag/v0.2.3-alpha.4) · [Alpha 4 chapter-preview package](https://github.com/ihearttokyo/null-choir/releases/download/v0.2.3-alpha.4/NULL-CHOIR-0.2.3-alpha.4-chapter-preview-Apple-Silicon.zip) (SHA-256 `f9880daac9b0036f3a106c000f2e6a8038c584ff2a52d8835af36ab86ac38b04`). [Alpha 3](https://github.com/ihearttokyo/null-choir/releases/tag/v0.2.3-alpha.3) and [Alpha 2](https://github.com/ihearttokyo/null-choir/releases/tag/v0.2.3-alpha.2) remain available as earlier rollback builds. Prior archives are not replaced or deleted.


[LICENSE](LICENSE) governs the original project and soundtrack. Official unmodified binary archives may be shared free of charge for noncommercial use; source and assets are not open source or public domain. Third-party notices retain their own terms.

## Development status

**Development roadmap:** [Major feature priorities and current work](docs/MAJOR-FEATURE-PRIORITIES.md). This is the maintained backlog and acceptance/release register. Agents and contributors start with [AGENTS.md](AGENTS.md); the roadmap distinguishes delivered features from prototypes, local candidates and unfinished requirements.

**Current release: Null Choir v0.101.** The exact package and shipping source snapshot are linked above. Source and feature-evidence details are in the release notes; matching package qualification is recorded separately. This remains a work-in-progress game: full-campaign balance, human play and sustained performance are not certified.

The source contains eight authored maps, offline selected Suno recordings, finite sprite-aware combat and saved campaign recovery. The retained Preview 06.1 release introduced the forward-aiming native Rivet Pistol and live Pixel Music Garden; v0.097 retains them, Preview 06's eight gate assemblies, chapter art and the Ossuary crossing. Original authoring sources and earlier assets remain preserved; the broader campaign and art roadmap remain in progress.

The new Rivet atlas consists of actual native Blender renders with its matching editable source. The other five refreshed weapon atlases retain their separate raster provenance and editable design companions; they are not relabeled as Blender renders. Earlier cathedral-style SoundTest work stays preserved in `source/prototypes/resonance-20261026/`, separate from the original procedural pixel garden. [DESIGN.md](DESIGN.md) remains the full project brief.

## Run and build

[Earlier builds](https://github.com/ihearttokyo/null-choir/releases) remain available for rollback. Source builds are development artifacts, not the signed/notarized release archive linked above. A source merge is not standalone-release acceptance.

Open `game/project.godot` in Godot 4.7.2, or run:

```sh
godot --path game
```

WASD moves, mouse looks, left click fires, **E** opens doors and other contextual interactables, Q/R cycles acquired weapons, Tab toggles the corner map, J opens recovered records, 1–6 selects them, and Escape pauses. **Walk over defeated enemies' equipment drops and earned seals to collect them; E is not item collection. Press Space at a usable nearby healing machine** to spend its finite stock. Gamepad defaults use left/right sticks, right trigger, A and shoulder buttons; X uses healing machinery. Settings includes sensitivity, separate music/effects gains, optional motion effects and native control rebinding. Save-and-title/quit preserve the session if saving fails and offer an explicit discard choice.

With Python 3.11 or newer, matching Godot 4.7.2 Mac export templates, Xcode and Apple's Metal Toolchain installed:

```sh
python3 tests/test_build_deadline.py
python3 tests/test_build_source.py --allow-window
python3 tests/test_macos.py
```

Shader baking requires a native macOS GPU export; headless export cannot bake these libraries. The build and native source-preservation test refuse by default before creating outputs or launching Godot. Use `--allow-window` only when opening and activating a Godot graphics window is intended; license generation and import remain headless. The builder copies the game into a temporary local folder, imports it separately, exports without rewriting the editable project, thins the official engine to arm64, applies a local ad-hoc signature, verifies it, and writes the ledger-named archive under `builds/macos/` (currently `Null-Choir-v0.096.zip`). It leaves installed templates and global configuration unchanged. This is a development app, without Developer ID signing or notarization. Extract the ZIP with Finder or `ditto`; cloud-folder metadata may invalidate signatures on copied app directories.

Build validation retains a 300-second deadline and terminates its isolated process group on timeout. The deadline fixture verifies that no live owned descendant survives.

`tests/test_macos.py` runs the exported binary's `--verify-export` path with a temporary isolated HOME. It checks all eight packed scenes, art, selected recorded audio and retained MIDI sources/soundbank, late weapons/actors/bosses, native Metal cache files, macOS 14 target metadata and the original start/fire/pause/checkpoint assertions. It does not prove GUI usability, audio timbre, frame rate or campaign completion.

## Source and checks

[ARCHITECTURE.md](ARCHITECTURE.md) describes module ownership. [Blender pipeline](docs/ART.md) covers regeneration and editable scenes; [audio playback](docs/AUDIO.md) records dependency pins, patches, licenses and runtime API.

```sh
python3 tools/check_game.py tests/test_scenery.gd tests/test_campaign.gd tests/test_level.gd tests/test_foundry.gd tests/test_processional.gd tests/test_processional_flow.gd tests/test_combat_expansion.gd tests/test_level_transition.gd tests/test_player.gd tests/test_gameplay.gd tests/test_enemy.gd tests/test_interaction.gd tests/test_autoaim.gd tests/test_completion.gd tests/test_sprite_direction.gd tests/test_save_failure.gd tests/test_music_game.gd tests/test_preferences.gd tests/test_controls.gd
python3 tools/check_game.py tests/test_metal_cache.gd
python3 tools/check_game.py --timeout 180 tests/test_save_placement.gd
python3 tools/check_game.py --timeout 360 tests/test_late_roles.gd
python3 tests/test_music.py
python3 tests/test_art.py
blender -b -t 4 --python-exit-code 1 --python tests/test_art_pose.py
godot --headless --audio-driver CoreAudio --fixed-fps 60 --path game --quit-after 20000 --script tests/test_traversal.gd -- --level=1
```

These use actual native gameplay/assets; headless input is simulated. A PASS marker and clean exit are required. The runner enforces a finite wall-clock deadline. The full late-role fixture needs about three minutes on the measured M4 host. MIDI assertions and native CoreAudio capture are separate from listening and GUI review.

Original code, compositions and art remain project-owned. Third-party notices are retained in `licenses/audio/`, packaged audio/add-on notices and `game/licenses/Godot-Third-Party.txt`. GeneralUser GS permits software redistribution but qualifies historical sample origins; that qualification is retained with the redistributed bank. No copied Doom maps, sprites or songs are included.
