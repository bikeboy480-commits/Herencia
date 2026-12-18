// Dusk and night grade on painted layers (D-068); see painted_light.gdshaderinc.
shader_type canvas_item;

#include "painted_light.gdshaderinc"

void fragment() {
	// COLOR comes in as texture x vertex colour, so its alpha carries the sprite's modulate (a cutout
	// fading while someone stands behind it).
	float alpha = COLOR.a;
	COLOR = painted_grade(texture(TEXTURE, UV), screen_at(UV, TEXTURE_PIXEL_SIZE));
	COLOR.a = alpha;
}
