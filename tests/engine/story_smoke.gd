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
	check("a conversation pauses the game and lists replies", paused and offered("Tell her") and offered("Leave"))
	await press(KEY_I)
	check("no second screen opens on top", text().contains("Tamsin"))
	await say("Tell her")
	await say("You know")
	await say("Why hide")
	await say("Go and read")
	check("the conversation closes itself", not paused and text() == "")
	await use("record")
	await say("Search")
	await say("Turn the page")
	await say("Copy what")
	await press(KEY_J)
	check("the journal separates belief, testimony and proof", text().contains("raised to believe the makers") and text().contains("Tamsin's family") and text().contains("dated dispatch") and text().contains("backed by proof"), text())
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
	check("a hostile parting is refused", text().contains("I have checked you"), text())
	await say("Understood")

	n.queue_free()
	await wait(0.2)
	await open_game()
	n.EnableSaves(path)
	await wait(0.2)
	await press(KEY_J)
	check("knowledge and the parting survive a reload", text().contains("dated dispatch") and text().contains("left as: Hostile") and not n.HasPartner, text())
	await press(KEY_ESCAPE)

	# The honest road, ending in a friendly parting and a reunion.
	n.SetSeed(2)
	await press(KEY_F2)
	await use("witness")
	await say("Tell her")
	await say("You know")
	await say("Why hide")
	await say("Go and read")
	await use("record")
	await say("Search")
	await say("Turn the page")
	await say("Copy what")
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

	# A new game: the bell, the guardian, and the other traveller.
	n.queue_free()
	await wait(0.2)
	await open_game()
	n.SetSeed(3)
	await use("town")
	n.BeginStory()
	await wait(0.2)
	await press(KEY_ESCAPE)
	await wait(0.2)
	check("a new game asks who you are, and waits for an answer", paused and offered("Mira Saren") and offered("Cael Varyn"), text())
	await say("Cael Varyn")
	await wait(0.2)
	check("then opens on the market, at the gate", paused and n.CurrentZone == 0 and text().contains("Market day"), text())
	for reply in ["Stop and", "You know", "You remember", "Go closer", "Time for", "Look around", "Call out", "Hold your"]:
		if not await say(reply):
			check("the opening offers " + reply, false, text())
		if reply == "You know":
			check("the history is the one Cael was taught", text().contains("Saboteurs"), text())
	await wait(0.1)
	check("the opening ends in the fight", not paused and n.CurrentZone == 0 and n.Notice.contains("guardian"), n.Notice)
	n.get_node("Brute/Vitals").Harm(100000.0)
	await wait(0.5)
	check("the victory is seen before anyone speaks", not paused and n.FightOver)
	await wait(1.6)
	check("the traveller speaks after the victory", paused and text().contains("uses the teacher"), text())
	await press(KEY_ESCAPE)
	await wait(2.0)
	check("leaving early does not reopen it by itself", not paused)
	await press(KEY_ENTER)
	await say("Who told")
	await say("The bell")
	await say("There is no")
	check("Enter returns to the traveller, who can be refused", offered("Travel with") and offered("I will look") and text().contains("Mira"), text())
	await press(KEY_ESCAPE)
	await use("town")
	await use("stranger")
	check("the unanswered traveller is waiting in town", text().contains("You were at the gate"), text())
	await say("The bell")
	await say("There is no")
	await say("I will look")
	await say("Thank you")
	await use("story")
	await wait(0.2)
	n.get_node("Brute/Vitals").Harm(100000.0)
	await wait(2.0)
	await press(KEY_ENTER)
	check("a refusal is respected and the fight can go on", not n.HasPartner and not paused and not n.FightOver)
	await use("town")
	await use("stranger")
	await say("Travel with")
	check("the traveller can still join in town", n.HasPartner and mate.visible and get_nodes_in_group("heroes").size() == 2, n.Notice)
	await say("Come on")
	await press(KEY_F2)
	await use("stranger")
	check("the pads follow the party", offered("Travel with"), text())
	await press(KEY_ESCAPE)

	# Chapters 1 and 2, alone.
	await use("witness")
	for reply in ["Tell her", "You know", "Why hide", "Go and"]:
		await say(reply)
	await use("record")
	for reply in ["Search", "Turn", "Copy"]:
		await say(reply)
	await use("witness")
	for reply in ["The page", "Who has", "Then somebody"]:
		await say(reply)
	await use("wilderness")
	p.position = n.Pad("outpost")
	await wait(0.1)
	check("the arrow follows the lead", n.HudText.contains("Satchel") and not n.HudText.contains("Next camp"), n.HudText)
	await use("satchel")
	for reply in ["Open", "Listen", "It is her", "Keep the"]:
		await say(reply)
	await wait(0.1)
	check("the crystal is taken once and the player is sent back", not n.HasPad("satchel") and n.Notice.contains("Somebody in town"), n.Notice)
	# Far enough from the gate that it is not already in view.
	p.position = n.Pad("outpost") + Vector2(60, 0)
	await wait(0.1)
	check("then the arrow leads home", not n.HudText.contains("Next camp") and n.HudText.contains("Town"), n.HudText)
	await use("gate")
	await use("envoy")
	check("the envoy comes from the player's own side", text().contains("Mister Varyn") and offered("Hand over") and offered("Refuse"), text())
	await say("Refuse")
	await press(KEY_ESCAPE)
	await use("envoy")
	check("the envoy does not ask twice", text().contains("still playing") and not offered("Hand over"), text())
	await say("Listen")
	check("Ilse thanks the founder of that side", text().contains("Aurel, thank you"), text())
	await say("Aurel")
	await say("Let them")
	await wait(0.1)
	await press(KEY_J)
	check("the promise is in the journal and the envoy is gone", text().contains("someone called Aurel") and not n.HasPad("envoy"), text())
	await press(KEY_J)
	finish()
