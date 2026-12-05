# Pressure and Purpose

**Not a release.** The shipped v0.099 install, Site, saves and release criteria
stay unchanged. This is the source preview in [PR #120](https://github.com/ihearttokyo/null-choir/pull/120).

## First pass: the rescue and the Foundry

- **The next task has a reason.** Mara needs the gate open in the Intake.
  In the Foundry, the person using Ellis's voice has issued a false unseal
  order. The current objective names the thing you are trying to stop. Later
  descent screens give you a specific reason to enter each chapter without
  giving away the recovered records or either ending.
- **Your first seal changes when a fight starts.** Take Blood at the Furnace
  and that return squad wakes immediately. Take Ivory at the Crucible and
  its squad wakes instead. The other side retains its normal trigger.
  The geometry, seals, drops and exit requirements are unchanged.
- **The next shot comes sooner after a close kill.** In those first two chapters,
  a close player-attributed defeat of an ordinary crawler or worker briefly
  primes faster follow-through on the next accepted shot. No ammo or health
  is granted. This particular change leaves movement and the save format alone.

## Second pass: what answers when you touch the machinery

In the Foundry, a contact under the service landing closes under your foot.
The work lamp gives you away. The warning buys you time to get off the live
floor, but you may hear a shutter lift before you see what came through it.
Copying certain records can close a circuit too. The copied record stays
readable after you move; you don't have to stand in the spill to finish it.

Four pieces of scenery now have a working contact: the Intake lamps bleed,
the Foundry manifold arcs, the Processional reeds vent gas, and the top
vessel in the Reliquary drains. These are optional. A station wakes existing
enemies rather than generating an endless supply of bodies.

The pistol and repeater draw from one rivet box. The pistol makes a deliberate
shot; the repeater puts more of that same supply down the passage. The
scattergun can spend one shell or, on sustained fire, two. Leftover ammunition
stays in the box if there is no room for it. A dropped box tells you what it
contains; a living enemy no longer wears a sign advertising its stock.

Use **Tab** for the corner map and **J** to read a copied record. They are
rebindable. Repeater, launcher and disruptor have new effects rather
than borrowing another weapon's report.

Enemies now react to sound, not just sight. A worker can move sideways into
range; a crawler can wind up a lunge. Bosses fire fans even on Merciful, and
minibosses wear lit rings instead of nameplates. The old save keeps the hit
points it recorded; a boss loaded from that save may start further into the
new health-based phases.

Old pistol and repeater reserves fold into one box in memory in all three
save snapshots. The game leaves the original file alone until a normal save.

## What was checked

The source-native Mac run loaded all six distinct weapon reports, spent shared
rivet rounds and one/two shells, opened a record from play, and ran the real
Foundry contact and Merciful Warden projectile code. The 640×360 captures
showed the corner map, record reader and Foundry warning. These were arranged
scenes, not an uninterrupted playthrough, a listening test or an FPS sample.

The art audit still checks the artwork and retained receipt data. When it
needs the exact consumer source from the shipped v0.099, it uses that frozen
source. The unmodified release verifier rejects this preview rather than
assigning the old captures to new gameplay.

## What to try in the next player run

In the Intake, open Tab while crossing a room and read a copied record
without going to the end-of-level screen. In the Foundry, cross the contact,
then turn to see where the answering squad is coming from. In the Nursery,
try to take cover instead of just backing away from the boss. Listen for
which weapon fired without looking at the HUD, and watch whether the new
rivet supply makes switching guns worthwhile. Native checks can exercise
these mechanics; they cannot tell us whether the fights feel better.

## Planning boundary

The former all-campaign goal was cleared and **set aside, not completed**.
Its durable roadmap, original scope, acceptance register and release proof
remain in [Major Feature Priorities](MAJOR-FEATURE-PRIORITIES.md). This one
integration does not check off or dilute those priorities. It does not
replace the public build, update the Site or change the installed copy.

### Original goal (archived verbatim)

> Use /Volumes/Backup (Biz)/Null Choir/repository/docs/MAJOR-FEATURE-PRIORITIES.md as the canonical, accessible major-feature checklist for NULL CHOIR. Read it first, reconcile delivered/partial/missing against current source and evidence, and check off priorities only when their required scope is independently accepted and delivered. Keep the document and its acceptance/release register current; preserve accepted work, originals, saves and rollback history.
>
> Deliver NULL CHOIR's remaining major upgrades through coherent v0.xxx releases: high-quality coherent title/chapter/runtime artwork with genuine native8K/editable masters; eight distinctive vertical levels with two exploration loops, seven tradition-inspired structures and two unique hero set pieces per level, meaningful routes/hazards/discoveries/revelations; in-game illustrated connected progression/interludes; rich live 1995-era pixel music artwork and accessible controls; the selected offline Suno soundtrack in its intended campaign/title/progression roles; differentiated weapon/projectile capabilities and scarcity, enemy/boss/difficulty/anatomical consequences and responsive combat; complete campaign continuity, checkpoints/save/Continue/lore/endings; and matching README/existing Site/released builds for every major upgrade. Reconcile delivered/partial/missing, preserve accepted work, prioritize genuinely major improvements, independently accept each feature at at least 9.2/10 unrounded, freeze it and deliver.
>
> Start with P01: finish current v0.097 player-reported ordinary-creature visibility, faster readable pursuit/lunges and automatic fast movement with NO slow-walk modifier. Current local implementation and arranged native checks are not rendered acceptance or release. Then advance substantive art/world and remaining major priorities in the document rather than reopening frozen work or endless cosmetic polishing. Work in /Volumes/Backup (Biz)/Null Choir/repository, reuse existing evidence and the operational checkpoint, retain model/tier/security/resource/authority constraints, distinguish static/native/rendered/packed/human evidence, and continue coherent implementation through qualified delivery. Do not mark the full Goal complete while required checklist items remain unfinished.

## What the earlier first-pass comparison showed

The same arranged scenario ran once on the released source and once on the
experimental source, using actual Godot level/enemy/weapon code and separate
user-data folders. Baseline Impact Tool recovery was 0.36 s; the primed
experimental shot used 0.27 s. Taking Blood or Ivory first woke exactly
the corresponding two Foundry return enemies; neither baseline squad was
awake at that point. The native HUD returned the rescue/false-order objectives.
Both arms exited successfully and logged the same engine resource-use warning
at teardown. After the run, the duplicate relay display was consolidated into
one static label; pixels and that final display change were not rerun.

That scenario arranged the kills and seal pickups. It did not measure player
enjoyment, natural route flow, balance, rendering, or performance.
