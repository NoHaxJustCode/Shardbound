# Shared helpers for the engine smoke scripts.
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

func load_arena() -> void:
	n = load("res://scenes/Boot.tscn").instantiate()
	root.add_child.call_deferred(n)
	for i in 10:
		await process_frame
	p = n.get_node("Player")
	agent = p.get_node("Agent")
	for body in n.get_node("Arena").get_children():
		var size: Vector2 = body.get_node("Shape").shape.size
		walls.append(Rect2(body.position - size / 2, size))
	# The movement and attack suites need a passive enemy.
	n.get_node("Brute").set("Aggressive", false)
	await wait(0.2)

func finish() -> void:
	print("RESULT checks=", checks, " fails=", fails)
	# Sound stops on its own thread, in real time. Quitting while it plays is reported as a leak.
	if is_instance_valid(n):
		n.queue_free()
	for i in 3:
		await process_frame
		OS.delay_msec(60)
	quit(1 if fails else 0)

func _init() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		ticks = int(args[0])
	Engine.physics_ticks_per_second = ticks
	# Without a graphics card, drawing takes nearly all of the time. The game itself runs the same either way.
	if args.has("nodraw"):
		RenderingServer.render_loop_enabled = false
	_run()

func _run() -> void:
	pass
