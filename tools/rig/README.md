# Replay captures on a two-host rig

`tools/oracle.py replay record|compare` drives both sides of a replay on one
Windows machine through WSL: it converts paths with `wslpath`, writes the
sandbox `.wsb` with `/mnt/c` host folders and runs our side as a Linux
executable beside it. That needs a Windows host with a WSL distribution and
the repository checked out inside it.

When the Windows host has no WSL, the two halves can still run, on two hosts:
the **Windows host** records the original in Windows Sandbox, and the **Linux
host** replays the scenario in our engine and compares the state dumps.
`tools/rig/replay.py` is that split:

```
# on the Windows host (MSVC build present)
python tools/rig/replay.py record --tree C:\wt\s218-replay \
    --scenario scenarios/walk_and_talk.txt --out C:\replay\runs\walk

# copy C:\replay\runs\walk\results\replay\* to the Linux host as
# /data/replay-runs/walk/original/, then
python tools/rig/replay.py compare --run /data/replay-runs/walk \
    --scenario walk_and_talk
```

## What each half does

`record` mirrors the sandbox branch of `oracle.record_original`: it builds a
fresh `.wsb` (build and tools mapped read-only, the game copy and the results
writable), writes `tools/sandbox/replay-driver.ps1` and its `config.json`,
stages the host's 32-bit DirectPlay files for the driver to install in the
sandbox, starts Windows Sandbox, waits for the driver's `done.txt`, closes the
sandbox and reports the injector's exit code and the recorder's status line.
The recorder's dumps land in `<out>/results/replay/`.

`compare` mirrors `oracle.run_ours` and `oracle.compare_checkpoints` /
`oracle.compare_frames`: it runs our Linux engine headless over the same
scenario with the same seed and dump interval, then compares every checkpoint
and periodic dump in `<run>/original/` with ours in `<run>/ours/`.

`record --probe FIRST-LAST` turns on the state probe
(`platform/replay_probe.h`, docs/rand-trace.md) for those frames, as
`IWD2R_PROBE` does for `oracle.py`'s recorder: `probe.txt` lands beside the
dumps with each frame's objects, positions, destinations and path nodes, and
`compare` plots our side's the same way when its `IWD2R_PROBE` is set, so the
two can be diffed. Use it when a dump field narrows a divergence to a walk
but not to the path the sprite took.

## Scenario header directives

Both halves honour the scenario header directives `oracle.py` reads (the
parser is `tools/realinput.py`), so a fixture-based scenario runs on the rig
the same way it does through `oracle.py`:

- `# fixtures: chr/X.CHR:0X.CHR[, ...]` stages each CHR into the game copy's
  `Characters` folder before the launch and puts the folder back afterwards:
  a file the copy already had under the alias gets its prior bytes back, and
  an alias the copy did not have is removed, together with whatever the run
  itself exported under that name. The path is relative to the `scenarios`
  root; the name after the colon is the alias both engines see in chargen's
  import list, so it has to sort ahead of the folder's real entries. `record`
  stages into the `--game` copy, `compare` into the `--home` oracle copy.
- `# cheats: 1` sets `[Game Options] Cheats=1` in the copy's `icewind2.ini`
  for the run, then restores the prior value (only that key, so the run's own
  INI write-back survives). `# cheats: 0` and no line at all leave the INI as
  the run prepared it.
- `# auto-pause: N` sets `[Game Options] Auto Pause State=N` and
  `Auto Pause Center=1` in the copy's `icewind2.ini` for the run and restores
  the two prior values afterwards. A scenario that clicks while Enemy Sighted
  or Attacked pauses the game (`# auto-pause: 547` is the state
  `first_fight` was recorded with) needs it: the stock GOG INI has no
  auto-pause bits set.

A header naming a fixture that is not a file, junk after `# cheats:`, two
fixtures staged under one name, or a copy whose INI has no `[Game Options]`
section is an error before the run touches anything; the run half's staging
is undone in a `finally`, a killed recording included.

## Prerequisites

Windows host:

- Visual Studio Build Tools with the x86 toolset (the project's
  `windows-msvc-x86` preset) and the replay targets built:

      cmake --preset windows-msvc-x86
      cmake --build --preset windows-msvc-x86 --target iwd2r_injector iwd2r_recorder

- Windows Sandbox and DirectPlay enabled (Windows Features: Containers-
  DisposableClientVM and Legacy Components/DirectPlay). The host's 32-bit
  `dplayx.dll` and friends are copied into the sandbox by the driver.
- A verified vanilla copy (its `iwd2.exe` MD5 is the one
  `oracle/loader/vanilla.json` records, `vanilla.ok` marker present). It is
  copied once to the writable game folder of `--game`; later runs only rewrite
  the copy's `icewind2.ini` (windowed, 800, muted).

Linux host:

- The engine built at `build/linux-gcc/iwd2r` (or pass `--exe`).
- The data home: `--home` holds `iwd2r-oracle/game` (a copy of the vanilla
  game with a valid `vanilla.ok`). `--win-home` is that folder's parent,
  because `tools/oracle.py` computes `ORACLE_DIR` from it at import time.

## Things a WSL-less rig has to do itself

- **Windows Sandbox will not start from an SSH session.** SSH lands in session
  0 and the sandbox needs the interactive console session, so `record`
  registers a one-shot scheduled task with an interactive logon token
  (`-LogonType Interactive`) and starts it; the sandbox then appears in the
  logged-on user's session. Pass `--user` if the token's user is not the one
  logged on.
- **The sandbox image has no Visual C++ runtime.** `injector.exe` exits with
  `STATUS_DLL_NOT_FOUND` (`0xC0000135`) without it, so `record` copies the x86
  runtime DLLs from the host's `SysWOW64` beside the build artifacts
  (`--no-deploy-runtime` skips it).
- **One sandbox at a time.** Two recordings cannot share the host's DirectPlay
  staging or the sandbox boot; `record` refuses to start while one is running
  and closes the sandbox when the driver is done.
- **The game INI's `[Alias]` paths must name the game copy**, which is also
  the path it has inside the sandbox, so the copy's INI is rewritten when it
  is made (`--install-hint` names the path it came from).
- **Every mapped `HostFolder` must be on `C:`.** A `.wsb` with any
  `HostFolder` on `D:` starts the sandbox and then silently never runs the
  `LogonCommand`, so `record` waits for a `done.txt` that never appears.
  Building under `D:\Work` is fine; only the sandbox mappings have to be on
  `C:`.
- **A wedged sandbox leaves an orphan `vmmemWindowsSandbox`** that
  `taskkill` cannot kill (no process to target from the host). Recover with
  an elevated scheduled task (`-RunLevel Highest`) running
  `C:\Windows\System32\hcsdiag.exe kill <id>` (`hcsdiag list` names the id);
  a plain non-elevated `hcsdiag` run is refused.

## Verification

The split was checked on the project's rig (Windows host + Linux host) with
`replay_click`, `world_entry`, `walk_and_talk` and `first_fight`: every
checkpoint and every periodic dump compared equal on the two sides
(`walk_and_talk` 154/154 frame dumps including the `door_open` checkpoint at
frame 4644, `first_fight` 190/190 including `fight_done` at frame 5729).
