extends SceneTree
# args: glb out size ortho elev yaw lookz [transparent]
func _init():
	var a := OS.get_cmdline_user_args()
	var doc := GLTFDocument.new(); var st := GLTFState.new(); print(doc.append_from_file(a[0], st))
	var n := doc.generate_scene(st)
	var vp := SubViewport.new(); var s := int(a[2]); vp.size = Vector2i(s, s); vp.msaa_3d = Viewport.MSAA_8X; vp.own_world_3d = true; vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS; vp.transparent_bg = a.size() > 7
	root.add_child(vp); vp.add_child(n)
	var kinds := {"cloth":0,"skin":1,"metal":2,"hair":3,"glow":4,"face":5,"blade":6}
	for m in n.find_children("*", "MeshInstance3D", true, false):
		for i in m.mesh.get_surface_count():
			var o = m.mesh.surface_get_material(i); var k: String = o.resource_name
			var t := ShaderMaterial.new(); t.shader = load("res://toon.gdshader"); t.set_shader_parameter("kind", float(kinds[k]))
			if k == "face": t.set_shader_parameter("face", o.albedo_texture)
			if k in ["skin", "face"]: t.set_shader_parameter("shade", Color(0.97, 0.85, 0.86)); t.set_shader_parameter("deep", Color(0.8, 0.62, 0.70))
			if k == "hair": t.set_shader_parameter("shade", Color(0.72, 0.86, 0.94))
			if k == "metal": t.set_shader_parameter("shade", Color(0.86, 0.80, 0.90))
			var q := ShaderMaterial.new(); q.shader = load("res://ink.gdshader"); q.set_shader_parameter("width", float(a[3]) * 0.0017); t.next_pass = q
			m.set_surface_override_material(i, t)
	var p = n.find_child("AnimationPlayer", true, false)
	if p: p.play(p.get_animation_list()[0]); p.advance(0.0)
	var c := Camera3D.new(); c.projection = Camera3D.PROJECTION_ORTHOGONAL; c.size = float(a[3]); vp.add_child(c)
	var e := deg_to_rad(float(a[4])); var y := deg_to_rad(float(a[5])); var look := Vector3(0, float(a[6]), 0)
	c.look_at_from_position(look + Vector3(sin(y) * cos(e), sin(e), cos(y) * cos(e)) * 8.0, look); c.current = true
	for i in 4: await process_frame
	vp.get_texture().get_image().save_png(a[1]); quit()
