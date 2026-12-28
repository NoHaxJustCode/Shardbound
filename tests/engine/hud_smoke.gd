# Engine smoke test for what the HUD says and that none of it is cut off (S07-05).
extends "res://../tests/engine/smoke_base.gd"

func press(k: Key) -> void:
	for down in [true, false]:
		var e := InputEventKey.new()
		e.keycode = k
		e.physical_keycode = k
		e.pressed = down
		send(e)
	await process_frame
	await process_frame

func hud() -> String:
	return n.HudText

func _run() -> void:
	await load_arena()
	check("solo shows one fighter, the enemy and the goal", hud().contains("Mira You") and not hud().contains("Cael") and hud().contains("Stone Guardian 300 / 300") and hud().contains("Defeat the guardian"), hud())
	check("all four abilities and the dodge are on the bar", hud().contains("Q Lance") and hud().contains("W Shatterfield") and hud().contains("E Vault") and hud().contains("R Starfall") and hud().contains("Dodge"), hud())
	await press(KEY_F2)
	await wait(0.1)
	check("a partner gets a card", hud().contains("Mira You") and hud().contains("Cael Partner"), hud())
	await press(KEY_TAB)
	check("swapping moves the You mark and the skill", hud().contains("Mira Partner") and hud().contains("Cael You") and hud().contains("Q Cleave"), hud())
	n.get_node("Partner/Vitals").Harm(10000.0)
	await wait(0.1)
	check("a fallen fighter is named as fallen", hud().contains("Cael Fallen") and hud().contains("Mira You"), hud())
	await press(KEY_Q)
	check("a used skill counts down", hud().contains("Lance") and not hud().contains("Lance Ready") and hud().contains("s "), hud())

	await press(KEY_ESCAPE)
	await press(KEY_7)
	check("settings fit in large text", n.SettingsText.contains("Large text: on") and n.SettingsClipped == "", n.SettingsClipped)
	await press(KEY_ESCAPE)
	p.position = n.Pad("town")
	await wait(0.1)
	await press(KEY_F)
	await wait(0.1)
	check("town has no enemy and names the next step", not hud().contains("Stone Guardian") and hud().contains("Defeat the guardian in the trial arena") and hud().contains("Town"), hud())
	p.position = n.Pad("board")
	await wait(0.1)
	check("standing at a board offers it", hud().contains("F Read the faction board"), hud())
	p.position = n.Pad("wilderness")
	await wait(0.1)
	await press(KEY_F)
	await wait(0.1)
	check("the long wilderness warning fits in large text", hud().contains("until you bank it") and n.HudClipped == "", n.HudClipped)
	finish()
