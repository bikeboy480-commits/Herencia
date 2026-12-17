// Soft dark falling in from a room's walls (rooms, docs/painted/doors.md "Room view"): the room's
// edge sinks into shade instead of stopping at a hard line on an empty backdrop. Drawn on one
// rectangle that covers the room and its margin; outside the room it is the solid backdrop.
// Worked out per world pixel, so the shade steps like the art round it at any zoom.
shader_type canvas_item;

// The rectangle's own size and where the room's top-left corner sits inside it, in world pixels.
uniform vec2 rect_size;
uniform vec2 room_pos;
uniform vec2 room_size;
// How far the shade reaches in from each wall: left, top, right, bottom (the front wall).
uniform vec4 reach = vec4(22.0, 22.0, 22.0, 10.0);
uniform vec4 shade : source_color = vec4(0.047, 0.039, 0.059, 1.0);

void fragment() {
	vec2 p = floor(UV * rect_size) + 0.5 - room_pos;
	vec4 d = vec4(p.x, p.y, room_size.x - p.x, room_size.y - p.y);
	vec4 lit = clamp(d / max(reach, vec4(0.001)), 0.0, 1.0);
	// smooth falloff on each side; the corners multiply so they sink deepest
	lit = lit * lit * (3.0 - 2.0 * lit);
	float a = 1.0 - lit.x * lit.y * lit.z * lit.w;
	COLOR = vec4(shade.rgb, a * shade.a);
}
