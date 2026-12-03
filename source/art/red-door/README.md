# Red Door service-bay artwork

- [Editable Blender master](red_door_service_bay_v8.blend)
- [V8 asset provenance](provenance-v8.json)
- [Opening and runtime details](../../../docs/RED-DOOR.md)

The V8 model fits the existing room in Godot meters without translating or
rescaling it. Five spatial meshes form the stair guards, lift, service hoist,
pump and lower stair surround. Two render-only replacement faces add worn
radio and breaker details. The game still owns the original collision and
use targets, including the fallback faces. The GLB adds no animation, camera,
light or collision.

The work lights, breaker pilot, ending silhouette and accessibility behavior
are staged in the opening script. Earlier editable scenes and the selected
visual references remain separately archived as development evidence; they
are not runtime assets.
