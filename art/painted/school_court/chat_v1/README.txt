School and court

The 2624 x 1600 composition is the reference for the 47 full-canvas PNG layers. Draw the files in layers/ from top to bottom of stack-order.txt, starting with ground.png. Use a common top-left origin at 2x.

Keep lights/ separate from that stack. Use floodlight-front behind the court and floodlight-back in front. The street lamp faces left. All three are unlit and have 20 px of transparent padding on all four sides. Place them at runtime.

The first 60 pixels of ground use the Main Street band table, including the lower sidewalks and the yards. Buildings and plants can cover portions of this ground. The marked screenshot was the approved source. Details hidden by feedback were restored, so the final art is not an exact pixel copy.

White in walk-mask.png marks candidate foot positions. White in stairs-mask.png marks the three flights within that area. The masks use the same canvas and origin as the layers. The validation file lists sampled approaches and exits in 2x pixels. Walkability was checked on the mask grid. Check actor clearance, sorting and triggers in Godot before shipping.
