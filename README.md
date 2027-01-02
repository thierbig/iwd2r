# Icewind Dale II Resurrected

The 2002 classic, at home on today's computers. Icewind Dale II Resurrected, iwd2r for short, is a new engine rebuilt from the original game's own program: same story, same rules, on any screen, with a camera that zooms and the art in HD. It is free. You bring your own copy of the game.

**[Download](https://github.com/thierbig/iwd2r/releases/latest)** · **[Website](https://iwd2r.com/)** · **[Discord](https://discord.gg/Mx89wss4ZY)** (the `iwd2r` channel)

[![The same moment in Targos: the original look on the left of the moving line, iwd2r with the HD pack on the right](https://raw.githubusercontent.com/thierbig/iwd2r-hd-pack/main/pack/review/readme/compare.webp)](https://github.com/thierbig/iwd2r-hd-pack/blob/main/pack/review/readme/original-vs-hd.mp4)

*Both sides are iwd2r: the original look on the left of the line, the [HD pack](https://github.com/thierbig/iwd2r-hd-pack) on the right. [Download the one-minute video](https://github.com/thierbig/iwd2r-hd-pack/blob/main/pack/review/readme/original-vs-hd.mp4?raw=true) (9 MB).*

## Play it

**Version 0.1.6 is a beta.** The game plays from the prologue to the ending; expect some bugs, and tell us about them.

You need Windows or Linux (64-bit) or a Mac with Apple silicon, and your own **Icewind Dale II**, version 2.01 in English, for example [from GOG](https://www.gog.com/en/game/icewind_dale_2). Other languages do not work yet.

1. **[Download iwd2r](https://github.com/thierbig/iwd2r/releases/latest)** for your system and unpack it anywhere.
2. **Start Icewind Dale II Resurrected.** It finds your game and asks what you want to play. Your own install is only read: you play on a copy, and your saved games can come along.
3. **Play.** The same program keeps everything up to date, repairs damaged files and uninstalls.

The HD pack is about 17 GB on your disk. On a Mac with Apple silicon (macOS 14 or newer), take the `.dmg` and drag the app to Applications; the first time, allow it under System Settings, Privacy & Security.

## One key between 2002 and today

[![A key goes down and the whole picture switches between the original's look and HD](https://raw.githubusercontent.com/thierbig/iwd2r-hd-pack/main/pack/review/readme/one-key.webp)](docs/running.md)

Press the **Insert** key while you play, and the whole game switches back to how it looked in 2002: maps, creatures, portraits, menus and text, on every screen, even in the middle of a fight. Press it again and you are back in HD.

## What is in it

- **The game in HD.** Every area, the interface, the portraits and the films at up to four times the detail, new painted films that open the chapters, and people and monsters in HD as they are finished.
- **Any screen.** Your screen's own resolution, with the menus and the world each at a size that suits you, and real fonts.
- **A camera that zooms** with the mouse wheel.
- **Icewind Dale II: Enhanced Edition.** The large fan-made overhaul with new spells, feats, items, companions and rules. The launcher gets it from [its authors' page](https://github.com/RedChimera/IWD2EE) and sets it up next to the original game.
- **Your own mods.** Drop in a WeiDU mod made for Icewind Dale II, tick the parts you want, and play it on a separate copy of the game. No mods are included; [these have been tested](docs/mods.md).
- **Or none of it.** Without the HD pack you get the original's art, chapter screens and films.

![A drow camp in the Underdark, original and HD](https://raw.githubusercontent.com/thierbig/iwd2r-hd-pack/main/pack/review/readme/drow-camp.jpg)

![The crashed airship in the snow, original and HD](https://raw.githubusercontent.com/thierbig/iwd2r-hd-pack/main/pack/review/readme/crashed-airship.jpg)

![A fight in Targos from afar and up close, original and HD](https://raw.githubusercontent.com/thierbig/iwd2r-hd-pack/main/pack/review/readme/fight.webp)

[More pictures](https://github.com/thierbig/iwd2r-hd-pack#pictures) are on the pack's page.

## What is different from the original

The story, the rules and the balance are the original's. What a player can notice is listed here and in the launcher; the full list is in [docs/deviations.md](docs/deviations.md).

- Multiplayer is removed permanently ([ADR 0002](docs/adr/0002-single-player-only.md)): the engine runs the original's single-player path, and the start screen is the original's connection screen without its multiplayer entry.
- The original's movies play from your game folder, except the three logos at the start (`Original Movies=2` shows those too, `0` skips all); with `HD Pack` set, the HD pack's versions play instead.
- Fullscreen is a borderless window scaled to the desktop with the aspect preserved. Alt-tab works as in any borderless game: the window is not kept always-on-top and stays in place (the game pauses) instead of minimizing as the original's exclusive fullscreen did.
- Positioned 3D sounds play centred, without distance attenuation.
- Where the original has a memory bug (a read or write past the end of an array, a missing NULL check, a leak, a double free), iwd2r keeps the safe behaviour instead of copying it. In normal play this is invisible; where the original would crash or corrupt memory, iwd2r does not. Each case is recorded in that function's evidence file as a `parity_waiver`.

## Something is wrong?

Press **Ctrl+Shift+B** in the game: it puts a picture, the log and your last save into one file on your computer. Then [open an issue](https://github.com/thierbig/iwd2r/issues) or tell us on [Discord](https://discord.gg/Mx89wss4ZY). Every setting is in [docs/running.md](docs/running.md).

## How it is made

The original `iwd2.exe` (v2.01) is turned back into C++, function by function, and each piece is checked by running the original's code and ours on the same input.

<!-- These percentages repeat the generated block in docs/status.md; update them when `tools/re_status.py compute` changes that block. -->

| Code recovered | Functions recovered | Verified against the original | Scenarios matched |
|---|---|---|---|
| **95.9%** of the code bytes | **87.5%** (7,792 of 8,903) | **85.5%** (7,614 functions) | 43 |

As of 2026-12-28. What the numbers mean and what is left: [docs/status.md](docs/status.md). Much of the code is written with AI, and the HD art is made from the game's own pictures with AI before you download it; nothing is computed by AI on your computer.

## Build

`cmake --preset linux-gcc && cmake --build --preset linux-gcc` on Linux, `windows-msvc-x64` on Windows, `macos-clang` on a Mac with Apple silicon. Packages, settings and how to start it: [docs/building.md](docs/building.md).

## Contributing

There is work for players, modders, translators, artists and programmers: [CONTRIBUTING.md](CONTRIBUTING.md) says how to take part, and [docs/TODO.md](docs/TODO.md) lists what is left. The HD art has [its own project](https://github.com/thierbig/iwd2r-hd-pack).

## Credits

- [alexbatalov/iwd2-re](https://github.com/alexbatalov/iwd2-re), the decompilation this project started from.
- [bartschneider](https://github.com/bartschneider), a major contributor: more than 300 merged pull requests since October 2026, across the message layer, sprites, effects, screens and layouts, with oracle, replay and emulator cases run against the original.
- [WillScarlettOhara](https://github.com/WillScarlettOhara/iwd2-re), for the parallel recovery, the Frida tracing method and the parity checks adopted from it, and the renderer to come; and [Deoroot](https://github.com/Deoroot/iwd2-re), for the layout fixes and functions taken from that fork.
- Bubb13 and the IWD2EE team, for IEex, IEexHelper and IWD2EE, and for the grant that lets iwd2r build on them.
- [sad0](https://github.com/sad0), for the published notes behind smooth motion, the idea of the bug report key (the code is ours), and [ie-pdb2linux](https://github.com/sad0/ie-pdb2linux), whose PDB reader our tools use.

## License

[LICENSE.md](LICENSE.md): the Sustainable Use License 1.0 applies to the whole repository, including new code, except the MIT-licensed ports listed in [docs/THIRD_PARTY.md](docs/THIRD_PARTY.md), which keep their notices. The original game, Icewind Dale II, is the property of its rights holders. This repository contains no game content and no original binary.
