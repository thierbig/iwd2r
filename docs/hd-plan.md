# The HD plan

How iwd2r goes from a faithful port to a remaster, in what order, and why the order is
fixed. Status: plan, 2026-10-23. Owner: project 6 in the [README](../README.md#status).
The render seam it builds on is project 4
([design](superpowers/specs/2026-10-13-iwd2r-render-api-design.md), done); the scalable
text path is [its own design](superpowers/specs/2026-10-14-iwd2r-scalable-text-design.md).

## 1. The one rule: vanilla first

Nothing in this plan starts before project 3 is complete: the engine runs the game end to
end, every function checked against the original, with the verification harness
(oracle cases, replay checkpoints, differential traces) green. Three reasons:

- **A remaster of a wrong engine remasters the bugs.** Every HD feature draws what the
  simulation says; if the simulation diverges from the original, the pretty frame is a
  pretty lie, and we lose the ability to tell a renderer bug from an engine bug.
- **The original look is the test.** At scale 1 with the classic presenter the pixels must
  equal the original's, frame for frame, in the replay captures. That comparison only means
  something while the engine underneath is the vanilla one.
- **Options stay options.** Every HD feature is a switch in the INI with the vanilla value
  as its default, so the port can always be run as the original for comparison, for mods,
  and for people who want the 2002 game on a 2026 machine and nothing else.

Until then the only renderer work that lands is base-engine recovery: the gaps the audits
found in the vanilla path (the night light map `m_pbmLumNight` is never allocated; the
24→16-bit and tinted 24-bit blits in `CVidBitmap` are stubs). Those are recovery batches
like any other, verified against the original.

## 2. What already exists

The graphics API is SDL3 GPU, full stop. There is no OpenGL anywhere in this plan: the
original's OpenGL 3D mode stays inert in the engine, and IWD2EE's OpenGL/HD renderer is not
ported. What we take from that work is ideas (zoom, HD packs, UI scale, viewport sound),
re-implemented on our own presenter.

| piece | state |
|---|---|
| Render API seam (project 4) | done: the engine draws into one CPU back buffer; a presenter puts it on screen |
| Classic presenter | done, default: SDL3 software blit, pixel-identical to the original at scale 1 |
| SDL3 GPU presenter | done, opt-in (`Presenter=gpu`): Vulkan backend on Linux and Windows, scale filters `nearest`, `sharp`, `smooth`, `fsr`, `nis`; runtime hotkey toggle; falls back to classic when no device exists |
| Region composition | done: each UI panel's 1× rectangle is composited at the UI scale, the world at its own scale, so the UI can be 2× at desktop resolution while the world stays 1× |
| Scalable text | done, opt-in: TrueType text rendering (`Text Renderer=scalable`) |
| Smooth creatures | done, opt-in (`Smooth Creatures=1`, `World Scale` 2 and up): the pack's EPX creature baseline computed while the game draws, so that baseline needs no pack |
| Creature pack | done, opt-in (`Creature Pack=<folder>` with `Smooth Creatures=1`): creatures drawn from the pack's 4x images with the game's own colours, tints, shadows and walls; a redrawn creature may be larger than the original. Normal maps are still phase 4 |
| HD area maps | the game side is done, opt-in (`HD Pack=<folder>`, `World Scale` 2 and up): 4x map tiles (`areas/<TILESET>.HDT`) under the game's own light, fog and creatures. No map is upscaled yet; the first is AR1000, [hd-pack#36](https://github.com/thierbig/iwd2r-hd-pack/issues/36) |
| HD movies and chapter screens | done, opt-in (`HD Pack=<folder>`): the pack's 1080p movies (phase 7) and 16:9 chapter screens (phase 3's first full-screen backgrounds), both made by smeagolheart. A chapter screen can also be a silent film, `chapters/<MOSAIC>.mpg` beside the picture: it begins with the narrator's voice (platform/reel.h) |
| HD interface | the game side is done, opt-in (`HD Pack=<folder>`, a UI scale above 1): panels, buttons, icons, pointer and stone borders from 4x pictures (`ui/<NAME>.HDM`, `.HDB`), each with the game's own as its fallback. The art is not upscaled yet; `pipeline/pack_ui.py` in the pack's repository takes it out and packs it |
| HD portraits | done, opt-in (`HD Pack=<folder>`, a UI scale above 1): the pack's 420x660 `<NAME>_L.BMP` in place of the 210x330 originals; the 42x42 `<NAME>_S` stay the game's |
| Desktop runs | `IWD2R_DESKTOP_OK=1 python3 tools/play.py --sound --resolution desktop --scale 2 ...` |
| Ideas borrowed from IWD2EE's unfinished OpenGL/HD work (not ported) | notes and traces under [renderer/wso/](renderer/wso/index.md): camera zoom, HD tiles, HD sprites, UI scale, supersampled fonts, viewport-relative sound, pathfinding, uncapped FPS, markers, load times. Its author never finished it; these are ideas, not a specification |

Vulkan is reached through SDL3 GPU, never written directly: SDL3 GPU owns the device, the
swapchain and the shader loading, and its other backends (D3D12, Metal) become available by
adding their shader blobs. We write shaders once in GLSL, compile them with
`glslangValidator` and commit the SPIR-V. No raw Vulkan code lives in this repository.

## Visual target: Pillars of Eternity II

The bar is Pillars of Eternity II: Deadfire's look, not a sharper copy of the original. An upscale alone gives what the existing HD mods for other Infinity Engine games give; Deadfire's look comes from the layers on top of sharp art:

| Layer | In Deadfire | How iwd2r gets it | Where it lives |
|---|---|---|---|
| Sharp art | high-resolution painted scenes | AI upscaling of the original art | the HD pack |
| Depth and normal maps | scenes built from 3D, so light knows the shapes | AI depth and normal estimation on the upscaled art, touched up by hand | the HD pack |
| Dynamic lighting and shadows | torches, spells and time of day light the scene | GPU shaders over those maps, with light sources from spells, items and the time of day | the engine (phase 5) |
| Living scenery | water, foliage, fog and weather in motion | shaders and animated overlays | the engine and the pack |
| Effects | particles, glow, distortion | GPU particles and post effects | the engine |
| Characters | 3D models lit live | 2D sprites with normal maps, so the same lights reach them | the pack and the engine |

Characters stay 2D: true 3D models would mean remodelling every creature by hand, a different project. The target is Deadfire's lighting and atmosphere on upscaled 2D art. That is why the pack produces depth and normal maps alongside the larger pixels, and why phase 5 is the heart of this plan rather than an extra. Every layer stays a switch, and vanilla stays the default.

## 3. The phases, in order

Each phase is its own spec and plan under `docs/superpowers/` when its turn comes, runs on
the same batch driver and review process as the recovery, and ships behind a switch. The
order is by dependency: each phase is the thing the next one is verified against.

### Phase 1: the GPU presenter draws the frame from parts, not from one bitmap

Today the GPU presenter uploads the finished CPU back buffer every frame. Phase 1 makes the
engine hand it the parts instead: the world as an atlas of tiles plus the sprite list with
positions and palettes, the fog of war as a texture, the UI panels as their own layers.
The classic presenter keeps compositing on the CPU exactly as now.

- Deliverable: the same pixels as phase 0 at scale 1 (the replay shot comparison proves
  it), with the world, fog and UI as separate GPU resources.
- Why first: every later feature (zoom, HD assets, lighting) needs the world as texture
  data the GPU can sample, not as a finished bitmap.
- Switch: `Presenter=gpu` (unchanged); the parts path is internal.

### Phase 2: camera zoom and smooth scrolling

With the world sampled from an atlas, zoom is a camera transform: the world draws at any
scale between the original 1× and about 0.5× (zoomed out) or 2× (zoomed in), the UI keeps
its own scale, and scrolling becomes sub-pixel. The simulation is untouched: pathing, fog
reveal, picking and triggers still happen in world coordinates at the original resolution.

- Required: camera zoom on the mouse wheel. Over the game world the wheel zooms in and out
  (zoom-to-cursor, so the point under the pointer stays put), within `Zoom Min`/`Zoom Max`;
  over a UI panel or list the wheel keeps doing what it does in the original.
- Deliverable: the wheel zoom above, scrolling that does not snap to 1× pixels, and picking
  that stays exact at every zoom.
- Verification: at zoom 1 the frame equals phase 1's; at other zooms the picked object for
  a click equals what the engine picks at 1× for the same world point (a replay with
  `IWD2R_SHOT_PRESENTED` shots plus the state dump).
- Switch: `Zoom=on|off`, default on; `Zoom Min` (0.5), `Zoom Max` (1.5). Built on the
  engine's own drawing instead of the atlas (src/render/world_zoom.h): a zoomed area is drawn
  into a surface of its own size and the presenter scales that once. Below 1 needs
  `World Scale` 2; scrolling at zoom 1 is unchanged. Not done: the HD map's tiles on the GPU.
- Idea source: IWD2EE's CameraZoom patch, for what felt right to its players.

### Phase 3: HD UI from packs

The UI panels draw from the original 1× art scaled by the region compositor today. Phase 3
lets a pack in `override/` supply higher-resolution versions of UI art (panels, buttons,
cursors, portraits) and fonts, chosen by the UI scale, with a clean fallback to the 1× art
per asset. Text already has its scalable path.

- Deliverable: a pack format (plain files under `override/hd/` keyed by the original
  resource name and scale; nothing bundled with the engine), per-asset fallback, and a
  layout that uses the extra pixels rather than blowing the 1× panel up.
- Verification: with no pack installed, the frame equals phase 2's at every scale.
- Full-screen backgrounds (decided 2026-12-20, starting with the chapter screens
  `IWD2TXT0`-`IWD2TXT6`, wide art offered to the pack by smeagolheart): without a pack the
  800×600 screen fills the window's height (`Fit Menus`) between bands of stone. With
  a pack that provides a wide version, it is drawn across the whole screen behind the panel,
  whose text and buttons stay where they are; on other aspect ratios the image is scaled to
  cover the screen and its edges cropped, so only the pack's extensions are ever trimmed.
- Switch: `UI Scale=1|2|auto` (exists), `HD Packs=on|off`.
- Not in scope: new UI layouts (a Pillars-style HUD is an idea from IWD2EE's notes for a
  later option, not part of HD UI).

### Phase 4: HD sprites and tiles from packs

The same pack mechanism for the world: higher-resolution tiles (the pre-rendered area art)
and creature animations, sampled by the atlas renderer at the zoom level in use, with the
original palette effects (tinting, pseudo-transparency, the blended and shadowed
sequences) reproduced in the shader rather than on the CPU. Assets come from packs players
install; the engine ships none and the original data stays the fallback for every missing
asset.

- Deliverable: tile and sprite packs, palette-effect shaders that match the CPU effects at
  1× (compared pixel for pixel in the replay shots before any HD asset is used), mipmapped
  sampling at zoom.
- Verification: no pack installed → identical frames; with a pack, the sprite's position,
  size and hit box equal the 1× ones.
- Switch: `HD Packs=on|off` (shared with phase 3).

#### Sprites: the weak point, piloted first

Creature sprites are the part most likely to fall short of the visual target. Deadfire's
characters are 3D models; ours stay the original 2D animations, which are small,
palette-indexed frames, far smaller than the area tiles. Upscaling them asks the model to
invent most of the detail, and the risks are known:

- Frame-to-frame shimmer: upscaling or estimating normals per frame makes detail and
  lighting flicker through a walk cycle. Animations are processed as sequences (a video
  restoration mode such as SeedVR's), and normal maps are made per animation, not per frame.
- Colour ranges: armour and clothing are recoloured through palettes at run time, so HD
  sprites stay palette-indexed; an RGB upscale would break the colour ranges.
- Zoom: zooming in magnifies sprites more than scenery, so phase 2's `Zoom Max` is set from
  the pilot's results, not chosen up front.
- Lighting: sprites may get a simpler model than the scenery (ambient plus a rim light, and
  soft contact shadows instead of the original blobs) if full normal-mapped lighting on
  them looks unstable.

Before the pack's full sprite pass, a pilot upscales one or two creatures (a walk and an
attack cycle in all directions), shows them lit in a real area at every zoom level next to
upscaled tiles, and is judged under the pack's fidelity policy. Its result decides the
sprite target: matched to the scenery, or a deliberately lower detail level that holds up.
The pilot is tracked in the HD pack repository.

State, 2026-12-27: the game side carries real HD creatures (`platform/creature_pack`, the "I2C2"
file). Each finer pixel names two palette entries, how much of the second, and how much of the
ground it covers; both are looked up in the creature's live palette, so colour ranges, tints,
stone, invisibility and the rest apply as to the original frame. Two kinds of art fit:

- True-colour monsters with a palette of their own: stored as mixes of their own colours (mean
  error under 1 of 255). The 18 creatures of PST:EE Forever are converted this way.
- People: shade and material are painted apart (two PNGs a frame) and become fractional steps of
  a colour range. Without any new art, the original frames enlarged by rule (steering kernels
  over the ranges, `pipeline/enlarge.py`) already look smoother than EPX.

### Phase 5: lighting and time of day

The original tints the scene by time of day through its light maps and the global tint
(`CGameArea::GetTintColor` and the night map). Phase 5 keeps that exact behaviour as the
default and adds, as an option, GPU lighting over the pre-rendered scenes: per-pixel use of
the light map, light sources from spell and item effects, and a normal-map pack format for
areas whose authors supply one. 2.5D in the Pillars of Eternity sense: lighting the painting,
not rebuilding it in 3D.

- Prerequisite: the vanilla night-map path recovered (the engine gap above), so there is a
  correct baseline to compare against.
- Verification: `Lighting=classic` equals the vanilla frames; `Lighting=hd` is judged by eye
  and by screenshots in the ledger, never by parity.
- Switch: `Lighting=classic|hd`, default classic.

### Phase 6: quality of life around the picture

Small, independent options, each its own switch, each verified by parity when off:
uncapped frame rate with the simulation still ticking at the original rate (IWD2EE's
UncapFPS idea), viewport-relative sound (its Sound patch), supersampled fonts for the 1×
text renderer, marker and selection-circle styles, faster load times by caching decoded
resources. None of these changes the simulation. The frame rate is done: `Smooth Motion=on`,
[research/smooth-motion.md](research/smooth-motion.md).

### The project's own HD pack

Besides packs from the community, the project makes one HD pack itself: upscaled UI,
portraits, tiles and creature animations, produced with AI upscalers and checked by hand.
Because it is derived from the game's art, it lives in its own repository with its own
releases, never in this one: iwd2r stays code only, and a dispute over the art can never
touch the engine. The pack's readme says it is a fan work, needs the player's own copy of
the game and is not for sale. The install wizard offers it as an optional download, like
IWD2EE. Producing it needs palette-aware handling of BAM files (frames, shadows, colour-key
transparency) on top of the upscaler, so the pipeline is a tool of its own in the pack's
repository.

### Phase 7: HD movies, in the HD pack

State: the engine side is done, 2026-12-25 (`HD Pack=<folder>`, platform/movie.cpp). The movies are
smeagolheart's 1080p versions, converted to MPEG-1 so that one small decoder plays them on every
platform. Without a pack the original's own movies play (`Original Movies`, since 2026-12-31),
through the same player and a small Bink decoder of our own (platform/bink_video.h).

HD movies ship in the community HD pack ([iwd2r-hd-pack](https://github.com/thierbig/iwd2r-hd-pack)),
alongside its upscaled art, and on the same terms: a fan work kept out of this repository and
installed separately, never part of iwd2r itself. The pack's pipeline upscales the original
movies with a local restoration model (SeedVR or a successor, the same family it uses for
art) and reviews them like any other pack resource; the results are too large for git, so
they are published as pack release downloads. The engine side needs the movie player to
accept a higher-resolution or modern-format file in place of the original (its playback path
is checked first); when the pack's movie is present the engine plays it, otherwise the
original, and the player's own files are never modified.

Generative video services (Seedance and the like) are not used for the original movies:
they invent footage rather than sharpen it, a cinematic becomes many short clips that drift
from shot to shot, and they run in the cloud on the user's own account. They are kept for
material we own outright, such as a wizard or menu background or a project trailer, and
even then without recognisable game characters or art.

## 4. How each phase is verified

- **Parity when off.** With every HD switch at its default, the presented frame is compared
  to the classic presenter's frame at scale 1 in the replay captures (`world_entry`,
  `first_fight`, `walk_and_talk`, and the scenarios recorded since). Zero differing pixels
  is the gate.
- **Picking and state when on.** A replay runs with the feature on; the state dumps must
  stay identical to the vanilla run at every checkpoint, since no HD feature may touch the
  simulation. The presented shots go to the ledger for a human look.
- **Packs are data.** A pack is tested by installing it into `override/` in a sandbox run;
  the engine's own test suite never contains HD assets.

## 5. What this plan does not do

- No 3D, no new game systems, no changes to the rules. Those are project 5 (native IEex
  layer and Lua API) and the later options project, after this one.
- No bundled assets in this repository: packs are separate downloads, like WeiDU mods are, including the project's own HD pack, which has its own repository.
- No game movies in this repository: HD movies are part of the HD pack, a separate download (phase 7).
- No raw Vulkan, D3D12 or Metal code; SDL3 GPU is the only graphics API we program.
- No OpenGL, and no reconstruction of IWD2EE's unfinished OpenGL renderer; its notes are read
  for ideas and credited where an idea is taken.

### Reference material (read-only)

- IEexLoader, Bubb13's LuaJIT branch of mrfearless's loader:
  <https://github.com/Bubb13/IEexLoader/tree/LuaJIT/IEex>, pinned at
  `099eac77f03bdd332524daac35adade0178ecfdc` (2020-12-11). RadASM assembly: `IEex/` builds the
  `IEex.exe` loader, `IEexDLL/` the injected `IEex.dll` hosting Lua 5.1/5.2 and SDL2; it
  targets IWD2 2.0.1.0 among BG, BG2, IWD and PST. Neither the fork nor the upstream carries a
  LICENSE file, so it is read for ideas only: no code and no binaries from it enter this tree.
  Read it with `git show` at the pinned sha, never checked out or executed, the same rule as
  the WSO fork.
- The IEex core and the IWD2EE helper (the part the renderer ideas come from) are not public;
  Bubb13 has offered a newer version. When it arrives: pin its sha, check its license, same
  read-only rule.

## 6. Open questions, to settle when phase 1 is specified

- Atlas layout for areas larger than the maximum texture size on older GPUs (tiling the
  atlas versus streaming).
- Whether the fog of war stays a per-cell texture or becomes a mask at world resolution.
- The pack manifest format: one file per pack naming the assets it provides and the scale,
  or discovery by file name alone.
