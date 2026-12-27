# The launcher

One program that installs iwd2r and starts it. It finds the player's Icewind Dale II, copies it (the original is only read), and from then on it is the program to start: Play, Settings, Repair. The design and the order of work are in [docs/superpowers/specs/2026-12-26-iwd2r-launcher-design.md](../docs/superpowers/specs/2026-12-26-iwd2r-launcher-design.md); updates and the HD pack download aren't there yet. IWD2EE can be installed when the game program was built with it (`-DIWD2R_IWD2EE=ON`, the `*-iwd2ee` presets).

```
cmake -B build/linux-gcc -DIWD2R_LAUNCHER=ON     # with your usual options
cmake --build build/linux-gcc --target iwd2r iwd2r-launcher iwd2r_launcher_tests
build/linux-gcc/iwd2r-launcher
```

It expects the game program (`iwd2r`, `iwd2r.exe`) beside itself, and with IWD2EE also the `iwd2ee` folder the build puts there.

On Windows: `cmake --preset windows-msvc-x64 -DIWD2R_LAUNCHER=ON`, then the same targets with `--build --preset windows-msvc-x64`. With the option on, both programs carry Microsoft's runtime in them, so a player needs `iwd2r-launcher.exe`, `iwd2r.exe` and, for IWD2EE, the `iwd2ee` folder, and nothing else.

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
| `games/iwd2ee/`, `games/iwd2ee.files` | the same for IWD2EE |
| `games/iwd2ee.new/` | IWD2EE's copy while it is made; it gets its name when everything in it is right |
| `downloads/` | IWD2EE and WeiDU as they were fetched, and the list of IWD2EE's parts |
| `versions/0.1.0/` | the game programs, one folder per version, each with its `iwd2ee` folder |
| `state.json`, `settings.json` | what is installed and how the last run ended; the player's settings |
| `logs/`, `reports/` | what the game and IWD2EE's installer printed; saved crash reports |

The settings are written into the copy's `icewind2.ini` before each start. Options the launcher doesn't know are left alone.

## IWD2EE

It is installed on a clean copy of the game, with `iwd2.exe` in it because the installer patches that file. An install that has IWD2EE already is copied as it is instead.

- IWD2EE's final release (`60de546`) comes from [RedChimera's page](https://github.com/RedChimera/IWD2EE), its installer WeiDU 251 from [WeiDU's](https://github.com/WeiDUorg/weidu). The window names both, with IWD2EE's authors, wherever it offers or fetches them. `PinnedSources` in `core/iwd2ee.cpp` has the size and SHA-256 of each; another file is thrown away and never unpacked or run. GitHub packs IWD2EE's archive itself and may do it differently one day, so its content has a hash too (`ModContent`: every file's name, size and SHA-256): an archive with other bytes is used when all its files are the known ones. A file the player puts into `downloads/` himself is used when it is the right one.
- `core/download` goes on where an earlier try stopped, if the server can; `core/http` uses WinHTTP on Windows and the system's libcurl elsewhere. `core/unzip` refuses links, doubles and names that lead out of the folder.
- WeiDU installs the parts of `kIwd2eeParts` that are recommended or that the player picked, about 20 minutes. It has no keyboard, so it can't wait for one, and it ends when the launcher stops or ends. Its `WeiDU.log` must then hold exactly the asked parts, in order. Not on Windows: line ends without `\r` in the mod's texts, `Override` renamed to `override`, and the `Shaders` folder copied, which the mod does with a Windows command.
- Stopped or failed halfway, `iwd2ee.new` is thrown away at the next start of the installation; the downloads stay. Installing it again makes a new copy first, brings the saves, characters and settings over and then takes the old one's place.
- Repair fetches what IWD2EE left alone from the player's game. For the rest it offers to install IWD2EE again.

## Unattended

The answers file is a JSON object. `do` lists the steps in order; the other answers are optional.

| Answer | |
|---|---|
| `do` | any of `find`, `check`, `parts` (lists IWD2EE's), `install`, `settings`, `repair`, `play`, `report` |
| `folder` | iwd2r's folder |
| `game` | the player's game, or `auto` (the default) to look for it |
| `play` | what to install, repair or start: `vanilla` (the default), `iwd2ee` or `both`, one after the other |
| `parts` | IWD2EE's parts by number; the recommended ones without it |
| `again` | `true` makes a finished IWD2EE copy anew, with these parts |
| `bring_saves`, `allow_mods` | `true` for yes |
| `settings` | `resolution` (`desktop` or `1920x1080`), `full_screen`, `ui_size`, `world_size`, `hd_pack`, `creature_pack`, `smooth_creatures`, `sound`, `volumes`, `auto_pause`; the same names as in `settings.json` |
| `program` | the game program, when it isn't beside the launcher |
| `screen` | the desktop's size, `1920x1080`, when nothing can be asked |
| `save_report` | saves a report when `play` ends in a crash |
| `test` | `free_space` and `stop_after_bytes`, to act out a full disk and a stop; `iwd2ee` and `weidu` with `url`, `size`, `sha256`, for a server of your own |

```json
{ "folder": "/tmp/iwd2r-try", "do": ["install", "play"], "settings": { "resolution": "1280x720", "full_screen": false } }
```

It prints one line per event, the last one `result: <code> <sentence>`. The exit code is 0 when every step worked, 2 for a bad answers file and 1 for anything else.
