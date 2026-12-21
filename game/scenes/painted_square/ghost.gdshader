shader_type canvas_item;
// The player drawn faintly over a house they stand behind (square_screen.gd, _add_ghost): the sprite with
// a one pixel light edge, or a brown jacket is lost on a tiled roof.
uniform vec4 edge : source_color = vec4(1.0, 0.95, 0.82, 1.0);
uniform float show = 0.0;  // how much of it shows, 0 to 1

void fragment() {
	vec4 here = texture(TEXTURE, UV);
	if (here.a < 0.5) {
		vec2 px = TEXTURE_PIXEL_SIZE;
		float near = max(max(texture(TEXTURE, UV + vec2(px.x, 0.0)).a, texture(TEXTURE, UV - vec2(px.x, 0.0)).a),
			max(texture(TEXTURE, UV + vec2(0.0, px.y)).a, texture(TEXTURE, UV - vec2(0.0, px.y)).a));
		here = vec4(edge.rgb, step(0.5, near) * edge.a);
	}
	COLOR = vec4(here.rgb, here.a * show);
}
