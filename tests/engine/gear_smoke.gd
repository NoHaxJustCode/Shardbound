# Engine smoke test for rewards, gear, skills, inscriptions and the miniboss (S03).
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
	await process_frame
	await process_frame

func click(at: Vector2) -> void:
	for down in [true, false]:
		var e := InputEventMouseButton.new()
		e.button_index = MOUSE_BUTTON_LEFT
		e.pressed = down
		e.position = at
		send(e)
	await process_frame
	await process_frame

func gear() -> String:
	return n.GearText

# The gear screen covers the game, so a restart is how each case begins untouched.
func fresh() -> void:
	n.Restart()
	await wait(0.1)

func win() -> void:
	enemy.Harm(10000.0)
	await wait(0.3)

func _run() -> void:
	await load_arena()
	brute = n.get_node("Brute")
	enemy = brute.get_node("Vitals")
	hero = p.get_node("Vitals")
	var outcome: Label = n.get_node("Hud/Outcome")
	n.SetSeed(11)
	await fresh()

	await win()
	check("a win pays XP and one item", n.Xp == 60 and n.ItemCount == 1, "xp %d items %d" % [n.Xp, n.ItemCount])
	await wait(1.0)
	check("a win pays only once", n.Xp == 60 and n.ItemCount == 1 and outcome.text.contains("+60 XP"), outcome.text)

	n.SetSeed(11)
	await fresh()
	n.GrantTestReward()
	await press(KEY_I)
	check("gear screen pauses the fight and lists the item", paused and gear().contains("Patched Coat") and gear().contains("Level 2"))
	await press(KEY_E)
	await press(KEY_1)
	check("equipping and a skill point show in the stats", gear().contains("Worn by Mira") and gear().contains("Health 125"), gear())
	await press(KEY_I)
	await wait(0.1)
	check("closing starts a fresh fight with the build", not paused and hero.MaxHealthNow == 125.0 and hero.Health == 125.0, "health %.0f" % hero.Health)

	hero.Harm(5.0)
	await press(KEY_I)
	await press(KEY_E)
	check("the build cannot change mid-fight", gear().contains("Change your build in town") and gear().contains("Worn by Mira"))
	await press(KEY_ESCAPE)
	check("closing without changes keeps the fight", hero.Health == 120.0, "health %.0f" % hero.Health)

	await fresh()
	await press(KEY_I)
	check("chance and the price of failure are shown first", gear().contains("Chance 80") and gear().contains("Gear destroyed 2") and gear().contains("may destroy the gear"), gear())
	await press(KEY_P)
	check("the protection rune's effect is shown", gear().contains("Your gear is safe") and not gear().contains("Gear destroyed"))
	await press(KEY_P)
	var room := gear().contains("Deep Well x1")
	await press(KEY_F)
	check("risking gear asks first and spends nothing", room and gear().contains("Press F again") and gear().contains("Deep Well x1"), gear())
	await press(KEY_UP)
	await press(KEY_DOWN)
	await press(KEY_F)
	check("any other key takes the confirmation back", gear().contains("Press F again") and not gear().contains("is now on"), gear())
	# Retry with new runes until one takes. A failure can destroy the coat, and each grant brings another.
	var tries := 0
	while not gear().contains("is now on") and tries < 20:
		await press(KEY_F)
		if not gear().contains("is now on"):
			n.GrantTestReward()
		tries += 1
	check("an inscription takes and uses the item's room", gear().contains("room 1/2 Deep Well:"), gear())
	await press(KEY_I)
	await wait(0.1)
	brute.position = Vector2(900, 900)
	p.position = Vector2(700, 900)
	await wait(0.2)
	root.warp_mouse(screen_of(brute.position))
	await press(KEY_Q)
	await wait(0.6)
	check("the inscription fires once for one hit", p.ProcCount == 1 and enemy.Health == 280.0, "procs %d health %.0f" % [p.ProcCount, enemy.Health])

	await fresh()
	var worn_before: String = p.WornIn(1)
	await press(KEY_I)
	await press(KEY_E)
	await press(KEY_0)
	await press(KEY_I)
	await wait(0.1)
	check("nothing is worn to be drawn any more", p.WornIn(1) == "" and worn_before == "item.armor.patched_coat", worn_before)
	check("removing gear and refunding restore the base stats", hero.MaxHealthNow == 100.0, "max %.0f" % hero.MaxHealthNow)

	n.SetSeed(3)
	await fresh()
	for i in 14:
		n.GrantTestReward()
	await press(KEY_I)
	for i in 9:
		await press(KEY_DOWN)
	check("a full list still fits the screen with the odds showing", n.GearClipped == "" and gear().contains("Chance 80") and gear().contains("Items 10/14"), n.GearClipped)
	# Clicking a row picks it, and clicking a button does what its key does.
	await click(Vector2(600, 157))
	check("a click picks an item", gear().contains("Items 6/14"), gear().left(200))
	for k in [KEY_I, KEY_ESCAPE, KEY_7, KEY_ESCAPE, KEY_I]:
		await press(k)
	await click(Vector2(1030, 531))
	check("a click works a button, and large text still fits", gear().contains("Protection rune: on") and n.GearClipped == "", n.GearClipped)
	for k in [KEY_I, KEY_ESCAPE, KEY_7, KEY_ESCAPE, KEY_I]:
		await press(k)
	await press(KEY_X)
	check("one press does not discard", n.ItemCount == 14 and gear().contains("Press X again"))
	await press(KEY_X)
	check("a second press does", n.ItemCount == 13)
	await press(KEY_I)

	n.SetSeed(5)
	await press(KEY_F3)
	await wait(0.2)
	check("the miniboss is tougher", enemy.MaxHealthNow == 600.0 and brute.SlamRadius == 110.0)
	await win()
	check("the miniboss pays more, with a rune and a ward", n.Xp == 150 and outcome.text.contains("rune") and outcome.text.contains("a protection rune"), outcome.text)
	await press(KEY_ENTER)
	await wait(0.1)
	await win()
	check("the next fight pays again", n.Xp == 300 and n.ItemCount == 2, "xp %d items %d" % [n.Xp, n.ItemCount])
	finish()
