# Engine smoke test for chapters 3 to 6: the travel gate, five tales, the council, the Unwritten and an ending.
extends "res://../tests/engine/smoke_base.gd"

const TOWN := 1

var path := ProjectSettings.globalize_path("user://tales_smoke.json")

func press(k: Key) -> void:
	for down in [true, false]:
		var e := InputEventKey.new()
		e.keycode = k
		e.physical_keycode = k
		e.pressed = down
		send(e)
	await wait(0.05)

func text() -> String:
	return n.DialogueText

# Picks the reply that starts with these words, whatever its number is.
func say(reply: String) -> void:
	for line in text().split("\n"):
		var at := line.find(". ")
		if at > 0 and line.substr(at + 2).begins_with(reply):
			await press((KEY_0 + int(line.substr(0, at))) as Key)
			return
	check("reply on offer: " + reply, false, text())

# Always the first reply, until the talk ends.
func walk() -> void:
	for i in 12:
		if text() == "":
			return
		await press(KEY_1)
	check("the talk ends", false, text())

func use(pad: String) -> void:
	p.position = n.Pad(pad)
	await wait(0.1)
	await press(KEY_F)
	await wait(0.05)

func win() -> void:
	for node in get_nodes_in_group("enemies"):
		node.get_node("Vitals").Harm(100000.0)
	await wait(0.3)

# The clock in the Dominion's street, from the offer to its end.
func side_story() -> void:
	var clock := "side:dominion.clock"
	check("side stories stand in the quiet street", n.HasPad(clock) and n.HasPad("side:dominion.bakery") and n.HasPad("side:dominion.claims"))
	await use(clock)
	await say("And today")
	await say("Let me look")
	await wait(0.1)
	await use("side:dominion.clockwork")
	for reply in ["Turn it", "Show it"]:
		await say(reply)
	await wait(0.1)
	await press(KEY_J)
	check("the journal keeps the next step", text().contains("The Clock That Is Always Wrong: Show Bram"), text())
	await press(KEY_J)
	await use(clock)
	await say("\"I don't know")
	await say("Hold the ladder")
	await wait(0.1)
	await press(KEY_J)
	check("and says when it is over", text().contains("The Clock That Is Always Wrong: finished"), text())
	await press(KEY_J)

func open_game() -> void:
	await load_arena()
	walls.clear()
	n.EnableSaves(path)
	await wait(0.2)

func _run() -> void:
	for f in ["", ".bak", ".tmp", ".damaged"]:
		DirAccess.remove_absolute(path + f)
	await open_game()
	n.StartNewGame(true)
	await wait(0.1)
	await win()
	await use("town")
	check("the travel gate waits for the story", not n.HasPad("travel") and not n.HasPad("council"))
	n.SkipStoryTo(3)
	await wait(0.1)
	check("chapter 3 opens it and says so", n.HasPad("travel") and n.Objective.contains("travel gate"), n.Objective)

	var number := 0
	for id in ["dominion", "covenant", "legion", "court", "freebound"]:
		number += 1
		await use("travel")
		await press((KEY_0 + number) as Key)
		await wait(0.1)
		check(id + ": the gate leads there", n.PlaceId == id and not paused, n.PlaceId)
		await use("contact")
		await walk()
		await wait(0.1)
		check(id + ": nothing is found before the fight", not n.HasPad("find"))
		await win()
		await wait(0.1)
		if id == "dominion":
			await side_story()
		await use("find")
		await walk()
		await wait(0.1)
		await use("find")
		if id == "dominion":
			check("the leader who sent the envoy speaks of the crystal", text().contains("Mister Varyn"), text())
			await say("You have my")
			await say("Take it back")
		await press(KEY_1)
		check(id + ": Ilse can be played, the rest are bargains", text().split("\n").size() >= 7, text())
		if id == "court":
			await say("Leave it half")
		else:
			await press(KEY_1)
		await walk()
		await wait(0.1)
		check(id + ": it is settled once", not n.HasPad("find"))
		await use("leave")
		await wait(0.1)

	check("the records go to Tamsin", n.CurrentZone == TOWN and n.Objective.contains("Tamsin"), n.Objective)
	await use("witness")
	check("four towns knew, so the tear is wide", text().contains("Put them down"), text())
	await say("Read them")
	await say("So that")
	await say("Run")
	check("half the town goes", text().contains("Half the town"), text())
	await walk()
	await wait(0.1)
	await use("council")
	for who in ["Eren", "Ivo", "Rovan", "Liora"]:
		await say("Tell " + who)
		await say("Who else")
	await say("That is everyone")
	await say("I will ask")
	await say("Then I know")
	await wait(0.1)
	check("the door needs the Warden's key", not n.HasPad("unwritten"))
	await use("door")
	await win()
	await press(KEY_ENTER)
	await wait(0.1)
	n.EndingShown()
	check("the key opens the way on", n.HasPad("unwritten") and n.Objective.contains("Ilse"), n.Objective)

	await use("unwritten")
	await use("contact")
	await say("How long")
	await say("Is there")
	await say("Stay in")
	await say("What was")
	check("somebody is waiting for Nyx", text().contains("After my mother"), text())
	await walk()
	await use("find")
	await walk()
	check("then the Doorkeeper", n.Objective.contains("Doorkeeper"), n.Objective)
	await win()
	await wait(0.1)
	await use("find")
	for reply in ["Three", "Sit", "Everyone", "Take them home"]:
		await say(reply)
	check("the third way needs all five", text().contains("In all five"), text())
	await say("Not yet")
	await use("leave")
	await use("council")
	await say("Tell Seris")
	check("the one kept in the dark had worked it out", text().contains("on Thursday"), text())
	await say("Who else")
	await say("That is all")
	await use("unwritten")
	await use("find")
	for reply in ["Three", "Sit", "Everyone", "Take them home", "Who goes", "And the next", "Take the woman", "Give them", "Tamsin"]:
		await say(reply)
	check("Tamsin takes Ilse home", text().contains("Mind the step"), text())
	await say("Blow out")
	await wait(0.2)
	check("the last screen is due in town", n.CurrentZone == TOWN and n.EndingDue and n.EndingTitle == "One at a Time", n.EndingTitle)
	n.queue_free()
	await wait(0.2)
	await open_game()
	check("and is kept through a reload", n.EndingDue and n.EndingTitle == "One at a Time")
	n.EndingShown()
	check("it is shown once, and play goes on", not n.EndingDue and not n.HasPad("council"), n.Objective)
	finish()
