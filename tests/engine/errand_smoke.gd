# Engine smoke test for what side stories ask of the world: finds, fights and someone to walk with.
extends "res://../tests/engine/smoke_base.gd"


var path := ProjectSettings.globalize_path("user://errand_smoke.json")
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

func _run() -> void:
	for f in ["", ".bak", ".tmp"]:
		DirAccess.remove_absolute(path + f)
	await open_game()
	n.SetSeed(3)
	n.EnableSaves(path)
	await use("town")
	n.EnterPlace("dominion")
	calm()
	check("no story fight before the place is quiet", not n.StartFight("clockwork") and enemies().size() == 1)
	await win()
	check("nor before the last one is settled", not n.StartFight("clockwork"))
	await press(KEY_ENTER)

	n.AddFind("dominion.lamp", "A lamp key", "test.lamp_key")
	p.position = n.Spot("dominion.lamp")
	await wait(0.1)
	check("a find is offered", n.HudText.contains("Take it"), n.HudText)
	await press(KEY_F)
	check("and can be taken once", n.Notice.contains("A lamp key") and not n.HudText.contains("Take it"), n.Notice)
	n.AddFind("dominion.lamp", "A lamp key", "test.lamp_key")
	check("it does not come back", not n.HasPad("find:test.lamp_key"))

	p.position = Vector2(960, 450)
	brute.set("Aggressive", true)
	check("a story starts its fight", n.StartFight("clockwork") and enemies().size() == 2)
	check("not on top of the party", brute.position.distance_to(p.position) > 200.0)
	await wait(0.2)
	check("it comes for the party", brute.Phase != 0 and n.HudText.contains("Runaway Clockwork"), n.HudText)
	await press(KEY_F2)
	check("the party and its gear are fixed until it ends", not n.HasPartner and not n.CanChangeBuild and enemies().size() == 2)
	hero.Harm(10000.0)
	await wait(0.2)
	await press(KEY_ENTER)
	check("falling calls it off", enemies().is_empty() and not hero.IsDead and n.PlaceId == "dominion")
	n.StartFight("clockwork")
	calm()
	var xp: int = n.Xp
	await win()
	check("winning pays", outcome.visible and n.Xp == xp + 60 and not n.HudText.contains("Defeat the Runaway"), "xp %d" % (n.Xp - xp))
	await press(KEY_ENTER)
	check("and it is quiet again, for good", enemies().is_empty() and n.CanChangeBuild and not n.StartFight("clockwork"))

	p.position = Vector2(960, 1000)
	n.StartWalk("lost_child")
	await wait(0.3)
	check("someone waits to be met", n.WalkerAt == n.Spot("dominion.clock") and not n.Following)
	p.position = n.WalkerAt + Vector2(60, 0)
	await wait(0.2)
	check("and comes along", n.Following)
	# Round the houses at an ordinary walk.
	tap(n.Spot("dominion.nine"))
	await wait(3.0)
	check("they keep up on the way", n.WalkerAt.distance_to(p.position) < 260.0, "%.0f behind" % n.WalkerAt.distance_to(p.position))
	await wait(6.0)
	check("and arrive", n.Notice.contains("where they wanted to be") and not n.Following, n.Notice)
	n.queue_free()
	await wait(0.2)
	await open_game()
	n.EnableSaves(path)
	n.EnterPlace("dominion")
	await wait(0.2)
	check("all of it is remembered", not n.Following and n.WalkerAt == Vector2.ZERO and not n.StartFight("clockwork"))
	finish()
