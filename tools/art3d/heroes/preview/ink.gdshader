shader_type spatial;
render_mode unshaded, cull_front;
uniform float width = 0.0065; uniform vec3 ink : source_color = vec3(0.17, 0.11, 0.13);
varying vec3 vc;
void vertex() { VERTEX += normalize(NORMAL) * width; vc = pow(COLOR.rgb, vec3(0.4545)); }
void fragment() { ALBEDO = mix(ink, vc * 0.26, 0.55); }
