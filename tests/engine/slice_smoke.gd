# Engine smoke test for the boss, the hidden trail, the pet, reforging and settings (S07).
extends "res://../tests/engine/smoke_base.gd"

const TOWN := 1
const BOSS := 3

var path := ProjectSettings.globalize_path("user://slice_smoke.json")
var prefs := ProjectSettings.globalize_path("user://slice_settings.json")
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
	await wait(0.15)

func use(pad: String) -> void:
	p.position = n.Pad(pad)
	await wait(0.1)
	await press(KEY_F)

func open_game() -> void:
	await load_arena()
	walls.clear()
	brute = n.get_node("Brute")
	enemy = brute.get_node("Vitals")
	hero = p.get_node("Vitals")

func until(done: Callable, seconds: float) -> bool:
	for i in int(seconds * ticks):
		if done.call():
			return true
		await tick()
	return done.call()

func _run() -> void:
	for f in [path, path + ".bak", prefs]:
		DirAccess.remove_absolute(f)
	await open_game()
	var outcome: Label = n.get_node("Hud/Outcome")
	var telegraph: Node2D = n.get_node("Telegraph")
	n.SetSeed(9)
	n.EnableSettings(prefs)
	n.EnableSaves(path)

	# Boss.
	await use("town")
	await use("door")
	check("the sealed door leads to the boss", n.CurrentZone == BOSS and brute.IsBoss and enemy.Health == 900.0 and brute.BossPhase == 1)
	brute.set("Aggressive", true)
	check("it warns before it strikes", await until(func(): return telegraph.visible, 6.0) and hero.Health == 100.0 and not brute.Inverted)
	enemy.Harm(350.0)
	await wait(0.2)
	check("a third down, the second phase begins", brute.BossPhase == 2, "phase %d" % brute.BossPhase)
	await until(func(): return telegraph.visible and brute.Inverted, 12.0)
	hero.ResetActor()
	p.position = brute.SlamCenter
	await until(func(): return not telegraph.visible, 4.0)
	check("standing in the ring's centre is safe", hero.Health == 100.0, "health %.0f" % hero.Health)
	await until(func(): return telegraph.visible and brute.Inverted, 12.0)
	hero.ResetActor()
	p.position = brute.SlamCenter + Vector2(400, 0)
	await until(func(): return not telegraph.visible, 4.0)
	check("standing outside the ring is not", hero.Health < 100.0, "health %.0f" % hero.Health)
	await press(KEY_F2)
	await use("leave")
	await use("door")
	brute.set("Aggressive", true)
	var mate: Node2D = n.get_node("Partner")
	enemy.Harm(350.0)
	await until(func(): return telegraph.visible and brute.Inverted, 15.0)
	hero.ResetActor()
	mate.get_node("Vitals").ResetActor()
	p.position = brute.SlamCenter
	mate.position = brute.SlamCenter + Vector2(230, 0)
	await until(func(): return not telegraph.visible, 4.0)
	check("the partner gets inside the ring in time", mate.get_node("Vitals").Health == 130.0, "health %.0f at %.0f" % [mate.get_node("Vitals").Health, mate.position.distance_to(brute.SlamCenter)])
	await press(KEY_F2)
	brute.set("Aggressive", false)
	enemy.Harm(10000.0)
	await wait(0.3)
	check("the first win pays the key once", n.ItemCount == 1 and n.Xp == 300 and outcome.text.contains("Warden's Key"), outcome.text)
	await press(KEY_ENTER)
	await use("door")
	brute.set("Aggressive", false)
	enemy.Harm(10000.0)
	await wait(0.3)
	check("a rematch pays nothing more", n.ItemCount == 1 and n.Xp == 300 and outcome.text.contains("nothing more"), outcome.text)
	await press(KEY_ENTER)
	check("and Enter returns to town", n.CurrentZone == TOWN)

	# Solo tuning run: the AI pilots, both patterns included.
	await use("door")
	p.set("Autopilot", true)
	brute.set("Aggressive", true)
	var start := Engine.get_physics_frames()
	await until(func(): return enemy.IsDead or hero.IsDead, 150.0)
	print("OBSERVE boss solo: ", "won" if enemy.IsDead else "lost", " in %.1f s, health %.0f, boss phase %d" % [float(Engine.get_physics_frames() - start) / ticks, hero.Health, brute.BossPhase])
	check("the boss fight ends one way or the other", enemy.IsDead or hero.IsDead)
	p.set("Autopilot", false)
	await press(KEY_ENTER)
	if n.CurrentZone == BOSS:
		await use("leave")
		if n.CurrentZone == BOSS:
			n.queue_free()
			await wait(0.2)
			await open_game()
			n.EnableSettings(prefs)
			n.EnableSaves(path)

	# Trail.
	await use("stone0")
	check("the first stone wakes", n.TrailProgress == 1, n.Notice)
	await use("story")
	await use("stone1")
	await use("town")
	await use("wilderness")
	brute.set("Aggressive", false)
	await use("stone2")
	var found: int = n.ItemCount
	check("three stones in order give the bell", n.TrailProgress == 3 and n.Notice.contains("Hollow Bell"), n.Notice)
	await use("stone2")
	check("only once", n.ItemCount == found)
	await use("gate")

	# Settings.
	await press(KEY_ESCAPE)
	check("Esc pauses and shows settings", paused and n.SettingsText.contains("Skill key: Q"))
	await press(KEY_1)
	await press(KEY_SPACE)
	check("a taken key is refused", n.SettingsText.contains("Space is already used") and n.SettingsText.contains("Skill key: Q"), n.SettingsText)
	await press(KEY_1)
	await press(KEY_W)
	await press(KEY_5)
	await press(KEY_ESCAPE)
	var help: Label = n.get_node("Hud/Help")
	check("the new key is bound and shown", not paused and help.text.contains("W skill") and InputMap.action_get_events("ability_q")[0].physical_keycode == KEY_W and brute.StrongWarnings)
	n.queue_free()
	await wait(0.2)
	await open_game()
	n.EnableSettings(prefs)
	n.EnableSaves(path)
	check("settings, key and trail survive a restart", InputMap.action_get_events("ability_q")[0].physical_keycode == KEY_W and n.TrailProgress == 3 and brute.StrongWarnings)
	await press(KEY_ESCAPE)
	await press(KEY_6)
	await press(KEY_ESCAPE)
	check("defaults come back", InputMap.action_get_events("ability_q")[0].physical_keycode == KEY_Q and not brute.StrongWarnings)
	finish()
