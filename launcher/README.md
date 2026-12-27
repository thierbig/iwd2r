# The launcher

One program that installs iwd2r and starts it. It finds the player's Icewind Dale II, copies it (the original is only read), and from then on it is the program to start: Play, Settings, Repair. The design and the order of work are in [docs/superpowers/specs/2026-12-26-iwd2r-launcher-design.md](../docs/superpowers/specs/2026-12-26-iwd2r-launcher-design.md); updates, the HD pack download and IWD2EE aren't there yet.

```
cmake -B build/linux-gcc -DIWD2R_LAUNCHER=ON     # with your usual options
cmake --build build/linux-gcc --target iwd2r iwd2r-launcher iwd2r_launcher_tests
build/linux-gcc/iwd2r-launcher
```

It expects the game program (`iwd2r`, `iwd2r.exe`) beside itself.

On Windows: `cmake --preset windows-msvc-x64 -DIWD2R_LAUNCHER=ON`, then the same targets with `--build --preset windows-msvc-x64`. With the option on, both programs carry Microsoft's runtime in them, so a player needs `iwd2r-launcher.exe` and `iwd2r.exe` and nothing else.

| Command | What it does |
|---|---|
| `iwd2r-launcher` | opens the window |
| `--folder DIR` | uses DIR as iwd2r's folder this time |
| `--unattended FILE` | does the same work without a window, see below |
| `--pictures DIR [SCALE]` | draws every page with made-up content to DIR as PNG files, without a window |

## Where things are

| Folder | |
|---|---|
| `core/` | everything the launcher does; no window, no SDL |
| `app/` | the window: `app` is the pages, `theme` the look, `worker` the second thread |
| `tests/` | run on a small made-up game; `ctest -R "launcher: "` |

iwd2r's folder is `%LOCALAPPDATA%\iwd2r`, `~/.local/share/iwd2r-launcher` or `~/Library/Application Support/iwd2r`. If the player picks another one, `location.json` there names it.

| In it | |
|---|---|
| `games/vanilla/` | the copy of the game |
| `games/vanilla.files` | the size, time and SHA-256 of every copied file, written as the copy goes; it is how a copy goes on after a stop and how Repair knows what is damaged |
| `versions/0.1.0/` | the game programs, one folder per version |
| `state.json`, `settings.json` | what is installed and how the last run ended; the player's settings |
| `logs/`, `reports/` | what the game printed; saved crash reports |

The settings are written into the copy's `icewind2.ini` before each start. Options the launcher doesn't know are left alone.

## Unattended

The answers file is a JSON object. `do` lists the steps in order; the other answers are optional.

| Answer | |
|---|---|
| `do` | any of `find`, `check`, `install`, `settings`, `repair`, `play`, `report` |
| `folder` | iwd2r's folder |
| `game` | the player's game, or `auto` (the default) to look for it |
| `play` | what to install; only `vanilla` yet |
| `bring_saves`, `allow_mods` | `true` for yes |
| `settings` | `resolution` (`desktop` or `1920x1080`), `full_screen`, `ui_size`, `world_size`, `hd_pack`, `creature_pack`, `smooth_creatures`, `sound`, `volumes`, `auto_pause`; the same names as in `settings.json` |
| `program` | the game program, when it isn't beside the launcher |
| `screen` | the desktop's size, `1920x1080`, when nothing can be asked |
| `save_report` | saves a report when `play` ends in a crash |
| `test` | `free_space` and `stop_after_bytes`, to act out a full disk and a stop |

```json
{ "folder": "/tmp/iwd2r-try", "do": ["install", "play"], "settings": { "resolution": "1280x720", "full_screen": false } }
```

It prints one line per event, the last one `result: <code> <sentence>`. The exit code is 0 when every step worked, 2 for a bad answers file and 1 for anything else.
