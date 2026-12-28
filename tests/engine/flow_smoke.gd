# Engine smoke test for the game from a new start to the ending, by the main road only.
extends "res://../tests/engine/smoke_base.gd"

const STORY := 0
const TOWN := 1

var brute: Node2D
var enemy
var hero
var path := ProjectSettings.globalize_path("user://flow_smoke.json")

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
	brute.set("Aggressive", false)

func win() -> void:
	for node in get_nodes_in_group("enemies"):
		node.get_node("Vitals").Harm(10000.0)
	await wait(0.3)

func open_game() -> void:
	await load_arena()
	walls.clear()
	brute = n.get_node("Brute")
	enemy = brute.get_node("Vitals")
	hero = p.get_node("Vitals")
	n.EnableSaves(path)
	brute.set("Aggressive", false)
	await wait(0.2)

func _run() -> void:
	for f in ["", ".bak", ".tmp", ".damaged"]:
		DirAccess.remove_absolute(path + f)
	await open_game()
	check("there is nothing to continue at first", not n.HasSave)
	n.StartNewGame(true)
	brute.set("Aggressive", false)
	await wait(0.2)
	check("a new game starts at the trial as the chosen fighter, saved", n.CurrentZone == STORY and hero.MaxHealthNow == 130.0 and not n.HasPartner and FileAccess.file_exists(path))
	check("the first goal is the trial", n.Objective.contains("trial arena"), n.Objective)
	await win()
	check("winning it moves the goal to the wild", n.Objective.contains("wilderness"), n.Objective)
	await use("town")

	await press(KEY_F2)
	p.position = n.Pad("witness")
	await wait(0.1)
	var at := p.position
	await press(KEY_I)
	var gear: String = n.GearText
	await press(KEY_E)
	await press(KEY_I)
	check("changing gear in town leaves you where you stand", p.position.distance_to(at) < 2.0 and n.GearText != gear, "moved %.0f" % p.position.distance_to(at))

	await use("wilderness")
	await win()
	check("unbanked finds come first", n.Objective.contains("Bank"), n.Objective)
	await press(KEY_ENTER)
	brute.set("Aggressive", false)
	await use("outpost")
	check("then the other camps", n.Objective.contains("every camp"), n.Objective)
	for i in 3:
		await win()
		await press(KEY_ENTER)
		brute.set("Aggressive", false)
	await use("outpost")
	check("then, once banked, the Warden", n.Objective.contains("Warden"), n.Objective)
	await use("gate")
	check("arriving clears old notices", n.CurrentZone == TOWN and n.Notice == "", n.Notice)
	# A full bag has no room for the key, which must not hold back the ending.
	for i in 25:
		n.GrantTestReward()
	await use("door")
	check("no ending before the victory", not n.EndingDue)
	await win()
	await press(KEY_ENTER)
	check("the ending waits in town after it", n.CurrentZone == TOWN and n.EndingDue and n.Notice == "")
	n.queue_free()
	await wait(0.2)
	await open_game()
	check("quitting before the ending does not lose it", n.HasSave and n.EndingDue)
	n.EndingShown()
	check("it is shown once, and play goes on", not n.EndingDue and n.Objective.contains("fallen"), n.Objective)

	n.StartNewGame(false)
	await wait(0.2)
	check("a new game keeps nothing", n.Xp == 0 and n.ItemCount == 0 and not n.HasPartner and hero.MaxHealthNow == 100.0 and n.Objective.contains("trial arena"))
	n.queue_free()
	await wait(0.2)
	await open_game()
	check("and it is what a reload brings back", n.HasSave and n.Xp == 0 and hero.MaxHealthNow == 100.0)
	n.BeginStory()
	n.StartNewGame(true)
	await wait(0.2)
	var told: String = n.DialogueText
	await press(KEY_ESCAPE)
	check("a new game opens with the story, for the fighter already chosen", told.contains("Market day") and n.HudText.contains("Cael You"), told + n.HudText)
	finish()
