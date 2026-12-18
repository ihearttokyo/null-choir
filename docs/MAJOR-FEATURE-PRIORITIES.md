# NULL CHOIR — Major Feature Priorities

Updated: 18 December 2026 (JST)

**v0.101 — [Tab opens the map](releases/v0.101.md).** P04/P05/P10 compatibility fix on the SSD branch `local/v0101-controls`, worktree `work/v0100-audit`, evidence in `work/v0101-proof`. A new control default requires a real pre-upgrade file, mixed remaps, conflict checks, actual input dispatch and a second launch. Fresh profiles alone missed this defect.

**v0.100 — [The Return Line](releases/v0.100.md).** [Audit, controls and evidence](v0.100-local-audit.md). This update includes [PR #120](https://github.com/ihearttokyo/null-choir/pull/120), `abd0a0a`, and fixes since that preview. Preserve the separate campaign checkpoint. The 18 December request adds publication, the existing Site and an Angus notification. The later installation instruction applies to each release (P10). No unrelated merges, paid services or CI triggers.

## Deferred campaign Goal (preserved)

Deliver NULL CHOIR's remaining major upgrades through coherent v0.xxx releases: high-quality coherent title/chapter/runtime artwork with genuine native8K/editable masters; eight distinctive vertical levels with two exploration loops, seven tradition-inspired structures and two unique hero set pieces per level, meaningful routes/hazards/discoveries/revelations; in-game illustrated connected progression/interludes; rich live 1995-era pixel music artwork and accessible controls; the selected offline Suno soundtrack in its intended campaign/title/progression roles; differentiated weapon/projectile capabilities and scarcity, enemy/boss/difficulty/anatomical consequences and responsive combat; complete campaign continuity, checkpoints/save/Continue/lore/endings; and matching README/existing Site/released builds for every major upgrade. Reconcile delivered/partial/missing, preserve accepted work, prioritize genuinely major improvements, independently accept each feature at at least 9.2/10 unrounded, freeze it and deliver.

## How to check off work

- A checked **foundation** means that bounded existing scope is delivered; it does not complete its larger priority.
- A checked **major priority** requires intended-use evidence, independent acceptance and the matching delivered release. Source code, a merged PR, a concept image or an automated test alone is insufficient.
- Track evidence as **source/static**, **arranged native**, **rendered**, **packed/installed**, or **human**. A result in one category cannot substitute for another.
- Before a new feature's results, freeze its scope, weighted rubric, dimension floors, material-failure veto and required evidence. Independent acceptance must be at least **9.2/10 without rounding**. Keep numerical assessments private to reviewer/integrator; authors receive concrete findings or scoped PASS. No self-grading.
- Freeze accepted source/artifact/evidence identities. Reopen only for demonstrated material regression or a changed user requirement. Nonblocking polish goes to backlog.
- Do not mark the whole Goal complete while any required major priority remains unfinished.

## At a glance

- **v0.100 delivered (18 December):** [The Return Line](https://github.com/ihearttokyo/null-choir/releases/tag/v0.100) is live on the [existing game page](https://null-choir.jaymoney.chatgpt.site/). The public Apple Silicon ZIP matches the signed, notarized archive byte for byte. The minimum 1% low was 30.4016 fps across 18 short native entry checks, not a sustained or packaged frame measurement. The immediate rollback is [v0.099](https://github.com/ihearttokyo/null-choir/releases/tag/v0.099).

- **v0.099 delivered (3 December):** [The Red Door](releases/v0.099.md) has a rewritten rescue premise, the false radio voice, editable Blender set dressing and an original score. Independent opening and arranged visibility reviews passed, all four PR checks passed, and the signed Mac build was notarized and verified. The short native runs measured a 42.72 fps minimum 1% low across 18 arranged opening/chapter-entry workloads. This is not whole-campaign or sustained performance acceptance. v0.097 was the previous public rollback; retain v0.098 evidence.

- **Performance, local:** checked 77 world models across all eight chapters, retained exact faster sprite-atlas sampling and indexed the walls without changing collision. On 3 December, exact wall/endpoint pruning cut CPU time for matched Intake hit queries and shared-material validation cut close-reservoir CPU work. Actual moving entry captures cover all eight chapters in both effects settings; this does not establish full routes or combat balance. The [frame-time standard](FRAME-TIME-STANDARD.md) separates these gains from the historical 80% whole-frame research target.

- **Red Door opening (2 December pre-release record):** [playable New Campaign prologue](RED-DOOR.md) establishes a rescue before Intake, with a decoy door, contextual controls and a threat on the return. Mara’s rescue now pays off at the Intake intermission, and her warning about a forged work order gives the player a reason to go to the Foundry. It layers ahead of the existing candidate without altering the accepted Intake maps or saved campaigns. Native test/capture evidence is separate from human comprehension, feature acceptance and packaged delivery. That pre-release evidence alone did not close the delivery gates; see the v0.099 delivery record above.

- **Available now:** v0.101. Accepted automatic fast movement (no slow-walk modifier), clearer threats and stronger pursuit remain frozen.
- **Passing bounded work:** Intake's physical bell/heart reveals, persistent machinery state, save migration/Continue and reduced-motion behavior; actual moving route evidence; source-grounded wheel-room/siphon-turn lighting correction. Preserve these passing scopes—do not reopen them for polish.
- **Artwork now frozen:** V16 passes independent whole-preview/native-detail craft review after continuous tissue, distinct bone/metal finishes and a localized heart key. The final native8192×4608 PNG/EXR passes full decode, native-detail and seam review; the compact illustration passes actual in-game UI review. Broader P02/P03 acceptance remains open. Earlier technically valid but rejected art remains retained as development evidence.
- **Next work:** preserve the v0.100 tag and the qualified v0.099 release. The larger campaign remains deferred. The v0.099 release is not overall P02/P03 acceptance.

## Where work lives

This tracked Markdown file is the source of truth for **what to do next and what counts as finished**. [AGENTS.md](../AGENTS.md) instructs agents to read it first; the [README](../README.md#development-status) exposes it to people browsing the repository. The native Goal points here rather than owning a separate backlog.

- **Requirements:** [DESIGN.md](../DESIGN.md), with current approved additions reconciled here. Do not silently weaken either; resolve material conflicts from the latest user instruction.
- **Implementation boundaries:** [ARCHITECTURE.md](../ARCHITECTURE.md) and linked feature contracts.
- **Current work, priorities and acceptance/release state:** this document. Keep the current work item below usable without chat history.
- **Historical reasoning and measurements:** dated plans, checkpoints and release notes. Read the relevant evidence, but do not revive stale status or restrictions.
- **PRs:** a review/delivery container for a coherent implementation, linked back to its priority ID. Use a draft PR once useful implementation/review work exists, not one placeholder PR per idea. Issues or project boards may later be views of this roadmap, not competing sources of truth.

### Maintenance during agentic loops

1. Read this file and reconcile actual source, branch, uncommitted work and evidence before choosing the next block. Check current native Goal status and direct user holds; a roadmap or delegated task does not authorize resuming a paused run.
2. Select the highest-priority meaningful unfinished scope; record its owner, candidate, required gates and next action. Delegate only bounded nonoverlapping work with this file and the priority ID in the packet.
3. Fold approved new ideas/requirements into the relevant stable item. Preserve the full scope; record unresolved decisions instead of quietly dropping them.
4. Update the current work item and acceptance/release row when implementation, evidence, blockers or delivery changes. Retain failed evidence and distinguish unrun checks.
5. Independently accept, freeze and deliver the coherent increment; only then check off its delivered scope and move forward. Do not create a new planning document as a substitute for implementation.

## v0.099 baseline and rollback

- Previous public release: [Null Choir v0.099 — The Red Door](https://github.com/ihearttokyo/null-choir/releases/tag/v0.099). Developer ID-signed, notarized, stapled and packed-resource tested; anonymous public ZIP download matches the verified bytes. The release does not complete the broader Goal.
- Exact export source: `77a80921c510e627f4abdf3825ae978234651c3b`; [archive and PCK identities](releases/v0.099.md). [PR #118](https://github.com/ihearttokyo/null-choir/pull/118) merged at `30c8eec7875d819a842ef9caaffc7bd51473c901`; its later test and evidence changes do not alter the export inputs.
- Canonical working repository: `/Volumes/Backup (Biz)/Null Choir/repository`.
- [Same existing Site](https://null-choir.jaymoney.chatgpt.site/) was verified for v0.099 at **version 16**, source `0ce183b455a796eba7f66ea6656c8f6da7d8456c`. Live HTTP returned the v0.099 link and exact archive checksum. This is not browser-pixel QA.
- [v0.097 rollback and historical release evidence](releases/v0.097.md) remain unchanged.
- v0.096 and all earlier rollback archives, original art/audio, editable work and user saves remain retained. Project work remains on the external drive with compatibility links.

## Delivery — v0.100 publication

Integration owner: NULL CHOIR main thread. Use branch `local/v0100-audit` in the SSD linked checkout `work/v0100-audit`, game source `47f066fdb44e0e4d743226129a5b603ffc6e5990`. The original checkout retains separate edits. Evidence: SSD `work/v0100-proof/`, not tracked. [See coverage by priority](v0.100-local-audit.md). Use the signed archive in `work/v0100-proof/distribution/`. The earlier `local/` build can reject a saved Scattergun unlock. Three fresh scripted Merciful campaigns covered both seal orders and both endings. Independent review passed the scoped local build. Follow-up: the exported pack under headless Godot reopened all 48 source-run saves plus 30 new ones. It reached the ending on Merciful. The first Relentless and Terminal runs ended in deaths, not clears. P09 passed the [short native workload and independent review](v0.100-local-audit.md#native-frame-result). P10: signed, notarized, stapled and verified after extraction. The tag identifies this release separately from main. Independent prepublication review passed at tag commit `d62e0a0`. GitHub release 487187771 and public Site version 17 (source `8b260ef`) were verified anonymously: both download buttons, the 281,427,586-byte ZIP, both new game captures, controls and rollback link. No main merge. After publication, the verified v0.100 app was installed in `~/Applications` and v0.099 moved to Trash. The already-running SSD session was preserved. See SSD `work/v0100-proof/distribution/publication.json` for delivery and notification status; never resend without checking delivery.

## Historical assignment — major creative consultation and music completion

Jared's2November direction supersedes the historical v0.097-only stop for this scoped work: consolidate the big art/world/remaining production questions into one deep Pro consultation; finish **P05/P06** rather than inventing cosmetic additions; defer minor bug-fixing/ground-detail polish. Preserve essential correctness, accepted assets and original recordings.

- **v0.097 handoff completed:** PR116 merged as `d8e058b0856811677b19699ee5f94ba39785904e`, final exact-head checks passed, external main synchronized, same Site updated, authorized Angus message delivered once, native Goal paused. Do not resend that notification. P01 remains accepted/frozen.
- **Latest authority (2November):** native Goal resumed. Jared explicitly permits bringing Chrome forward for this consultation. Create the consultation thread, submit the prepared mega prompt once, inspect/capture its complete report and any actual images, independently adjudicate the proposals and implement **Intake art and world first (P02/P03)**. Preserve accepted work; deliver the next coherent release only after independent acceptance at **9.2/10 or higher, unrounded**, with actual source/build/Site evidence. No new Angus notification authorized.
- **Consultation recovery (4 November):** the separately reserved retrieval-only follow-up completed. Expanding its “Worked for10m 40s” section exposes all numbered parts, not only the final coverage JSON. Full rendered conversation text (297,859 characters) and indexed recovered report/code parts (271,983 characters) are retained outside Git under external `work/pro-consult-major-upgrades-20261102/recovery-inline-20261103/`. All 17 report sections, appendices and 12 proposal files are present inline; binary PDF/ZIP layout and separate package receipts are not retrieved. Four original concept PNGs remain inspected/retained. Full substantive text/code and all four reference images have now been read/inspected; selected mechanisms are locally dispositioned in the private Intake adjudication. This is advisory source evidence, not feature acceptance. No Library upload occurred or is required. No duplicate broad consultation.
- **Latest4 November scope:** Goal active; implement Intake first. Angus reports some areas too dark. Preserve suspense through broad value separation and localized asset-grounded practicals, readable safe floors/threats and warm/cool depth—not a blanket exposure wash. Seven-lamp fixture should carry actual visible candle/flame forms at source-bound cups, subtle flicker with steady accessibility state and bounded pooled light. No new shadowed-light forest, strobe or collision/stock changes. Test both ordinary and reduced-effects moving output.
- **Lean workflow:** Sol design/integration/checking; Luna xhigh bounded implementation/research allowed, no Astra. Theo’s relevant latest video was directly opened and its full auto-generated YouTube transcript read. Official TStack commit `1085050f3baed1ac724caa4a8166145fb2ac88af` was inspected and installed: eight compatible skills registered explicit-only; incompatible cross-provider council recoverably retired/de-registered, pinned source and backups retained. Catalog/registry validation passed. Use bounded Sol review and retained-failure/actual-output comparisons without weakening the independent unrounded 9.2 gate. Existing goal-loop/loopgen/domain safeguards were not superseded and remain intact.
- **Current4 November implementation:** Luna owns new finite Intake mechanism/strict three-envelope codec and editable art, with Sol design/checking. New seven-lamp practical module adds source-anchored batched flame cores/shells and two bounded shadowless lights; six existing nave sconces extend actual reach10.08→14.4m without changing energy/color/positions or ambient. Actual hidden Mobile/Metal, 11 matched views independently show clearer entry floors/fixture/arches while retaining dark recesses; hero approaches remain unresolved. Corrected real-renderer practical checks cover anchors, observable phase, pause and reduced-state stillness. Dummy MultiMesh query limitation/initial compile failures remain retained, not mislabeled passing. This is bounded arranged/rendered preparation, NOT P02/P03 acceptance, performance or release.
- **Intake service integration:** editable source and two independently articulated GLBs built after two retained footprint failures. Actual isolated Godot import and Main/Level interaction/save/failure-rollback fixture pass; independent Sol code review approved the strict codec and resolved the sole world-fixture finding in round2. The failed-save witness now observes prior poses/markers and exact durable bytes without repairing presentation. Audio-fixture teardown leaks were reproduced and fixed with the existing mixer-drain convention. No rendered feature, performance or package acceptance follows from these checks. Art v3 preview failed the independent structural gate (flat stage/black voids/weak heart hierarchy); a coherent receding-nave revision is underway before any8K render.
- **Current structural/meaning gate (5 November):** final bell-v3 attempt02, heart-v3 attempt03 and derived heart-frame-v2 pass independent source/artifact review and bounded actual Mobile/Metal image review (`service-candidate07`,30frames). The actual shield exposes attached tissue, exposure persists on reversal, and clearly differentiated loaded/slack tendons transfer to their attached destinations. Main interaction/save/rollback/Continue, allthree save envelopes, real persisted reduced motion, pause-bound transitions and affected migration/routes pass scoped tests. Preserve this bounded world freeze. Native04/05 now provide honest joined ordered-loop/seven-structure coverage (including a separately arranged gated solar view and actual walking frames), but independent readability review FAILS the wheel reservoir and lower siphon turn. The two local source-grounded corrections now independently PASS paired normal/reduced pixel review (candidate06), retaining dark recesses: a roof-safe wheel-room sconce and extended existing lower-siphon pool. Non-light map fields match exactly; old failed images/overall04FAIL and unchanged geometry/route evidence stay retained. No whole-feature numerical acceptance yet. Original hero sources and P01 player/enemy sources remain unchanged. Existing unrelated encounter-ammo failure remains documented.
- **Intake gate:** prospective `INTAKE-P02-P03-v1` scope/rubric retained under external `work/intake-upgrade-20261102/acceptance-v1.json` before any new candidate renders. Parent inspected the selected Intake reference and rejectedpilot02: center stair still hides the heart and the modeled architecture/canopy lack the selected direction's craft. Reassess composition before another render; no upscale or primitive assembly may stand in for an accepted editable/native8K master. Both hero experiences, loops, seven structures and actual player-height readability must remain meaningful.
- **Intake preparation evidence:** all four currently generated Pro concept images inspected and privately retained; they are1536×1024 or1672×941, not8K. Original editable bell source retains216objects with semantic structure roles; heart retains184objects, enabling nondestructive reuse rather than inventing a primitive substitute. Original files remain unchanged. Source/layout/save and native navigation baselines report zero failures. The old traversal controller's momentum overshoot and a new overstrict reported-velocity predicate were retained as FAILs; independently reviewed input-only controller/arrival correction now passes all12 forward/reverse routes and240released-coast observations (3702ticks). This is source-native geometric traversal, not new-art, hazard, physical-input/full-speed or earned-campaign acceptance.
- **P05/P06 reconciliation:** independent source audit found no demonstrated missing major music feature or material runtime defect. Preserve Pixel Music Garden, three styles, measured Music-band response, reduced motion, eight recordings plus separate title selection, one transport owner and persisted volume. Music/SoundTest code is unchanged from the released baseline.
- **Current evidence:** nine source-native headless/Dummy suites pass: recorded transport, Suno menu roles, SoundTest component/menu/spectrum/motion/procedural art, Main gameplay audio and arranged restored-route/ending callers. Tests used a separate application userdata namespace; no user saves were used. Raw logs/results: external `work/music-qualification-20261102/`. This is not rendered UI, physical keyboard/controller input, actual listening, shipping-template or earned full-campaign proof.
- **New bounded P06 evidence:** Actual Main/Music ending and reentry both request `title` then `interlude`, independently reproduced in an isolated headless/Dummy probe. Final role is correct; no audible defect is claimed. Raw evidence: external `work/music-qualification-20261102/probe_ending_role_sequence.log`. No production fix applied; full recovered proposal text is now available for local adjudication; original PDF/ZIP bytes remain unretrieved.
- **Still open:** intended-use navigation/readability verification and actual audition of all eight selected recordings, musical fit, repeat seams and role transitions. Do not check off P05/P06 from source tests alone or fabricate numerical acceptance. Sound test currently continues background music when focus leaves; campaign pauses. This observed policy is not itself a demonstrated defect.
- **Next:** finish current-source qualification, signed-package and same-Site delivery. Final native8K and compact actual-UI gates now pass. The craft gate is now passing; do not reopen it for optional polish.
- **Frozen world scope:** source-grounded wheel-room/siphon-turn lighting passes paired native normal/reduced checks; physical hero reveals, persistent load paths and save/Continue behavior pass their bounded checks. Preserve all passing runtime hashes.
- **Selected artwork:** V16's whole preview and actual8192-camera-raster detail crops independently pass the frozen craft floor. Continuous myocardial geometry, tension-folded membrane, two original1254px flat albedos, supported portal construction and distinct finished bone/metal resolve the retained failures. The localized450W art key improves heart readability without changing game lighting or global ambient. These are not8K textures or reference-scene projections.
- **Retained contrary evidence:** V8 produced a genuinely native8192×4608 PNG/EXR with successful full decode/seam checks but failed artistic craft. V9–V15 are development variants, not accepted masters; their failed checks remain retained. V16's own complete master now passes full PNG/EXR decoding, original/native crop and all six representative seam reviews.
- **Qualification:** portable native-render and scoped derivative recipes pass source review. Encoder7tests include an explicitly synthetic8K-sized positive fixture, not art evidence. Five strict historical-current art checks correctly reject changed source against frozenv0.097 receipts. Finish the additive current-source qualification; never repin or weaken old evidence to hide that drift.
- **Delivery still open:** compact contract/UI, current-source captures, qualified signed/notarized package, independent feature acceptance, README and existing Site. Candidate v0.098 is allocated; publication remains pending and publicv0.097 remains rollback. P05/P06 follow Intake.


### Independent P02 preparation — retained, not accepted

Two editable Intake scene candidates and actual 1280×720 CPU previews are retained under `source/art/chapter-native-v1/` (currently untracked), with private receipts in external `work/chapter-masters-native/pilot01/` and `pilot02/`. Existing selected references were inspected. Pilot 1's independent review found structural composition/craft failures; pilot 2 removes the helper cube and foreground ceiling, but the stair still obscures the heart and the bell/architecture remain below the selected direction. Neither is an accepted master, an actual 8K render, a runtime replacement or part of v0.097. An 8K scene setting alone does not meet P02.

On authorized resumption, reassess the structural composition and craft before another bounded preview; do not scale a rejected preview to 8K or replace accepted runtime paintings. Preserve the selected references, original sources, both rejected candidates and their receipts.

## Deferred campaign execution order (historical, not current authority)

1. **P01 is accepted and published as v0.097.** Its merge/notification/pause handoff is complete. Preserve the frozen increment.
2. **Under the November assignment**, retain the completed consultation and continue **Intake P02/P03** as the next coherent major art/world block; retain P05/P06 remaining qualification without letting it stall the creative upgrade. Choose from actual source and rendered evidence, not catalog counts. Preserve the staged machinery work until it can meet its own contract.
3. Close substantive gaps in **P04–P08**, reusing delivered foundations and unaffected evidence.
4. Apply **P09 and P10** to every affected increment. Deliver each accepted major block, then continue to the next; do not endlessly polish a passing feature.

---

## [x] P01 — Readable threats, frightening pursuit and automatic fast movement

**Status: independently accepted and published in v0.097; frozen within this scoped playability increment. The merge/notification/pause handoff is complete; see current assignment above.**

- [x] v0.096 provides eight directional enemy/boss runtime bodies, role-specific attack tells, earned seal bearers and exit wardens.
- [x] v0.096 provides Doom-inspired acceleration, friction, momentum and native collision/slide foundations.
- [x] Deliver automatic fast movement with **no slow-walk modifier**. Shift, the legacy run binding and its controller equivalent must not slow the player. Preserve analog strength and existing input/pause safety; keep old serialized preferences compatible without advertising an obsolete control.
- [x] Keep ordinary creatures readable when they leave fixed light pools. Preserve shaded original artwork, alpha/hit coverage, local darkness and depth/occlusion; no global fill or fullbright replacement.
- [x] Deliver faster role-specific pursuit and genuinely fast, readable, dodgeable lunges. Preserve locked aim, wall/ground collision, finite reach, one contact per charge, recovery and distinct ranged/summoning roles.
- [x] Inspect moving current-source output at640×360 across all eight chapters, near/mid distance, dark-pool transitions, occluded negatives and reduced effects. Measure aggregate Mobile lighting cost; do not infer sustained FPS.
- [x] Qualify affected recovery, saves, combat/art-consumer contracts and the actual portable build; independently accept and deliver through P10.

**Earlier partial evidence, not sufficient alone:**13 independent pace/direction/finite-commitment observations (all eight roles, ranged-strafe and Warden alternate-attack admission),274 finite-supply state checks and actual checkpoint disk-failure/Continue/focus-loss cases, plus270 arranged native movement cases with legacy modifier held/released; native slide/corner checks; real crawler AI contact/dodge/wall-stop/full-charge-pose checks; brute/Warden grounding and shared finite charge-lane checks; ordinary enemy telegraphs; enemy damage/infighting/death;32 atlas-direction selections. Headless fixed-clock evidence is not rendered visibility or human feel. Light configuration/ownership checks are not pixel acceptance. Failed attempts and their diagnoses remain retained.

The current326-frame set and strict technical joins supplement—not relabel—the older evidence. See [player-fix notes](POST-V0096-PLAYER-FIXES.md) and [exact release/evidence limits](releases/v0.097.md).

## [ ] P02 — Coherent title, chapter and runtime art with true native8K/editable masters

**Status: runtime foundations delivered; native8K/master-source requirement unproved.**

- [x] Title and eight chapter paintings are consumed in-game at their actual delivered resolutions.
- [x] Directional runtime bodies, the corrected forward Rivet Pistol, eight living thresholds, dimensional wall families and healing-machine families are delivered in their accepted scopes.
- [ ] Reconcile genuinely sub-rubric title/chapter/runtime artwork into a coherent production direction without regenerating accepted assets unnecessarily.
- [ ] Deliver genuine native8K chapter masters and matching editable/native or Blender authoring sources. A small raster upscale, concept sheet or loosely matching design companion does not satisfy this requirement.
- [ ] Generate and inspect selected references before substantial new art authoring. Retain actual outputs, originals, provenance, editable scenes, textures and export recipes.
- [ ] Verify compact runtime derivatives against their actual consumed pixels, framing, animation and gameplay size. Never ship authoring masters as runtime textures unnecessarily.
- [ ] Independently accept the art in actual use and deliver the matching package and public presentation.

## [ ] P03 — Eight distinctive vertical worlds with meaningful machinery and route consequences

**Status: topology and asset-count foundations delivered; deeper purpose, staging and consequences partial.**

- [x] All eight chapters already have two authored closed exploration loops, two unique hero IDs and seven tradition-associated constructions; elevation, seals, discoveries and return encounters exist.
- [x] Eight volumetric wall families and living gates are delivered. They are not eight wholly rebuilt maps.
- [ ] Qualify each chapter's distinctive visual identity and purposeful staging, not merely its asset count or recolored props.
- [ ] Give each loop a memorable, genuinely unique hero experience; retain/edit actual Blender sources where new articulation or geometry is required. Do not animate material-merged runtime meshes as though they were semantic mechanical parts.
- [ ] Add meaningful route choices, readable hazards, safe alternatives, discoveries and revelations tied to the restraint machinery. Avoid unavoidable damage, seal-order dependencies and supply softlocks.
- [ ] Preserve both Blood→Ivory and Ivory→Blood routes, real floor/roof support, navigation, collision, checkpoints, discoveries and finite recovery resources.
- [ ] Demonstrate both loops and their consequences in actual player-height moving output, then independently accept and deliver.

Seven aesthetic directions: Christian, Buddhist, Shinto, Islamic, Hindu, Jewish and ancient Egyptian. Model recognizable structure, chapter-specific purpose and intentional staging. A hero may fulfill a tradition category when its actual design supports it; seven additional unrelated assets are not required. The fictional manipulation is the antagonist, not a real religious community.

| Chapter | Existing hero anchors to preserve/deepen | Major world acceptance |
|---|---|---|
| Intake | Skin bell; siphon heart | [ ] |
| Foundry | Vertebral furnace; marrow crucible | [ ] |
| Processional | Walking bone organ; ossified palanquin | [ ] |
| Reliquary | Face halo; memory wheel | [ ] |
| Nursery | Gestation engine; seed orrery | [ ] |
| Ossuary | Rib bridge; bone mandala | [ ] |
| Inversion | Surgical cradle; tilted gyroscope | [ ] |
| Heart | Mouth restraint; pulse mandala | [ ] |

**Preserved candidate:** the16-apparatus “The Restraint Answers” machinery tranche has source, pure-logic and arranged-physics work. It is **unaccepted, not integrated and not part of v0.097**. Reuse it only after current-source recheck and actual world/readability/recovery evidence. Do not mistake four hazard templates or a static placement test for completed world identity.

## [ ] P04 — Illustrated connected progression and interludes inside the game

**Status: delivered foundation; full journey/completion qualification partial.**

- [x] An illustrated connected descent chart and unlocked chapter interludes exist in-game, not only on the website.
- [ ] Reconcile any remaining major gaps in connection, chapter identity, unlock/completion states and ending presentation.
- [ ] Exercise progression through real transitions, Continue and checkpoint recovery, including accessibility/focus and retained lore states.
- [ ] Independently qualify the full intended journey and deliver any required substantive improvement. Do not rebuild the existing chart merely to add illustration counts.

## [ ] P05 — Rich live1995-era pixel music artwork and accessible controls

**Status: accepted Pixel Music Garden delivered; broader major gaps must be demonstrated.**

- [x] The original cute, crisp16-color live Pixel Music Garden, transport, variants and real Music-bus band response are delivered.
- [ ] Reconcile any genuinely missing major music-responsive experience without replacing accepted art with a smooth generic visualizer or inventing a scene-count requirement.
- [ ] Preserve accurate playback ownership, transport, volume, focus, pause, settings and reduced-motion/reduced-effects behavior.
- [ ] Verify accessible keyboard/controller/remapped controls and readable HUD/settings in intended use. Include P01's removal of any movement modifier.
- [ ] Independently accept and deliver any substantive extension; otherwise retain the frozen foundation rather than polish it indefinitely.

## [ ] P06 — Selected offline Suno soundtrack in the intended campaign roles

**Status: eight selections and role playback delivered; listening/perceptual fit incomplete.**

- [x] Eight selected recordings play offline; title uses the selected Processional recording and interlude/completion uses Heart. Original recordings, MIDI and editable composition sources are preserved.
- [ ] Reconcile the actual title, eight campaign, interlude and completion roles, switching, repeat boundaries, pause/resume, restart, volume/mute and ownership in the current build.
- [ ] Audition the recordings and transitions for actual musical fit and audible seams. Technical playback checks cannot establish unheard music quality.
- [ ] Verify the standalone package needs no host conversion tools or online playback dependency. Do not generate redundant songs merely to increase counts.
- [ ] Independently accept the remaining role/fit work and deliver; keep human listening distinct where still unrun.

## [ ] P07 — Differentiated arsenal, scarcity and authored combat consequences

**Status: substantial v0.096 systems delivered; encounter-level qualification and broader consequences partial.**

[Pressure and Purpose](PRESSURE-AND-PURPOSE-EXPERIMENT.md) is the source preview for related P04/P07/P08 changes: shared ammunition, distinct enemy attacks and weapon reports, optional traps, a corner map and direct record access. It does not count as a released build or close these priorities.

- [x] Six weapon/effect families, finite carrier-earned equipment, partial-capacity pending drops, walk-over loot/seals and32 finite Space-operated healing points are delivered.
- [x] Worker pressure-clutch and Nursery Warden front pressure-node mechanics are delivered within their authored scopes. They are not universal headshots or general anatomical hitboxes.
- [ ] Reconcile meaningful projectile/hitscan speed, range, spread, bounded per-shot variation, cadence, penetration/splash/stagger and tactical capability differences through real near/mid/far encounters.
- [ ] Validate inverse-power ammunition scarcity and sustainable guaranteed prefixes across both seal orders, all difficulties, low carryover, misses and zero optional supplies. Do not count a victim's own drop as ammunition available to defeat it.
- [ ] Extend enemy/boss/difficulty/anatomical consequences only where authored visible anatomy, collision and readable state support them. Preserve directional coverage, meaningful seal/miniboss fights, fairness and responsive feedback.
- [ ] Preserve finite partial/pending stock, save/Continue/checkpoint semantics, one-shot grants, useful-only automatic collection and deliberate finite environmental healing. No arbitrary floor supplies, farming, regeneration or reloading.
- [ ] Exercise current actual encounters and affected recovery/accessibility; independently accept and deliver without reopening frozen artwork absent a demonstrated regression.

## [ ] P08 — Complete campaign continuity, recovery, lore and endings

**Status: campaign systems and retained completion runs exist; complete current-context qualification partial.**

- [x] Eight maps, progression, checkpoint/save/Continue, optional records and two endings exist. Local v0.100 earned both endings with live AI and finite stock in scripted Merciful runs. This does not establish every route/difficulty or human playability.
- [ ] Reconcile real current route continuity, including old Blood/Return concerns only if current evidence still reproduces them.
- [ ] Validate earned campaign traversal, checkpoint restoration, death/restart, save failure, Continue, lore ownership and ending selection on the current release composite.
- [ ] Preserve existing saves, all resource envelopes, finite grants/depletion and legacy migration. Reject malformed state atomically without corrupting current progress or user files.
- [ ] Evaluate actual pacing and balance against the intended first-play experience; keep the75–100minute campaign and8–12minute chapter targets labeled targets until measured.
- [ ] Independently qualify and deliver the complete intended campaign. Arranged fixtures cannot be relabeled earned full-campaign success.

## [ ] P09 — Moody local illumination, performance and intended-use evidence

**Status: local lighting delivered in scoped v0.096 contexts; P01 ordinary-threat visibility qualified; broader performance evidence remains open.**

- [x] Local non-ray-traced practical illumination and dark negative space are delivered foundations.
- [ ] Keep threats, navigation, machinery, loot, healing and attack tells readable without blanket ambient fill. Qualify P01's ordinary-actor fix and overlapping lights at actual640×360.
- [x] For the v0.100 short entry workloads, meet the [v0.099 performance standard](FRAME-TIME-STANDARD.md): independently ≥9.5/10 unrounded and ≥30 fps 1% low across the shipping workload, without material regressions. Retain the earlier 80% comparison as research.
- [ ] Measure relevant frame cadence, memory and load behavior on native hardware after affected changes. Do not infer sustained FPS from headless, fixed-clock, static or screenshot checks.
- [ ] Keep human physical-input feel, listening and first-play pacing explicitly separate from automated evidence. Seek/record human evidence where needed without blocking unrelated qualified increments.
- [ ] Preserve fresh memory/disk admission, serialized heavy native/render/build jobs and unrelated app/window states. Blender runs background CLI only. No paid/account/runner fallback or resumed unrelated retrieval holds.

## [ ] P10 — Coherent releases, actual builds and matching README/Site

**The v0.100 tag, public archive and existing Site are verified. The remaining checklist applies to every release; signing alone never establishes public delivery.**

For each major release:

- [ ] Allocate the next identity through `docs/build-iterations.json`; use **Null Choir v0.xxx** consistently. Never reuse a failed issued ordinal or advance for packaging/test-only retries.
- [ ] Bind the accepted scope to exact source, runtime assets and evidence. Finish independent review and material findings; retain rejected attempts honestly.
- [ ] Batch a coherent PR. Before a CI trigger inspect scope, exact-SHA results and expected cost; preserve protections, resolve substantive review findings and merge SHA-bound. No skip/status tricks, unchanged-failure reruns without diagnosis or paid fallback.
- [ ] Produce and test the actual self-contained Apple Silicon package, including all affected chapter/art/audio/save contracts and offline resource consumption.
- [ ] Verify Developer ID signing, notarization, stapling, system checks, archive identity and actual downloadable bytes. A source merge or signing-only milestone is not a delivered build.
- [ ] Update the repository README, release notes and **same existing Site** with truthful player-facing copy and actual captures matching the qualified package. Preserve its public audience and rollback URLs.
- [ ] Retain originals, editable masters, audio, user saves, recovery history and previous releases. External notifications require their own exact authorization; do not resend the completed v0.096 Angus notification.
- [ ] **Every Mac release:** install the verified app in Jared’s `~/Applications`. Verify the installed version, signature and game data before moving the replaced NULL CHOIR app to Trash. Confirm only one version remains installed. Preserve saves, original builds and rollback archives. Open the installed copy unless the same release is already in play; never interrupt a session or start a competing save writer. Honor any newer hold.
- [ ] Freeze the passing increment and update this checklist; continue the next major priority only when authorized. The30October release/pause boundary was fulfilled; follow the latest scoped assignment above.

## Working acceptance and release register

Add one row per coherent major block; retain links to exact evidence. Mark a parent priority complete only when all its required scope is delivered.

| Block | State | Exact source / evidence | Next action |
|---|---|---|---|
| P04/P07/P08 Pressure and Purpose | Merged source preview | [PR #120](https://github.com/ihearttokyo/null-choir/pull/120), `abd0a0ab15fb746b9acc054bf715a9f336897eba` | Preserve as local comparison baseline |
| P04/P05/P10 control upgrade | [v0.101](releases/v0.101.md), scoped fix | `166ccec` independently accepted. Same legacy preferences in both packs: Tab failed in v0.100, toggled live map in v0.101. 876 binding checks, separate preference save, rollback and nine extracted app checks passed. | Verify public bytes, Site and installed copy; preserve v0.100 |
| P04/P07/P08 The Return Line; P01/P09/P10 checks | [v0.100](releases/v0.100.md), scoped preview | `47f066f`, [local audit and evidence index](v0.100-local-audit.md); independent scoped pass, both scripted endings and 78 exported-data Continue checks (32 of these saves independently reviewed on source) | Short frame gate passed. Released 18 December via tag `d62e0a0` and Site v17. Human play/listening still open |
| v0.099 The Red Door | Delivered, scoped | [Verified release](releases/v0.099.md) | Keep as rollback |
| v0.096 accepted foundations | Delivered; scoped, not whole Goal | [Release notes](releases/v0.096.md); [retained public release](https://github.com/ihearttokyo/null-choir/releases/tag/v0.096) | Preserve; reopen only demonstrated affected regressions |
| v0.097 readable pursuit / automatic fast movement | Independently accepted; package and same Site published; frozen | `e8f2de5c4728938632552813de84703885145486`; external `work/behavior-checks/`; [candidate notes](POST-V0096-PLAYER-FIXES.md) | Handoff completed; preserve frozen P01; never infer notification resend authority |
|16-apparatus machinery tranche | Staged; unaccepted, not integrated | External `work/local-lead-20261029/chapter-consequences/` | Recheck exact candidate and qualify real world/route consequences before promotion |
| Native8K/editable chapter masters | Two Intake pilot scenes/previews retained; unaccepted, no actual 8K render | Untracked `source/art/chapter-native-v1/`; external `work/chapter-masters-native/`; accepted paintings unchanged | Structural composition/craft reassessment, then bounded preview before true masters and consumed derivatives |

## Resume notes and source references

- [Design requirements](../DESIGN.md), [architecture](../ARCHITECTURE.md), [historical major-upgrade plan](MAJOR-UPGRADE-PLAN-2026-10-26.md), [earned-arsenal contracts](EARNED-ARSENAL-IMPLEMENTATION.md).
- Current operational checkpoint: `/Volumes/Backup (Biz)/Null Choir/work/CURRENT-STATE.md`. Raw private evidence and numerical reviews stay outside public Git.
- The nine reviewed healing-machine importer remaps are now committed; unrelated generated UID/import files, P02 art and private work remain untracked and must not enter the release by blanket staging. Historical minimal descriptors and diagnosed failures remain preserved.
- Full access is active for the lead; no additional access setup is requested. Respect actual tool/security boundaries, and do not revive aborted stale child approval calls. Preserve the selected lead model/tier and current permissions; no silent capacity/model/billing substitution.
- The old plan contains superseded time-of-day/model/status text. Current user authority and verified release facts take precedence; do not resurrect retired holds, old one-shot grants or already-completed consultations.
