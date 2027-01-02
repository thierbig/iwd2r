# The launcher

One program that installs iwd2r and starts it. It finds the player's Icewind Dale II, copies it (the original is only read), and from then on it is the program to start: Play, Update, Settings, Repair. The design and the order of work are in [docs/superpowers/specs/2026-12-26-iwd2r-launcher-design.md](../docs/superpowers/specs/2026-12-26-iwd2r-launcher-design.md); updates and the HD pack's download wait for the first release. Icewind Dale II: Enhanced Edition (IWD2EE; the window says "the Enhanced Edition" for short) can be installed when the game program was built with it (`-DIWD2R_IWD2EE=ON`, the `*-iwd2ee` presets).

```
cmake -B build/linux-gcc -DIWD2R_LAUNCHER=ON     # with your usual options
cmake --build build/linux-gcc --target iwd2r iwd2r-launcher iwd2r_launcher_tests
"build/linux-gcc/Icewind Dale II Resurrected"
```

It expects the game program (`iwd2r`, `iwd2r.exe`) beside itself, and with IWD2EE also the `iwd2ee` folder the build puts there.

On Windows: `cmake --preset windows-msvc-x64 -DIWD2R_LAUNCHER=ON`, then the same targets with `--build --preset windows-msvc-x64`. With the option on, both programs carry Microsoft's runtime in them, so a player needs `iwd2r-launcher.exe`, `iwd2r.exe` and, for IWD2EE, the `iwd2ee` folder, and nothing else.

| Command | What it does |
|---|---|
| `Icewind Dale II Resurrected` | opens the window |
| `--folder DIR` | uses DIR as iwd2r's folder this time |
| `--unattended FILE` | does the same work without a window, see below |
| `--pictures DIR [SCALE [least]]` | draws every page with made-up content to DIR as PNG files, without a window; `least` takes the smallest window. The pictures on the pages are screenshots of iwd2r in `app/art`, built into the program |

## Where things are

| Folder | |
|---|---|
| `core/` | everything the launcher does; no window, no SDL |
| `app/` | the window: `app` is the pages, `theme` the look, `worker` the second thread |
| `tests/` | run on a small made-up game; `ctest -R "launcher: "` |

A download shows only the launcher; the game program and everything else lie in `program` beside it. On a Mac it is an app in a disk image (`tools/release_pack.py image`), with `program` in `Contents/Resources`; updates come as the archive, go to `versions` like everywhere, and leave the app as it is. iwd2r's folder is `iwd2r data` beside the launcher, with the game copies and the HD pack in it. Where that can't be (no right to write there, a temporary folder, OneDrive, inside a game or a macOS program) it is `%LOCALAPPDATA%\iwd2r`, `~/.local/share/iwd2r-launcher` or `~/Library/Application Support/iwd2r`. `location.json` there names the folder in use, so that a launcher unpacked elsewhere finds it (`ChooseRoot`).

| In it | |
|---|---|
| `games/vanilla/` | the copy of the game |
| `games/vanilla.files` | the size, time and SHA-256 of every copied file, written as the copy goes; it is how a copy goes on after a stop and how Repair knows what is damaged |
| `games/iwd2ee/`, `games/iwd2ee.files` | the same for IWD2EE |
| `games/vanilla-mods/`, `games/iwd2ee-mods/` | the same again with the player's mods in it, built by Apply; the ones without mods stay clean. `.new` beside it while it is made, `.old` while they change places |
| `mods/<name>/` | the mods that were added: `files/` as unpacked, `mod.json` with what was read from them |
| `mods.json` | the list of mods of each game: order, on or off, choices, answers to installers' questions |
| `games/iwd2ee.new/` | IWD2EE's copy while it is made; it gets its name when everything in it is right |
| `downloads/` | IWD2EE and WeiDU as they were fetched, and the list of IWD2EE's parts |
| `packs/hd/`, `packs/creatures/` | the HD pack's parts, as the game reads them; `packs/<part>.json` lists what is in one |
| `packs/new/` | a part's new files until all of them are here |
| `downloads/gog/` | the game out of GOG's installer for Windows, on a Mac (`core/gog_installer`, `tools/innoextract.sh`); it stays, as the player's game that Repair reads |
| `versions/0.1.0/` | the game programs, one folder per version, each with its `iwd2ee` folder; the played one and the one before it are kept. A released one also has its launcher and its signed list of files, `iwd2r-release.txt` |
| `versions/0.2.0.new/` | the next version until every file in it is checked |
| `launcher-try.json` | there while a newer launcher takes over, see Updates |
| `state.json`, `settings.json` | what is installed and how the last run ended; the player's settings |
| `facts.json` | the answer to "May iwd2r tell us what you play with?", the random number and the last day something was sent, see Facts |
| `achievements.txt` | the achievements the player earned, for all games together. The game writes it, when its option is on, where `IWD2R_ACHIEVEMENTS` says; the launcher only reads it. It is never sent. Uninstall leaves it there when the saves are kept |
| `logs/`, `reports/` | what the game and IWD2EE's installer printed; saved crash reports |

The settings are written into the copy's `icewind2.ini` before each start. Options the launcher doesn't know are left alone.

## IWD2EE

It is installed on a clean copy of the game, with `iwd2.exe` in it because the installer patches that file. An install that has IWD2EE already is copied as it is instead.

- IWD2EE's final release (`60de546`) comes from [RedChimera's page](https://github.com/RedChimera/IWD2EE), its installer WeiDU 251 from [WeiDU's](https://github.com/WeiDUorg/weidu). The window names both, with IWD2EE's authors, wherever it offers or fetches them. `PinnedSources` in `core/iwd2ee.cpp` has the size and SHA-256 of each; another file is thrown away and never unpacked or run. GitHub packs IWD2EE's archive itself and may do it differently one day, so its content has a hash too (`ModContent`: every file's name, size and SHA-256): an archive with other bytes is used when all its files are the known ones. A file the player puts into `downloads/` himself is used when it is the right one.
- `core/download` goes on where an earlier try stopped, if the server can; `core/http` uses WinHTTP on Windows and the system's libcurl elsewhere. `core/unzip` refuses links, doubles and names that lead out of the folder.
- WeiDU installs the parts of `kIwd2eeParts` that are recommended or that the player picked, 5 to 20 minutes. It has no keyboard, so it can't wait for one, and it ends when the launcher stops or ends. Its `WeiDU.log` must then hold exactly the asked parts, in order. Not on Windows: line ends without `\r` in the mod's texts, `Override` renamed to `override`, and the `Shaders` folder copied, which the mod does with a Windows command.
- Stopped or failed halfway, `iwd2ee.new` is thrown away at the next start of the installation; the downloads stay. Installing it again makes a new copy first, brings the saves, characters and settings over and then takes the old one's place.
- Repair fetches what IWD2EE left alone from the player's game. For the rest it offers to install IWD2EE again.

## Mods

Any WeiDU mod for Icewind Dale II can be added: a `.zip`, an `.iemod`, its folder, its `.tp2`, or its page on GitHub. None is shipped. The design is in [docs/superpowers/specs/2026-12-30-launcher-mods-design.md](../docs/superpowers/specs/2026-12-30-launcher-mods-design.md).

- `core/mod_info` reads the script, WeiDU's list of the choices and the `.ini` that authors write for Project Infinity (name, author, order). `core/mods` keeps the mods and the lists, `core/github` finds a mod's newest release without a key, `core/mod_share` writes and reads a list for other players.
- Nothing changes until Apply (`core/modded`). It copies the game without mods to `.new`, installs the mods there one after the other (`core/mod_install`), brings the saves and then lets the new game take the old one's place. A stop, a failure or a power cut leaves the game that was there. New mods at the end of the list go on top of a copy of the game with mods, except on IWD2EE, whose patch for other mods has to come last.
- Each mod runs alone, with WeiDU's language and choices given on its command line. An installer that prints nothing, runs nothing and reads or writes nothing for a second waits for an answer: the window shows its text with a field, and the answer is kept in the list.
- A mod counts as installed only when WeiDU's own `WeiDU.log` says so. What a mod left out by itself is told with its reason.
- Not on Windows: the mods' Windows helpers don't run, so a part that needs one may fail. `oggdec`, which most of them use for sounds, is the launcher itself under another name (`core/oggdec`); the rest of the changes are those for IWD2EE.
- Mods are programs of strangers. The window says so before the first one; archives with links or names that lead out of the folder are refused, and only `http` and `https` addresses are opened.

## Updates

Each release brings one ZIP file per system and `iwd2r-release.txt`: the version, the save format, what changed, and every file with its size and SHA-256, signed with our key (Ed25519). `core/release.h` describes it. Nothing is read from it before the signature is verified, and nothing is used that isn't on it, byte for byte.

- The public half of the key is `IWD2R_RELEASE_KEY` in `CMakeLists.txt`. The owner keeps the private half outside of the repository. A build without a key looks for nothing and says so.
- At the start the launcher asks for `releases/latest/download/iwd2r-release.txt` on GitHub, on a thread of its own: Play works at once. It asks again every hour while the start page is open and nothing else goes on, for the HD pack too. The request holds nothing but the address. Settings can switch it off.
- A version older than the newest installed one is never offered, signed or not.
- An update goes to `versions/<version>.new/`, is checked there, gets its name, and is played as soon as `state.json` names it. An end between any two of these steps leaves the old version. It needs the locks of both games, so nothing changes while one runs.
- A released version is compared with its list before each start. A damaged one isn't started; it can be fetched again, or the player goes back. Repair checks it too.
- **Go back** changes to the other version that is kept, and forward again. It warns when the two write different save formats: `kSaveFormat` in `core/save_format.h`, to be raised in the change that makes older versions unable to load the new saves.
- The launcher never overwrites itself. A released version has a launcher in its folder; an older launcher that is started checks it and lets it take over (`core/handover`). When the new one opens no window twice in a row, the older one stays. After an update the launcher starts again by itself, so the new one takes over at once; it waits for a download of the HD pack and for the start page.

`tools/release_pack.py` packs and signs; its first lines say how. `.github/workflows/release.yml` runs it on GitHub and leaves a draft.

For a try, build with a key of your own and `-DIWD2R_RELEASE_URL=http://127.0.0.1:8000/releases`, and serve `latest/download/iwd2r-release.txt` and `download/v<version>/<archive>` there.

## The HD pack

Why it is done this way is on one page, [docs/launcher-hd-pack.md](../docs/launcher-hd-pack.md); `core/pack.h` describes the files.

- The player picks parts: maps, creatures, interface, portraits, chapter screens, movies, AI voices (a part can be optional: left out unless marked; the voices were in pack 5). A signed index says what there is, a list per part names each file with its hash and its place in a bundle, and the launcher asks for exactly the bytes it lacks. So an update is only what changed.
- `IWD2R_PACK_URL` in `CMakeLists.txt` is a **placeholder** until the pack is out, and `IWD2R_PACK_KEY` is empty, which means the releases' key. As long as the address or the key is missing, the launcher asks nobody and says that the pack comes with the first release.
- It is fetched while everything else works, also while a game runs. A part that is complete goes in when no game runs, before the next Play at the latest, and always as a whole: `HdPack::PlaceOne` can be stopped at any point and done again.
- With the first part in place the launcher turns on what the pack needs to be seen (`Settings::TurnOnHd`); after that the player's choices stay. Settings can switch the pack off.
- HD maps and creatures need `World Scale` 2, so 1600 x 1200 or more. The pack's page says so on a smaller screen.
- Repair reads every file of the pack, takes damaged ones away and leaves it to the download to bring them again.

`pipeline/pack_release.py` in [iwd2r-hd-pack](https://github.com/thierbig/iwd2r-hd-pack) makes the files. For a try, let it pack and sign with a key of your own, start `pack_release.py serve`, and build with `-DIWD2R_PACK_KEY=<public key> -DIWD2R_PACK_URL=http://127.0.0.1:8000/releases`.

## Facts

A player can let us know once a day what he plays with: versions, parts, mods, and how far the newest saves are. [docs/telemetry.md](../docs/telemetry.md) says it for players, [server/facts](../server/facts) takes it in.

- `IWD2R_FACTS_URL` is the address, https only. It is empty by default, and then there is no question, no switch and no sending. `http://127.0.0.1:<port>/facts` works too, for a try with `npx wrangler dev` or a server of your own.
- `Launcher::BeginFacts` sends once a day at most and only after a yes: right after it, and then at the starts. The day is noted before the sending, so a failure waits for the next day too. It runs on a thread of its own, gives up after 10 seconds and says nothing. `--unattended` never asks and never sends.
- `core/facts` makes the text, and the window shows the same one. It reads chapter, hours, classes and levels from a save's `ICEWIND2.GAM` with every offset checked, and never the names. The difficulty isn't in a save; it comes from that copy's `icewind2.ini`.
- A mod is named only when the launcher fetched it from its page on GitHub itself. All others are counted.
- `tests/test_facts.cpp` lists every field: a new one fails there until it is added, and the server refuses fields it doesn't know.

## Unattended

The answers file is a JSON object. `do` lists the steps in order; the other answers are optional.

| Answer | |
|---|---|
| `do` | any of `find`, `check`, `parts` (lists IWD2EE's), `install`, `settings`, `repair`, `play`, `report`, `look` (for a newer version), `update` (fetches it, if there is one), `switch` (to the other version that is kept), `pack-look` (what the HD pack has), `pack` (fetches its parts or brings them up to date), `pack-remove`, `pack-check`, `mods-add`, `mods-set`, `mods-sort`, `mods-list`, `mods-remove`, `mods-apply`, `mods-take-away` (removes the game with mods) |
| `mods_add`, `mods_remove` | files, folders or GitHub addresses to add; names of mods to remove |
| `mods` | the list for `mods-set`, in order: `[{ "id": "merchant", "on": true, "choices": [0] }]` |
| `answers` | what to answer when installers ask, in order |
| `pack` | the HD pack's parts for these steps, `["maps", "creatures"]`; those that are there without it |
| `folder` | iwd2r's folder |
| `game` | the player's game, GOG's installer for Windows where the launcher can unpack it, or `auto` (the default) to look for it |
| `play` | what to install, repair or start: `vanilla` (the default), `iwd2ee` or `both`, one after the other; `vanilla-mods` and `iwd2ee-mods` for the games with mods |
| `parts` | IWD2EE's parts by number; the recommended ones without it |
| `again` | `true` makes a finished IWD2EE copy anew, with these parts |
| `bring_saves`, `allow_mods` | `true` for yes |
| `settings` | `resolution` (`desktop` or `1920x1080`), `full_screen`, `ui_size` (`auto` or 1 to 4, also `1.5`), `world_size`, `use_pack`, `hd_pack`, `creature_pack` (folders of your own instead of the fetched ones), `short_music_pauses`, `mute_in_background`, `highlight_key`, `main_menu` (our own start screen: `auto`, with the HD pack; `new`, always; `original`, never), `new_chapters` (the pack's chapter films), `smooth_creatures`, `smooth_motion`, `v_sync`, `follow_camera`, `health_bars`, `spell_area`, `grey_pause`, `creature_outline` (`off`, `pointed` or `all`), `space_continues`, `portrait_status`, `quick_saves` (how many are kept, 1 to 10; 0 is off), `quest_journal`, `journal_popup`, `number_details`, `compare_items`, `achievements`, `lighting`, `lighting_strength` (0 to 100), `zoom`, `quest_xp` (left out: as the game has it), `heart_of_fury` (new games only), `cheats` (Ctrl+Tab opens the console), `game_speed` (the game's steps a second, 10 to 60, usually 30), `sound`, `volumes`, `auto_pause`, `look_for_updates`; the same names as in `settings.json` |
| `program` | the game program, when it isn't beside the launcher |
| `screen` | the desktop's size, `1920x1080`, when nothing can be asked |
| `save_report` | saves a report when `play` ends in a crash |
| `test` | `free_space` and `stop_after_bytes`, to act out a full disk and a stop; `iwd2ee` and `weidu` with `url`, `size`, `sha256`, for a server of your own; `releases` with `url` and `key` for updates, `pack` with the same for the HD pack |

```json
{ "folder": "/tmp/iwd2r-try", "do": ["install", "play"], "settings": { "resolution": "1280x720", "full_screen": false } }
```

It prints one line per event, the last one `result: <code> <sentence>`. The exit code is 0 when every step worked, 2 for a bad answers file and 1 for anything else.
