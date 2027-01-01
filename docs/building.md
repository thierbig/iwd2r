# Building and running iwd2r

For developers, and for macOS, which has no download. Players get iwd2r from the [README](../README.md#play-it).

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

The game folder should be an unmodded install (patch 2.01). WeiDU mods that change data files mostly work: [docs/mods.md](mods.md) lists what was tested, alone and together. Mods that patch `IWD2.exe` have no effect here. A folder with IWD2EE needs the [IWD2EE build](iwd2ee.md); the normal build stops on its new effects (for example `Unknown effect id: 500`).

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

The game then runs at your screen's native size. `auto` picks how far the interface is enlarged (1x at 1080p, 2x at 1440p, 3x at 4K) while the game world is drawn at 1x, so you see more of each area at once (set `World Scale` to the same number as `Scale` for a closer view), and the text is drawn with TrueType fonts at full resolution instead of enlarged bitmaps. The GPU presenter needs Vulkan, or Metal on a Mac; without it the game falls back to the classic presenter by itself. The defaults are the original's own look: 800x600 and bitmap fonts. While you play, Insert (`Classic Look Key`) shows the original's look in place of all that, and again to go back.

Screen size and scaling are keys of `icewind2.ini`'s `[Program Options]`: `Resolution` (a width, or `desktop`), `Height`, `Scale`, `World Scale`, `Presenter` (`classic` or `gpu`), `Scale Filter`, `Text Renderer` (`classic` bitmap fonts or `scalable` TrueType), `Smooth Creatures` (`1` smooths the creatures' edges, at `World Scale=2` or more), `Creature Pack` (a folder: with `Smooth Creatures`, the creatures come from the HD pack's 4x images), `HD Pack` (a folder: the HD pack's 1080p movies, 16:9 chapter screens, still or as films, double-size portraits at a `Scale` of 2 or more and 4x area maps at a `World Scale` of 2 or more) and `Controller` (`on` for the optional local SDL3 gamepad; off by default; mapping in [docs/running.md](running.md#screen-presenter-and-text-settings)). Ctrl+Shift+R switches the presenter, Ctrl+Shift+T the text renderer, Ctrl+Shift+C the smooth creatures and Ctrl+Shift+M the HD maps while the game runs. Ctrl+Shift+B saves a [bug report](running.md#reporting-a-bug) as one zip.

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

The first is a headless scripted run on Linux; the second plays the same scenario with real mouse and keyboard input on a hidden X display (`--suite` runs them all). Every setting, the `play.py` flags, the game-data copies, real-input runs on Linux and in Windows Sandbox, and the scenario format are in [docs/running.md](running.md).
