# Smooth motion: how the world is drawn between two ticks

`Program Options/Smooth Motion=on` draws the world as often as the screen shows a picture while the game keeps its 30 ticks a second. This note says how, and why that way. The code is `src/render/smooth_motion.cpp` (the engine's side) and `platform/smooth_motion.cpp` (the arithmetic).

## The choice

Two ways were possible: **A**, run the engine's own world drawing again with the moving things elsewhere, or **B**, keep the last picture's layers and move them when it is presented.

**A was built.** Everything that has to move with a creature is worked out while the engine draws it: the walls that cover it, its fog and tint, the circle, the text over its head, its shadow, the finer pixels of the HD layers. Drawn again from another place, all of it is right by itself. With B each of these would have to be cut out, masked by the walls and covered again by hand, the ground behind a creature would have to be kept, and scrolling would need a margin of world around the view. A costs a full drawing for each extra frame (the figures are below); B would cost less, but could be wrong in many small ways.

## How it works

- **Nothing of the game is written.** An object's drawing asks `Drawn(*this)` for its place and uses that instead of `m_pos`; everything else reads the real one: the rules, path finding, the mouse, a save's picture.
- **What is drawn trails the logic.** A creature is moved every other tick, by 5 to 10 pixels. When it is moved, it starts to glide there and arrives when the next step is due. So it is drawn up to two ticks (66 ms) behind, a projectile and the camera one tick. Guessing ahead instead would overshoot at every stop and turn.
- **No glide** leads to a first sight, into another area, over a leap (48 pixels in one step for a creature, 128 for a projectile, 200 for the camera), after 8 ticks unseen, or through a screen shake. In a pause the last step ends and everything stands.
- **What is counted per frame waits for the tick's own frame:** scrolling, the shake, the zoom's ease. An extra frame starts from the own frame's dice, so lightning and blood look the same in it, and puts the engine's back.
- **Threads.** A logic update holds a gate; an extra frame starts only if it gets the gate at once. So extra frames never run beside an update, which the engine's own frames may. The main thread takes the engine's locks in the order it always does and waits for none that an update holds.
- **A slow machine.** An extra frame starts only if the last ones' cost says it is done before the next tick is due. If none fits there is none, and the tick's own frames still glide. A frame that takes longer than it should delays that tick's update by the difference; the timer and the tick count do not notice.

## What it costs

Measured on Windows at 2560x1440 with the HD pack, the classic presenter and a scaled view: an extra frame took 7.9 ms in the middle and 11.6 ms for one in twenty, of a tick's 33. At 60 pictures a second one fits in every tick; at 144 as many as fit.

## What does not glide

The frames of the animations, rain, snow, blood and the sparks of spells change with the ticks. Places are whole pixels of the world, two of the screen's at `World Scale` 2.

## Tools

- `IWD2R_SMOOTH_TRACE=<file>` writes each frame with the logic's and the drawn place of all that moves.
- `IWD2R_SMOOTH_HZ=<n>` acts as if the screen had n pictures a second.
- `IWD2R_SMOOTH_FRAMES=<n>` draws n extra frames a tick in the replay mode, without a clock. A replay with them and one with the option off must write the same state, byte for byte.
