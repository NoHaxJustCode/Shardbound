shader_type spatial;
render_mode unshaded, cull_disabled;
uniform vec3 sun = vec3(-0.42, 0.80, 0.42);
uniform vec3 shade : source_color = vec3(0.84, 0.81, 0.92);
uniform vec3 deep : source_color = vec3(0.50, 0.44, 0.68);
uniform sampler2D face : source_color, filter_linear_mipmap;
uniform float kind = 0.0; // 0 cloth, 1 skin, 2 metal, 3 hair, 4 glow, 5 face, 6 blade
varying vec3 wn; varying vec3 wp;
void vertex() { wn = (MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz; wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec3 n = normalize(wn) ; vec3 l = normalize(sun);
	vec3 c = kind == 5.0 ? pow(texture(face, vec2(UV.x, UV.y)).rgb, vec3(0.80)) : pow(COLOR.rgb, vec3(0.4545));
	float ao = COLOR.a; float d = dot(n, l);
	float w = fwidth(d) * 0.8 + 0.015;
	float lit = smoothstep(-w, w, d - 0.10 - (1.0 - ao) * 0.30 + (kind == 5.0 ? 0.30 : kind == 1.0 ? 0.10 : 0.0));
	float dark = smoothstep(0.0, 0.10, 0.42 - ao - 0.12 * d);
	vec3 sh = c * shade; sh = mix(vec3(dot(sh, vec3(0.3, 0.5, 0.2))), sh, 1.18);
	vec3 col = mix(sh, c, lit); col = mix(col, sh * deep * 1.35, dark * (1.0 - lit) * 0.8);
	col *= mix(vec3(0.90, 0.90, 0.99), vec3(1.05, 1.03, 0.98), smoothstep(0.1, 1.6, wp.y)); // painted fall-off to the ground
	float brush = sin(wp.x * 23.0 + 3.0 * sin(wp.y * 9.0)) * sin(wp.y * 17.0 + 2.0 * sin(wp.z * 13.0)); if (kind != 5.0) col *= 1.0 + 0.035 * brush;
	if (kind == 0.0 || kind == 3.0) col = mix(col, col * vec3(0.80, 0.84, 0.93), smoothstep(0.75, 0.15, d) * lit * 0.55);
	vec3 v = normalize(CAMERA_POSITION_WORLD - wp); if (PROJECTION_MATRIX[3][3] == 1.0) v = normalize((INV_VIEW_MATRIX * vec4(0.0, 0.0, 1.0, 0.0)).xyz);
	float rim = smoothstep(0.62, 0.70, (1.0 - abs(dot(n, v))) * (0.55 + 0.45 * d)) * lit;
	if (kind == 2.0 || kind == 6.0) { vec3 h = normalize(l + v); col = mix(col, vec3(1.0, 0.98, 0.92), smoothstep(0.93, 0.95, dot(n, h)) * 0.85); }
	if (kind == 3.0) { float b = UV.y + 0.05 * sin(UV.x * 25.0); float band = smoothstep(0.26, 0.28, b) * smoothstep(0.42, 0.40, b); col = mix(col, vec3(0.80, 1.0, 0.95), band * lit * 0.75); col *= mix(1.0, 0.84, smoothstep(0.55, 1.0, UV.y)); }
	if (kind != 5.0 && kind != 1.0) col += rim * 0.16 * vec3(1.0, 0.95, 0.8);
	if (kind == 4.0) col = c * mix(1.0, 1.5, lit);
	ALBEDO = col;
}
