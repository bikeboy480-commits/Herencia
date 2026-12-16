// Dusk and night on painted screens (D-068). The paintings carry daylight: sun shadows and lit
// highlights painted in. As light falls, painted_grade (1) flattens that painted light by pulling
// each pixel's brightness toward its neighbourhood's (soft = the screen blurred), and (2) grades
// colour toward the time of day. The CanvasModulate then multiplies by `tint`, so the result here
// is divided by it, and people (tinted only by the CanvasModulate) match the ground they stand on.
// Shared by painted_light.gdshader (plain) and painted_light_normal.gdshader (lit by shape).

// Blurred copy of the screen painting, alpha premultiplied. Unset for props (no flattening).
uniform sampler2D soft : filter_linear, repeat_disable;
uniform bool has_soft = false;
// Where this sprite's texture sits on the screen painting, and the painting's size, in pixels.
uniform vec2 soft_offset = vec2(0.0);
uniform vec2 soft_size = vec2(688.0, 384.0);

global uniform float light_flatten; // 0 keeps painted light, 1 removes it
global uniform float light_saturation;
global uniform vec3 light_colour;   // the grade the scene should end with
global uniform float light_gamma;
global uniform vec3 light_lift;
global uniform vec3 light_tint;     // the CanvasModulate colour, divided out

const vec3 LUMA = vec3(0.299, 0.587, 0.114);

// Where this pixel sits on the screen painting, 0-1 (for soft and the normal map).
vec2 screen_at(vec2 uv, vec2 pixel_size) {
	return (uv / pixel_size + soft_offset) / soft_size;
}

vec4 painted_grade(vec4 c, vec2 at) {
	vec3 rgb = c.rgb;
	float l = max(dot(rgb, LUMA), 0.002);
	if (has_soft && light_flatten > 0.0) {
		vec4 s = texture(soft, at);
		float lb = max(dot(s.rgb / max(s.a, 0.004), LUMA), 0.002);
		float l2 = lb * pow(l / lb, 1.0 - light_flatten);
		rgb *= l2 / l;
		l = l2;
	}
	vec3 grey = vec3(pow(l, light_gamma));
	rgb = (grey + (rgb - vec3(l)) * light_saturation) * light_colour + light_lift;
	return vec4(clamp(rgb, 0.0, 1.0) / max(light_tint, vec3(0.01)), c.a);
}
