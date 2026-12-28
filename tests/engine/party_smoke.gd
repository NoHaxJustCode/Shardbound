# Engine smoke test for the partner, control swapping, Resonance and solo/duo fights (S02).
extends "res://../tests/engine/smoke_base.gd"

var mate: CharacterBody2D
var brute: Node2D
var enemy

func press(k: Key) -> void:
	for down in [true, false]:
		var e := InputEventKey.new()
		e.keycode = k
		e.physical_keycode = k
		e.pressed = down
		send(e)

func until(done: Callable, seconds: float) -> bool:
	for i in int(seconds * ticks):
		if done.call():
			return true
		await tick()
	return done.call()

func setup(blade: bool, partner: bool, aggressive: bool) -> void:
	button(false, Vector2.ZERO)
	n.ChooseHero(blade)
	if n.HasPartner != partner:
		n.TogglePartner()
	brute.set("Aggressive", aggressive)
	await wait(0.2)

func camera_owner() -> Node:
	return root.get_camera_2d().get_parent()

# Lets the AI pilot everyone against the enemy and reports how it went.
func fight(label: String, blade: bool, partner: bool) -> float:
	await setup(blade, partner, true)
	p.set("Autopilot", true)
	p.position = Vector2(900, 900)
	mate.position = Vector2(830, 900)
	brute.position = Vector2(1200, 900)
	var start := Engine.get_physics_frames()
	var won := await until(func(): return enemy.IsDead or n.get_node("Hud/Outcome").visible, 60.0)
	var seconds := float(Engine.get_physics_frames() - start) / ticks
	var hp := "hero %.0f" % p.get_node("Vitals").Health
	if partner:
		hp += ", partner %.0f" % mate.get_node("Vitals").Health
	print("OBSERVE ", label, ": ", "won" if enemy.IsDead else "lost", " in %.1f s, health left %s, resonances %d" % [seconds, hp, enemy.Resonances])
	check(label + " wins", won and enemy.IsDead)
	p.set("Autopilot", false)
	return seconds

func _run() -> void:
	await load_arena()
	mate = n.get_node("Partner")
	brute = n.get_node("Brute")
	enemy = brute.get_node("Vitals")

	await setup(false, false, false)
	check("starts solo", not n.HasPartner and not mate.visible and get_nodes_in_group("heroes").size() == 1)
	press(KEY_TAB)
	await wait(0.1)
	check("solo cannot swap", not n.ControllingPartner and camera_owner() == p)

	press(KEY_F2)
	await wait(0.1)
	check("partner joins once", n.HasPartner and mate.visible and get_nodes_in_group("heroes").size() == 2)
	brute.position = Vector2(1700, 1000)
	p.position = Vector2(600, 900)
	mate.position = Vector2(530, 900)
	tap(Vector2(900, 900))
	await settle()
	await wait(1.0)
	var gap := mate.position.distance_to(p.position)
	check("partner follows the controlled hero", gap < 130.0, "gap %.0f" % gap)

	press(KEY_TAB)
	await wait(0.1)
	check("swap moves control and camera", n.ControllingPartner and camera_owner() == mate)
	press(KEY_TAB)
	await wait(0.1)
	check("swap is refused on cooldown", n.ControllingPartner)
	var other := p.position
	var from := mate.position
	tap(from + Vector2(60, 0))
	await wait(0.5)
	check("only the controlled hero takes orders", mate.position.distance_to(from + Vector2(60, 0)) < 3.0 and p.position.distance_to(other) < 3.0, "mate %s hero %s" % [mate.position, p.position])
	await wait(1.0)
	press(KEY_F2)
	await wait(0.1)
	check("departure returns control to the protagonist", not n.HasPartner and not n.ControllingPartner and camera_owner() == p and not mate.visible)

	# Partner AI fights without input.
	await setup(false, true, false)
	p.position = Vector2(900, 900)
	mate.position = Vector2(830, 900)
	brute.position = Vector2(1100, 900)
	var hero_from := p.position
	await wait(3.0)
	check("partner attacks on its own", enemy.Health < 300.0, "enemy %.0f" % enemy.Health)
	check("controlled hero does not act on its own", p.position.distance_to(hero_from) < 1.0 and p.get_node("Vitals").Resource == 100.0)

	# Resonance: mark with the lance, shatter with the cleave.
	await setup(false, true, false)
	mate.set("process_mode", Node.PROCESS_MODE_DISABLED)
	p.position = Vector2(900, 900)
	mate.position = Vector2(1100, 960)
	brute.position = Vector2(1100, 900)
	root.warp_mouse(screen_of(brute.position))
	press(KEY_Q)
	await wait(0.6)
	check("lance leaves a mark, no reaction alone", enemy.Health == 280.0 and enemy.Resonances == 0, "health %.0f" % enemy.Health)
	mate.set("process_mode", Node.PROCESS_MODE_INHERIT)
	press(KEY_TAB)
	mate.get_node("Vitals").Charge(100.0)
	await wait(0.05)
	press(KEY_Q)
	await wait(0.05)
	check("cleave shatters the mark exactly once", enemy.Resonances == 1 and enemy.Health == 235.0, "health %.0f resonances %d" % [enemy.Health, enemy.Resonances])

	# Fallen controlled hero hands control to the survivor.
	await setup(false, true, false)
	p.get_node("Vitals").Harm(1000.0)
	await wait(0.2)
	check("control passes to the survivor", n.ControllingPartner and camera_owner() == mate and not n.get_node("Hud/Outcome").visible)
	press(KEY_TAB)
	await wait(1.2)
	press(KEY_TAB)
	await wait(0.1)
	check("cannot swap onto the fallen", n.ControllingPartner)
	mate.get_node("Vitals").Harm(1000.0)
	await wait(0.2)
	check("defeat only when everyone falls", n.get_node("Hud/Outcome").visible and n.get_node("Hud/Outcome").text.begins_with("Defeated"))
	press(KEY_F2)
	await wait(0.1)
	check("the party cannot change after a defeat", n.HasPartner and n.get_node("Hud/Outcome").visible)
	press(KEY_ENTER)
	await wait(0.1)
	check("restart keeps the party and returns control", n.HasPartner and not n.ControllingPartner and p.get_node("Vitals").Health == 100.0 and mate.get_node("Vitals").Health == 130.0)

	await setup(false, false, false)
	p.position = Vector2(62, 600)
	press(KEY_F2)
	await wait(0.2)
	check("a partner joining beside a wall is inside the arena", mate.position.x >= 60.0 and p.position.x >= 60.0, "mate %s" % mate.position)

	await setup(false, false, true)
	p.position = Vector2(1000, 900)
	brute.position = Vector2(1450, 900)
	await wait(0.3)
	var idle := brute.position
	root.warp_mouse(screen_of(brute.position))
	press(KEY_Q)
	await wait(1.0)
	check("a hit from beyond sight wakes the enemy", enemy.Health == 280.0 and brute.position.x < idle.x - 50.0, "brute %s" % brute.position)

	# Solo and duo tuning experiment.
	var solo_lancer := await fight("solo lancer", false, false)
	var solo_blade := await fight("solo blade", true, false)
	var duo_lancer := await fight("duo as lancer", false, true)
	var duo_blade := await fight("duo as blade", true, true)
	check("a partner makes the fight faster", max(duo_lancer, duo_blade) < min(solo_lancer, solo_blade), "solo %.1f/%.1f duo %.1f/%.1f" % [solo_lancer, solo_blade, duo_lancer, duo_blade])
	finish()
