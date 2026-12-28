# Engine smoke test for town, travel, the expedition, death and saving (S04).
extends "res://../tests/engine/smoke_base.gd"

const STORY := 0
const TOWN := 1
const WILD := 2

var brute: Node2D
var enemy
var hero
var path := ProjectSettings.globalize_path("user://world_smoke.json")

func press(k: Key) -> void:
	for down in [true, false]:
		var e := InputEventKey.new()
		e.keycode = k
		e.physical_keycode = k
		e.pressed = down
		send(e)
	await wait(0.15)

func use(pad: String) -> void:
	p.position = n.Pad(pad)
	await wait(0.1)
	await press(KEY_F)

func win() -> void:
	for node in get_nodes_in_group("enemies"):
		node.get_node("Vitals").Harm(10000.0)
	await wait(0.3)

func die() -> void:
	p.get_node("Vitals").Harm(10000.0)
	await wait(0.3)

func open_game() -> void:
	await load_arena()
	# Zones replace their walls, so the overlap tracking of the movement suite does not apply.
	walls.clear()
	brute = n.get_node("Brute")
	enemy = brute.get_node("Vitals")
	hero = p.get_node("Vitals")

func reopen() -> void:
	n.queue_free()
	await wait(0.2)
	await open_game()
	n.EnableSaves(path)
	brute.set("Aggressive", false)
	await wait(0.2)

# Walks by right-click, one visible hop at a time, to prove the route is open.
func walk_to(goal: Vector2) -> bool:
	for i in 40:
		if p.position.distance_to(goal) < 30.0:
			return true
		var path_points := NavigationServer2D.map_get_path(p.get_world_2d().navigation_map, p.position, goal, true)
		if path_points.is_empty() or path_points[-1].distance_to(goal) > 30.0:
			return false
		tap(p.position + (goal - p.position).limit_length(300.0))
		await wait(1.3)
	return false

func _run() -> void:
	for f in ["", ".bak", ".tmp", ".damaged"]:
		DirAccess.remove_absolute(path + f)
	await open_game()
	var outcome: Label = n.get_node("Hud/Outcome")
	n.SetSeed(7)
	n.EnableSaves(path)
	check("starts at the trial with no save yet", n.CurrentZone == STORY and not FileAccess.file_exists(path))

	p.position = Vector2(600, 600)
	await press(KEY_F)
	check("F away from a gateway does nothing", n.CurrentZone == STORY)
	await use("town")
	check("gateway leads to town, which is saved and safe", n.CurrentZone == TOWN and not brute.visible and FileAccess.file_exists(path))
	check("town can be walked", await walk_to(Vector2(1600, 600)), "at %s" % p.position)
	await press(KEY_F)
	check("town leads back to the trial", n.CurrentZone == STORY and brute.visible and enemy.MaxHealthNow == 300.0)
	await use("town")
	await press(KEY_F2)
	await use("wilderness")
	brute.set("Aggressive", false)
	var mate: Node2D = n.get_node("Partner")
	check("the pair arrive in the wilderness with a camp ahead", n.CurrentZone == WILD and n.HasPartner and mate.visible and brute.visible and brute.position.distance_to(p.position) > 420.0, "brute %s" % brute.position)
	check("the outpost can be walked to", await walk_to(n.Pad("outpost")), "at %s" % p.position)

	await win()
	check("wild loot is unbanked, XP is not", n.PouchCount >= 1 and n.ItemCount == 0 and n.Xp == 60 and outcome.text.contains("unbanked"), "pouch %d xp %d" % [n.PouchCount, n.Xp])
	var first := brute.position
	await press(KEY_ENTER)
	check("Enter moves to the next camp", brute.visible and brute.position != first and not outcome.visible and not enemy.IsDead)
	p.get_node("Vitals").Harm(30.0)
	await press(KEY_F2)
	check("the party cannot be re-formed to heal", n.HasPartner and hero.Health == 70.0)
	var carried: int = n.PouchCount
	await use("outpost")
	check("the outpost banks and heals", n.PouchCount == 0 and n.ItemCount == 1 and hero.Health == 100.0, n.Notice)
	await press(KEY_F)
	check("banking twice adds nothing", n.ItemCount == 1 and carried >= 1)

	await reopen()
	check("a reload resumes at the outpost with everything", n.CurrentZone == WILD and n.ItemCount == 1 and n.Xp == 60 and n.HasPartner and p.position.distance_to(n.Pad("outpost")) < 2.0, "zone %d items %d" % [n.CurrentZone, n.ItemCount])

	await win()
	var at_risk: int = n.PouchCount
	await reopen()
	check("unbanked loot survives a reload", n.PouchCount == at_risk and at_risk >= 1)
	p.get_node("Vitals").Harm(10000.0)
	n.get_node("Partner/Vitals").Harm(10000.0)
	await wait(0.3)
	outcome = n.get_node("Hud/Outcome")
	check("death takes only the unbanked", n.PouchCount == 0 and n.ItemCount == 1 and n.Xp == 120 and outcome.text.contains("lost"), outcome.text)
	await reopen()
	check("reloading cannot bring it back", n.PouchCount == 0 and n.ItemCount == 1 and n.CurrentZone == WILD)

	n.GrantTestReward()
	n.GrantTestReward()
	n.GrantTestReward()
	await use("gate")
	await use("wilderness")
	brute.set("Aggressive", false)
	check("the wilderness is harder at a higher level", n.Level >= 4 and enemy.MaxHealthNow == 375.0, "level %d health %.0f" % [n.Level, enemy.MaxHealthNow])
	await use("gate")
	await use("story")
	check("the trial stays the same", enemy.MaxHealthNow == 300.0)

	var broken := FileAccess.open(path, FileAccess.WRITE)
	broken.store_string("{ not a save")
	broken.close()
	await reopen()
	check("a damaged save falls back to the backup", n.ItemCount >= 1 and n.Notice.contains("backup"), n.Notice)
	for f in ["", ".bak"]:
		var bad := FileAccess.open(path + f, FileAccess.WRITE)
		bad.store_string("{ not a save")
		bad.close()
	await reopen()
	await use("town")
	check("with no good copy, nothing is overwritten and the warning stays", n.SavingOff.contains("Saving is off") and FileAccess.get_file_as_string(path) == "{ not a save", n.SavingOff)
	finish()
