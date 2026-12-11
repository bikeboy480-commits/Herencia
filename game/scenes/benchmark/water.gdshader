shader_type canvas_item;
// Moves painted water in whole pixels, so it stays pixel art. The sprite's alpha is the mask.
// mode 0: a fall, scrolling `strip` downward inside the mask. mode 1: ripples, shifting rows.
uniform sampler2D strip : filter_nearest, repeat_enable;
uniform int mode = 0;
uniform vec2 strip_origin = vec2(311.0, 84.0);
uniform vec2 strip_size = vec2(67.0, 64.0);

void fragment() {
	vec4 base = texture(TEXTURE, UV);
	vec2 size = 1.0 / TEXTURE_PIXEL_SIZE;
	vec2 px = floor(UV * size);
	if (mode == 0) {
		// Neighbouring columns fall at slightly different speeds, which hides the loop.
		float lane = floor(px.x / 3.0);
		float speed = 46.0 + 14.0 * fract(sin(lane * 12.9898) * 43758.5453);
		float y = px.y - strip_origin.y - floor(TIME * speed) + lane * 17.0;
		vec2 at = vec2(px.x - strip_origin.x + 0.5, mod(y, strip_size.y) + 0.5) / strip_size;
		vec3 fall = texture(strip, at).rgb;
		COLOR = vec4(fall, base.a);
	} else {
		float shift = floor(sin(px.y * 0.55 + TIME * 2.2) * 1.6 + sin(px.y * 0.21 - TIME * 1.3) * 1.2 + 0.5);
		vec4 moved = texture(TEXTURE, (px + vec2(shift, 0.0) + 0.5) / size);
		COLOR = moved.a > 0.5 ? vec4(moved.rgb, base.a) : base;
	}
}
