// Dusk and night grade plus lighting by shape (D-068 step 2): screens with a normal layer
// (walls face the street, ground and roofs face up) take each lamp's light by what faces it,
// so a lamp lights the walls that face it, pools on the ground under it and leaves roofs dark.
shader_type canvas_item;

#include "painted_light.gdshaderinc"

// The screen's normal map (x right, y up, z out), screen sized like the painting.
uniform sampler2D normal_tex : filter_nearest, repeat_disable;

void fragment() {
	vec2 at = screen_at(UV, TEXTURE_PIXEL_SIZE);
	// COLOR comes in as texture x vertex colour, so its alpha carries the sprite's modulate (a cutout
	// fading while someone stands behind it).
	float alpha = COLOR.a;
	COLOR = painted_grade(texture(TEXTURE, UV), at);
	COLOR.a = alpha;
	NORMAL_MAP = texture(normal_tex, at).rgb;
}
