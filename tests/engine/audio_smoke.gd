# Engine smoke test for sound and music (S07-06). It checks what is asked to play, not how it sounds.
extends "res://../tests/engine/smoke_base.gd"

const CALM := 3.2
const CUES := ["lance_hit", "sword_hit", "hero_hurt", "lance_cast", "cleave_cast", "mark_cast", "big_mark", "rush", "guard", "block",
	"blast", "big_blast", "dodge", "circle_warning", "ring_warning", "small_warning", "slam", "small_slam", "small_down", "resonance", "enemy_down", "boss_phase", "swap", "gate", "victory", "defeat", "level_up"]

var audio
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
	await wait(0.15)

func use(pad: String) -> void:
	p.position = n.Pad(pad)
	await wait(0.1)
	await press(KEY_F)

func until(done: Callable, seconds: float) -> bool:
	for i in int(seconds * ticks):
		if done.call():
			return true
		await tick()
	return done.call()

func total() -> int:
	var sum := 0
	for cue in CUES:
		sum += audio.Played(cue)
	return sum

func _run() -> void:
	await load_arena()
	walls.clear()
	audio = n.get_node("Audio")
	brute = n.get_node("Brute")
	enemy = brute.get_node("Vitals")
	hero = p.get_node("Vitals")
	n.SetSeed(9)
	check("every sound and track is present", audio.LoadedCount == CUES.size() + 4, "%d loaded" % audio.LoadedCount)
	check("starting up makes no sound effect", total() == 0, "%d played" % total())
	check("quiet arena plays the calm track", audio.Track == "wilds" and audio.TrackPlaying("wilds"), audio.Track)

	# Player actions. A refused one stays silent.
	await reset(Vector2(700, 860))
	await press(KEY_Q)
	check("a cast sounds once", audio.Played("lance_cast") == 1)
	await press(KEY_Q)
	check("a refused cast is silent", audio.Played("lance_cast") == 1)
	await press(KEY_SPACE)
	await press(KEY_SPACE)
	check("a dodge sounds once", audio.Played("dodge") == 1)

	# The other abilities. The burst covers its own hits; a rush hits with the weapon.
	await reset(Vector2(700, 860))
	hero.ResetActor()
	enemy.ResetActor()
	brute.position = Vector2(860, 860)
	root.warp_mouse(screen_of(brute.position))
	await wait(0.1)
	await press(KEY_W)
	await wait(0.5)
	check("a marked circle sounds, then its burst", audio.Played("mark_cast") == 1 and audio.Played("blast") == 1 and audio.Played("lance_hit") == 0 and enemy.Health < enemy.MaxHealthNow)
	root.warp_mouse(screen_of(brute.position))
	await press(KEY_E)
	await wait(0.3)
	check("a rush sounds, its hit and the reaction too", audio.Played("rush") == 1 and audio.Played("lance_hit") == 1 and audio.Played("resonance") == 1)
	hero.ResetActor()
	root.warp_mouse(screen_of(brute.position))
	await wait(0.1)
	await press(KEY_R)
	await wait(1.0)
	check("an ultimate has its own burst", audio.Played("big_mark") == 1 and audio.Played("big_blast") == 1 and audio.Played("blast") == 1 and audio.Played("lance_hit") == 1)
	enemy.ResetActor()
	brute.position = Vector2(1500, 860)
	await reset(Vector2(700, 860))

	# Being hunted.
	enemy.Harm(10.0)
	await wait(0.1)
	check("a hit on the enemy sounds once", audio.Played("lance_hit") == 2 and audio.Played("hero_hurt") == 0)
	p.position = brute.position + Vector2(-80, 0)
	brute.set("Aggressive", true)
	await until(func(): return brute.Phase == 2, 6.0)
	await wait(0.4)
	check("the fight brings in the fight music", audio.Track == "combat" and audio.TrackDb("combat") > -1.0, "%s %.0f dB" % [audio.Track, audio.TrackDb("combat")])
	check("the circle is announced once", audio.Played("circle_warning") == 1 and audio.Played("ring_warning") == 0)
	p.position = brute.SlamCenter
	await until(func(): return brute.Phase == 3, 3.0)
	await wait(0.1)
	check("the blow lands and hurts", audio.Played("slam") == 1 and audio.Played("hero_hurt") == 1)
	brute.set("Aggressive", false)
	brute.ResetBrain()
	await wait(CALM + 1.0)
	check("calm returns after the fight, not at once", audio.Track == "wilds" and audio.TrackDb("combat") < -50.0, audio.Track)

	# Winning. Enough experience for a level is given to hear that too.
	n.GrantTestReward()
	enemy.Harm(10000.0)
	await wait(2.2)
	check("victory sounds once, then the level", audio.Played("victory") == 1 and audio.Played("enemy_down") == 1 and audio.Played("level_up") == 1 and audio.Played("defeat") == 0)
	var before := total()
	await press(KEY_ENTER)
	await wait(0.3)
	check("a restart is silent", total() == before, "%d more" % (total() - before))
	hero.Harm(10000.0)
	await wait(0.3)
	check("a defeat has its own phrase", audio.Played("defeat") == 1 and audio.Played("victory") == 1)
	await press(KEY_ENTER)

	# Swapping is heard, but a restart that hands control back is not.
	await press(KEY_F2)
	await press(KEY_TAB)
	check("a swap sounds once", n.ControllingPartner and audio.Played("swap") == 1)
	before = total()
	n.Restart()
	await wait(0.2)
	check("a restart while playing the partner is silent", not n.ControllingPartner and total() == before)
	await press(KEY_F2)

	# Pausing on the victory screen holds everything until play goes on.
	n.GrantTestReward()
	enemy.Harm(10000.0)
	await wait(0.3)
	await press(KEY_ESCAPE)
	await wait(2.5)
	var held: bool = audio.Played("level_up") == 1
	await press(KEY_ESCAPE)
	await wait(2.0)
	check("a pause holds the level sound back", held and audio.Played("level_up") == 2, "%d" % audio.Played("level_up"))
	await press(KEY_ENTER)

	# Places and the boss.
	await use("town")
	# The defeat phrase first holds the music down for a moment.
	await wait(4.5)
	check("town has its own music", audio.Track == "town" and audio.Played("gate") == 1 and audio.TrackDb("town") == 0.0, audio.Track)
	await use("door")
	check("so does the boss", audio.Track == "boss", audio.Track)
	brute.set("Aggressive", true)
	enemy.Harm(350.0)
	await wait(0.2)
	check("a new boss phase is announced", audio.Played("boss_phase") == 1)
	await until(func():
		hero.ResetActor()
		return brute.Phase == 2 and brute.Inverted, 15.0)
	await wait(0.1)
	check("the ring sounds different from the circle", audio.Played("ring_warning") == 1)

	# A pack has smaller sounds of its own, once each however many act together.
	brute.set("Aggressive", false)
	await use("leave")
	await press(KEY_F1)
	await use("wilderness")
	enemy.Harm(10000.0)
	await wait(0.3)
	await press(KEY_ENTER)
	var small := get_nodes_in_group("enemies").filter(func(e): return e != brute)
	brute.set("Aggressive", false)
	for e in small:
		e.set("Aggressive", true)
		e.position = p.position + Vector2(60, 0)
	hero.ResetActor()
	hero.Charge(100.0)
	await wait(0.1)
	await until(func(): return audio.Played("small_warning") > 0, 6.0)
	await press(KEY_W)
	var hurt: int = audio.Played("hero_hurt")
	await until(func(): return audio.Played("small_slam") > 0, 3.0)
	await wait(0.1)
	check("a pack warns and strikes with its own sounds", small.size() == 2 and audio.Played("small_warning") >= 1 and audio.Played("small_slam") >= 1)
	check("a shield is heard going up and holding", audio.Played("guard") == 1 and audio.Played("block") >= 1 and audio.Played("hero_hurt") == hurt)
	check("a pack alone brings the fight music", audio.Track == "combat", audio.Track)
	for e in small:
		e.position = p.position + Vector2(60, 0)
	hero.Charge(100.0)
	await wait(0.1)
	await press(KEY_Q)
	check("a cleave through two sounds as one sword hit", audio.Played("cleave_cast") == 1 and audio.Played("sword_hit") == 1)
	var falls: int = audio.Played("small_down")
	for e in small:
		e.get_node("Vitals").Harm(10000.0)
	await wait(0.2)
	check("two that fall together sound once", audio.Played("small_down") == falls + 1)

	# Volume, straight from the settings.
	n.SetVolumes(0.0, 1.0)
	await wait(0.1)
	var music := AudioServer.get_bus_index("Music")
	var sfx := AudioServer.get_bus_index("SFX")
	check("music and effects have separate volumes", AudioServer.is_bus_mute(music) and not AudioServer.is_bus_mute(sfx) and is_zero_approx(AudioServer.get_bus_volume_db(sfx)))
	finish()
