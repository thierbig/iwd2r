# padsim — virtual Xbox 360 controller + screen capture for testing the gamepad work

A small Windows CLI that drives a virtual **Xbox 360 controller** through
ViGEmBus (`Nefarius.ViGEm.Client`) and captures the screen. It is how the
controller work (issue #384, `Controller=on`) is tested: send a sequence of
pad actions, wait, take a screenshot, look at the PNG.

It is test tooling only. Nothing here is part of the iwd2r build, and no game
code knows it exists: the game's SDL3 gamepad code sees an ordinary XInput
controller and reads it the way it reads a physical pad.

## Prerequisites

- Windows with the **ViGEmBus** driver installed (1.21.442 tested; use the
  Nefarius release installer:
  <https://github.com/nefarius/ViGEmBus/releases>). The virtual pad appears as
  `Xbox 360 Controller for Windows` (`VID_045E&PID_028E`).
- **.NET 10 SDK** to build from source, or a published `dist\padsim.exe` (the
  NuGet package `Nefarius.ViGEm.Client` 1.21.256 is restored on publish and
  bundles the ViGEm client DLL).
- For screenshots of the game: the game built and running with
  `Controller=on` in the interactive desktop session.

## Build

From `tools/padsim` (PowerShell or cmd):

```
dotnet publish . -c Release -o dist
```

The build output (`bin\`, `obj\`, `dist\`), logs, `server.ready` and `shots\`
are ignored by git; do not commit them.

## Run

`padsim.cmd` forwards to `dist\padsim.exe`.

```
padsim.cmd status
padsim.cmd "press LS; wait 0.5; shot wheel; release LS; wait 0.4; shot after"
padsim.cmd run demo_w81a.txt
```

A command can run through the persistent named-pipe server `iwd2r-padsim`, or
in **direct mode** in the caller's process when no server is running. Direct
mode can drive the pad, but a screenshot taken from a non-interactive session
(an SSH session 0) will not show the game desktop, so use the server for
screenshots.

Start (or restart) the server in the logged-on user's desktop session:

```
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_padsim_server.ps1
```

It registers the scheduled task `iwd2r-padsim-serve` (interactive logon token,
no time limit) to run `padsim.exe serve` from this directory, waits for
`server.ready`, and prints `padsim.exe status`. The task runs as the logged-on
desktop user (the owner of the interactive `explorer.exe`); set
`PADSIM_USER_SID` to pick another user's SID explicitly. `padsim.cmd stop`
disconnects the virtual pad and stops the server.

Wrappers (all work relative to their own directory):

- `run_padsim_server.ps1` — start/restart the pipe server task.
- `ensure_sim_primary.ps1` — briefly disables physical controller PnP devices
  so the game's 500 ms SDL rescan drops a physical pad and picks the virtual
  one, then re-enables them. Run it if the game bound a physical pad before
  the virtual one connected.
- `pads.ps1` — list present game controllers, XInput child devices, joystick
  OEM names and screens.
- `xinput_slots.ps1` — dump XInput slots 0-3 (`xinput1_4`) and controller
  device names.

## Action grammar

One command per line (or separated by `;`); `#` and `//` start comments.
Both a script file (`padsim.cmd run file.txt` or `padsim.cmd file.txt`) and
inline text work.

| Command | Meaning |
|---|---|
| `connect` / `disconnect` | connect/disconnect the virtual pad (the server connects once at start) |
| `reset` | release all buttons, centre sticks, triggers 0 |
| `press <btn>` / `release <btn>` | hold/release a button |
| `tap <btn> [ms]` | press, wait (default 90 ms), release |
| `stick ls <x> <y>` / `stick rs <x> <y>` | left/right stick axes, −1..1; **+x right, +y down** (screen/SDL convention; `ls 0 1` = pointer down) |
| `trigger lt <0..1>` / `trigger rt <0..1>` | analog triggers (aliases `lt <v>`, `rt <v>`) |
| `wait <seconds>` / `sleep <seconds>` | pause |
| `shot <name>` | bring the game window forward, capture the primary screen → `<shots dir>\<name>.png` (`.png` added if missing) |
| `log <text>` | print a line |
| `status` | server/pad state |

Buttons: `A B X Y` · `LB RB` (aliases `L1 R1`) · `LT RT` · `START` · `BACK` (alias `SELECT`) ·
`LS RS` (aliases `L3 R3`) · `UP DOWN LEFT RIGHT` (aliases `DPADUP DPADDOWN DPADLEFT DPADRIGHT`) ·
`GUIDE`. Every command prints what it did; `ERR ...` and exit code 1 on a bad command.

Example (see `demo_w81a.txt` for the full end-to-end demo):

```
status
press LS; wait 0.5; shot wheel-hold       # quick-action radial wheel
release LS; wait 0.5; shot wheel-released # cancels without a pick
stick ls 0.35 0.15; wait 0.3; stick ls 0 0; wait 0.4; shot stick-moved
press A; wait 0.15; release A; wait 1.2; shot press-a
reset
```

## Screenshots, logs and overrides

By default everything is relative to the `tools/padsim` directory (or
wherever the source / published `dist\` sits):

- `shots\<name>.png` — screenshots from `shot`. Override with
  `PADSIM_SHOTS=<dir>` (or `PADSIM_SHOTS_DIR`). The directory is created if
  missing.
- `padsim.log` — every command (server and client), `server.log` — server
  lifecycle, `server.ready` — written when the server has connected the pad.
  Override the directory for these with `PADSIM_HOME=<dir>`.

## How the pad looks to the game

- The virtual device identifies as `Xbox 360 Controller for Windows` and
  takes XInput slot 0 (`xinput1_4`: slot 0 connected, slots 1-3 empty while
  physical pads are off) and appears to SDL as `XInput Controller #1`.
- `platform/gamepad.cpp` polls `SDL_GetGamepads()` every 500 ms only while it
  has no open pad, and opens the first gamepad it sees. If the game started
  while a physical pad was active, it holds that physical pad and ignores the
  virtual one until the physical pad disconnects. In that case run
  `ensure_sim_primary.ps1` (or turn the physical pad off); the game keeps its
  open virtual pad while `padsim serve` stays connected. SDL index order is
  not guaranteed when both are live; `ensure_sim_primary.ps1` avoids relying
  on it.
- The game needs `Controller=on`; the pad mapping, drive mode, wheels, dialog
  and menu focus are documented in
  [docs/running.md](../../docs/running.md#screen-presenter-and-text-settings).

## Files

- `Program.cs`, `padsim.csproj` — source (`net10.0-windows`, `Nefarius.ViGEm.Client` 1.21.256)
- `padsim.cmd` — wrapper for `dist\padsim.exe` (`padsim.cmd status`, `padsim.cmd run demo_w81a.txt`)
- `run_padsim_server.ps1` — start/restart the desktop-session pipe server task
- `ensure_sim_primary.ps1` — drop a physical pad binding if the game is stuck on it
- `pads.ps1`, `xinput_slots.ps1` — device/slot inventory helpers
- `demo_w81a.txt` — end-to-end demo script from the original controller test pass
