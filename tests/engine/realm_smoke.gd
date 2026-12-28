# Engine smoke test for factions, the clock, weather and the guild (S06).
extends "res://../tests/engine/smoke_base.gd"

var path := ProjectSettings.globalize_path("user://realm_smoke.json")

func press(k: Key) -> void:
	for down in [true, false]:
		var e := InputEventKey.new()
		e.keycode = k
		e.physical_keycode = k
		e.pressed = down
		send(e)
	await wait(0.15)

func text() -> String:
	return n.DialogueText

func say(words: String) -> bool:
	for line in text().split("\n"):
		if line.length() > 3 and line.substr(1, 2) == ". " and line.substr(3).begins_with(words):
			await press(KEY_1 + line.substr(0, 1).to_int() - 1)
			return true
	return false

func use(pad: String) -> void:
	p.position = n.Pad(pad)
	await wait(0.1)
	await press(KEY_F)

func open_game() -> void:
	await load_arena()
	walls.clear()

# Goes out, wins one camp and comes home.
func win_outside() -> String:
	await use("wilderness")
	n.get_node("Brute").set("Aggressive", false)
	n.get_node("Brute/Vitals").Harm(10000.0)
	await wait(0.3)
	var shown: String = n.get_node("Hud/Outcome").text
	await press(KEY_ENTER)
	await use("gate")
	return shown

func _run() -> void:
	for f in ["", ".bak", ".tmp"]:
		DirAccess.remove_absolute(path + f)
	await open_game()
	n.SetSeed(3)
	n.EnableSaves(path)
	await use("town")

	var start: int = n.Minutes
	await wait(2.0)
	check("the clock runs with the game", n.Minutes - start >= 7 and n.Minutes - start <= 10, "%d minutes" % (n.Minutes - start))
	await use("board")
	var frozen: int = n.Minutes
	await wait(1.0)
	check("and stops while a screen is open", paused and n.Minutes == frozen)
	await say("Join the A")
	check("joining is offered once", text().contains("member, rank 1") and not text().contains("Join the"), text())
	await say("Take the Auric Dominion's contract")
	await say("Fight for the Auric")
	check("contract and pledge are shown", text().contains("Open contract") and text().contains("pledged to the Auric Dominion"), text())
	await press(KEY_ESCAPE)

	var outcome := await win_outside()
	check("a wild win completes the contract and the skirmish", outcome.contains("Contract for the Auric Dominion done") and outcome.contains("holds the crossing"), outcome)
	await use("board")
	check("standing, rank and the winner are on the board", text().contains("standing 50, member, rank 2") and text().contains("held by the Auric Dominion"), text())
	await press(KEY_ESCAPE)

	await use("guild")
	await say("Hire a smith")
	check("a rank-2 member can hire the smith", text().contains("Smith: hired") and not n.HasPartner, text())
	await say("Build a storeroom")
	check("the storeroom needs its price", text().contains("Not enough shards"), text())
	await press(KEY_ESCAPE)
	await win_outside()
	await win_outside()
	await win_outside()
	await use("guild")
	await say("Build a storeroom")
	check("the storeroom enlarges the bag", text().contains("Bag space: 30"), text())
	await press(KEY_ESCAPE)

	var noon: Color = n.SkyColor
	await use("fire")
	await say("Rest for six hours")
	await say("Rest for six hours")
	await press(KEY_ESCAPE)
	await wait(0.2)
	check("night falls and tints the world", n.SkyColor.r < 0.7, "noon %s now %s" % [noon, n.SkyColor])
	check("the courier is at the gate by night", n.Pad("courier").distance_to(Vector2(320, 860)) < 1.0, "%s" % n.Pad("courier"))
	n.PassTime(14 * 60)
	await wait(0.2)
	check("and in the square by day", n.Pad("courier").distance_to(Vector2(960, 420)) < 1.0, "%s" % n.Pad("courier"))
	await use("courier")
	check("the courier can be spoken to", text().contains("COURIER"))
	await press(KEY_ESCAPE)

	var minutes: int = n.Minutes
	n.queue_free()
	await wait(0.2)
	await open_game()
	n.EnableSaves(path)
	await wait(0.2)
	await use("board")
	check("faction, rank and clock survive a reload", text().contains("rank 2") and abs(n.Minutes - minutes) < 20, "%d then %d" % [minutes, n.Minutes])
	await press(KEY_ESCAPE)
	await use("guild")
	check("so does the guild", text().contains("Smith: hired") and text().contains("Storeroom: built") and text().contains("Bag space: 30"), text())
	finish()
