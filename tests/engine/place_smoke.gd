# Engine smoke test for the story places: one fight each, once, then somewhere quiet to talk.
extends "res://../tests/engine/smoke_base.gd"

const TOWN := 1
const PLACE := 4
const IDS := ["dominion", "covenant", "legion", "court", "freebound", "unwritten"]

var path := ProjectSettings.globalize_path("user://place_smoke.json")
var brute: Node2D
var hero
var outcome: Label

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

func enemies() -> Array:
	return get_nodes_in_group("enemies")

func calm() -> void:
	for e in enemies():
		e.set("Aggressive", false)

func win() -> void:
	for e in enemies():
		e.get_node("Vitals").Harm(10000.0)
	await wait(0.3)

func open_game() -> void:
	await load_arena()
	walls.clear()
	brute = n.get_node("Brute")
	hero = p.get_node("Vitals")
	outcome = n.get_node("Hud/Outcome")

func reaches(to: Vector2) -> bool:
	var map: RID = p.get_world_2d().navigation_map
	var way := NavigationServer2D.map_get_path(map, p.position, to, true)
	return way.size() > 0 and way[-1].distance_to(to) < 5.0

func _run() -> void:
	for f in ["", ".bak", ".tmp"]:
		DirAccess.remove_absolute(path + f)
	await open_game()
	n.SetSeed(3)
	n.EnableSaves(path)
	await use("town")

	var walkable := true
	var names := {}
	var fair := true
	for id in IDS:
		n.EnterPlace(id)
		calm()
		await wait(0.2)
		names[n.HudText.get_slice("Defeat the ", 1).get_slice(" I ", 0)] = true
		var points := [n.PlaceSpot(id, 0), n.PlaceSpot(id, 1), n.Pad("leave"), brute.position]
		if id == "dominion":
			for spot in ["bakery", "lamp", "nine", "claims", "bench_left", "bench_right", "clock", "clockwork"]:
				points.append(n.Spot("dominion." + spot))
		for to in points:
			if not reaches(to):
				walkable = false
				print("cannot reach %s in %s" % [to, id])
		# Whatever it does first is marked on the ground, and hurts only where it is marked.
		p.position = brute.position + Vector2(0, 80)
		brute.set("Aggressive", true)
		for i in ticks * 4:
			await tick()
			if brute.WindupProgress > 0.0:
				break
		fair = fair and brute.WindupProgress > 0.0 and brute.Threatens(p.position)
	check("every spot can be walked to", walkable)
	check("each place names its own fight", names.size() == 6, str(names.keys()))
	check("each fight marks the ground first", fair)

	n.EnterPlace("legion")
	calm()
	await wait(0.2)
	check("the sergeant has company", enemies().size() == 5 and n.HudText.contains("Banner Sergeant + 4") and n.PlaceId == "legion", n.HudText)
	hero.Harm(10000.0)
	await wait(0.2)
	await press(KEY_ENTER)
	check("falling starts the place over", n.CurrentZone == PLACE and hero.Health == hero.MaxHealthNow and enemies().size() == 5 and p.position.distance_to(Vector2(960, 1000)) < 2.0)
	calm()

	var xp: int = n.Xp
	p.position = Vector2(700, 700)
	await win()
	var earned: int = n.Xp - xp
	check("the win pays", outcome.visible and earned > 0, "xp %d" % earned)
	hero.Harm(20.0)
	await press(KEY_ENTER)
	check("then it is quiet, and nobody is moved", enemies().is_empty() and not outcome.visible and hero.Health == hero.MaxHealthNow and p.position.distance_to(Vector2(700, 700)) < 2.0)
	check("nothing is left to defeat", not n.HudText.contains("Defeat the Banner") and not n.HudText.contains("Sergeant"), n.HudText)
	check("gear can be changed there", n.CanChangeBuild)

	n.queue_free()
	await wait(0.2)
	await open_game()
	n.EnableSaves(path)
	await wait(0.2)
	xp = n.Xp
	check("a save made in a place resumes in town", n.CurrentZone == TOWN and n.PlaceId == "")
	check("a place is not the trial", n.Objective.contains("trial arena"), n.Objective)
	n.EnterPlace("legion")
	await wait(0.3)
	check("a reload keeps it won, without paying again", n.PlaceId == "legion" and enemies().is_empty() and n.Xp == xp and xp > 0)
	n.EnterPlace("court")
	await wait(0.2)
	check("the others still have their fights", enemies().size() == 1 and n.HudText.contains("Silent Archivist"), n.HudText)

	# A fallen partner gets up, and a full bag loses nothing.
	await press(KEY_F2)
	calm()
	var mate = n.get_node("Partner/Vitals")
	for i in 40:
		n.GrantTestReward()
	mate.Harm(10000.0)
	await win()
	check("a full bag keeps the find for the outpost", n.PouchCount == 1 and outcome.text.contains("bank it"), outcome.text)
	await press(KEY_ENTER)
	check("a fallen partner gets up", not mate.IsDead and n.HasPartner)
	n.EnterPlace("freebound")
	await use("leave")
	check("the way out leads to town", n.CurrentZone == TOWN and n.PlaceId == "")
	await use("story")
	calm()
	await wait(0.1)
	check("the trial guardian is itself again", brute.get_node("Vitals").MaxHealthNow == 300.0 and brute.scale == Vector2.ONE and enemies().size() == 1)
	await use("town")
	await press(KEY_F2)
	await use("wilderness")
	n.EnterPlace("court")
	check("an expedition cannot be left that way", n.PlaceId == "")

	# The Doorkeeper holds whoever it catches: slow on foot, and violet, but the dodge still works.
	await use("gate")
	n.EnterPlace("unwritten")
	var boss = brute.get_node("Vitals")
	calm()
	await wait(0.1)
	check("the Doorkeeper is a boss of three phases", brute.IsBoss and brute.BossPhase == 1 and boss.MaxHealthNow == 1300.0 and n.HudText.contains("Doorkeeper") and n.HudText.contains("phase 1"), n.HudText)
	p.position = brute.position + Vector2(0, 200)
	brute.set("Aggressive", true)
	for i in ticks * 5:
		await tick()
		if hero.SpeedFactor < 1.0:
			break
	calm()
	var full: float = hero.Health
	check("its first strike hurts little and holds", is_equal_approx(hero.SpeedFactor, 0.4) and full >= hero.MaxHealthNow - 8.0 and full < hero.MaxHealthNow, "speed %.2f, health %.0f" % [hero.SpeedFactor, full])
	var from := p.position
	tap(from + Vector2(0, 300))
	await wait(0.5)
	var held := p.position.distance_to(from)
	check("walking is slow while held", held > 20.0 and held < 75.0, "%.0f in half a second" % held)
	await wait(3.0)
	check("and it wears off", hero.SpeedFactor == 1.0)
	boss.Harm(500.0)
	await wait(0.1)
	check("hurting it brings the next phase", brute.BossPhase == 2)
	await use("leave")
	await use("wilderness")

	# How one fighter fares when the AI plays, for tuning.
	await use("gate")
	for id in ["dominion", "covenant", "freebound", "unwritten"]:
		n.EnterPlace(id)
		for e in enemies():
			e.set("Aggressive", true)
		p.position = brute.position + Vector2(0, 300)
		p.set("Autopilot", true)
		var start := Engine.get_physics_frames()
		for i in ticks * 150:
			await tick()
			if outcome.visible:
				break
		print("OBSERVE solo in ", id, ": ", outcome.text.get_slice("\n", 0) if outcome.visible else "unfinished", " in %.1f s, health %.0f, level %d" % [float(Engine.get_physics_frames() - start) / ticks, hero.Health, n.Level])
		p.set("Autopilot", false)
	finish()
