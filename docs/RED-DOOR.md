# Red Door — New Campaign opening candidate

Ellis Marr is sent to restart the Intake pumps after the night crew goes
missing. Mara radios that a pipe has pinned her leg; without power the doors
won’t open. The breaker brings a red door to life, and something behind it
repeats a line Mara just said on the radio. Mara tells Ellis she’s one level
down. The service stair behind the lift leads to Intake, where opening the
gate gives her a way out. Once she’s safe, she hears someone use Ellis’s
voice again, this time to order the Foundry crew to unseal their machine.
That gives Ellis a reason to go to the Foundry. No existing ending is
replaced.

## Integration boundary

- New Campaign difficulty selection starts a self-contained service bay before
  normal Intake entry. Continue, checkpoint/level restart and the
  regular campaign verifier use their existing paths. A separate package
  check exercises the prologue GLB and decoded score before that verifier.
  Returning to title from the
  prologue leaves any prior campaign intact. No new save fields or actor IDs.
- Controls use the existing remapped actions and fast horizontal movement
  model. The prologue adds no run modifier or mandatory jump. The side strip
  crosses the missing tread; the decoy door is not a route. Actual interactions
  require a facing, in-range first collider hit and are processed in physics.
- Radio instructions arrive in short cues as the player approaches the stairs.
  The red door repeats the earlier phrase before Mara corrects it. The player
  can move during the beat; the correction remains available with a recap.
  The door uses two synthesized spatial knocks; all dialogue is captioned,
  not voice acted. The returning apparition is presentation-only, with no
  ability to damage the player. Under reduced effects it holds a static pose.
  Escape/Start and focus loss allow pausing without saving the prologue.
- Final handoff runs standard Intake entry with a short radio call connecting
  the real seal gate to the rescue. Later discoveries and endings are
  unchanged. The v0.099 candidate keeps the tested movement route and
  instances a render-only service-bay export derived from an editable Blender
  master. The local candidate has a low radio console, a connected lift
  frame, an installed disconnect bank, a foreground pump and hoist braces.
  V8 gives the radio and breaker distinct, editable equipment faces without
  changing their use colliders. Two local work lamps pick out the controls
  without lifting the room's ambient light. A steady pilot comes on after the
  breaker is thrown. The returning crawler has a clearer silhouette and
  directional movement; reduced effects keep it in one readable pose.
  The raised shutter reveals a lit safety grille; it is still not a route.
  “Last Shift” is an original, editable 32-second loop on the Music bus.
  It recedes at the doorway imitation, returns on the rescue route, and does
  not replace the Suno title or Intake selections.

## Qualification

Run `game/tests/test_red_door.gd` with Godot 4.7.2, a fresh isolated
`validation-home`, and muted CoreAudio on the Mac. It exercises native
movement and collision, remapped contextual action path, pause/resume,
the split doorway/reply reveal, paused timing, silhouette timing, genuine Intake
handoff, the arranged Intake intermission payoff, abandoning to
title, and absence of campaign write. Synthetic input is not physical input.

Independent opening review accepted the revised premise, V8 art and local
visibility changes in ordinary and reduced-effects renders. The final
native route check also verified the rescue and Foundry handoffs.
The short source-native frame check passed; that result does not qualify the
packed build, the retained-art GitHub checks, or delivery. Uncoached first play and device listening remain unmeasured.
Voice performance and late-campaign consequences remain outside this slice.

The isolated candidate passed native traversal and rendering. It also
captured non-silent samples on the actual Music bus at entry and return, with
the score lower and the Effects-bus knock visible in the samples during the
reveal. This checks audio playback and separation; it does not establish
human listening or first-play comprehension.
The opening prompt uses the player's actual remap and a controller-neutral
face-button name. Gameplay bindings and default movement are unchanged.

The 3 December material pass uses three embedded finishes. An initial V5
export darkened the equipment by storing linear color in sRGB byte images;
V6 corrected this with unchanged geometry, lighting and roughness. The
V7 pass replaces the visible radio and breaker shells, not their use
bodies. A missing, misaligned, or transparent replacement leaves the
original face visible and the original interaction usable. The V7 course,
eight real player-height views and offline engine-bus mix passed. Device
listening and an uncoached first play were not measured.

## Reservoir performance follow-up (local)

The injured player can still inspect and use the same finite reservoirs. Close
framing exposed a CPU cost in the prompt path: it revalidated hundreds of
imported parts twice per physics update, then validated the nearest machine
again for its prompt anchor. A cheap authored range preflight now avoids deep
hierarchy work for out-of-range machines. The eligible machine still passes the
original live binding, exact distance, facing and occlusion checks. The HUD
publishes one observation per ordinary physics update. The original render
meshes, materials, lights, collision and stock accounting are unchanged.

An isolated native headless check with the actual Intake rig matched the old
and new close selection, rejected a displaced dial, and preserved range and
facing. A paired CPU microbenchmark of the close HUD refresh measured a median
14.36 ms before versus 0.99 ms after. This is not end-to-end GPU or measured FPS.
