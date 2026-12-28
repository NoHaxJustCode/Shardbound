# Engine smoke test for the W, E and R abilities of both prototype fighters.
extends "res://../tests/engine/smoke_base.gd"

var brute: Node2D
var enemy: Node
var hero: Node

func press(code: Key) -> void:
	var e := InputEventKey.new()
	e.physical_keycode = code
	e.keycode = code
	e.pressed = true
	send(e)
	var up := e.duplicate()
	up.pressed = false
	send(up)

func restart_at(player_at: Vector2, brute_at: Vector2) -> void:
	n.Restart()
	p.position = player_at
	brute.position = brute_at
	brute.set("Aggressive", false)
	await wait(0.2)

func aim(world: Vector2) -> void:
	root.warp_mouse(screen_of(world))

func _run() -> void:
	await load_arena()
	brute = n.get_node("Brute")
	enemy = brute.get_node("Vitals")
	hero = p.get_node("Vitals")

	# Lancer: W marks a circle that lands late, slows and leaves the target brittle.
	await restart_at(Vector2(600, 900), Vector2(900, 900))
	aim(Vector2(900, 900))
	press(KEY_W)
	await wait(0.1)
	check("shatterfield warns before it hits", enemy.Health == 300.0 and hero.Resource < 80.0, "health %.0f mana %.0f" % [enemy.Health, hero.Resource])
	await wait(0.4)
	check("shatterfield hits once and slows", enemy.Health == 288.0 and is_equal_approx(enemy.SpeedFactor, 0.6), "health %.0f speed %.2f" % [enemy.Health, enemy.SpeedFactor])

	# E rushes through the enemy and shatters the mark: 12 damage and 15 for the reaction.
	p.position = Vector2(780, 900)
	await wait(0.1)
	aim(Vector2(960, 900))
	press(KEY_E)
	await wait(0.4)
	check("vault passes through, hits once and shatters", enemy.Health == 261.0 and enemy.Resonances == 1, "health %.0f reactions %d" % [enemy.Health, enemy.Resonances])
	check("vault travels its full range", absf(p.position.x - 1000.0) < 4.0, "x %.1f" % p.position.x)
	var at := p.position
	press(KEY_E)
	await wait(0.3)
	check("vault is refused on cooldown", p.position == at and enemy.Health == 261.0)

	# R out of reach lands at its longest range, not at the cursor.
	await restart_at(Vector2(200, 900), Vector2(660, 900))
	aim(Vector2(800, 900))
	press(KEY_R)
	await wait(0.6)
	check("starfall takes its time", enemy.Health == 300.0)
	await wait(0.4)
	check("starfall lands at its longest reach", enemy.Health == 240.0, "health %.0f" % enemy.Health)

	# A restart clears a circle that has not gone off.
	await restart_at(Vector2(600, 900), Vector2(900, 900))
	aim(Vector2(900, 900))
	press(KEY_R)
	await wait(0.2)
	await restart_at(Vector2(600, 900), Vector2(900, 900))
	await wait(1.0)
	check("a restart clears a pending circle", enemy.Health == 300.0, "health %.0f" % enemy.Health)

	# A rush stops at walls.
	await restart_at(Vector2(100, 600), Vector2(900, 900))
	aim(Vector2(20, 600))
	press(KEY_E)
	await wait(0.4)
	check("a rush stops at a wall", deepest < 1.5 and p.position.x < 95.0 and p.position.x > 0.0, "x %.1f depth %.2f" % [p.position.x, deepest])

	# Blade.
	n.ChooseHero(true)
	await restart_at(Vector2(700, 900), Vector2(860, 900))
	aim(Vector2(900, 900))
	press(KEY_W)
	press(KEY_R)
	await wait(0.1)
	check("guard and faultline need echo", hero.Shield == 0.0 and get_nodes_in_group("projectiles").is_empty())
	press(KEY_E)
	await wait(0.4)
	check("lunge is free and hits once", enemy.Health == 285.0, "health %.0f" % enemy.Health)
	hero.Charge(60.0)
	press(KEY_R)
	await wait(0.7)
	check("faultline shatters the lunge's mark", enemy.Health == 205.0 and enemy.Resonances == 1, "health %.0f" % enemy.Health)
	press(KEY_W)
	hero.Harm(50.0)
	check("guard takes the first 40", hero.Health == 120.0 and hero.Shield == 0.0, "health %.0f" % hero.Health)
	finish()
