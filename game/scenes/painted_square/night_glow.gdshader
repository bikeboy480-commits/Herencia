// The night layer of painted screens (D-073, tools/art/night_kit.py). One picture holds two things:
// opaque pixels are lit shapes (glass, lamps, shop fronts) and replace the painting; soft pixels are
// light falling on walls and ground and are added to it.
// The layer is drawn once on the painting and once on each piece people walk behind; each copy shows
// only the pixels of its own piece (`owner`), named by the red of the sprite's self_modulate.
shader_type canvas_item;
render_mode unshaded, blend_premul_alpha;

// 0 by day, 1 at night.
uniform float on = 0.0;
// Which piece is front-most at each pixel, as n / 255 (0 = the painting itself).
uniform sampler2D owner : filter_nearest, repeat_disable;

varying flat vec2 mine; // this sprite's piece number / 255, and how solid the piece is

void vertex() {
	mine = COLOR.ra;
}

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	float lit = step(0.99, c.a);
	float here = step(abs(texture(owner, UV).r - mine.x), 0.5 / 255.0);
	COLOR = vec4(c.rgb * c.a, lit) * on * here * mine.y;
}
