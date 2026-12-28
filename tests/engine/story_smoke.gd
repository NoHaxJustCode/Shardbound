# Engine smoke test for conversations, the journal and partner consequences (S05).
extends "res://../tests/engine/smoke_base.gd"

var path := ProjectSettings.globalize_path("user://story_smoke.json")
var mate: Node2D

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

# Picks the listed reply that starts with these words.
func say(words: String) -> bool:
	for line in text().split("\n"):
		if line.length() > 3 and line.substr(1, 2) == ". " and line.substr(3).begins_with(words):
			await press(KEY_1 + line.substr(0, 1).to_int() - 1)
			return true
	return false

func offered(words: String) -> bool:
	return text().contains(". " + words)

func use(pad: String) -> void:
	p.position = n.Pad(pad)
	await wait(0.1)
	await press(KEY_F)

func open_game() -> void:
	await load_arena()
	walls.clear()
	mate = n.get_node("Partner")

func _run() -> void:
	for f in ["", ".bak", ".tmp"]:
		DirAccess.remove_absolute(path + f)
	await open_game()
	n.SetSeed(1)
	n.EnableSaves(path)
	await use("town")
	await press(KEY_F2)
	await use("record")
	check("nothing to search for yet", offered("Close it") and not offered("Search"), text())
	await press(KEY_ESCAPE)
	await use("witness")
	check("a conversation pauses the game and lists replies", paused and offered("Recite") and offered("Leave"))
	await press(KEY_I)
	check("no second screen opens on top", text().contains("Witness"))
	await say("Recite")
	await say("Remember")
	check("the conversation closes itself", not paused and text() == "")
	await use("record")
	await say("Search")
	await say("Keep a copy")
	await press(KEY_J)
	check("the journal separates belief, testimony and proof", text().contains("raised to believe the other side") and text().contains("witness says") and text().contains("dated record") and text().contains("backed by proof"), text())
	await press(KEY_J)
	await press(KEY_T)
	check("the choice to share is offered once", offered("Show them") and offered("Keep what"))
	await say("Keep what")
	await say("It is nothing")
	await press(KEY_T)
	check("withholding can be confronted, and is not offered again", offered("About what I kept") and not offered("Show them"))
	await say("About what")
	check("an apology or defiance, but no promise never made", offered("Tell the truth") and offered("I would do it again") and not offered("I promised"))
	await say("I would do it again")
	await say("Let them go")
	check("they leave and control stays with you", not n.HasPartner and not mate.visible and not n.ControllingPartner and n.Notice.contains("left"), n.Notice)
	await press(KEY_F2)
	check("the shortcut cannot bring them back", not n.HasPartner)
	await use("former")
	await say("Travel together")
	check("a hostile parting is refused", text().contains("Not now"), text())
	await say("Understood")

	n.queue_free()
	await wait(0.2)
	await open_game()
	n.EnableSaves(path)
	await wait(0.2)
	await press(KEY_J)
	check("knowledge and the parting survive a reload", text().contains("dated record") and text().contains("left as: Hostile") and not n.HasPartner, text())
	await press(KEY_ESCAPE)

	# The honest road, ending in a friendly parting and a reunion.
	n.SetSeed(2)
	await press(KEY_F2)
	await use("witness")
	await say("Recite")
	await say("Remember")
	await use("record")
	await say("Search")
	await say("Keep a copy")
	await press(KEY_T)
	await say("Show them")
	await say("We carry")
	await press(KEY_T)
	await say("Ask them to stand")
	await say("I mean it")
	await press(KEY_T)
	check("a promise is made only once", not offered("Ask them to stand"))
	await say("Ask them to leave")
	await say("It is")
	await use("former")
	await say("Travel together")
	await say("Set out")
	check("a friendly parting can be mended", n.HasPartner and mate.visible and get_nodes_in_group("heroes").size() == 2, n.Notice)
	await press(KEY_T)
	await say("Ask them to leave")
	await say("It is")
	await press(KEY_F1)
	await press(KEY_F2)
	await press(KEY_F1)
	check("changing hero cannot bring back someone who left", not n.HasPartner, n.Notice)
	finish()
