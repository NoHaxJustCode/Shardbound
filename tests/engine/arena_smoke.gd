# Engine smoke test for the lance, dodge, enemy warning and restart (S01-04 to S01-06).
extends "res://../tests/engine/smoke_base.gd"

var brute: Node2D
var enemy
var hero

func press(k: Key) -> void:
	for down in [true, false]:
		var e := InputEventKey.new()
		e.keycode = k
		e.physical_keycode = k
		e.pressed = down
		send(e)

func aim(world: Vector2) -> void:
	root.warp_mouse(screen_of(world))

func restart_at(player_at: Vector2, brute_at: Vector2, aggressive: bool) -> void:
	n.Restart()
	p.position = player_at
	brute.position = brute_at
	brute.set("Aggressive", aggressive)
	await wait(0.2)

func until(done: Callable, seconds: float) -> bool:
	for i in int(seconds * ticks):
		if done.call():
			return true
		await tick()
	return done.call()

func _run() -> void:
	await load_arena()
	brute = n.get_node("Brute")
	enemy = brute.get_node("Vitals")
	hero = p.get_node("Vitals")

	# Lance.
	await restart_at(Vector2(600, 900), Vector2(900, 900), false)
	aim(brute.position)
	press(KEY_Q)
	await wait(0.02)
	check("lance costs mana once", hero.Resource >= 70.0 and hero.Resource < 71.0, "mana %.1f" % hero.Resource)
	await wait(0.6)
	check("lance hits once", enemy.Health == 100.0, "health %.0f" % enemy.Health)
	var mana: float = hero.Resource
	press(KEY_Q)
	await wait(0.6)
	check("lance is refused on cooldown", enemy.Health == 100.0 and hero.Resource >= mana, "health %.0f" % enemy.Health)
	await wait(2.0)
	aim(Vector2(300, 900))
	press(KEY_Q)
	await wait(1.0)
	check("lance fired away misses", enemy.Health == 100.0 and hero.Resource < 75.0, "health %.0f mana %.0f" % [enemy.Health, hero.Resource])
	await restart_at(Vector2(600, 900), Vector2(1150, 900), false)
	aim(brute.position)
	press(KEY_Q)
	await wait(1.0)
	check("lance stops at its range", enemy.Health == 120.0 and get_nodes_in_group("projectiles").is_empty())
	await restart_at(Vector2(520, 480), Vector2(760, 480), false)
	aim(brute.position)
	press(KEY_Q)
	await wait(1.0)
	check("lance is blocked by a wall", enemy.Health == 120.0, "health %.0f" % enemy.Health)

	# Dodge.
	await restart_at(Vector2(600, 900), Vector2(1600, 900), false)
	aim(Vector2(900, 900))
	press(KEY_SPACE)
	await wait(0.3)
	check("dodge covers its distance", abs(p.position.x - 740.0) < 3.0, "x %.1f" % p.position.x)
	press(KEY_SPACE)
	await wait(0.3)
	check("dodge is refused on cooldown", abs(p.position.x - 740.0) < 3.0, "x %.1f" % p.position.x)
	await restart_at(Vector2(560, 480), Vector2(1600, 900), false)
	aim(Vector2(800, 480))
	press(KEY_SPACE)
	await wait(0.3)
	check("dodge does not pass through walls", p.position.x <= 560.5, "x %.1f" % p.position.x)

	await restart_at(Vector2(600, 900), Vector2(1600, 900), false)
	var s := screen_of(p.position) + Vector2(250, 0)
	hold(s)
	await wait(0.3)
	press(KEY_SPACE)
	await wait(0.5)
	var after_dodge := p.position.x
	await wait(0.5)
	check("held button keeps steering after a dodge", p.position.x > after_dodge + 100, "x %.0f then %.0f" % [after_dodge, p.position.x])
	button(false, s)

	# Enemy warning and strike.
	await restart_at(Vector2(900, 900), Vector2(1150, 900), true)
	var telegraph: Node2D = n.get_node("Telegraph")
	check("enemy chases and warns", await until(func(): return telegraph.visible, 5.0))
	check("warning is where the player stands", telegraph.global_position.distance_to(p.position) < 1.0 and hero.Health == 100.0)
	await wait(0.7)
	check("no damage before the warning fills", hero.Health == 100.0 and telegraph.visible, "health %.0f" % hero.Health)
	await wait(0.2)
	check("standing still is hit", hero.Health == 75.0 and not telegraph.visible, "health %.0f" % hero.Health)

	await restart_at(Vector2(900, 900), Vector2(1150, 900), true)
	await until(func(): return telegraph.visible, 5.0)
	await wait(0.4)
	aim(Vector2(600, 900))
	press(KEY_SPACE)
	await wait(0.6)
	check("a timed dodge avoids the hit", hero.Health == 100.0 and not telegraph.visible, "health %.0f" % hero.Health)

	# Defeat, restart, victory, restart.
	await restart_at(Vector2(900, 900), Vector2(1000, 900), true)
	check("standing still ends in defeat", await until(func(): return hero.IsDead, 15.0), "health %.0f" % hero.Health)
	await wait(0.2)
	var outcome: Label = n.get_node("Hud/Outcome")
	check("defeat is shown", outcome.visible and outcome.text.begins_with("Defeated"))
	var where := p.position
	tap(Vector2(700, 900))
	await wait(0.5)
	check("the dead take no orders", p.position.distance_to(where) < 0.1)
	press(KEY_ENTER)
	await wait(0.1)
	check("Enter restarts with everything reset", hero.Health == 100.0 and hero.Resource == 100.0 and enemy.Health == 120.0 and not outcome.visible and p.position == Vector2(960, 600) and brute.position == Vector2(1450, 860), "p %s brute %s" % [p.position, brute.position])

	await restart_at(Vector2(1300, 860), Vector2(1450, 860), false)
	tap(brute.position)
	check("enemy can be beaten", await until(func(): return enemy.IsDead, 12.0), "health %.0f" % enemy.Health)
	await wait(0.2)
	check("victory is shown", outcome.visible and outcome.text.begins_with("Victory") and not telegraph.visible)
	press(KEY_ENTER)
	await wait(0.1)
	check("fight can be replayed", not enemy.IsDead and enemy.Health == 120.0 and not outcome.visible)
	finish()
