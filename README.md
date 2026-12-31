# Icewind Dale II Resurrected

Icewind Dale II Resurrected, iwd2r for short, is a source recovery of the Icewind Dale II engine: the original `iwd2.exe` (v2.01) turned back into C++ that builds natively on Linux, Windows and macOS (Apple silicon). The recovered code is checked against the original exe function by function: oracle cases call the original's code and ours with the same inputs, replays compare both games' state at every checkpoint, Frida traces and an x86 emulator run the two side by side. It contains no game data; you bring your own copy of the game.

**[Website](https://iwd2r.com/)** · **[Discord](https://discord.gg/Mx89wss4ZY)** (the `iwd2r` channel)

[![The same moment in Targos: the original look on the left of the moving line, iwd2r with the HD pack on the right](https://raw.githubusercontent.com/thierbig/iwd2r-hd-pack/main/pack/review/readme/compare.webp)](https://github.com/thierbig/iwd2r-hd-pack/blob/main/pack/review/readme/original-vs-hd.mp4)

*Both sides are iwd2r: the original look on the left of the line, the [HD pack](https://github.com/thierbig/iwd2r-hd-pack) (in the making) on the right. [Download the one-minute video](https://github.com/thierbig/iwd2r-hd-pack/blob/main/pack/review/readme/original-vs-hd.mp4?raw=true) (9 MB), or see [more pictures](#how-it-looks).*

## One key between 2002 and today

[![A key goes down and the whole picture switches between the original's look and HD](https://raw.githubusercontent.com/thierbig/iwd2r-hd-pack/main/pack/review/readme/one-key.webp)](docs/running.md)

Press the **Insert** key while you play, and the whole game switches back to how it looked in 2002: maps, creatures, portraits, menus and text, on every screen, even in the middle of a fight. Press it again and you are back in HD. Nothing else changes, and the key can be set to another one (`Classic Look Key` in `icewind2.ini`).

<!-- The three percentages below repeat the generated Recovery status block further down; update them when `tools/re_status.py compute` changes that block. -->

| Code recovered | Functions recovered | Verified against the original | Scenarios matched |
|---|---|---|---|
| **95.9%** of the code bytes | **87.5%** (7,792 of 8,903) | **85.5%** (7,614 functions) | 43 |

As of 2026-12-28. What each number counts is under [Recovery status](#recovery-status). "Verified" means a case ran the original's code against ours; the other recovered functions rest on a reading of the disassembly so far.

## Play it now

You need your own **Icewind Dale II** (GOG v2.01), unmodded for now. From Linux or WSL, this builds iwd2r and starts it full screen at your desktop resolution, with the interface scaled to your screen, the GPU presenter's sharp filter and crisp TrueType text:

```
IWD2R_DESKTOP_OK=1 python3 tools/play.py --fullscreen --sound --data "/path/to/Icewind Dale II" --resolution desktop --scale auto --set "Program Options/World Scale=auto" --set "Program Options/Smooth Motion=on" --set "Program Options/Presenter=gpu" --set "Program Options/Scale Filter=sharp" --set "Program Options/Text Renderer=scalable"
```

The game plays from the prologue to the ending; expect bugs, and the odd crash. Use a copy of the game folder, since the engine writes saves and INI files into it. Without Vulkan it falls back to the classic presenter by itself. More under [Playing](#playing) and [Recommended settings](#build).

> **Coming: your own mods, from the launcher.** We are building a mod manager into the iwd2r launcher. Drop in a WeiDU mod made for Icewind Dale II, tick the parts you want, and play it on a separate copy of the game. No mods are included. It is not in the launcher yet and will come as an update. More under [IWD2EE](#iwd2ee), and in the [list of mods tested so far](docs/mods.md).

> **Looking for contributors: the community HD pack.** An HD art pack for iwd2r (upscaled UI, portraits, area tiles and creature animations) is being made as a separate project, [iwd2r-hd-pack](https://github.com/thierbig/iwd2r-hd-pack): the interface, the portraits and the intro are done, every area is in the game, and the creatures are under way. It is a fan work, kept out of this repository, and it needs help: people with AI upscaling experience, Infinity Engine BAM and palette know-how, or an eye for pixel art. See its README.

**Want to help?** Read **[CONTRIBUTING.md](CONTRIBUTING.md)**: there is work for players, modders, translators, artists and programmers, and [docs/TODO.md](docs/TODO.md) lists everything that is left. One outside contributor, [bartschneider](https://github.com/bartschneider), has landed more than 300 pull requests.

## How it looks

Both halves of each picture are iwd2r at 1440p: with the game's own art and nearest-pixel scaling on the left, and with the [HD pack](https://github.com/thierbig/iwd2r-hd-pack), the sharp filter and TrueType text on the right. The pack is not out yet; the first download comes with iwd2r's first release.

![A drow camp in the Underdark, original and HD](https://raw.githubusercontent.com/thierbig/iwd2r-hd-pack/main/pack/review/readme/drow-camp.jpg)

![The crashed airship in the snow, original and HD](https://raw.githubusercontent.com/thierbig/iwd2r-hd-pack/main/pack/review/readme/crashed-airship.jpg)

![A fight in Targos from afar and up close, original and HD](https://raw.githubusercontent.com/thierbig/iwd2r-hd-pack/main/pack/review/readme/fight.webp)

[More pictures](https://github.com/thierbig/iwd2r-hd-pack#pictures) are on the pack's page.

## Playing

You need your own copy of **Icewind Dale II: Complete** from GOG (the DRM-free v2.01 is the reference) and nothing else. There is no release yet, so today you build iwd2r yourself and point it at the game:

1. Install the game, or keep GOG's installer: `python3 tools/oracle.py vanilla-gog <installer>` unpacks a clean copy on Linux and macOS ([docs/running.md](docs/running.md#building-the-copy-from-gogs-installers)).
2. Build iwd2r ([Build](#build)).
3. Run it with `IWD2_DATA` set to the game folder, the one that holds `CHITIN.KEY` (the unpacked copy is `~/.local/share/iwd2r/game`): `IWD2_DATA="/path/to/Icewind Dale II" ./build/linux-gcc/iwd2r`

The story has been played from the prologue to the ending without a crash, in test sessions that set some quest steps and won many of the fights by console; side quests and Heart of Fury are being played now. Like the original, the engine writes saves, cache and INI files into the game folder, so use a copy rather than an install you care about.

## Status

The work is split into numbered projects; other documents refer to them by number. In the order they happen:

| Project | State | Where it stands |
|---|---|---|
| **1. Portability foundation**: the code builds on modern compilers and platforms | Done | |
| **2. Verification harness**: the tools that compare our code with the original exe | Done | See [Verification](#verification) |
| **4. Renderer**: drawing the game | Done | Draws exactly like the original by default. An optional GPU mode (Vulkan) adds scaling filters: nearest, sharp, smooth, FSR and NIS |
| **3. Game engine**: the rules, the world, the screens | Playable to the end, being checked | **Recovered: 96% of the original's code** (87% of its functions; what is left is mostly compiler-generated code and multiplayer). **Proven against the original: 85.5% of functions**, plus 43 recorded play scenarios that match it at every checkpoint, among them a new party entering the world, moving and talking, fights, shops, level-ups and saving and loading. The story plays from the prologue to the ending. Left: finding the remaining bugs by playing, and proving the last recovered code. Details in [Recovery status](#recovery-status) |
| **7. Imports from the other recoveries** | Ongoing | WillScarlettOhara's tree: caught up. Deoroot's: under way. See [Other recoveries](#other-recoveries) |
| **5. IWD2EE as an optional build** | Playable, being tested | IWD2EE runs inside iwd2r on Linux and Windows: its rules (all but two of its options, the sneak attack and grapple rules), its interface features and its saves. All 368 rule checks and all 13 test saves pass. Left: more play testing. The default build stays vanilla. See [IWD2EE](#iwd2ee) |
| **6. HD renderer** | Done except lighting; the art is being made | Already there, from project 4: desktop resolutions with the UI and the world scaled separately (the UI can be 2× while the world stays 1×), crisp TrueType text as an option, and the GPU mode with its filters. The HD pack's 1080p movies and 16:9 chapter screens (by smeagolheart, the intro by bartschneider) play when the pack is installed. Also in: camera zoom on the mouse wheel, and HD areas, interface, portraits, spell effects and creatures from the pack. The art so far: every area (105 maps) and 22 of about 110 character sets; the monsters come after them. Still to come: the rest of that art, and lighting ([docs/hd-plan.md](docs/hd-plan.md)) |

### Recovery status

<!-- re-status:begin -->
Generated by `tools/re_status.py compute` on 2026-12-29 UTC; `--check` in the gate keeps it current.

| Measure | Value | What it counts |
|---|---|---|
| `.text` code recovered | **95.9%** (3,631,333 / 3,785,205 bytes) | Byte-weighted, over the 8,903 functions Ghidra lists minus 19,632 SEH funclets, 1,636 SEH unwind stubs, 7 thunks and 1,201 functions of the statically linked libraries the port takes from its own toolchain (zlib, the MSVC CRT and MFC). |
| Functions recovered | **87.5%** (7,792 / 8,903) | By count, same denominator; a function counts once its body is more than a stub: a body whose only code is a constant return or nothing stays a stub when it carries a TODO, NotImplemented or assert(false) (as does any body with NotImplemented or assert(false) in its code), any statement counts, and an empty body counts when the exe's function is at most 16 bytes or is a constructor/destructor calling only base/member constructors, destructors and the compiler's member construction/destruction helpers (`operator new`/`operator delete`, `construct_array`, `array_destruct`, the `eh vector` iterators); a destructor may also call what the exe destructor of its base classes calls (the inlined base destructor). |
| Verified against the original | **85.5%** (7,614 / 8,903; 3,481,065 bytes) | Recovered functions whose evidence is an oracle case (554), a replay checkpoint (315), a Frida trace of our build against the original (213) or a differential-emulator run of both (6,532); the rest depend on a reading of the decompile. |
| Scenarios matched | 43 | `action_bar`, `bash`, `biography`, `blood_rage`, `chargen_cancel`, `chargen_replay`, `chr_druid_cast`, `chr_raise_druid`, `cleave`, `companion_scripts`, `console_cheats`, `container_loot`, `containers`, `creature_render`, `door_effect`, `druid_flame_blade`, `equip_shots`, `first_fight`, `flee`, `idle_walk`, `inventory`, `level_up`, `mold_touch`, `options`, `party_selection`, `pickpocket`, `projectile_arrival`, `ranged_fight`, `record_tour`, `replay_click`, `save_load`, `save_load_screens`, `shroud_flame`, `spell_effects`, `spell_showcase`, `start_screen`, `store`, `store_tail`, `summon`, `walk_and_talk`, `world_entry`, `world_map`, `world_map_travel`: scenarios with recorded original state dumps (`scenarios/*.expect.json`), replayed identically at every checkpoint. |
<!-- re-status:end -->

1,111 functions (153,872 bytes of code) have no counterpart in our source, but only 2 of them are behaviour we lack; the rest is compiler and library code, multiplayer, or written in another place ([the list](docs/unrecovered.md)). Of the 7,792 recovered, 178 still rest on a reading of the disassembly; turning those into cases that run is the next step, and it is what contributors' areas are made of.

### IWD2EE

Vanilla stays vanilla. [IWD2EE](https://github.com/RedChimera/IWD2EE), the Icewind Dale II Enhanced Edition mod, is an optional patch chosen at compile time: a CMake option, off by default. The default build has none of it and keeps the original game's behaviour, which is what every case and scenario above verifies. Building with the option adds IWD2EE: its Lua runtime, its three new effect opcodes, its rules hooks and its UI features. How to build and run it is in [docs/iwd2ee.md](docs/iwd2ee.md).

The project is permitted. On 2026-12-17 Bubb13, speaking for the whole IWD2EE project, gave iwd2r the right to use all files and assets of the IWD2EE project and its subprojects, IEexHelper included, on the condition that iwd2r sends players to IWD2EE's own page to download it. IWD2EE is finished; iwd2r targets its final release, `RedChimera/IWD2EE@60de546`. The game's own files as IWD2EE alters them are not covered and are never redistributed.

How the IWD2EE build is meant to work:

- **Rules.** IWD2EE's rules stay in Lua: its own files run on an IEex-compatible runtime inside iwd2r, with no injected DLL.
- **UI.** Its interface and quality-of-life features are rebuilt as native iwd2r features, compiled in with the same option.
- **Game files.** IWD2EE's edits to the original game's own resource files are applied on the player's machine and never shipped. The original game's data is not ours to distribute.
- **Getting IWD2EE.** iwd2r does not distribute IWD2EE. Players get it from [its own page](https://github.com/RedChimera/IWD2EE), either by hand, installing it on their copy of the game as usual, or through the launcher below; the IWD2EE build of iwd2r then runs that install.
- **The launcher (in progress, [design](docs/superpowers/specs/2026-12-26-iwd2r-launcher-design.md)).** One program that installs iwd2r, starts it and keeps it up to date. The player picks vanilla, IWD2EE, or later options. For IWD2EE it downloads the release from RedChimera's page itself, says on screen that that is where it comes from and who made it, fetches [WeiDU](https://github.com/WeiDUorg/weidu), runs IWD2EE's own installer with a recommended set of components (or the player's own), checks the result and starts a prebuilt iwd2r with the IWD2EE option compiled in. Nothing of IWD2EE is hosted by iwd2r. The Linux build of WeiDU already reproduces a Windows install of IWD2EE byte for byte, which is what makes this possible; the test install iwd2r checks against is built that way from the final release.
- **A mod manager in the launcher (being built, not in it yet; [design](docs/superpowers/specs/2026-12-30-launcher-mods-design.md)).** Drop in a WeiDU mod, tick the parts you want, and the launcher installs it on a separate copy of the game, vanilla or IWD2EE. Taking a mod out builds that copy again from the clean game, so nothing of it stays behind. It is meant to take mods as they are, so their authors have nothing to change. iwd2r ships and hosts no mods. Which ones have been tested so far is in [docs/mods.md](docs/mods.md).

The phases, in order:

- **P0, done.** The grant is on record in [docs/THIRD_PARTY.md](docs/THIRD_PARTY.md#iwd2ee-and-ieex), and IWD2EE's Lua is in [mod/iwd2ee/](mod/iwd2ee/README.md): 46 files from the final release, with a manifest of their original hashes and a list of the nine edits iwd2r needs.
- **P1, done.** IWD2EE saves load in a build with the option ([docs/iwd2ee.md](docs/iwd2ee.md)): the three opcodes (500 to 502) load as inert effects and are written back unchanged. All 13 saves of a real IWD2EE install load.
- **P2, done.** IWD2EE's Lua runs inside iwd2r on LuaJIT 2.1, which gives the same random numbers as the LuaJIT 2.0.5 IWD2EE was written for. It reads the live game through generated offset tables, so it runs on 64-bit Linux without changes to its code; checked on all 13 saves. Opcode 500 runs the first two of IWD2EE's functions.
- **P3 and P4, done.** The Lua functions the effects call, and the places where the engine calls the rules (feats, stats, effects, actions, projectiles). `tools/iwd2ee_rules.py` checks them with 368 cases. The options for sneak attacks and grappling (`MESNEAKA`, `MEGRAPP2`) are still off.
- **After that, done:** the UI features, each with its own switch, and the Windows build.
- **Next:** the speed of large fights, more play testing, macOS and ARM.

### Layouts checked against IEexHelper

IEexHelper's `engine_structs.h` describes the original's structs independently of this project, so it was compared member by member with the 32-bit build ([docs/offsets](docs/offsets/README.md)). Each difference was settled by the exe's own instructions and not by the header, which was itself wrong in places. The pass found and fixed dozens of classes whose 32-bit layout had drifted from the exe: classes the exe packs to 2 bytes, missing and phantom members, and one heap overflow, in the `CGameTiledObject` constructor. Each fix is pinned with a `static_assert` on 32-bit builds.

The same folder holds the Win32 against Linux x86-64 offset table: 41,665 members in 1,070 classes move, because pointers grow from 4 to 8 bytes. It serves the 64-bit cleanup ([docs/64bit-cast-sites.md](docs/64bit-cast-sites.md)) and the IEex runtime, which must translate the Win32 offsets IWD2EE's Lua reads.

### Other recoveries

Two other trees recover the same exe from the same base: [WillScarlettOhara/iwd2-re](https://github.com/WillScarlettOhara/iwd2-re) and its fork [Deoroot/iwd2-re](https://github.com/Deoroot/iwd2-re). iwd2r takes a function body or a layout from either only after the exe confirms it, and marks the commit with an `Imported-From:` trailer ([docs/THIRD_PARTY.md](docs/THIRD_PARTY.md), [docs/wso/README.md](docs/wso/README.md)).

Where WillScarlettOhara's tree and ours had recovered a function differently, each case was settled against the original: 641 verdicts, 614 for ours, 15 for his, 12 for neither ([tally](docs/wso/xrec-report.md)). Imports are caught up with his latest commit (2026-10-24); Deoroot's later layout fixes and functions are being imported the same way.

### Roadmap

In this order, because each step is what makes the next one verifiable:

1. **The engine runs the game correctly.** Project 3 to its end, with the recovered functions moved from readings to cases that run against the original. This goes on alongside everything below.
2. **IWD2EE as an optional build**, in the phases above. The default build stays vanilla.
3. **The GPU renderer.** A port of WillScarlettOhara's renderer into iwd2r. His renderer is built on IEex, which is why it follows the IWD2EE work. [docs/hd-plan.md](docs/hd-plan.md) is the earlier plan for this work and predates the grant.
4. **A player release**: builds you download instead of compiling.
5. **Later:** fixes to original bugs, 3e rule corrections and additions, and quality-of-life features, each a switchable option so vanilla stays available for comparison.

## Build

Requires CMake 3.28. Presets: `linux-gcc`, `linux-clang`, `macos-clang`, `windows-msvc-x64`, `windows-msvc-x86`. SDL3, miniaudio and Catch2 are fetched by CMake at pinned versions.

```
cmake --preset linux-gcc && cmake --build --preset linux-gcc && ctest --preset linux-gcc
```

- **Ubuntu** packages:

  ```
  build-essential cmake ninja-build clang pkg-config libasound2-dev libpulse-dev libx11-dev libxext-dev libxrandr-dev libxcursor-dev libxfixes-dev libxi-dev libxss-dev libxkbcommon-dev libdrm-dev libgbm-dev libgl1-mesa-dev libegl1-mesa-dev libwayland-dev libdecor-0-dev libudev-dev libdbus-1-dev libpipewire-0.3-dev
  ```

- **Windows:** Visual Studio 2022 and CMake; the same three commands with `windows-msvc-x64`. The executable is `build\windows-msvc-x64\RelWithDebInfo\iwd2r.exe`.
- **macOS (Apple silicon):** the Xcode command line tools (`xcode-select --install`) and `brew install cmake ninja`; the same three commands with `macos-clang`. The engine builds and its tests pass there (macOS 27 on arm64, reported by contributors). Playing on macOS has not been tried beyond the tests, and the verification pipeline needs Linux or WSL and a Windows host.

Without game data the tests that need it are skipped; set `IWD2_DATA` to run them all.

## Run

The game folder should be an unmodded install (patch 2.01). WeiDU mods that change data files mostly work: [docs/mods.md](docs/mods.md) lists what was tested, alone and together. Mods that patch `IWD2.exe` have no effect here. A folder with IWD2EE needs the [IWD2EE build](#iwd2ee); the normal build stops on its new effects (for example `Unknown effect id: 500`).

Point the engine at your game folder with `IWD2_DATA` (Linux and macOS, then Windows Command Prompt, then PowerShell):

```
IWD2_DATA="/path/to/Icewind Dale II" ./build/linux-gcc/iwd2r
set IWD2_DATA=C:\Games\Icewind Dale II
$env:IWD2_DATA = "C:\Games\Icewind Dale II"
```

A link named `IWD2` next to the executable or at the repository root works too.

**Recommended settings.** For a picture that fits any screen, with sharp text, put these keys in the `[Program Options]` section of `icewind2.ini` in your game folder:

```ini
Full Screen=1
Resolution=desktop
Scale=auto
World Scale=auto
Presenter=gpu
Scale Filter=sharp
Text Renderer=scalable
```

To pause only when a fight starts or a trap is found, and not at every attack, set `Auto Pause State=512` and `Pause On Trap=1` in the `[Game Options]` section (or choose them in the game, Options, Gameplay, Auto-Pause).

The game then runs at your screen's native size. `auto` picks how far the interface is enlarged (1x at 1080p, 2x at 1440p, 3x at 4K) while the game world is drawn at 1x, so you see more of each area at once (set `World Scale` to the same number as `Scale` for a closer view), and the text is drawn with TrueType fonts at full resolution instead of enlarged bitmaps. The GPU presenter needs Vulkan; without it the game falls back to the classic presenter by itself. The defaults are the original's own look: 800x600 and bitmap fonts. While you play, Insert (`Classic Look Key`) shows the original's look in place of all that, and again to go back.

Screen size and scaling are keys of `icewind2.ini`'s `[Program Options]`: `Resolution` (a width, or `desktop`), `Height`, `Scale`, `World Scale`, `Presenter` (`classic` or `gpu`), `Scale Filter`, `Text Renderer` (`classic` bitmap fonts or `scalable` TrueType), `Smooth Creatures` (`1` smooths the creatures' edges, at `World Scale=2` or more), `Creature Pack` (a folder: with `Smooth Creatures`, the creatures come from the HD pack's 4x images), `HD Pack` (a folder: the HD pack's 1080p movies, 16:9 chapter screens, still or as films, double-size portraits at a `Scale` of 2 or more and 4x area maps at a `World Scale` of 2 or more) and `Controller` (`on` for the optional local SDL3 gamepad; off by default; mapping in [docs/running.md](docs/running.md#screen-presenter-and-text-settings)). Ctrl+Shift+R switches the presenter, Ctrl+Shift+T the text renderer, Ctrl+Shift+C the smooth creatures and Ctrl+Shift+M the HD maps while the game runs. Ctrl+Shift+B saves a [bug report](docs/running.md#reporting-a-bug) as one zip.

To build and play from a checkout with the recommended settings in one command (from Linux or WSL; on WSL it builds the Windows executable and opens it on the desktop):

```
IWD2R_DESKTOP_OK=1 python3 tools/play.py --fullscreen --sound --data "/path/to/Icewind Dale II" --resolution desktop --scale auto --set "Program Options/World Scale=auto" --set "Program Options/Smooth Motion=on" --set "Program Options/Presenter=gpu" --set "Program Options/Scale Filter=sharp" --set "Program Options/Text Renderer=scalable"
```

`play.py` allows two launches per attempt; add `--new-attempt "<any reason>"` to start a new one, and `--no-build` to skip the rebuild.

For development, `tools/play.py` builds, runs and cleans up after itself: it backs up and restores every INI, writes a run folder with the log and screenshots, and can drive the game from a script.

```
python3 tools/play.py --linux --headless --script scenarios/options.txt
python3 tools/play.py --vm linux --script scenarios/options.txt
```

The first is a headless scripted run on Linux; the second plays the same scenario with real mouse and keyboard input on a hidden X display (`--suite` runs them all). Every setting, the `play.py` flags, the game-data copies, real-input runs on Linux and in Windows Sandbox, and the scenario format are in [docs/running.md](docs/running.md).

## Verification

A function counts as done only when it compiles, matches the original, and has an evidence file in `docs/evidence/` that says how it was checked. The ways to check:

- **Function oracle.** The original `iwd2.exe` is mapped into a 32-bit runner on Windows, and its functions and ours are called with the same inputs.
- **Replays.** A scenario is played in the original with a recorder and in ours with the same seed; the state dumps are compared field by field at every checkpoint.
- **Frida traces.** The same function is hooked in the original and in ours over the same scenario, and the two traces are diffed.
- **Differential emulation.** One function of the original and of our x86 build run in the Unicorn CPU emulator from the same inputs; every memory write, outgoing call and return value is compared. It runs on Linux in seconds.
- **Structural parity.** Every changed function is checked against the binary: its callees, the strings it uses, its vtable slots, the class layout and member offsets.

Today: 3,932 evidence files, 2,284 emulator cases, 43 scenarios matched at every checkpoint, 1,368 engine tests and 1,403 tool tests.

The gate, `tools/gates.sh --base first`, builds both Linux presets and runs their tests, checks evidence and structural parity for every changed function, and re-runs every emulator-backed evidence row; every integration runs it. GitHub Actions is disabled for now. Each tool, with its commands, is described in [docs/verification.md](docs/verification.md); the design is in [the harness spec](docs/superpowers/specs/2026-10-12-iwd2r-verification-harness-design.md) and [ADR 0003](docs/adr/0003-oracle-runtime.md).

## Contributing

[CONTRIBUTING.md](CONTRIBUTING.md) says how to take part: what to pick, how to set up, how to report a bug, how to prove a function and what a pull request needs. [docs/maintaining.md](docs/maintaining.md) covers the full verification pipeline. The short version:

- The original exe decides. A behaviour or a layout is settled by its instructions, never by a guess, another fork or a third-party header.
- Every function you change that carries a `// 0xADDR` comment needs evidence.
- Match the exe's layout; never copy its undefined behaviour.

## Deviations from the original

What a player can notice; the full list, with the developer-facing ones, is in [docs/deviations.md](docs/deviations.md).

- Multiplayer is removed permanently ([ADR 0002](docs/adr/0002-single-player-only.md)): the engine runs the original's single-player path, and the start screen is the original's connection screen without its multiplayer entry.
- The original's movies play from your game folder, except the three logos at the start (`Original Movies=2` shows those too, `0` skips all); with `HD Pack` set, the HD pack's versions play instead.
- The OpenGL 3D video mode, IME text composition and GDI (TrueType) text are inert.
- Fullscreen is a borderless window scaled to the desktop with the aspect preserved. Alt-tab works as in any borderless game: the window is not kept always-on-top and stays in place (the game pauses) instead of minimizing as the original's exclusive fullscreen did.
- Positioned 3D sounds play centred, without distance attenuation.
- Resolutions beyond the original four, `Resolution=desktop` and the `Height` and `Scale` keys are an extension in the style of IWD2EE.
- Two copies can run against the same install, where the original refused to start a second.
- On Windows a console window appears alongside the game window for now.
- Where the original has a memory bug (a read or write past the end of an array, a missing NULL check, a leak, a double free), iwd2r keeps the safe behaviour instead of copying it. In normal play this is invisible; where the original would crash or corrupt memory, iwd2r does not. Each case is recorded in that function's evidence file as a `parity_waiver`.
- Optional and off by default: the GPU presenter with its scaling filters, TrueType text, wider UI and world scales, and mouse-wheel camera zoom once it lands. With the defaults iwd2r draws exactly like the original.

## Credits

- [alexbatalov/iwd2-re](https://github.com/alexbatalov/iwd2-re), the decompilation this project started from.
- [bartschneider](https://github.com/bartschneider), a major contributor: more than 300 merged pull requests since October 2026, across the message layer, sprites, effects, screens and layouts, with oracle, replay and emulator cases run against the original.
- [WillScarlettOhara](https://github.com/WillScarlettOhara/iwd2-re), for the parallel recovery, the Frida tracing method and the parity checks adopted from it, and the renderer to come; and [Deoroot](https://github.com/Deoroot/iwd2-re), for the layout fixes and functions taken from that fork.
- Bubb13 and the IWD2EE team, for IEex, IEexHelper and IWD2EE, and for the grant that lets iwd2r build on them.

## License

[LICENSE.md](LICENSE.md): the Sustainable Use License 1.0 applies to the whole repository, including new code, except the MIT-licensed ports listed in [docs/THIRD_PARTY.md](docs/THIRD_PARTY.md), which keep their notices. The original game, Icewind Dale II, is the property of its rights holders. This repository contains no game content and no original binary.

## References

- IESDP, for file formats.
- GemRB, as a behavioral reference only (GPL; nothing is copied).
- benilla, as a pattern reference for the data environment variable, no bundled assets and generated-map conventions.
- [Bubb13/IEexLoader](https://github.com/Bubb13/IEexLoader), the loader IWD2EE uses on the original exe (`IWD2EE.exe` and `IEex.dll`); iwd2r injects nothing and needs none of it.
- [Bubb13/EEex](https://github.com/Bubb13/EEex), the extender for the Enhanced Editions by the same author, a naming reference.
- WillScarlettOhara's [IWD2EE OpenGL/HD branch](https://github.com/WillScarlettOhara/IWD2EE/tree/opengl-hd-beta7), where his renderer lives, and his [iwd2ee-installer](https://github.com/WillScarlettOhara/iwd2ee-installer), the WeiDU front end used to install that branch for the GL captures.
- [sad0/ie-pdb2linux](https://github.com/sad0/ie-pdb2linux), whose PDB reader the offset table uses.
