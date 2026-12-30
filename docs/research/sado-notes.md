# What sad0's projects teach us

Read 2026-12-30. sad0 publishes several projects for the Baldur's Gate Enhanced Editions with their findings written down. Those engines are descendants of ours, so much of it applies. Addresses in sad0's notes are BG2EE 2.7.3's, not `IWD2.exe`'s.

| Project | What it is | Licence |
|---|---|---|
| [IEX](https://github.com/sad0/IEX) | engine extender for BG2EE; the most useful notes are in its `docs/` | GPL-3.0 |
| [Sado Engine](https://github.com/sad0/SadoEngine-releases) | a new engine for the BG games; binaries and modding guide only, no source | none given |
| [MapSmithEE](https://github.com/sad0/MapSmithEE) | builds areas from a 3D layout rendered in Blender | CC BY-NC-SA 4.0 |
| [ie-pdb2linux](https://github.com/sad0/ie-pdb2linux) | moves structure offsets from the Windows PDB to Linux builds | MIT |

We take ideas and facts from here and write our own code; nothing is copied.

## Smooth motion above 30 frames a second

`IEX/docs/FRAMERATE.md`. This is the most useful find, and a worked design for phase 6 of [hd-plan.md](../hd-plan.md).

- The logic stays at 30 ticks a second on a fixed schedule. Extra frames are drawn while a tick waits. Raising the tick rate instead makes the whole game faster.
- A walking creature changes its place only every second tick, so even 30 frames a second show 15 steps a second.
- For the drawing only, each object's position is replaced by a point between its last place and its new one, over the ticks since its previous move (1 or 2), and put back right after. AI, path search and saves never see it.
- No in-between point on first sight, in another area, after more than 8 ticks unseen, or for a jump over 128 pixels.
- The picture runs one step (33 to 66 ms) behind the logic. Animation frames stay on the ticks.
- sad0's proof: the logged positions of a party walk were the same with it on and off.
- Things counted per drawn frame must not speed up: scroll inertia, countdowns, the area flash.

To find out for iwd2r: BG2EE does logic and drawing in one loop, while ours has an AI thread, so the positions have to be read under the locks the drawing already takes.

## HD creatures

`IEX/docs/HD_SPRITES.md`, a study without code. It arrives at what we have: frames as palette indices at a multiple of the size, so the game's own colours, tints and light still work, with the 1x frame deciding clicks and size. It names the places where such a path goes wrong, a good checklist for ours: wall cover, grey tone, blur, outline, translucency, mirror images, additive effects.

## HD maps

`IEX/docs/HD_TILES.md`. Large tiles shown small shimmer without mipmaps. The sample point is clamped half a texel inside its tile, so no neighbour bleeds in at any zoom.

## 3D characters

[The Sado Engine's guide](https://github.com/sad0/SadoEngine-releases/blob/main/docs/modding/5-interface-maps-dialogues.md#characters-in-three-dimensions): glTF bodies with named motions (`stand`, `ready`, `walk`, `attack`, `shoot`, `damage`, `die`, `getup`, `conjure`, `cast`), joints that carry weapon, shield and helmet, colour ranges per material, a few calm tones and a thin outline. A character with one part missing keeps its sprite. Tried for us in [iwd2r-hd-pack#64](https://github.com/thierbig/iwd2r-hd-pack/issues/64).

MapSmithEE renders with an orthographic camera and gives 38 degrees above the ground as the angle of BG's own areas.

## Comfort features

From the Sado Engine's announcement, as ideas for after the first release; none is planned here yet: a key that packs log, picture and save into one bug report file; a spell's area shown on the ground before casting; one stash for the party with search and sorting; an interface whose parts can be moved and resized; mods switched on and off per save.

## Engine bugs

`IEX/docs/ENGINE_FIXES.md` lists 18 bugs of BG2EE. Looked up in our source so far:

| Bug | Here |
|---|---|
| Indented rows in a 2DA are not counted but are written, past the end of the array | not in ours: `C2DArray::Load` 0x402B70 counts and fills the same lines |
| Party XP is divided unsigned, so a negative amount gives billions | the same in `CInfGame::AddExperienceParty` 0x5C0BB0; only a script giving negative XP would show it |
| Sums of party levels kept in a byte | `CGameSpawning` keeps one too; six members at level 30 make 180, so it cannot wrap |

Not looked up: XP below zero, the launcher's weapon speed, effects read and not freed when they do not apply (182, 183), a missing EFF in effect 248, and the rest. Some concern files and effects this game does not have.
