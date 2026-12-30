# Running iwd2r

How to start the engine, by hand or through `tools/play.py`, and every setting that changes what it shows. The short version is in the [README](../README.md#run); this file is the reference. What you need on a machine to run the verification pipeline (Windows Sandbox, the oracle's game copies, Frida) is in [maintaining.md](maintaining.md).

Nothing here ships game data: every run reads your own copy of Icewind Dale II.

## Running the executable directly

Point the engine at your install with `IWD2_DATA`:

```
IWD2_DATA=/path/to/Icewind\ Dale\ II ./build/linux-gcc/iwd2r
```

On Windows (Command Prompt, then PowerShell):

```
set IWD2_DATA=C:\Games\Icewind Dale II
$env:IWD2_DATA = "C:\Games\Icewind Dale II"
```

Alternatively, place a link named `IWD2` next to the executable or at the repository root. The directory must contain `CHITIN.KEY`. The engine writes saves, cache and INI files into it exactly as the original does.

### Screen, presenter and text settings

All of these are keys of the `[Program Options]` section of `icewind2.ini`. The keys marked "an iwd2r key" do not exist in the original.

- `Resolution` is a width in pixels, such as the 1366 IWD2EE sets, or `desktop` for the primary display's native size.
- `Height` (optional, an iwd2r key) is the height. Without it, 800, 1024, 1600 and 2048 take their original 4:3 heights (600, 768, 1200, 1536) and any other width takes the desktop's aspect (1366 on a 1920x1080 desktop is 1366x768).
- `Scale` (optional, an iwd2r key, default 1) is 1 to 4 or `auto`: the engine runs at the requested size divided by the scale, and every frame is scaled up with nearest-neighbour filtering, windowed and fullscreen; the mouse is mapped back. `auto` picks the largest factor that keeps the engine's height at least 720 (1920x1080 runs at 1; 2560x1440 at 2, inside 1280x720; 3840x2160 at 3, inside 1280x720). With `World Scale` it is the UI's scale only.
- `World Scale` (optional, an iwd2r key, default the value of `Scale`) is 1 to 4 or `auto` (1 when `Scale` is 2 or more, else `Scale`); a value above `Scale` is taken as `Scale`, so the UI is never smaller than the world. The engine runs at the requested size divided by `World Scale`, so the world is drawn at that scale, while the UI panels keep their pixel size and are shown at `Scale`. On the world screen the bottom panels get a band `max(Scale, World Scale) / World Scale` times their height and the world viewport ends above it; every other screen (start, character generation, inventory, options and the rest) shows its 800x600 UI centred. The UI scale is lowered where the UI would not fit, never below `World Scale`, with a line on stderr: on the world screen to the largest scale at which the 800-pixel-wide panels fit the width and the 284-row dialog band the height (1920x1080 at `Scale=3` shows them at 2), on the other screens to the largest at which 800x600 fits (1920x1080 at `Scale=2` shows them at 1, 2560x1440 at 2). The mouse is mapped per region, so clicks land where the panels are shown; in fullscreen the regions are letterboxed like the whole frame. `Resolution=2560`, `Scale=2`, `World Scale=1` gives the world at 2560x1440 with the UI at twice its size.
- `Fit Menus` (optional, an iwd2r key, default 1) is 0 or 1. With 1, every 800x600 screen (start, inventory, options and the rest) is shown as large as the window allows, with no empty stone above and below it: 2.4 times its size at 2560x1440, 1.8 times at 1920x1080. It needs `Presenter=gpu` and a `Scale Filter` other than `nearest`, which draws whole scales only evenly; without them, and with 0, these screens are shown at `Scale`. The world screen and the movies do not change.
- `Presenter` (optional, an iwd2r key, default `classic`) is what shows the frames: `classic`, SDL's 2D renderer with one texture scaled nearest-neighbour; `gpu`, the SDL3 GPU presenter on Vulkan, which draws the world and the UI regions at their own scales and applies `Scale Filter`; or `auto`, which behaves as `gpu` (kept for INIs that name it). Before the game creates a GPU device in its own process it runs itself as `iwd2r --probe-gpu` in a child process (start the GPU presenter offscreen at 1x1: a Vulkan device, every filter's pipeline and one frame drawn; print `probe-gpu: ok <driver> <device>` or `probe-gpu: unavailable <reason>`, exit 0 or 1; a crash in the child prints `probe-gpu crash: ...` on stderr), because a broken Vulkan stack (Windows Sandbox's) can crash the process that loads it even when the device creation fails; only a clean `ok` lets the game create its device. A probe that fails, crashes or runs past 10 s, or a device that cannot be created, falls back to `classic` with one line on stderr (`presenter: gpu unavailable (...), using classic`; `(probe: ...)` for the probe), and so does a device lost again after its one rebuild per run. After such a loss the game stays `classic` for the rest of the run: a new window (Alt+Enter) or the hotkey does not start `gpu` again. The probe runs once per session; the Ctrl+Shift+R hotkey reuses its verdict. `IWD2R_GPU_PROBE=skip` creates the device without the probe and `IWD2R_GPU_PROBE=fail` forces the fallback (for tests). At `Scale=1` with `nearest` the two presenters show the same pixels. Windows Sandbox has no Vulkan, so `gpu` and `auto` show `classic` there.
- Ctrl+Shift+R switches the presenter between `classic` and `gpu` while the game runs and prints the one now active on stderr (`presenter: gpu`); the engine does not see the key. When `gpu` cannot start it stays on `classic`; switching goes through the same child-process probe (its verdict kept for the session), so a Vulkan driver that crashes when probed cannot take the game down; the first switch to `gpu` in a session runs the probe, which takes about 150 ms (up to its 10 s limit on a broken driver).
- `Scale Filter` (optional, an iwd2r key, default `nearest`) is how the GPU presenter (`Presenter=gpu`) scales the frame: `nearest`; `sharp` (nearest at texel centres, linear within one output pixel of each texel edge); `smooth` (bilinear); `fsr`, AMD FidelityFX Super Resolution 1.0 (EASU edge-adaptive upscaling, then RCAS sharpening); or `nis`, NVIDIA Image Scaling (a directional 6-tap scaler with adaptive sharpening). Both upscalers are spatial and run on any Vulkan GPU; NVIDIA supports NIS from 1x to 2x, so its quality at `Scale` 3 or 4 is outside that range and untested; their licences are in `docs/THIRD_PARTY.md`. A region shown at one frame pixel per window pixel (the world at `World Scale=1`, or everything at `Scale=1`) is drawn with `nearest` under `fsr` and `nis` too, so the native-resolution picture is never sharpened. The classic presenter always uses nearest; it ignores `Scale Filter` and `Sharpness` (a line on stderr says so when the INI sets them under `Presenter=classic`).
- `Sharpness` (optional, an iwd2r key, default 0.5) is 0 to 1, how much `fsr` and `nis` sharpen: 0 is none, 1 the most. For `fsr` it is RCAS's linear amount (RCAS counts stops below its maximum: 1 is 0 stops, 0.5 one stop, 0 off); for `nis` it is the SDK's own 0 to 1 sharpness. Any other value uses 0.5 with a line on stderr.
- `Text Renderer` (optional, an iwd2r key, default `classic`) is `classic`, the original's bitmap fonts drawn into the engine's frame and scaled up with it, or `scalable`, which draws the text with TrueType faces at the window's resolution over the presented frame, so it stays sharp at any `Scale` and filter. Line breaks, widths, clipping and every layout keep the bitmap fonts' metrics (each character sits in the cell the bitmap glyph would have used), so only the picture changes: the engine's state, its random numbers and replays are the same in both modes. The faces are Crimson Pro Bold for the running text, the captions, the tooltips and the speech over people's heads (the NORMAL, TOOLFONT and INFOFONT fonts), Marcellus and Marcellus SC for the carved headings (STONEBIG, STONESML, STONESM2) and Uncial Antiqua for the uncial lettering (REALMS; its digits are Crimson Pro Bold, as the bitmap font's stand on the line and the uncial's hang below it), all under the SIL Open Font License (`docs/THIRD_PARTY.md`); light text gets a thin dark outline like the bitmap fonts' border. Drop caps and symbol fonts keep their bitmaps. With `Font Name` or `Double Byte Character Support` set (the original's own TrueType path) the text stays as it was. Both presenters draw it. Screenshots (`NAME.png`) are the engine's frame, which then lacks the text; `--shot-presented` shows it (`NAME-presented.png`).
- `Text Font Scale` (optional, an iwd2r key, default 1) is 0.5 to 2, a multiplier on the scalable text's size for reading comfort; characters wider than their cell are narrowed to fit it.
- Ctrl+Shift+T switches the text between `classic` and `scalable` while the game runs (for comparing them) and prints the one now active on stderr (`text: scalable`); the screen redraws its controls in the other mode at once. The engine does not see the key.
- `Smooth Creatures` (optional, an iwd2r key, default 0) is 0 or 1. With 1, creatures and other sprites the world view draws the same way are shown at the window's resolution with their edges smoothed by EPX/Scale2x, the rule the HD pack's creature baseline uses. It needs `World Scale` 2 or more: at 1 a game pixel is one screen pixel and there is nothing to smooth (stderr says so). The engine's frame is unchanged; where something is drawn over a creature, that spot is shown as the frame has it. The lines of the world view (circles, target marks, the outlines of doors and containers, rain, lightning, the arrows at the view's edge) are drawn as smooth lines at the same resolution. Spell effects, projectiles and the maps' fires, which let the ground through by their brightness, are interpolated smoothly from the game's own frames and blended with the game's own rules, a mod's as well.
- `Creature Pack` (optional, an iwd2r key, empty by default) is a folder of the HD pack's creature files (`<RESREF>.I2C`, made in [iwd2r-hd-pack](https://github.com/thierbig/iwd2r-hd-pack): `pipeline/pack_creatures.py` for plain 4x frames, `pack_smooth_creatures.py`, `pack_effects.py` (map animations, items on the ground and the effects with hard edges), `pack_hds_creatures.py` and `pack_painted_creatures.py` for frames with soft edges and finer shading, at 2x for `World Scale` 2 or 4x for more); for the Windows build, a Windows path. With `Smooth Creatures=1` and `World Scale` 2 or more, a creature whose every layer has a matching file is drawn from the pack's images. The colours, tints, shadows and the walls in front of it are the game's. Anything else (a mod's creature, a glow) is smoothed as without a pack. The engine's frame does not change.
- `Zoom` (optional, an iwd2r key, default on) is `on` or `off`: whether the mouse wheel over the world moves the camera nearer or farther, about 12% a notch, with the point under the pointer staying in place. `Zoom Min` (0.5 to 1, default 0.5) and `Zoom Max` (1 to 2, default 1.5) are its limits. `Zoom Start` (0.5 to 2, default 1) is where it starts. With an `HD Pack` at `World Scale` 1 on a screen larger than 800x600 (1920x1080), the pack's finer art is used too: the game starts at 1.5 there, so that it shows, and goes to 2. Zooming out below 1 needs `World Scale` 2 or more and a screen larger than 800x600. The panels keep the wheel for their lists.
- `Smooth Motion` (optional, an iwd2r key, default off) is `on` or `off`: whether walking creatures, projectiles and the camera glide between the game's 30 ticks a second, drawn at the screen's refresh rate. The game's speed and rules do not change. Each extra picture costs about as much processor time as an ordinary one; on a machine that is too slow for them there are fewer or none, and the game keeps its speed. The frames of the creatures' animations stay the original's.
- `Controller` (optional, an iwd2r key, `off` by default) is `on` or `off`: the optional local SDL3 gamepad (issue #384, P1 and P2). With `on` and a gamepad connected, the window shim publishes a virtual cursor and synthetic key and mouse-button states where the engine polls its input, after the replay and script hooks (`platform/gamepad.h`): the last device that moved owns the pointer — a stick or button on the pad takes it, and the real mouse takes it back when it moves — and the keyboard and mouse buttons still work alongside it. With `off` or no pad nothing changes. Nothing runs in the replay mode; there is no server or companion display yet. The pad's mapping:

  | Input | Tactical cursor mode (default) | Drive mode (Back/Select toggles) |
  |---|---|---|
  | Left stick | move the virtual cursor | move the party leader (left-clicks the ground ahead; formation follows) |
  | Right stick / D-pad | pan the camera continuously while held | pan the camera continuously while held |
  | A | left click at the cursor | activate the highlighted target |
  | B | right click | right click |
  | X | character record (`R`) | character record (`R`) |
  | Y | inventory (`I`) | inventory (`I`) |
  | L1 / R1 | previous / next party member | previous / next party member |
  | L1 + R1 together | tap `H` (Clean HUD) | tap `H` (Clean HUD) |
  | Start | pause (`Space`) | pause (`Space`) |
  | Back/Select | switch to drive mode | switch to tactical cursor mode |
  | LT / RT | zoom out / in (mouse wheel) | zoom out / in (mouse wheel) |
  | LS click (hold) | quick-action radial wheel (left stick picks, release confirms) | same |
  | RS click (hold) | screen radial wheel (left stick picks, release confirms) | same |

  X, Y and L1/R1 inject the game's default keymap keys (`R`, `I`, `1`-`6`); a customised Keymap.ini may move them. A single shoulder waits about 80 ms for the other before cycling the party (or acts at once when released), so the L1+R1 chord is not lost to one shoulder arriving a few frames first. The D-pad and right stick pan the camera with the engine's arrow keys, reported as a held key so the view scrolls continuously. Drive mode only acts while the world screen is the active engine; on any other screen the pad behaves as in tactical mode. In drive mode a cone in front of the leader (the left stick's direction, else the leader's facing) picks the nearest door, container, ground loot, travel or info trigger or non-party sprite within 220 units, or an adjacent one within 56 units, on an explored tile; unfound secret doors, type-0 triggers (traps and script areas) and switched-off triggers are left out. The virtual cursor sits on the picked target and A clicks it, and the picked target is drawn with a ring and a kind prompt (`DOOR`, `CONTAINER`, `LOOT`, `EXIT` for a travel trigger, `LOOK` for an info trigger, `NPC`).

  The wheels are drawn around the screen's centre: the quick-action wheel holds `PAUSE` (`Space`), `REST` (`Z`), `SPECIAL` (`V`), `DIALOG` (`D`), `FORMATION` (`F`), `QUICK SAVE` (`Q`), `SELECT ALL` (`VK_OEM_PLUS`, the `=` key the engine polls) and `TOGGLE AI` (`A`); the screen wheel holds `INVENTORY` (`I`), `CHARACTER` (`R`), `JOURNAL` (`J`), `MAP` (`M`), `SPELLBOOK` (`S`), `OPTIONS` (`O`) and `RETURN` (`G`). The left stick picks the highlighted entry (sticky until you move it again), the released stick click confirms it by injecting that key; releasing without a pick cancels. While a wheel is open the other pad input waits.

  Clean HUD (L1 + R1 together) taps `H` through the same synthetic-key path as the other buttons, so the engine's own checks run in its own update: it hides the toolbar and panels and restores them on the next chord, with the view change that goes with it. If the pad goes away, the keyboard's `H` brings the interface back.

  While a conversation waits for a reply, the virtual cursor jumps to the dialog option list: the left stick or D-pad moves between the options and A confirms the highlighted one, and stepping to an option outside the visible lines scrolls the dialog text to show it. This is active only with `Controller=on`.

  On any other screen with buttons on its active panels (inventory, character record, journal, map, spellbook, options, ...), the pad is a menu focus graph: the focus ring sits on a focusable control and the left stick or D-pad moves it to the nearest control in that direction; A clicks the centre of the focused control through the engine's own click path; B or Back/Select cancels (`Escape`) instead of switching modes. The focus remembers the panel and control id, so it stays on the same control when a button becoming enabled or disabled shifts the list. On these screens the right stick moves a free pointer for what is not a focusable button (the world and area maps, scroll bars, sliders and text lists) and A clicks there until the focus is moved again by the D-pad or left stick. The buttons (A, B, X, Y, L1/R1, Start, LT/RT and the wheels) keep their mapping. The target highlight, the focus ring and the wheels are composed as a `text::Overlay` by `platform/gamepad_overlay.{h,cpp}` — labels in the embedded scalable face, clearing and dirty-uploading only the old and new drawn rectangles — and drawn by the presenter over the finished frame in both backends.

  To test the pad without a physical controller on Windows, [`tools/padsim/`](../tools/padsim/README.md) is a scriptable virtual Xbox 360 pad (ViGEmBus) with screen capture: it drives a normal XInput pad, so the game needs no special code, only `Controller=on`.
- `HD Pack` (optional, an iwd2r key, empty by default) is the HD pack's folder; for the Windows build, a Windows path. `<folder>/movies/<NAME>.mpg` (`INTRO`, `MIDDLE`, `END`; MPEG-1 video with MP2 sound) plays where the original plays `<NAME>.mve`, with the game's own subtitles (`Display Movie Subtitles`) and volume (`Volume Movie`). `<folder>/chapters/<MOSAIC>.png` (`GUICHP0B` to `GUICHP6B`; 8-bit RGB) is shown across the whole window behind the chapter screen's text and buttons. `<folder>/areas/<TILESET>.HDT` (made by `pipeline/pack_areas.py` in [iwd2r-hd-pack](https://github.com/thierbig/iwd2r-hd-pack)) is an area's map at 4x, shown at `World Scale` 2 or more, and at 1 on a screen larger than 800x600; its tiles are read while you play, and a tile that is not there yet is shown as the game has it. The dots at the edge of the unexplored black and over what is out of sight become a smooth shade there. `<folder>/portraits/<NAME>_L.BMP` (420x660, 24-bit, uncompressed) is shown where the game draws its own 210x330 `<NAME>_L`, and `<NAME>_S.BMP` (168x168) where it draws its 42x42 `<NAME>_S`, the party's portraits, at a UI scale above 1; your own portraits (the `portraits` and `override` folders) stay as they are. `<folder>/ui/<NAME>.HDM` and `<NAME>.HDB` (made by `pipeline/pack_ui.py` in the same repository) are the interface at 4x: panels, buttons, icons, the pointer, the stone borders and the map screen's overviews (from `pipeline/overview_maps.py`), shown at a UI scale above 1 under the game's own light. On the map screen the rim of the unexplored part is a soft shade then, and the party's rings are smooth. Each picture that is missing, or that a mod has replaced, is shown as the game has it; `IWD2R_UI_ART_DEBUG=1` lists them on stderr. Files that are missing are skipped, and stderr says at start-up what the pack has. As in the original, a movie can be skipped with Escape or a click once it has been seen.
- Ctrl+Shift+M switches the HD pack's maps while the game runs (`maps: HD` or `maps: original` on stderr). The engine does not see the key.
- Ctrl+Shift+C switches the smooth creatures while the game runs and prints the state on stderr (`creatures: smooth`, and with a pack how many drawings came from it). The engine does not see the key.
- Development aids for the scalable text (environment variables, not INI keys): `IWD2R_TEXT_FONT_<RESREF>=<file.ttf>[@<size factor>]` draws one bitmap font (`IWD2R_TEXT_FONT_NORMAL`, `IWD2R_TEXT_FONT_STONEBIG`, ...) with a TrueType file instead of its bundled face, for comparing candidate faces without a rebuild (stderr names the file it loaded); `IWD2R_TEXT_DEBUG=1` prints one stderr line per font, colour and flags combination the capture sees: the colours it chose, the cap height and baseline it measured, and a sample string.
- The engine's screen must be at least 800x600; anything smaller is refused at start-up with a message.

At 800x600, 1024x768, 1600x1200 and 2048x1536 the layout is the original's (1600 and 2048 draw the UI double size). At any other size the 800x600 UI is centred, one stone frame runs along the screen's edges, the world view fills the whole screen and the world screen's panels sit bottom-centre over it. Override any key for one run with `IWD2R_INI_OVERRIDE="Program Options/Resolution=800"` (entries are `Section/Key=Value`, separated by `;`).

The game window is the engine's screen times `World Scale` (`Scale` unless set); with `Full Screen=1`, or when that is as wide as the desktop (the original's rule), it is letterboxed onto the desktop. Like the original, iwd2r pins itself to one CPU core at start-up, so expect one busy core.

### Reporting a bug

Ctrl+Shift+B opens the bug report on any screen, in a text field and during a film. The game holds still behind it and goes on where it was when the panel closes. Write what happened, press Enter (or `Save report`), and one zip is made: `reports/iwd2r-report-<date>-<time>.zip` in the game's folder. The panel then opens that folder or the page for a new issue on GitHub. Nothing is sent by the game. Tab moves between the text and the buttons, Shift+Enter starts a new line, Esc closes; the text is kept for the next time when nothing was saved.

`Bug Report Key` in `icewind2.ini`'s `[Program Options]` is another key (`Ctrl+Alt+F9`, `F10`), or `off`. A key that types needs Ctrl or Alt.

In the zip:

- `report.txt`: the text, the version and commit, the edition, the packs, the screen, area and game time, the system, the graphics card and presenter, the window and scales, which save it holds, and what the game printed (its start and its last 60,000 characters).
- `picture.png`: the game as it was when the key was pressed, without the panel; half the size when it would be too large for GitHub.
- `mpsave/<name>/`: a save. Unzip it into a game's folder to load it. It is a new one (`000000099-Bug-Report`) when the game can be saved: a game is running, the world or the options are on the screen, and the game's own rules allow it (not in a dialogue, a rest, a film or combat, for example). It is made in `reports/new-save`, never in `mpsave`, and removed again. Otherwise it is the newest save there is, and the report says why. The zip is first written with the newest save and then again with the new one, so there is a report even if saving stops the game.
- `settings.ini`: `[Program Options]` and `[Game Options]` of `icewind2.ini`. The other sections hold multiplayer names and typed cheats and stay out.

The home folder and the account's name are taken out of the texts (`~` and `<name>`). The save and the names of its characters are in the file as they are; the panel says so. When the launcher started the game, what the game printed is read back from its log. Started from a terminal, only the error output is there on Linux and macOS, and nothing on Windows.

### Headless smoke run

It prints a framebuffer hash. The engine writes into the folder it reads (cache, saves, INI), so point it at a copy you can spare rather than the one the tests use; `tools/play.py --linux --headless` below does that for you with a private view of the data.

```
IWD2_DATA=/path/to/a/copy SDL_VIDEO_DRIVER=dummy SDL_AUDIO_DRIVER=dummy IWD2R_SMOKE_FRAMES=300 ./build/linux-gcc/iwd2r
```

## Running through `tools/play.py`

`tools/play.py` builds the engine and runs it with a backup of every INI, a run folder and, on request, scripted or real input. From WSL, one command syncs the working tree to a Windows checkout, builds it with MSVC and opens the game window on the desktop. Each worktree has its own checkout: `%USERPROFILE%\iwd2r-build` for the `first` worktree, `%USERPROFILE%\iwd2r-build-<worktree folder>` for any other, or `$IWD2R_WIN_CHECKOUT` when set:

```
python3 tools/play.py
```

To try it at your desktop resolution with the UI drawn at 2x, the world at 1x, TrueType text and sound:

```
IWD2R_DESKTOP_OK=1 python3 tools/play.py --sound --resolution desktop --scale 2 --set "Program Options/World Scale=1" --set "Program Options/Text Renderer=scalable"
```

`IWD2R_DESKTOP_OK=1` is the opt-in for a window on your desktop: without it `play.py` refuses, because the agents that drive the game run it headless or in a sandbox, where a stray click would land in their run. The run needs the vanilla copy that `python3 tools/oracle.py vanilla` builds from a GOG install (see [Game data](#game-data) below).

An automated check on Linux, headless, driven by an input script that takes screenshots:

```
python3 tools/play.py --linux --headless --script scenarios/options.txt
```

### Options and the run folder

Options are flags, never INI edits: `--windowed` (default) or `--fullscreen`, `--resolution W|desktop` (default 800), `--scale 1|2|3|4|auto` (the `Scale` key), `--set "Section/Key=Value"` for anything else (`--set "Program Options/Height=1080"` for the height), `--frames N`, `--data PATH`, `--shot-presented` (each screenshot also writes `NAME-presented.png`, the frame as the presenter drew it, through `IWD2R_SHOT_PRESENTED`). They reach the engine through `IWD2R_INI_OVERRIDE`. Each run writes `runs/<YYYYMMDD-HHMMSS>/` with `log.txt` (the game's output), the screenshots, `ini-backup/` and `summary.txt`. Every `*.ini` in the install is backed up before the run and restored byte-identical afterwards, also on Ctrl-C, because the engine rewrites `icewind2.ini` on exit. Script commands (`wait`, `click`, `rclick`, `move`, `key`, `type`, `shot`, `quit`, `origin`) are documented in `platform/script.h`; the starter scenarios are in `scenarios/`. Click and move coordinates are in the original's 800x600 UI by default (`origin ui`): at larger sizes the UI is centred, and the engine (or the real-input driver) adds the centring offset, so one scenario clicks the same buttons at every resolution; `origin screen` switches to screen pixels.

### Game data

The game data is a vanilla copy by default, because the project verifies against vanilla first: Linux runs read `${IWD2R_HOME:-~/.local/share/iwd2r}/game` (as `tools/gates.sh` does), and Windows runs (the host build and `--vm windows`) read `%USERPROFILE%\iwd2r-oracle\game` (`$IWD2R_WIN_HOME/iwd2r-oracle/game` from WSL, default `/mnt/c/Users/<your user>`; see `tools/winhome.py`), the verified copy that `python3 tools/oracle.py vanilla` builds and marks with `vanilla.ok`. Make the Linux copy from it with `rsync -a --exclude temp --exclude cache --exclude tempsave --exclude mpsave --exclude ScrnShot /mnt/c/Users/<you>/iwd2r-oracle/game/ ~/.local/share/iwd2r/game/`. When the copy is missing, `play.py` stops and says how to make it. Your own install (for example one with IWD2EE) is never the default: point a run at it with `--data PATH` or `IWD2_DATA`, which take precedence.

`--iwd2ee` plays the IWD2EE build instead, on a copy of your IWD2EE install that it makes itself: see [iwd2ee.md](iwd2ee.md#windows).

### Building the copy from GOG's installers

Without a Windows install, macOS and Linux build the same copy straight from GOG's installers:

```
python3 tools/oracle.py vanilla-gog ~/Downloads/icewind_dale_2_complete_en_v2_01_16618.pkg
python3 tools/oracle.py vanilla-gog "$HOME/Downloads/setup_icewind_dale_2_2.01_fixes_(77030).exe"
```

The `.pkg` needs macOS's `pkgutil`, or `xar`, `gzip` and `cpio`; the Windows installer needs `innoextract` (`brew install innoextract`, `apt install innoextract`) with its `-1.bin` beside it. It writes `${IWD2R_HOME:-~/.local/share/iwd2r}/game` (`--game DIR` for another folder, `--rebuild` to replace the copy), leaves out the installer's redistributables, support files, caches and GOG extras, names the exe `iwd2.exe`, points `icewind2.ini`'s `[Alias]` paths at GOG's install path (the engine re-roots every drive path into the data root, `platform/fs.cpp`) with `Resolution=800`, and writes `vanilla.ok` only after the checks `oracle.py vanilla` makes pass, naming the installer and its SHA-256.

### Desktop runs

A run that would open a window on your desktop (`--windowed`, `--fullscreen`, or a Linux run with a display) refuses unless `IWD2R_DESKTOP_OK=1` is set. Automated runs use `--headless`, `--vm linux` or `--vm windows` instead, so an agent's run never steals focus from you. To play yourself:

```
IWD2R_DESKTOP_OK=1 python3 tools/play.py --windowed --data "/mnt/c/Games/Icewind Dale II" --sound
```

### Real-input runs (`--vm`)

`--vm` runs the same scenario files with genuine operating-system input in an isolated display, so nothing appears on your desktop: mouse and keyboard events travel OS → SDL → window shim → engine, as a player's do, and the in-engine script (`IWD2R_SCRIPT`) stays off.

```
python3 tools/play.py --vm linux --script scenarios/options.txt
python3 tools/play.py --vm linux --suite --jobs 3
python3 tools/play.py --vm all --suite
```

- `--vm linux` builds `linux-gcc`, starts `Xvfb :N` (N from 90 up) at the output size (the requested resolution; its height from `--set "Program Options/Height=H"`, else 4:3 for 800, 1024, 1600 and 2048, else 16:9; `--resolution desktop` is 1920x1080), runs the game windowed on it with the X11 video driver and drives it with xdotool (`tools/realinput.py`). Runs started at the same moment, from one worktree or from several, each get a display of their own: the number is picked and the server started under one lock, `${IWD2R_HOME:-~/.local/share/iwd2r}/xvfb-display.lock`. One-time setup: `sudo apt-get install -y xvfb xdotool imagemagick`.
- `--vm windows` runs each scenario in a fresh Windows Sandbox (`tools/winsandbox.py`, `tools/sandbox/driver.ps1`): the worktree's MSVC build (with the MSVC runtime DLLs copied next to `iwd2r.exe`), a copy of the game data in `%USERPROFILE%\iwd2r-vm\game`: by default the vanilla copy `%USERPROFILE%\iwd2r-oracle\game`, never the install. `%USERPROFILE%\iwd2r-vm\game.source.json` records the source path and the SHA-256 of its `vanilla.ok`; a cache from another source (an older cache copied from the install, a rebuilt vanilla copy, or `--data` pointing elsewhere) is deleted and copied again from scratch, a changed `CHITIN.KEY` of the same source is resynced with rsync, and the check runs before every scenario under the sandbox lock, the copy also holding the vanilla copy's `vanilla.lock`; the source folder is never mapped, networking off. The driver uses `SendInput` and captures the screen with System.Drawing. One-time setup, in an admin PowerShell, then reboot: `Enable-WindowsOptionalFeature -Online -FeatureName Containers-DisposableClientVM -All`. Only one sandbox runs at a time, so `--jobs` does not apply, and each scenario holds `%USERPROFILE%\iwd2r-vm\sandbox.lock`, so a run from another worktree waits.
- `--vm all --suite` runs the suite on Linux, then on Windows when the sandbox is available, and prints both tables.
- `--suite` runs every `scenarios/*.txt`; `--jobs N` (default 1) runs that many Linux scenarios at once, each on its own display and CPU core and in a private view of the install (links to its files, with its own `cache`, `temp`, `tempsave` and INI copies, since parallel games would otherwise race on them); `--timeout S` bounds every scenario, else a scenario's own header line `# timeout: S` (walk_and_talk's is 420), else 180 s. The host waits for the sandbox that long plus 120 s.

How commands map to input: `click`/`rclick`/`move` move the real pointer to the game coordinates (UI coordinates plus the centring offset, times the scale: the window's client area is the game screen scaled up) and press the button for 2 frames; each phase of a click or key (the move, the press, the release) also lasts until the engine has read the mouse buttons again (at most 1 s), because the engine reads only "down" and "pressed since the last read" once per AI update, and a release and the next press with no read between them would look like one press (a lost double click); `key` presses a real key; `type` types real key strokes; `wait N` lasts N/30 s and until the engine has presented N frames, so slow screen loads do not desynchronise the script; `shot NAME` captures the display (`NAME-screen.png`, the OS view with the engine-drawn pointer) and the engine's framebuffer (`NAME.png`), with `--shot-presented` also the presenter's output (`NAME-presented.png`: the window-sized frame after scaling, region composition and the filter; at `Scale=1` with the nearest filter it is byte-identical to `NAME.png` under either presenter); `quit` closes the window as a window manager's close button does (`WM_DELETE_WINDOW` on X11, `WM_CLOSE` on Windows) and confirms the engine's "quit?" message box with Return. The framebuffer shots and frame counts come from a small control channel: with `IWD2R_CONTROL_DIR` set, the engine answers `shot-NAME.req`, `frames.req`, `input.req` (its mouse-button reads) and `state-NAME.req` (a state dump, `checkpoint-NAME.json`) files in that folder once per presented frame and after each mouse-button read; it injects no input. At every `checkpoint NAME` line the drivers ask for that state dump.

What lands in `runs/<YYYYMMDD-HHMMSS>/` (one subfolder per scenario with `--suite`, under `linux/` and `windows/` with `--vm all`): `driver.log` (every action with timestamps), `log.txt` (the game's output), `script.txt`, `actions.json` (the parsed scenario), both kinds of screenshots and `summary.txt`; Linux runs add `xvfb.log` and `ini-backup/`, Windows runs `run.wsb`. A suite writes `suite.txt` with the table (scenario, exit code, duration, screenshot count). The exit code is the game's, 124 on a timeout, or non-zero when the driver failed; a scenario that exits 0 but did not write every `shot NAME` as `NAME.png` (and `NAME-presented.png` with `--shot-presented` on Linux) fails with code 1 and "missing shot NAME", and so does one without a state dump at a checkpoint or whose dumps disagree with `scenarios/NAME.expect.json`: what the original reached at each checkpoint (the screen, the character generation choices, the area, the dialog and the doors), made from the original's replay dumps with `python3 tools/realinput.py expect scenarios/NAME.txt runs/<stamp>/original` (`checkpoints.txt` lists every difference). In Windows Sandbox the driver disables the logon task whose console window took the foreground about 30 s after logon, and fails the run when another process takes the foreground from the game while the scenario runs; Xvfb, the game and the sandbox are closed on every exit path, including Ctrl-C.

### Pending scenarios

`scenarios/pending/` holds scenarios our engine cannot finish yet, such as a milestone's exit scenario before it passes (M3's `first_fight.txt` was one until it matched the original). They are recorded in the original (`python3 tools/oracle.py replay record scenarios/pending/NAME.txt`) and run by path, but `--suite` takes only `scenarios/*.txt`, and the integration gate compares only those. A pending scenario moves to `scenarios/` when it passes, with its `NAME.expect.json`.
