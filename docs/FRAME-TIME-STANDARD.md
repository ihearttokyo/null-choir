# NULL CHOIR whole-frame standard (P09)

**v0.099 release gate (3 December):** independently score at least
**9.5/10 unrounded** and achieve **at least 30 fps 1% low** in each declared
shipping-settings workload. The earlier 80% reduction remains a research
target and historical comparison, not a v0.099 release blocker.

For this release, 1% low is 1,000 divided by the arithmetic mean in
milliseconds of the slowest ceiling(1% of N) consecutive frame intervals.
The limit is an unrounded 33⅓ ms mean for that tail. Document the sample
count, p99, maximum frame, and hitch counts. Preserve all sampled active
gameplay hitches; report launch, loads and transitions separately. Use the
normal window render loop with shipping VSync and the exact release candidate;
never substitute forced offscreen frames or a pooled favorable average.
Native draw intervals are not independent timestamps of physical presentation.

## Freeze the comparison before trusting gains

- Baseline: the last locally playable Red Door + reservoir fix, before this
  performance pass. Record the production tree and package, game settings,
  engine/driver, Mac, resolution/render scale, quality/accessibility mode,
  display refresh, VSync and thermal/power conditions. Keep the same settings
  in the candidate. Preserve raw samples and output captures, including fails.
- Historical 80% research comparison: in each predeclared matched scene, report median, p95 and
  p99 **end-to-end frame times**, equivalent work done, and hitch counts
  and longest observed frame. Require candidate median and p95 ≤20% of their
  baseline values in **each** scene, with no p99/hitch regression. Do not
  substitute a favorable pooled average. Separately compare cold-start and
  first-use hitches, memory, and load times; don't discard them as warm-up.
- v0.099 shipping workload (latest direction): short native checks in the
  opening and all eight chapter entries at the shipping resolution and
  settings. Use ordinary and reduced-effects observations. Record the
  lowest individual workload's 1% low, conditions and sample counts.
- Crowded combat, longer repeated routes and broader reservoir/set-piece
  matrices are useful diagnostics, not required for this release.
  Do not imply those longer workloads were qualified by the short check.
- Measure uncapped native game work to avoid refresh-rate quantization and run
  a separate shipping-VSync cadence check. A hidden/offscreen draw probe,
  source inventory, microbenchmark, or timing of only physics/only rendering
  may direct work, but cannot establish the whole-frame or physical display
  result. Record unavailable GPU counters as unavailable, not zero cost.

## Independent quality assessment

Use the exact candidate and matched native evidence. Weight visual fidelity
and readability 30%, unchanged gameplay and responsiveness 30%, frame cadence
and resource stability 30%, accessibility/recovery and operability 10%. Require
overall **≥9.5 unrounded**, each dimension ≥9.2, and no material regression:
no missing/late threats or tells, moved hit areas, visual pops or light wash,
gate/collision/recovery or stock regressions, or performance bought by lower
resolution, hidden active assets, altered gameplay/physics, or benchmark-only
shortcuts. Preserve accepted originals and rollback. No public numerical
review scores, self-grading, or release claim before the required gates pass.

## Candidate order

1. Reproduce, inventory all eight levels and rank visible GPU and CPU work by
   native traces. Separate heavily reused opaque meshes from actually blended
   set pieces, shadows, shader/atlas first use, AI, physics, HUD and audio.
2. Remove work with an exact-output contract first. Profile changes in isolation
   before running the combined whole-frame matrix. Do not rewrite all assets
   based on triangle count alone.
3. Only then explore batched repeated opaque scenery, authored close-up safe
   LODs, and bounded transparency/lighting work where native evidence supports
   it. Hold to the same image, navigation and combat requirements. Stop an
   alternative if it loses quality or simply moves the bottleneck.


## First measured increment

The read-only census found 77 distinct authored world GLBs across eight
chapters (286,621–694,066 source triangles per chapter before culling/LOD and
excluding built walls, enemies and healing machines). Repeated cathedral
vaults and vault set pieces in Nursery, Ossuary, Inversion and Heart are
candidates, not measured bottlenecks. Nursery and Inversion contain authored
blended surfaces; keep those on a separate overdraw investigation.

The enemy-atlas sampler now skips rows that cannot beat the best occupied
texel in each bin and compares decoded alpha bytes directly. This leaves
every tested selected pixel unchanged; 444 paired comparisons covered
eight imported body atlases and synthetic edge/alpha cases. In one bounded
native headless run, the matched cold sampling batch took 2.178 s before
and 0.159 s after. A separate lazy-readback trial did skip unnecessary cold
reads correctly, but its repeated native-frame runs were unfavorable.
That trial was backed out of the working candidate. The narrower exact
atlas sampler remains.

Neither result measures total frame time. Existing synthetic aim-resolution
and aim-publication failures were reproduced on the pre-pass baseline;
narrow sprite and aim-observation tests passed. Baseline identity and
asset/candidate test receipts are retained in the external work folder.

## Native diagnostic, not a release result

A bounded Mobile/Metal comparison now runs the production title, near and
far views with a live aimed Intake reservoir prompt, the Intake spawn
sightline, and the Red Door. The hidden 1280×720 viewport is a diagnostic,
not a test of physical presentation. It used the exact 519-file source
baseline and kept raw frame, physics and render counters.

In the first matched diagnostic, the Intake spawn view reported a median
1,140 visible draw calls and about 591,000 visible primitives on both
sources, versus 127 calls and about 4,400 primitives at the close reservoir.
That makes the wide view a better candidate for render optimization than
indiscriminately reducing reservoir detail. There was no consistent
whole-frame improvement in the first runs, and the renderer did not expose
an explicit GPU-time counter. Do not attribute the timing difference to
one subsystem or treat this run as meeting the target.

The V3 A/B/B/A follow-up also missed the gate: Intake spawn medians were
4.68 and 4.84 ms on the baseline and 9.78 and 9.71 ms on the full trial.
Keeping V3 and isolating the readback change gave 4.64 and 9.54 ms; that
inconsistency prevents a causal or sustained improvement claim. Figures are
hidden test intervals, not the player's displayed FPS.

A second interleaved diagnostic used the engine's
[per-viewport render timers](https://docs.godotengine.org/en/stable/classes/class_renderingserver.html#class-renderingserver-method-viewport-get-measured-render-time-gpu).
The CPU timer reported usable data, but the GPU timer produced no positive
samples in this setup. On the observed low-power battery setting, even the
same source's repeated Intake timings varied considerably. The next
qualification needs repeatable power/display conditions and the full
moving workload, not another favorable single capture.

Wall render meshes now reuse identical vertices across triangles. Expanding
the indexed arrays reproduced the old ordered positions, normals, UVs and
collision faces in all eight chapters. Stored wall vertices decreased from
1,277,640 to 783,389 (38.7% fewer, plus the new index arrays). This is not
a 38.7% memory or frame-time claim. The separate static-prop batch trial
reduced visible submissions at the Intake spawn but changed the rendered
view; it is not part of this candidate.

## 3 December: before/after checks on live game objects

- The hit query can now discard billboards whose exact plane is past the end
  of a shot or behind the native wall hit, before reading atlas pixels.
  Ninety paired rays in two actual Intake poses produced identical results.
  In alternating 360-query batches, median CPU time went from 117.29 to
  62.47 ms at spawn and from 117.84 to 61.28 ms by the entry reservoir.
  These are aggregate query times, not times per game frame.
- The reservoir validator still checks every part and its material binding.
  It now checks each shared finish once per synchronous scan, not once per
  part. The 122-part Intake fixture went from 1.017 to 0.735 ms per scan
  (paired CPU medians); both versions reject a live shared-material change.
- The first complete hidden Mobile/Metal before/after arms on AC had very
  similar, roughly 8.4 ms intervals. The next arm failed to collect a complete
  cathedral sample. This is not a controlled frame-time win.
- An explicitly no-swap native test recorded only callbacks from its own
  renderer draws, separating those intervals from display refresh. One
  matched frozen-baseline/candidate pair gave Intake reservoir near p95
  3.88→3.42 ms, with median 1.20→1.29 ms; the cathedral p95 was unchanged
  at about 3.95 ms. The pair does not show the target and cannot establish
  a sustained improvement or display result.
- Two interleaved exact V6 runs gave close-reservoir p95 of 3.40–3.43 ms
  versus 3.86–3.88 ms on the frozen baseline; the close median did not
  improve. Cathedral p95 was essentially unchanged in one pair and slower
  in the other. This fixed-pose result is neither the whole-frame target nor
  a reason to lower geometry quality or alter simulation cadence.

## Normal-window feasibility (3 December, arranged short sample)

The accepted opening source ran on an Apple M4 in a visible, non-minimized
normal window with Mobile/Metal, VSync enabled, 60 Hz, 1280×720 logical and
2560×1440 effective viewport. The trace collected 1,538 consecutive draws.
The short standard opening interior sample measured 57.65 fps 1% low and
the 16 short chapter-entry interior samples all exceeded 30 fps 1% low
(lowest 33.69). Scene setup ranged from 1.62 to 3.02 seconds in that run.
This feasibility trace used Dummy audio and separated setup/capture
overhead. It does not establish the sustained, crowded encounter and
reservoir workloads, the exact exported app, or physical presentation.

## Short v0.099 check (3 December)

The exact opening-and-runtime source in 27ae25f passed the approved short
scope on Apple M4 with normal Mobile/Metal rendering, VSync enabled and a
1280×720 logical / 2560×1440 root viewport. The run used CoreAudio with the
isolated master muted. The lowest individual 1% low across 18 ordinary and
reduced-effects opening/chapter-entry workloads was **42.72 fps** (ordinary
Intake: 128 intervals; 23.408 ms mean of the slowest two; 36.398 ms
maximum). All 4,234 draw callbacks remain in the raw record; explicitly
phased loads and PNG readbacks are separate from those active samples.
Independent recomputation reproduced the result. This is engine draw
cadence, not physical presentation, packed-app cadence or sustained play.
The following verifier-only change does not run during ordinary play.
