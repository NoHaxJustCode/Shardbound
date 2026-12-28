# Engine smoke test for right-click movement (S01-01). Run it through tools/run_engine_smoke.py.
# User args after "--": the physics tick rate. Every failed check makes the process exit 1.
extends SceneTree

const BODY_RADIUS := 20.0

var ticks := 60
var fails := 0
var checks := 0
var p: CharacterBody2D
var agent: NavigationAgent2D
var n: Node
var walls: Array[Rect2] = []
var deepest := 0.0

func check(label: String, ok: bool, detail := "") -> void:
	checks += 1
	if not ok:
		fails += 1
	print("CHECK ", "PASS " if ok else "FAIL ", label, "  ", detail)

func tick() -> void:
	await physics_frame
	# Track how far the body ever overlaps a wall.
	for w in walls:
		var nearest := p.position.clamp(w.position, w.end)
		deepest = max(deepest, BODY_RADIUS - p.position.distance_to(nearest))

func wait(seconds: float) -> void:
	for i in int(round(seconds * ticks)):
		await tick()

func send(e: InputEvent) -> void:
	Input.parse_input_event(e)
	Input.flush_buffered_events()

func key_s(down: bool) -> void:
	var e := InputEventKey.new()
	e.physical_keycode = KEY_S
	e.pressed = down
	send(e)

func button(down: bool, screen: Vector2) -> void:
	var e := InputEventMouseButton.new()
	e.button_index = MOUSE_BUTTON_RIGHT
	e.pressed = down
	e.position = screen
	send(e)

func screen_of(world: Vector2) -> Vector2:
	return root.get_canvas_transform() * world

# Press and release with no frame in between.
func tap(world: Vector2) -> void:
	var s := screen_of(world)
	root.warp_mouse(s)
	button(true, s)
	button(false, s)

func hold(screen: Vector2) -> void:
	root.warp_mouse(screen)
	button(true, screen)

func reset(at: Vector2) -> void:
	button(false, Vector2.ZERO)
	key_s(true)
	key_s(false)
	p.position = at
	await wait(0.2)

func drift(seconds: float) -> float:
	var a := p.position
	await wait(seconds)
	return p.position.distance_to(a)

# Waits until the character has been still for a quarter of a second.
func settle() -> void:
	var last := p.position
	var still := 0
	for i in ticks * 8:
		await tick()
		still = still + 1 if p.position.distance_to(last) < 0.01 else 0
		last = p.position
		if still >= ticks / 4:
			return
	check("came to rest within 8 s", false, "at %s" % p.position)

func go(label: String, from: Vector2, to: Vector2) -> void:
	await reset(from)
	tap(to)
	await settle()
	check(label, p.position.distance_to(to) < 3.0, "ended %s, wanted %s" % [p.position, to])

func _init() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		ticks = int(args[0])
	Engine.physics_ticks_per_second = ticks
	_run()

func _run() -> void:
	n = load("res://scenes/Boot.tscn").instantiate()
	root.add_child.call_deferred(n)
	for i in 10:
		await process_frame
	p = n.get_node("Player")
	agent = p.get_node("Agent")
	var marker: Node2D = n.get_node("MoveMarker")
	for body in n.get_node("Arena").get_children():
		var size: Vector2 = body.get_node("Shape").shape.size
		walls.append(Rect2(body.position - size / 2, size))
	await wait(0.2)

	await go("quick tap arrives", Vector2(960, 600), Vector2(1160, 600))
	await go("routes around pillar", Vector2(500, 480), Vector2(780, 480))
	await go("routes around ledge", Vector2(1100, 420), Vector2(1100, 230))
	check("arrived character does not drift", await drift(0.5) < 0.1)

	var before := 0.0
	await reset(Vector2(960, 900))
	tap(Vector2(1500, 900))
	await wait(1.0)
	before = p.position.x - 960
	check("speed is about 260 px/s", abs(before - 260) < 12, "moved %.1f in 1 s" % before)
	# No reset here: the new click must arrive while the first order is still being carried out.
	var travel := await drift(0.1)
	check("still travelling before retarget", travel > 20 and p.position.x < 1480, "moved %.1f in 0.1 s, at %s" % [travel, p.position])
	tap(Vector2(700, 900))
	await settle()
	check("retarget while moving lands on the clicked point", p.position.distance_to(Vector2(700, 900)) < 3.0, "ended %s" % p.position)

	await reset(Vector2(500, 480))
	tap(Vector2(640, 480))
	await settle()
	check("click inside pillar rests outside it", not Rect2(580, 420, 120, 120).has_point(p.position), "ended %s" % p.position)
	await reset(Vector2(400, 600))
	tap(Vector2(-60, 600))
	await settle()
	check("click outside map stops at wall", p.position.x >= 59.0 and p.position.x < 80.0, "ended %s" % p.position)

	# Stop while the button is held.
	await reset(Vector2(400, 900))
	var s := screen_of(p.position) + Vector2(200, 0)
	hold(s)
	await wait(0.5)
	check("held button moves", await drift(1.0) > 240)
	key_s(true)
	await wait(0.05)
	check("S stops while button held", await drift(0.5) < 0.1 and not marker.visible)
	key_s(false)
	check("no drift after S released, button still held", await drift(0.5) < 0.1)
	button(false, s)
	await wait(0.1)
	check("releasing the button after S does not move", await drift(0.3) < 0.1)
	hold(s)
	await wait(0.1)
	check("fresh press resumes", await drift(0.5) > 100)
	button(false, s)
	await settle()

	# Held updates are bounded and follow the cursor.
	await reset(Vector2(400, 900))
	s = screen_of(p.position) + Vector2(200, 0)
	hold(s)
	var changes := 0
	var last_target := agent.target_position
	for i in ticks:
		await tick()
		if agent.target_position != last_target:
			changes += 1
			last_target = agent.target_position
	check("held updates are rate limited", changes >= 8 and changes <= 11, "%d target changes in 1 s" % changes)
	root.warp_mouse(Vector2(640, 160))
	await wait(0.2)
	var a := p.position
	await wait(0.5)
	check("held cursor steers", p.position.y < a.y - 100 and abs(p.position.x - a.x) < 20, "delta %s" % (p.position - a))
	button(false, Vector2(640, 160))
	await settle()

	# Hold toward the far side of a pillar: must get round it without going backwards.
	await reset(Vector2(480, 500))
	s = screen_of(p.position) + Vector2(320, 0)
	hold(s)
	var worst_back := 0.0
	var last_x := p.position.x
	for i in ticks * 2:
		await tick()
		worst_back = max(worst_back, last_x - p.position.x)
		last_x = p.position.x
	check("held steering gets round pillar", p.position.x > 760, "ended %s" % p.position)
	check("no back-and-forth while rounding", worst_back < 1.0, "largest backward step %.2f" % worst_back)
	button(false, s)
	await settle()

	# Aim.
	await reset(Vector2(960, 900))
	for m in [Vector2(1100, 360), Vector2(640, 100), Vector2(100, 360), Vector2(640, 700)]:
		root.warp_mouse(m)
		await wait(0.1)
		var want := (p.get_global_mouse_position() - p.global_position).angle()
		check("aim toward screen %s" % m, abs(angle_difference(p.get_node("Aim").rotation, want)) < 0.02)
	var kept: float = p.get_node("Aim").rotation
	root.warp_mouse(screen_of(p.global_position))
	await wait(0.1)
	check("cursor on character keeps last aim", is_equal_approx(p.get_node("Aim").rotation, kept))

	# Test-only sealed room: its floor is walkable but cannot be reached from outside.
	var arena: NavigationRegion2D = n.get_node("Arena")
	for r in [Rect2(1500, 300, 240, 30), Rect2(1500, 510, 240, 30), Rect2(1500, 330, 30, 180), Rect2(1710, 330, 30, 180)]:
		var body := StaticBody2D.new()
		body.position = r.get_center()
		var shape := CollisionShape2D.new()
		shape.shape = RectangleShape2D.new()
		shape.shape.size = r.size
		body.add_child(shape)
		arena.add_child(body)
		walls.append(r)
	arena.bake_navigation_polygon(false)
	await wait(0.3)
	var inside := Vector2(1620, 420)
	var on_island := NavigationServer2D.map_get_closest_point(p.get_world_2d().navigation_map, inside)
	check("fixture really has a walkable sealed room", on_island.distance_to(inside) < 1.0, "closest %s" % on_island)
	await reset(Vector2(1300, 420))
	tap(inside)
	await wait(0.2)
	var shown := marker.global_position
	check("unreachable marker is visible while travelling", marker.visible)
	check("unreachable marker is outside the room", not Rect2(1500, 300, 240, 240).has_point(shown), "marker %s" % shown)
	await settle()
	# The agent finishes within path_desired_distance (6 px) of the last path point.
	check("unreachable order ends on the marker", p.position.distance_to(shown) < 7.0, "ended %s, marker %s" % [p.position, shown])
	check("unreachable click rests outside the room", not Rect2(1500, 300, 240, 240).has_point(p.position), "ended %s" % p.position)
	check("unreachable click gets closer first", p.position.x > 1400, "ended %s" % p.position)
	check("unreachable click does not jitter", await drift(0.5) < 0.1 and not marker.visible)

	# Hold the button with the cursor kept over the sealed room while the camera moves.
	await reset(Vector2(1300, 420))
	hold(screen_of(inside))
	# Long enough to walk to the far side of the room and stop (under 3 s at 260 px/s).
	for i in ticks * 5:
		root.warp_mouse(screen_of(inside))
		await tick()
	check("held unreachable order gets closer", p.position.x > 1400, "ended %s" % p.position)
	check("held unreachable order rests outside the room", not Rect2(1500, 300, 240, 240).has_point(p.position), "ended %s" % p.position)
	var roam := 0.0
	var rest := p.position
	var shown_frames := 0
	for i in ticks:
		root.warp_mouse(screen_of(inside))
		await tick()
		roam = max(roam, p.position.distance_to(rest))
		if marker.visible:
			shown_frames += 1
	check("held unreachable order does not jitter", roam < 0.1 and shown_frames == 0, "roam %.2f, marker visible on %d ticks" % [roam, shown_frames])
	button(false, screen_of(inside))

	check("never penetrated a wall", deepest < 0.5, "deepest overlap %.2f px" % deepest)
	print("RESULT checks=", checks, " fails=", fails)
	quit(1 if fails else 0)
