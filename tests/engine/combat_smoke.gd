# Engine smoke test for basic attacks (S01-02, S01-03). Run it through tools/run_engine_smoke.py.
extends "res://../tests/engine/smoke_base.gd"

func _run() -> void:
	await load_arena()
	var dummy: Node2D = n.get_node("Brute")
	var vitals = dummy.get_node("Vitals")
	vitals.set("MaxHealth", 60.0)
	vitals.ResetActor()

	await reset(Vector2(1000, 860))
	tap(dummy.position)
	await wait(0.2)
	check("out of range: walks toward the enemy first", p.position.x > 1020 and vitals.Health == 60.0, "x %.0f health %.0f" % [p.position.x, vitals.Health])
	for i in ticks * 4:
		await tick()
		if vitals.Health < 60.0:
			break
	var reach := p.position.distance_to(dummy.position) - 22.0
	check("first hit lands at attack range", reach <= 150.0 and reach > 138.0 and vitals.Health == 50.0, "reach %.1f health %.0f" % [reach, vitals.Health])
	check("stands still while attacking", await drift(0.2) < 0.1)
	await wait(0.35)
	check("attack rate is limited", vitals.Health == 50.0, "health %.0f after 0.55 s" % vitals.Health)
	await wait(0.3)
	check("attacks again after the cooldown", vitals.Health == 40.0, "health %.0f" % vitals.Health)

	# A ground click cancels the attack order.
	tap(Vector2(1000, 860))
	await wait(2.5)
	var left: float = vitals.Health
	await wait(1.0)
	check("ground click cancels the attack", vitals.Health == left and p.position.distance_to(Vector2(1000, 860)) < 3.0, "health %.0f at %s" % [vitals.Health, p.position])

	# S cancels it too.
	await reset(Vector2(1320, 860))
	tap(dummy.position)
	await wait(0.1)
	left = vitals.Health
	key_s(true)
	key_s(false)
	await wait(1.0)
	check("S cancels the attack", vitals.Health == left, "health %.0f then %.0f" % [left, vitals.Health])

	# The picture stands far taller than the body on the ground.
	vitals.ResetActor()
	await reset(Vector2(1320, 860))
	var top := dummy.position
	for y in range(40, 260, 4):
		if dummy.PictureCovers(dummy.position - Vector2(0, y)):
			top = dummy.position - Vector2(0, y)
	tap(top)
	await wait(0.3)
	check("clicking high on the picture attacks", dummy.position.y - top.y > 60.0 and vitals.Health < 60.0 and p.position.distance_to(Vector2(1320, 860)) < 1.0, "%.0f above, health %.0f" % [dummy.position.y - top.y, vitals.Health])
	await reset(Vector2(1320, 860))
	dummy.set("Aggressive", true)
	p.position = dummy.position + Vector2(50, 0)
	for i in ticks * 3:
		await tick()
		if dummy.WindupProgress > 0.0:
			break
	var threatened: bool = dummy.Threatens(p.position)
	left = vitals.Health
	tap(top)
	await wait(0.3)
	check("while standing in a mark the same click walks away", threatened and vitals.Health == left and p.position.distance_to(top) < Vector2(50, dummy.position.y - top.y).length() - 20.0, "health %.0f, %.0f from the click" % [vitals.Health, p.position.distance_to(top)])
	dummy.set("Aggressive", false)
	await reset(Vector2(1320, 860))
	check("empty space beside the picture is ground", not dummy.PictureCovers(dummy.position + Vector2(190, -190)))

	await reset(Vector2(1320, 860))
	tap(dummy.position)
	await wait(6.0)
	check("enemy dies with health at zero", vitals.IsDead and vitals.Health == 0.0, "health %.0f" % vitals.Health)
	check("clicking the dead enemy's spot just moves", await moves_to(Vector2(1450, 860)), "ended %s" % p.position)
	finish()

func moves_to(point: Vector2) -> bool:
	await reset(Vector2(1320, 860))
	tap(point)
	await settle()
	return p.position.distance_to(point) < 3.0
