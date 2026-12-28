# Engine smoke test for the title screen, new game, the way to a camp and the ending (S07-05).
extends "res://../tests/engine/smoke_base.gd"

var path := ProjectSettings.globalize_path("user://title_smoke.json")

func press(k: Key) -> void:
	for down in [true, false]:
		var e := InputEventKey.new()
		e.keycode = k
		e.physical_keycode = k
		e.pressed = down
		send(e)
	await process_frame
	await process_frame

func use(pad: String) -> void:
	p.position = n.Pad(pad)
	await wait(0.1)
	await press(KEY_F)
	await wait(0.1)

func title() -> String:
	return n.TitleText

func _run() -> void:
	for f in [path, path + ".bak"]:
		if FileAccess.file_exists(f):
			DirAccess.remove_absolute(f)
	await load_arena()
	n.EnableSaves(path)
	n.ShowTitle()
	await process_frame
	check("a first start offers a new game and no continue", paused and title().contains("New game") and not title().contains("Continue") and n.TitleClipped == "", title())
	await press(KEY_I)
	check("no other screen opens over the title", title().contains("New game") and not n.GearText.contains("Level"), n.GearText)
	await press(KEY_1)
	check("both fighters are offered", title().contains("Mira Saren") and title().contains("Cael Varyn") and n.TitleClipped == "", title())
	await press(KEY_2)
	await wait(0.1)
	check("picking one starts the game as them", not paused and title() == "" and n.HudText.contains("Cael You") and FileAccess.file_exists(path), n.HudText)

	n.GrantTestReward()
	n.ShowTitle()
	await process_frame
	check("a saved game can be continued", title().contains("Continue") and title().contains("level 2"), title())
	await press(KEY_3)
	await press(KEY_M)
	for i in 2: await press(KEY_E)
	check("music and effects have their own volume", n.SettingsText.contains("Music: 80%") and n.SettingsText.contains("Effects: 0%") and not n.SettingsText.contains("Quit") and n.SettingsClipped == "", n.SettingsText)
	await press(KEY_ESCAPE)
	check("settings go back to the title, still paused", paused and title().contains("Continue") and n.SettingsText == "", title())
	await press(KEY_2)
	check("a new game asks before replacing the save", title().contains("Start over?") and n.Level == 2, title())
	await press(KEY_ENTER)
	check("Enter never replaces it", title().contains("Start over?") and n.Level == 2)
	await press(KEY_1)
	await press(KEY_1)
	await wait(0.1)
	check("continuing keeps everything", not paused and n.Level == 2 and n.ItemCount == 1)

	await press(KEY_ESCAPE)
	check("pausing offers the title and quitting", n.SettingsText.contains("Title screen") and n.SettingsText.contains("Quit") and n.SettingsClipped == "", n.SettingsText)
	await press(KEY_T)
	check("the pause screen leads back to the title", paused and n.SettingsText == "" and title().contains("Continue"), title())
	await press(KEY_1)
	check("and the game goes on", not paused and title() == "" and n.Level == 2 and n.ItemCount == 1)

	await use("town")
	await use("wilderness")
	check("the way to the next camp is shown", n.HudText.contains("Next camp") and n.HudText.contains("camps 0/4") and n.HudClipped == "", n.HudText)
	await use("gate")
	await use("door")
	n.get_node("Brute/Vitals").Harm(10000.0)
	await wait(0.2)
	await press(KEY_ENTER)
	await wait(0.2)
	check("the ending shows after the Warden", paused and title().contains("Keep playing") and n.TitleClipped == "", title())
	await press(KEY_1)
	await wait(0.3)
	check("it shows once and play goes on", not paused and title() == "")
	finish()
