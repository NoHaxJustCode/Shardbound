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
	# One is woken; the camp answers together.
	p.position = brute.position + Vector2(0, 1)
	for e in get_nodes_in_group("enemies"):
		e.set("Aggressive", true)
	await wait(0.3)
	check("the camp wakes together", get_nodes_in_group("enemies").all(func(e): return e.Phase != 0))
	check("the top bar counts the shardlings", n.HudText.contains("Guardian + 3"), n.HudText)
	hero.ResetActor()
	for i in ticks * 4:
		await tick()
		if hero.Health < 100.0:
			break
	var lost: float = 100.0 - hero.Health
	check("shardlings hit lightly", lost > 0.0 and is_zero_approx(fmod(lost, 8.0)) or lost >= 25.0, "lost %.0f" % lost)
	p.position += Vector2(200, 0)
	await wait(1.5)
	var closest := 1000.0
	for a in pack():
		for b in pack():
			if a != b:
				closest = min(closest, a.position.distance_to(b.position))
	check("they do not stand in one spot", closest > 15.0, "closest %.0f" % closest)
	if hero.IsDead:
		await press(KEY_ENTER)

	# How one fighter fares when the AI plays, for tuning.
	hero.ResetActor()
	p.set("Autopilot", true)
	var start := Engine.get_physics_frames()
	for i in ticks * 90:
		await tick()
		if outcome.visible:
			break
	print("OBSERVE solo against three shardlings and a guardian: ", outcome.text.get_slice("\n", 0), " in %.1f s, health %.0f" % [float(Engine.get_physics_frames() - start) / ticks, hero.Health])
	check("the fight ends one way or the other", outcome.visible)
	finish()
