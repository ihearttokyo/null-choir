# Pressure and Purpose — experimental branch

**Not a release.** The shipped v0.099 install, Site, saves and release criteria
stay unchanged. This branch is intentionally disposable.

## What changes when you play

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
  is granted, and movement, enemy rates and the save format stay the same.

## One final comparison

Against the released v0.099 source, use the same Intake close-kill/next-shot
scenario and both Foundry seal orders. Look for a reason to act sooner,
a clear choice and a readable consequence. Technical differentiation is not
proof of enjoyment. Keep only if the changed fights are better in actual play.

## Planning boundary

The former all-campaign goal was cleared and **set aside, not completed**.
Its durable roadmap, original scope, acceptance register and release proof
remain in [Major Feature Priorities](MAJOR-FEATURE-PRIORITIES.md). This one
experiment does not check off or dilute those priorities. No intermediate
tests, merge, public build, Site update or install are in this loop.

### Original goal (archived verbatim)

> Use /Volumes/Backup (Biz)/Null Choir/repository/docs/MAJOR-FEATURE-PRIORITIES.md as the canonical, accessible major-feature checklist for NULL CHOIR. Read it first, reconcile delivered/partial/missing against current source and evidence, and check off priorities only when their required scope is independently accepted and delivered. Keep the document and its acceptance/release register current; preserve accepted work, originals, saves and rollback history.
>
> Deliver NULL CHOIR's remaining major upgrades through coherent v0.xxx releases: high-quality coherent title/chapter/runtime artwork with genuine native8K/editable masters; eight distinctive vertical levels with two exploration loops, seven tradition-inspired structures and two unique hero set pieces per level, meaningful routes/hazards/discoveries/revelations; in-game illustrated connected progression/interludes; rich live 1995-era pixel music artwork and accessible controls; the selected offline Suno soundtrack in its intended campaign/title/progression roles; differentiated weapon/projectile capabilities and scarcity, enemy/boss/difficulty/anatomical consequences and responsive combat; complete campaign continuity, checkpoints/save/Continue/lore/endings; and matching README/existing Site/released builds for every major upgrade. Reconcile delivered/partial/missing, preserve accepted work, prioritize genuinely major improvements, independently accept each feature at at least 9.2/10 unrounded, freeze it and deliver.
>
> Start with P01: finish current v0.097 player-reported ordinary-creature visibility, faster readable pursuit/lunges and automatic fast movement with NO slow-walk modifier. Current local implementation and arranged native checks are not rendered acceptance or release. Then advance substantive art/world and remaining major priorities in the document rather than reopening frozen work or endless cosmetic polishing. Work in /Volumes/Backup (Biz)/Null Choir/repository, reuse existing evidence and the operational checkpoint, retain model/tier/security/resource/authority constraints, distinguish static/native/rendered/packed/human evidence, and continue coherent implementation through qualified delivery. Do not mark the full Goal complete while required checklist items remain unfinished.

## Result of the single native comparison

The same arranged scenario ran once on the released source and once on the
experimental source, using actual Godot level/enemy/weapon code and separate
user-data folders. Baseline Impact Tool recovery was 0.36 s; the primed
experimental shot used 0.27 s. Taking Blood or Ivory first woke exactly
the corresponding two Foundry return enemies; neither baseline squad was
awake at that point. The native HUD returned the rescue/false-order objectives.
Both arms exited successfully and logged the same engine resource-use warning
at teardown. After the run, the duplicate relay display was consolidated into
one static label; pixels and that final display change were not rerun.

**Disposition:** keep as a draft for a real player comparison, not for merge.
The scenario arranged the kills and seal pickups. It did not measure player
enjoyment, natural route flow, balance, rendering, or performance.
