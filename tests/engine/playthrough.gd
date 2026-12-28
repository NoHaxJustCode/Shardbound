# Plays the real game the way a person would: only mouse clicks and keys, one launch per stage, with the game's own
# save file carried between launches. tools/run_playthrough.py runs the stages in order in a private data folder.
# Unlike the smoke tests, nothing here teleports, sets health, fixes the dice or calls the game's test helpers.
# It reads positions and warnings that a player can see on screen.
extends "res://../tests/engine/smoke_base.gd"

const STORY := 0
const TOWN := 1
const WILD := 2
const BOSS := 3

var stage := ""
var shots := ""
var brute: Node2D
var enemy
var hero
var mate: Node2D
var telegraph: Node2D
var outcome: Label
var casts := {}

func press(k: Key) -> void:
	for down in [true, false]:
		var e := InputEventKey.new()
		e.keycode = k
		e.physical_keycode = k
		e.pressed = down
		send(e)
	await wait(0.12)

func point(screen: Vector2) -> void:
	root.warp_mouse(screen)
	var e := InputEventMouseMotion.new()
	e.position = screen
	send(e)

# The hero under the player's control right now.
func me() -> CharacterBody2D:
	return mate if n.ControllingPartner else p

func on_screen(world: Vector2) -> Vector2:
	var size := root.get_visible_rect().size
	var s := screen_of(world)
	var middle := screen_of(me().global_position)
	# Too far to click: click the edge of the screen in that direction instead.
	var room := Rect2(Vector2(12, 12), size - Vector2(24, 24))
	if room.has_point(s):
		return s
	var step := (s - middle).normalized()
	var at := middle
	while room.has_point(at + step * 8):
		at += step * 8
	return at

func click(world: Vector2) -> void:
	var s := on_screen(world)
	point(s)
	button(true, s)
	button(false, s)

func until(done: Callable, seconds: float) -> bool:
	for i in int(seconds * ticks):
		if done.call():
			return true
		await tick()
	return done.call()

# Right-clicks towards a place until there. Says so when the way is blocked.
func walk(to: Vector2, near := 50.0, limit := 40.0) -> bool:
	var waited := 0.0
	while me().global_position.distance_to(to) > near:
		if outcome.visible and hero.IsDead or waited > limit:
			return false
		if marked(me().global_position, 30) != null:
			click(escape())
			await wait(0.1)
			waited += 0.1
			continue
		click(to)
		await wait(0.3)
		waited += 0.3
	return true

func use(pad: String) -> bool:
	var there := await walk(n.Pad(pad))
	check_quiet("walked to %s in zone %d" % [pad, n.CurrentZone], there, "stopped at %s, wanted %s" % [me().global_position, n.Pad(pad)])
	await press(KEY_F)
	return there

# Only failures are listed one by one, so that the number of checks does not depend on how a fight goes.
var trouble: Array[String] = []

func check_quiet(label: String, ok: bool, detail := "") -> void:
	if not ok:
		trouble.append("%s (%s)" % [label, detail])
		print("TROUBLE ", label, "  ", detail)

func solid(at: Vector2) -> bool:
	if at.x < 70 or at.y < 70 or at.x > 1850 or at.y > 1130:
		return true
	for body in n.get_node("Arena").get_children():
		if body is StaticBody2D:
			for part in body.get_children():
				if part is CollisionShape2D:
					if Rect2(body.position - part.shape.size / 2, part.shape.size).grow(28).has_point(at):
						return true
	return false

# Everyone still standing, nearest first.
func foes() -> Array:
	var alive := get_nodes_in_group("enemies").filter(func(e): return e.visible and not e.get_node("Vitals").IsDead)
	var at := me().global_position
	alive.sort_custom(func(a, b): return at.distance_to(a.global_position) < at.distance_to(b.global_position))
	return alive

# The enemy whose marked ground covers a place, if any. A ring is the other way round and is handled in fight().
func marked(at: Vector2, margin: float) -> Node2D:
	for e in foes():
		if e.WindupProgress > 0.0 and not e.Inverted and at.distance_to(e.SlamCenter) <= e.SlamRadius + margin:
			return e
	return null

# The nearest open ground outside every mark.
func escape() -> Vector2:
	var best := me().global_position
	var least := INF
	for e in foes():
		if e.WindupProgress <= 0.0 or e.Inverted:
			continue
		for i in 24:
			var at: Vector2 = e.SlamCenter + Vector2.RIGHT.rotated(TAU * i / 24) * (e.SlamRadius + 45)
			var far := me().global_position.distance_to(at)
			if far < least and not solid(at) and marked(at, 15) == null:
				least = far
				best = at
	return best

# The strongest ability that is ready and would reach, by the names the ability bar shows.
func choose_key(gap: float) -> Key:
	var bar: String = n.HudText.to_lower()
	for option in [["starfall", KEY_R, 420.0], ["faultline", KEY_R, 170.0], ["shatterfield", KEY_W, 380.0],
			["lance", KEY_Q, 420.0], ["cleave", KEY_Q, 100.0], ["lunge", KEY_E, 220.0]]:
		if bar.contains(option[0] + " ready") and gap < option[2]:
			casts[option[0]] = casts.get(option[0], 0) + 1
			return option[1]
	if bar.contains("guard ready") and me().get_node("Vitals").Health < me().get_node("Vitals").MaxHealthNow * 0.7 and gap < 200.0:
		casts["guard"] = casts.get("guard", 0) + 1
		return KEY_W
	return KEY_NONE

# A careful but human fight: leave marked ground, go to safe rings, use Q when ready, otherwise right-click to attack.
func fight(limit := 150.0) -> String:
	var began := Engine.get_physics_frames()
	var order := 0.0
	while float(Engine.get_physics_frames() - began) / ticks < limit:
		if outcome.visible:
			break
		var at := me().global_position
		if foes().is_empty():
			await wait(0.1)
			continue
		var foe: Vector2 = foes()[0].global_position
		var mark := marked(at, 12)
		if telegraph.visible and brute.Inverted:
			if at.distance_to(brute.SlamCenter) > brute.SlamRadius * 0.6:
				click(brute.SlamCenter)
			order = 0.0
			await wait(0.1)
			continue
		if mark != null:
			# A person needs a moment to notice.
			if mark.WindupProgress > 0.2:
				click(escape())
				if mark.WindupProgress > 0.75:
					point(on_screen(escape()))
					await press(KEY_SPACE)
			order = 0.0
			await wait(0.08)
			continue
		var gap := at.distance_to(foe)
		var key := choose_key(gap)
		if key != KEY_NONE and order > 0.2:
			point(on_screen(foe))
			await press(key)
			order = 0.0
			continue
		if order <= 0.0:
			click(foe)
			order = 0.6
		await wait(0.1)
		order -= 0.1
	var took := float(Engine.get_physics_frames() - began) / ticks
	var end := "timeout" if not outcome.visible else ("lost" if hero.IsDead and (not n.HasPartner or mate.get_node("Vitals").IsDead) else "won")
	print("OBSERVE fight zone %d: %s in %.1f s, health %.0f/%.0f, level %d  | %s" % [n.CurrentZone, end, took, me().get_node("Vitals").Health, me().get_node("Vitals").MaxHealthNow, n.Level, outcome.text.replace("\n", " / ")])
	return end

# The companion waiting in town, or the test key on versions that have nobody there.
func recruit() -> void:
	for pad in n.get_node("Pads").get_children():
		if pad.position == Vector2(1600, 1000):
			check_quiet("walked to the companion", await walk(pad.position))
			await press(KEY_F)
			await talk(["Travel with"])
			return
	await press(KEY_F2)

func shot(label: String) -> void:
	if shots.is_empty():
		return
	# Drawing is off while playing (see _run), and on for the few frames before a picture.
	RenderingServer.render_loop_enabled = true
	for i in 5:
		await process_frame
	root.get_texture().get_image().save_png("%s/%s-%s.png" % [shots, stage, label])
	RenderingServer.render_loop_enabled = false

func open_game() -> void:
	change_scene_to_file("res://scenes/Boot.tscn")
	for i in 10:
		await process_frame
	n = current_scene
	p = n.get_node("Player")
	mate = n.get_node("Partner")
	brute = n.get_node("Brute")
	enemy = brute.get_node("Vitals")
	hero = p.get_node("Vitals")
	telegraph = n.get_node("Telegraph")
	outcome = n.get_node("Hud/Outcome")
	# The title: Continue where there is a save, or else New game and then Mira, or Cael for the game played alone.
	await shot("title")
	var saved: bool = n.TitleText.contains("Continue")
	check_quiet("the title offers to continue only after the first launch", saved == (stage not in ["first_launch", "alone"]), n.TitleText)
	await press(KEY_1)
	if not saved:
		await press(KEY_2 if stage == "alone" else KEY_1)
	check_quiet("the title is left", n.TitleText == "", n.TitleText)
	await wait(0.3)

func pick(text: String) -> bool:
	# Reads the numbered replies on screen and presses the matching number.
	for line in n.DialogueText.split("\n"):
		if line.contains(text) and line.substr(0, 1).is_valid_int():
			await press((KEY_0 + int(line.substr(0, 1))) as Key)
			return true
	check_quiet("reply on offer: " + text, false, n.DialogueText)
	return false

# Answers until the conversation closes: the first wanted reply on offer, or else the first reply.
func talk(wanted: Array) -> void:
	for turn in 20:
		if not paused:
			return
		var choice := ""
		var first := ""
		for line in n.DialogueText.split("\n"):
			if not (line.substr(0, 1).is_valid_int() and line.substr(1, 1) == "."):
				continue
			if first.is_empty():
				first = line.substr(0, 1)
			for text in wanted:
				if choice.is_empty() and line.contains(text):
					choice = line.substr(0, 1)
		if choice.is_empty():
			choice = first
		if choice.is_empty():
			break
		await press((KEY_0 + int(choice)) as Key)
		await wait(0.2)
	check_quiet("the conversation comes to an end", false, n.DialogueText)

func has_any(text: String, options: Array) -> bool:
	return options.any(func(option): return text.contains(option))

func summary() -> void:
	print("STATE zone=%d level=%d xp=%d items=%d shards=%d pouch=%d trail=%d partner=%s notice=%s" % [n.CurrentZone, n.Level, n.Xp, n.ItemCount, n.Shards, n.PouchCount, n.TrailProgress, n.HasPartner, n.Notice])

func _init() -> void:
	var args := OS.get_cmdline_user_args()
	stage = args[1]
	if args.size() > 2:
		shots = args[2]
	super()

# --- Stages ---------------------------------------------------------------------------------------------------------

func first_launch() -> void:
	if paused:
		await shot("opening")
		await talk(["Mira", "Lancer"])
		await wait(0.3)
	if paused:
		await talk([])
	check("a first launch starts in the trial arena at level 1", n.CurrentZone == STORY and n.Level == 1 and n.ItemCount == 0)
	await shot("start")
	var won := 0
	for i in 6:
		if await fight() == "won":
			won += 1
		if won == 1 and i == 0:
			await shot("victory")
		await wait(2.0)
		if paused:
			await shot("meeting")
			await talk(["I will look"])
		if won >= 3:
			break
		await press(KEY_ENTER)
	check("the first enemy can be beaten", won >= 3, "%d wins" % won)
	check("wins pay items and levels", n.ItemCount == won and n.Level >= 2, "level %d, items %d" % [n.Level, n.ItemCount])
	await press(KEY_I)
	check("I opens the gear screen", paused and n.GearText.begins_with("Gear"))
	await press(KEY_E)
	await press(KEY_1)
	await shot("gear")
	check("an item goes on and a point is spent", n.GearText.contains("Worn by") and n.GearText.contains("Points to spend: %d" % (n.Level - 2)), n.GearText)
	await press(KEY_ESCAPE)
	await press(KEY_ENTER)
	check("the new fight uses the new build", hero.MaxHealthNow > 100.0, "max health %.0f" % hero.MaxHealthNow)
	await use("town")
	check("the gateway leads to town", n.CurrentZone == TOWN)
	await shot("town")

func story() -> void:
	check("the next launch resumes in town with everything", n.CurrentZone == TOWN and n.ItemCount >= 3 and n.Level >= 2 and hero.MaxHealthNow > 100.0, "items %d, level %d, health %.0f" % [n.ItemCount, n.Level, hero.MaxHealthNow])
	await use("record")
	check("the record gives nothing without a lead", not n.DialogueText.contains("Search"), n.DialogueText)
	await press(KEY_ESCAPE)
	await use("witness")
	await shot("witness")
	await talk(["Recite", "Tell her"])
	await use("record")
	await talk(["Search"])
	await press(KEY_J)
	check("the journal holds belief, testimony and proof", n.DialogueText.contains("backed by proof"), n.DialogueText)
	await shot("journal")
	await press(KEY_J)
	await recruit()
	check("a partner joins", n.HasPartner and mate.visible)
	await wait(1.0)
	await press(KEY_T)
	await talk(["Show them"])
	await press(KEY_T)
	await talk(["Ask what they"])
	await press(KEY_T)
	await talk(["Ask them to stand", "I mean it"])
	await press(KEY_TAB)
	check("Tab hands over control", n.ControllingPartner)
	await use("board")
	await shot("board")
	await pick("Join ")
	await pick("Take ")
	await pick("Fight for ")
	check("the board takes membership, contract and pledge", n.DialogueText.contains("member, rank 1") and n.DialogueText.contains("Open contract") and n.DialogueText.contains("pledged"), n.DialogueText)
	await press(KEY_ESCAPE)
	summary()

func chapter_two() -> void:
	await use("witness")
	await talk(["The page"])
	check("Tamsin sends the player after the visitor", n.Objective.contains("Follow the visitor"), n.Objective)
	await use("wilderness")
	await shot("satchel")
	await use("satchel")
	check("the satchel is at the gate", n.DialogueText.contains("grey satchel"), n.DialogueText)
	await talk(["Open"])
	await use("gate")
	check("the crystal leads back to town", n.CurrentZone == TOWN and n.Objective.contains("Somebody has seen"), n.Objective)
	await use("envoy")
	await shot("envoy")
	await talk(["Offer a copy"])
	await press(KEY_J)
	check("the journal holds the founder's promise", n.DialogueText.contains("someone called Sylara"), n.DialogueText)
	await press(KEY_J)
	check("and the road goes on to the five factions", n.Objective.contains("travel gate") and not n.HasPad("envoy"), n.Objective)
	await press(KEY_T)
	await talk(["Tell them about Ilse"])
	summary()

func wilderness() -> void:
	check("the partner is still there after a relaunch", n.CurrentZone == TOWN and n.HasPartner)
	await use("wilderness")
	check("the gateway leads to the wilderness", n.CurrentZone == WILD)
	await shot("arrive")
	var wins := 0
	var deaths := 0
	while wins < 4 and deaths < 4:
		if await fight() == "won":
			wins += 1
			if wins == 1:
				await shot("won")
			await press(KEY_ENTER)
			await use("outpost")
			# The next camp may have noticed the party, and then the outpost rightly refuses until it is beaten.
			if not n.Notice.contains("after you"):
				check_quiet("the outpost banks", n.PouchCount == 0, n.Notice)
		else:
			deaths += 1
			await press(KEY_ENTER)
			if n.CurrentZone == TOWN:
				await use("wilderness")
	await use("outpost")
	check("everything found gets banked", n.PouchCount == 0, n.Notice)
	check("three camps and the lair can be cleared", wins == 4, "%d wins, %d defeats" % [wins, deaths])
	check("nothing is left to fight and no result stays on screen", not brute.visible and not outcome.visible, outcome.text)
	check("the contract and skirmish paid", n.Shards >= 30, "shards %d" % n.Shards)
	summary()

func guild() -> void:
	check("a launch after banking resumes at the outpost", n.CurrentZone == WILD, "zone %d" % n.CurrentZone)
	await use("gate")
	check("the gate leads home", n.CurrentZone == TOWN)
	await use("guild")
	await pick("Hire a smith")
	check("the smith moves in", n.DialogueText.contains("Smith: hired"), n.DialogueText)
	await shot("guild")
	await press(KEY_ESCAPE)
	await press(KEY_I)
	await press(KEY_V)
	check("the smith reforges", n.GearText.contains("The smith reforged") and has_any(n.GearText, [", reforged", "reforged  room"]), n.GearText)
	await press(KEY_I)
	# Earn enough for the storeroom and the moth.
	var trips := 0
	while n.Shards < 30 and trips < 8:
		trips += 1
		await use("wilderness")
		if await fight() == "won":
			await press(KEY_ENTER)
			await use("outpost")
			await use("gate")
		else:
			await press(KEY_ENTER)
			if n.CurrentZone == WILD:
				await use("gate")
	await use("guild")
	await pick("Build a storeroom")
	await pick("Adopt")
	check("storeroom and moth can be earned", n.DialogueText.contains("Storeroom: built") and n.DialogueText.contains("moth settles"), "%s after %d trips" % [n.DialogueText, trips])
	await press(KEY_ESCAPE)
	summary()

func trail() -> void:
	await use("stone0")
	await use("story")
	await use("stone1")
	check("two stones are warm", n.TrailProgress == 2, n.Notice)
	await shot("stone")
	await use("town")
	await use("wilderness")
	var before: int = n.ItemCount
	await use("stone2")
	check("the trail gives the bell", n.TrailProgress == 3 and n.ItemCount == before + 1, n.Notice)
	await use("gate")
	summary()

func warden() -> void:
	var tries := 0
	var end := ""
	await use("door")
	check("the door leads to the Warden", n.CurrentZone == BOSS and brute.IsBoss)
	await wait(1.0)
	await shot("arrive")
	while end != "won" and tries < 5:
		tries += 1
		end = await fight()
		if end != "won":
			await press(KEY_ENTER)
	check("the Warden can be beaten", end == "won", "%d tries" % tries)
	await shot("won")
	await press(KEY_ENTER)
	check("Enter returns to town", n.CurrentZone == TOWN)
	await wait(0.3)
	check("the story so far ends once the Warden is beaten", n.TitleText.contains("Keep playing"), n.TitleText)
	await shot("ending")
	await press(KEY_1)
	summary()

func after() -> void:
	await press(KEY_I)
	var seen := ""
	for i in n.ItemCount:
		seen += n.GearText
		await press(KEY_DOWN)
	check("the key and the bell survive a relaunch", seen.contains("Warden's Key") and seen.contains("Hollow Bell"))
	await press(KEY_I)
	await press(KEY_T)
	await pick("Ask them to leave")
	await pick("Go well")
	check("a partner can be sent away", not n.HasPartner, n.Notice)
	await use("former")
	check("the former partner can be found in town", n.DialogueText.contains("Travel together again"), n.DialogueText)
	await press(KEY_ESCAPE)
	# A deliberate defeat with unbanked loot.
	await use("wilderness")
	var got := await fight()
	var held: int = n.PouchCount
	var owned: int = n.ItemCount
	await press(KEY_ENTER)
	# Stand by the next enemy and do nothing.
	await walk(brute.global_position, 150.0)
	click(me().global_position)
	await until(func(): return outcome.visible, 60.0)
	check("defeat takes only the unbanked loot", got == "won" and held > 0 and n.PouchCount == 0 and n.ItemCount == owned and outcome.text.contains("Defeated"), "%s, held %d, %s" % [got, held, outcome.text])
	await shot("defeat")
	await press(KEY_ENTER)
	check("and play goes on from the checkpoint", n.CurrentZone == TOWN and not hero.IsDead)
	summary()

func dress() -> void:
	await press(KEY_I)
	for i in n.ItemCount:
		if not n.GearText.contains("Worn by"):
			await press(KEY_E)
		await press(KEY_DOWN)
	for k in [KEY_1, KEY_1, KEY_1, KEY_2, KEY_2, KEY_2]:
		await press(k)
	await press(KEY_I)

# The whole road from a new game to the ending as Cael, alone and without any test key.
func alone() -> void:
	await talk([])
	check("Cael can be chosen", n.CurrentZone == STORY and hero.MaxHealthNow == 130.0)
	var won := 0
	for i in 6:
		if await fight() == "won":
			won += 1
		await wait(2.0)
		if paused:
			await talk(["I will look"])
		if won >= 3:
			break
		await press(KEY_ENTER)
	await use("town")
	await dress()
	await use("wilderness")
	var wins := 0
	var deaths := 0
	while wins < 4 and deaths < 6:
		if await fight() == "won":
			wins += 1
			await press(KEY_ENTER)
			await use("outpost")
		else:
			deaths += 1
			await press(KEY_ENTER)
			if n.CurrentZone == TOWN:
				await use("wilderness")
	check("every camp can be cleared alone", wins == 4 and not n.HasPartner, "%d wins, %d defeats" % [wins, deaths])
	await use("outpost")
	await use("gate")
	await dress()
	await use("door")
	var end := ""
	for i in 5:
		end = await fight(240.0)
		if end == "won":
			break
		await press(KEY_ENTER)
	check("the Warden can be beaten alone", end == "won")
	await press(KEY_ENTER)
	await wait(0.5)
	check("and the ending is reached", n.CurrentZone == TOWN and n.TitleOpen and n.TitleText.contains("Locked From This Side"), n.TitleText)
	await shot("end")
	summary()

func _run() -> void:
	# Nothing here depends on drawn frames, so drawing is off except for screenshots. This needs --fixed-fps, and
	# must go if the game ever uses GPU particles in its rules.
	RenderingServer.render_loop_enabled = false
	await open_game()
	await call(stage)
	check("nothing got in the way", trouble.is_empty(), "; ".join(trouble))
	print("OBSERVE casts ", casts)
	# Leave the way a player does, by closing the window.
	n.notification(Node.NOTIFICATION_WM_CLOSE_REQUEST)
	finish()
