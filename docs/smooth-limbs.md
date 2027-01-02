# Smooth limbs

The original changes a creature's pose every other tick, 15 times a second (30 when hasted). With `Smooth Limbs=on` and limb maps (the HD pack's `limbs` folder, or `Limb Maps=<folder>`) the extra pictures of `Smooth Motion` show poses in between. Only drawing changes: pose numbers start sounds, hits and the next animation, and stay as they are.

## How
- `render/smooth_creatures` notes each cell the engine draws for the HD pack. `CGameArea::Render` says whose cells they are, and `limb_motion::Poses` keeps when each got its pose. Until the next one may come (two ticks, four for one that stands, one for a hasted one) the creature is painted between the last pose and the new one.
- A map file says for each step between two frames where every 8 x 8 pixels of the pack's image come from in the one frame and in the other (RIFE 4.26's motion at the middle, in half pixels), and which of the two counts there. Both frames are painted with the palette of the moment, moved, and mixed. So colours, tints, shadows and see-through creatures stay right.
- A weapon is turned about its grip as one stiff piece instead: a motion estimate loses a thin blade.
- A part the estimate loses (an axe that is painted into a monster) stands as the one pose has it, then as the other, while the rest glides.
- Walking, a creature changes its direction in the middle of its steps: the maps have the steps to the directions beside it too.
- Without a map for a step the whole creature changes half way; when its body begins another animation, its weapon changes at once with it.
- Effects (spells, projectiles, explosions) go the same way: the two pictures are put together plainly, and the result is laid over the ground with the blend the game has for it (`platform/glow`). Each cell of an effect goes for itself, as one drawing can hold many that began at different times. Most effects are not in the pack; their maps are made from the game's own frames at twice the size, with one game pixel more on every side, and so are their in-betweens. A tall effect (a pillar of light) is several pictures on top of each other; motion stops on both sides of one that is cut off straight, so that no gap opens between them and none reaches over the next.
- What walls hide is judged on the engine's own frame, as before.
- `Creature Outline` draws its line around the pose that is shown.
- Smooth Motion makes extra pictures while a pose is on its way, so for figures that stand and fight too.

## What stays as it was
The change from one animation to another; the pulse of the target markers; a creature one of whose layers has no map; a creature the pack does not have; an effect without a map; dots (rain, sparks, blood).

## Known limit
The largest monsters are drawn in tiles, each with maps of its own. Where a tail or wing enters the next tile, that piece shows about half a pose early or late.

## File (`<RESREF>.I2M`)
`I2M1`, the size of the rest unpacked (u32), the print of the art it was made from (u32), then zlib: the number of steps (u32), and for each the two frame numbers (u16), the grid's corner from the frames' centre in pack pixels (i16 x, y), its columns and rows (u8), whether it is stiff (u8), a zero; for a stiff one the grip's x and y, the angle and the length in the first frame and in the second (8 floats); then five signed bytes for each grid cell: the way to the first frame (x, y) and to the second, in half pixels, and the first one's share of 15, or 16 for a part without a way.

The print is a CRC-32: of the header and the frame records of the pack's `.I2C`, or, for an effect made from the game's own frames, of the BAM's frame entries. A file whose print is not that of the art on the screen is left out, so maps of another pack version or for a BAM that a mod replaced never move anything wrongly.

The step back uses the same map.
