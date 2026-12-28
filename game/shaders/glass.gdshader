shader_type canvas_item;
// One pane of glass: the game behind it blurred, bent at the rim, tinted, and never brighter than text can stand.
render_mode unshaded;

uniform sampler2D screen : hint_screen_texture, repeat_disable, filter_linear_mipmap;
// All in pixels of the interface, which the engine scales to the window.
uniform vec2 size = vec2(100.0);
uniform float margin = 20.0;
uniform float radius = 18.0;
uniform vec4 tint : source_color = vec4(0.09, 0.12, 0.22, 0.4);
uniform float blur = 5.0;
// The brightest the glass may get. White text on 0.38 keeps a contrast of about 6 to 1.
uniform float ceiling = 0.38;

const float RIM = 18.0;
const vec2 FROM_ABOVE = vec2(-0.55, -0.835);

float edge(vec2 p) {
	vec2 half_size = size * 0.5;
	float r = min(radius, min(half_size.x, half_size.y));
	vec2 q = abs(p) - half_size + r;
	return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}

vec3 seen(vec2 uv, vec2 texel, float spread, float pixels) {
	// Two rings over an already softened copy: smooth without many samples.
	float lod = log2(max(1.0, spread * pixels * 0.8));
	vec3 sum = textureLod(screen, uv, lod).rgb * 2.0;
	for (int i = 0; i < 6; i++) {
		float a = float(i) * 1.0472;
		vec2 ring = vec2(cos(a), sin(a));
		sum += textureLod(screen, uv + ring * texel * spread, lod).rgb;
		sum += textureLod(screen, uv + ring.yx * texel * spread * 1.9, lod).rgb * 0.6;
	}
	return sum / 11.6;
}

void fragment() {
	vec2 whole = size + 2.0 * margin;
	vec2 p = (UV - 0.5) * whole;
	float d = edge(p);
	// The size of one interface pixel on the screen copy, whatever the window's size.
	vec2 texel = vec2(length(dFdx(p)), length(dFdy(p)));
	float pixels = 1.0 / max(texel.x, 0.0001);
	texel = SCREEN_PIXEL_SIZE / max(texel, vec2(0.0001));

	if (d > 0.75) {
		float shadow = 1.0 - smoothstep(0.0, margin, edge(p - vec2(0.0, 5.0)));
		COLOR = vec4(0.0, 0.01, 0.04, shadow * shadow * 0.34);
	} else {
		vec2 normal = normalize(vec2(edge(p + vec2(0.5, 0.0)) - edge(p - vec2(0.5, 0.0)),
			edge(p + vec2(0.0, 0.5)) - edge(p - vec2(0.0, 0.5))) + vec2(0.00001));
		float rim = clamp(1.0 + d / RIM, 0.0, 1.0);
		// A thick curved rim shows what lies further in, squeezed together, and less blurred.
		float bend = rim * rim * rim * 40.0;
		vec2 at = SCREEN_UV - normal * bend * texel;
		vec3 glass = seen(at, texel, mix(blur, blur * 0.35, rim * rim), pixels);

		float grey = dot(glass, vec3(0.299, 0.587, 0.114));
		glass = mix(vec3(grey), glass, 1.7);
		glass = mix(glass, tint.rgb, tint.a);
		grey = max(dot(glass, vec3(0.299, 0.587, 0.114)), 0.001);
		// Dark and middling scenes come through as they are; only what is too bright for white text is held down.
		float knee = ceiling * 0.66;
		float room = ceiling - knee;
		if (grey > knee)
			glass *= (knee + room * (1.0 - exp((knee - grey) / room))) / grey;

		// Light from above left catches the near edge, and a little comes out at the far one.
		float facing = dot(normal, FROM_ABOVE);
		float line = smoothstep(-2.2, -0.9, d) * (1.0 - smoothstep(-0.5, 0.6, d));
		float shine = 0.12 + 0.8 * pow(max(facing, 0.0), 1.6) + 0.42 * pow(max(-facing, 0.0), 2.5);
		glass += line * shine;
		glass += rim * rim * rim * (0.05 + 0.13 * max(facing, 0.0));
		COLOR = vec4(max(glass, vec3(0.0)), 1.0 - smoothstep(-0.6, 0.6, d));
	}
}
