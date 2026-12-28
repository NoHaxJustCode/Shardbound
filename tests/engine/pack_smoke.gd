# Engine smoke test for the shardlings that stand with a guardian in the wild.
extends "res://../tests/engine/smoke_base.gd"

const WILD := 2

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

func pack() -> Array:
	return get_nodes_in_group("enemies").filter(func(e): return e != brute)

func calm() -> void:
	for e in get_nodes_in_group("enemies"):
		e.set("Aggressive", false)

func kind(id: String):
	return pack().filter(func(e): return e.KindId == id)[0]

# What the first strike of one enemy costs someone who stands still.
func alone(id: String, away: float) -> float:
	calm()
	await wait(3.0)
	var it = kind(id)
	it.position = p.position + Vector2(-away, 0)
	hero.ResetActor()
	it.set("Aggressive", true)
	for i in ticks * 6:
		await tick()
		if hero.Health < hero.MaxHealthNow:
			break
	it.set("Aggressive", false)
	return hero.MaxHealthNow - hero.Health

func win() -> void:
	for e in get_nodes_in_group("enemies"):
		e.get_node("Vitals").Harm(10000.0)
	await wait(0.3)

func _run() -> void:
	await load_arena()
	walls.clear()
	brute = n.get_node("Brute")
	hero = p.get_node("Vitals")
	outcome = n.get_node("Hud/Outcome")
	n.SetSeed(7)
	brute.set("Aggressive", false)
	await use("town")
	await use("wilderness")
	check("the first camp is a lone guardian", n.CurrentZone == WILD and n.PackSize == 0)
	await win()
	check("a win says to bank before the next camp", outcome.text.contains("Bank at the outpost now"), outcome.text)
	await use("outpost")
	check("and once banked it no longer does", not outcome.text.contains("Bank at") and outcome.text.contains("(banked)"), outcome.text)
	await press(KEY_ENTER)
	calm()
	check("the second has two shardlings beside it", pack().size() == 2 and pack().all(func(e): return e.position.distance_to(brute.position) < 100.0))
	brute.get_node("Vitals").Harm(10000.0)
	await wait(0.3)
	check("the fight goes on while any stands", not outcome.visible)
	var small = pack()[0]
	small.get_node("Vitals").Harm(10000.0)
	await wait(0.2)
	check("one left is still a fight", not outcome.visible)
	var xp: int = n.Xp
	await win()
	check("it is won, once, when all are down", outcome.visible and n.Xp == xp + 60, "xp %d" % n.Xp)

	await press(KEY_ENTER)
	calm()
	check("the third has three, and the fallen are gone", pack().size() == 3 and pack().all(func(e): return not e.get_node("Vitals").IsDead))
	# One notices; the others stand too far off to see anyone, and still come.
	var far := pack()
	p.position = brute.position + Vector2(150, 0)
	for i in far.size():
		far[i].position = brute.position + Vector2(-400 - 20 * i, 0)
	for e in get_nodes_in_group("enemies"):
		e.set("Aggressive", true)
	await wait(0.3)
	check("the camp wakes together", get_nodes_in_group("enemies").all(func(e): return e.Phase != 0))
	check("the top bar counts the shardlings", n.HudText.contains("Guardian + 3"), n.HudText)

	# Each kind by itself, against someone who stands still. All start from one spot.
	brute.get_node("Vitals").Harm(10000.0)
	for e in far:
		e.position = p.position + Vector2(-300, 0)
	await wait(0.6)
	var closest := 1000.0
	for a in far:
		for b in far:
			if a != b:
				closest = min(closest, a.position.distance_to(b.position))
	check("they do not stand in one spot", closest > 15.0, "closest %.0f" % closest)
	check("the top bar says how many are left", n.HudText.contains("Others left: 3"), n.HudText)
	check("a shardling hits lightly", await alone("shardling", 60.0) == 8.0)
	var spitter = kind("spitter")
	check("a spitter strikes from afar", await alone("spitter", 300.0) == 10.0 and spitter.position.distance_to(p.position) > 250.0, "%.0f away" % spitter.position.distance_to(p.position))
	p.position = spitter.position + Vector2(90, 0)
	spitter.set("Aggressive", true)
	await wait(5.0)
	check("and backs away from anyone near", spitter.position.distance_to(p.position) > 150.0, "%.0f away" % spitter.position.distance_to(p.position))
	var burster = kind("burster")
	check("a burster goes off once, and hard", await alone("burster", 200.0) == 22.0 and burster.get_node("Vitals").IsDead)
	await win()
	await press(KEY_ENTER)

	# How one fighter fares when the AI plays, for tuning.
	calm()
	check("the lair has its own two", pack().size() == 2)
	var chief = brute.get_node("Vitals")
	chief.Harm(200.0)
	var before: float = chief.Health
	p.position = brute.position + Vector2(-200, 0)
	hero.ResetActor()
	var mender = kind("mender")
	mender.set("Aggressive", true)
	for i in ticks * 6:
		await tick()
		if mender.WindupProgress > 0.0 and mender.Threatens(mender.position):
			break
		if chief.Health > before:
			break
	check("a mender heals the others and hurts nobody", chief.Health > before and not mender.Threatens(mender.position) and hero.Health == hero.MaxHealthNow, "%.0f to %.0f" % [before, chief.Health])
	chief.ResetActor()
	mender.set("Aggressive", false)
	hero.ResetActor()
	p.position = brute.position + Vector2(-200, 0)
	for e in get_nodes_in_group("enemies"):
		e.set("Aggressive", true)
	p.set("Autopilot", true)
	var start := Engine.get_physics_frames()
	for i in ticks * 90:
		await tick()
		if outcome.visible:
			break
	print("OBSERVE solo against the lair: ", outcome.text.get_slice("\n", 0), " in %.1f s, health %.0f" % [float(Engine.get_physics_frames() - start) / ticks, hero.Health])
	check("the fight ends one way or the other", outcome.visible)
	finish()
