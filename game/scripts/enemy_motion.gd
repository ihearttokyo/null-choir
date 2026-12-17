extends RefCounted
## Authoritative pace/charge constants. No state, artwork, damage or save writes.
## Late-role walking speeds remain Enemy.LATE's single active authority.
const REGULAR_SPEEDS = {"crawler":7.6,"worker":4.4,"caster":3.8}
const STRAFE_SPEEDS = {"worker":2.8,"caster":2.4}
# Shorter role-owned rests make active groups keep pressure up, without
# shortening their authored windups, recovery poses, projectile speed, or damage.
# Boss phase-two acceleration is still applied by Enemy after this base interval.
const ATTACK_COOLDOWNS = {
	"crawler":0.68,"worker":1.45,"caster":1.85,
	"brute":2.6,"guardian":2.25,"summoner":3.25,
	"nursery_warden":2.75,"choir_avatar":2.6}
# Sight and preferred combat distances are role-owned rather than one shared
# radius. The angle is a horizontal half-cone in radians; large bodies notice
# more peripheral motion, while the crawler is more committed to its approach.
const VISION = {
	"crawler":{"range":30.0,"half_angle":1.12},
	"worker":{"range":28.0,"half_angle":1.55},
	"caster":{"range":34.0,"half_angle":1.22},
	"brute":{"range":27.0,"half_angle":1.05},
	"guardian":{"range":31.0,"half_angle":1.48},
	"summoner":{"range":36.0,"half_angle":1.85},
	"nursery_warden":{"range":36.0,"half_angle":1.38},
	"choir_avatar":{"range":40.0,"half_angle":1.7}}
const STANDOFF = {
	"worker":{"back":8.0,"strafe":18.0},
	"caster":{"back":11.0,"strafe":24.0}}
const SEARCH_SECONDS = {"crawler":2.2,"worker":3.5,"caster":4.2,"brute":2.4,"guardian":4.0,"summoner":5.0,"nursery_warden":4.5,"choir_avatar":5.0}
const CHARGES = {
	"crawler":{"speed":18.0,"seconds":0.32,"contact":1.9,"commit_cap":7.0},
	"brute":{"speed":18.0,"seconds":0.75,"contact":2.4,"commit_cap":30.0},
	"nursery_warden":{"speed":16.0,"seconds":0.65,"contact":2.4,"commit_cap":30.0}}

static func charge_speed(role: String) -> float:
	return float(CHARGES.get(role,{}).get("speed",0.0))

static func charge_seconds(role: String) -> float:
	return float(CHARGES.get(role,{}).get("seconds",0.0))

static func charge_distance(role: String) -> float:
	return charge_speed(role)*charge_seconds(role)

static func vision_range(role: String) -> float:
	return float(VISION.get(role,{"range":30.0}).get("range",30.0))

static func vision_dot(role: String) -> float:
	var half_angle: float = float(VISION.get(role,{"half_angle":1.35}).get("half_angle",1.35))
	return cos(half_angle)

static func standoff(role: String) -> Dictionary:
	return STANDOFF.get(role,{})

static func attack_cooldown(role: String) -> float:
	return float(ATTACK_COOLDOWNS.get(role,2.2))

static func search_seconds(role: String) -> float:
	return float(SEARCH_SECONDS.get(role,3.0))

static func commit_range(role: String, variant: int = 0) -> float:
	# Warden's alternate volley still retains its original30m range.
	if role == "nursery_warden" and variant != 0: return 30.0
	if not CHARGES.has(role): return 30.0
	var profile: Dictionary = CHARGES[role]
	return minf(float(profile.commit_cap),charge_distance(role)+float(profile.contact))
