# Replay screenshot comparison — plan (parked, not started)

**Status:** planned 2026-12-03 for later; nobody is assigned. Open a work issue from this file when it is picked up.

**Goal:** close the largest gap in "same behaviour as the original": rendering. Replays compare game *state* at every checkpoint, but nothing compares what is *drawn*. This tool captures one frame from each engine at the same replay checkpoints and compares them pixel by pixel, with explicit, reviewed masks for the differences we accept.

**Why now-ish:** state replays, the oracle, the emulator and Frida cover game logic. Rendering (sprites, palettes and tints, fog of war, UI panels, text) is the main behaviour none of them see. Bugs found during the recovery show it matters, for example the area tint merge (#199, /255 vs /128) and the `CVidCell`/UI layout packing.

## What already exists (reuse, don't rebuild)

- **Our side:** the engine can dump its own framebuffer to PNG. `platform/present.h` exposes the primary surface's pixels, size and pitch. `platform/png.h`/`png.cpp` is a minimal 8-bit RGB PNG writer on the vendored zlib. `tools/sandbox/driver.ps1` already has `shot NAME`, which writes `NAME.png` (the engine framebuffer, through `IWD2R_CONTROL_DIR`) plus `NAME-screen.png` (the desktop through System.Drawing).
- **Replays:** `tools/oracle.py replay record|compare` plays the same scenario in both engines, seeded and frame-locked (`platform/replay_clock.h`, `IWD2R_STATE_DUMP`). Named `checkpoint` lines in the scenario are where state dumps are compared. The original runs in Windows Sandbox with the recorder DLL injected (`oracle/replay/injector.cpp`, `recorder.cpp`).
- **Accepted differences:** `oracle/replay/known_differences.json` already has the shape we need (per checkpoint, or `*`).

## Design

1. **Capture the original's frame from inside the recorder, not from the desktop.** At a `checkpoint` the recorder already pauses to dump state. Add a frame dump at the same moment: read the original's DirectDraw back buffer or primary surface by hooking `IDirectDrawSurface::Flip`/`Blt` (or `Lock`) once, keeping the last presented surface, and converting its 16-bit 5-6-5 (or 8-bit paletted) pixels to RGB. Desktop screenshots stay as a fallback only: window chrome, DPI and focus make them noisy.
2. **Capture ours at the same checkpoint.** The replay mode writes `checkpoint-NAME.png` from `present.h` next to the state dump. It's the same frame counter, so it's the same game frame.
3. **Normalize before comparing:** same size (the original is 800x600; ours renders at the scenario's resolution, so force 800x600 in replay mode), same pixel format (RGB888), and the same mouse cursor state (hide it on both sides during capture).
4. **Compare** (`tools/oracle.py replay compare --frames`):
   - Exact compare first; if equal, done.
   - Otherwise compute the per-pixel difference, the changed-pixel count and bounding boxes of the changed regions. Write `diff-NAME.png` (a heat map) and a side-by-side image.
   - Apply masks from `oracle/replay/frame_masks.json`: a rectangle plus a reason plus a scope (checkpoint, scenario or `*`). For example the scalable-text overlay when it's enabled, an FPS counter, or a known renderer rounding.
   - Apply a tolerance: a channel delta of 1–2 for 16-bit-to-24-bit rounding, and a small changed-pixel budget per region. Report the verdict as `EQUAL`, `EQUAL(tolerance)`, `EQUAL(masked)` or `DIFF`.
5. **Determinism:** animations already advance on the replay frame counter. Any wall-clock-driven effect (cursor blink, ambient animation started by time) must be frame-driven in replay mode on both sides, or masked. Each such case gets an entry in the masks file with a reason, never a silent loosening.
6. **Evidence:** a frame-matched checkpoint is added to the replay checkpoint's evidence. The functions it covers (the renderer path behind that screen) can cite it like a replay checkpoint. That's optional at first: start as a gate-less report, then make it a gate step once the masks are stable.

## Phases (each its own PR)

| # | Deliverable | Test |
|---|---|---|
| 1 | Ours: `checkpoint-NAME.png` written in replay mode (800x600, cursor hidden) | a unit test on the PNG writer path + one scenario producing frames on Linux |
| 2 | Original: recorder dumps the presented surface at each checkpoint (DirectDraw hook, 5-6-5/paletted → RGB) | a recorder self-test: a known solid-color frame round-trips |
| 3 | `replay compare --frames`: exact/tolerance/mask compare, diff + side-by-side PNGs, verdict lines, `frame_masks.json` schema + validation in `tests/test_tools.py` | synthetic image pairs: equal, rounding-only, masked region, real diff |
| 4 | Run on the 13 existing scenarios, triage every DIFF: real rendering bug → fix PR with the frame as regression; accepted difference → mask entry with reason | the 13 scenarios at EQUAL/EQUAL(masked) |
| 5 | Gate integration (optional): frame verdicts reported by `gates.sh` next to the state replays; README "Verified" text mentions frame-matched checkpoints | gate run |

## Risks and decisions to make when it starts

- **Renderer differences we chose on purpose** (OpenGL path, scalable text, resolution scaling) will diff by design. Run frames with those features off (vanilla rendering settings) and document that.
- **Capturing the original's surface** is the hard part (hook timing, surface lost/restore). Spike it first, on one scenario, before committing to phases 3–5.
- **Cost:** frames add about 1.4 MB uncompressed per checkpoint per side. Keep the PNGs in `runs/` only, never committed. Masks and expectations are the only committed artefacts.
- **Owner:** a Windows-side contributor is best placed (Bart's rig already runs the recorder in the sandbox). The Linux side (phases 1 and 3) can go to the GLM lane.
