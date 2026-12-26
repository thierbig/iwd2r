# iwd2r setup: the install wizard

Date: 2026-12-26. Implements T14 of [docs/TODO.md](../../TODO.md) and the wizard described in the README's IWD2EE section.

## Goal

A player who owns Icewind Dale II downloads one file, answers three questions and plays. No Python, no compiler, no command line, no INI editing.

## What the player sees

1. **Your game.** The wizard finds the install itself (GOG's registry entry, the usual folders, or the folder the player picks) and says what it found: clean, or already modded.
2. **What to play.** Vanilla or IWD2EE. IWD2EE says who made it and links to [its own page](https://github.com/RedChimera/IWD2EE).
3. **HD pack.** On or off, with the download size.
4. **Progress**, with what is being downloaded and from where. Can be stopped and picked up again.
5. **Play**, and a shortcut. The next start goes straight to the game; the shortcut "iwd2r setup" changes the choices later.

## Rules it keeps

- **The player's own install is only read.** iwd2r plays on a copy in its own folder (1.4 GB for vanilla), so saves, INI files and mods of the original stay as they are. The player can choose to bring the saves over.
- **iwd2r hosts no game data and no IWD2EE.** IWD2EE comes from RedChimera's release, WeiDU from its own; both are named on screen while they download.
- **Nothing is upscaled or built on the player's machine**, apart from what WeiDU itself does when it installs IWD2EE.
- **Every download is checked** against a SHA-256 in a manifest that ships inside the wizard. A file that doesn't match is not used.
- **The machine's settings are chosen for the player:** desktop resolution, matching UI scale, sharp text. They can be changed on the last page.

## How it is built

- One program, `iwd2r-setup`, in `setup/`, C++ like the rest. The window uses SDL3, which iwd2r already has, with Dear ImGui (MIT) for the controls. The same code runs on Windows, Linux and macOS.
- The work is in a library without a window (`setup/core`): find the game, check it, copy it, download with resume, verify, unpack, run WeiDU, write the settings. The window only calls it. A `--unattended <answers file>` run uses the same library and is what the tests use.
- Downloads use what each system has (WinHTTP; libcurl on Linux and macOS). No own TLS code.
- IWD2EE is installed as `docs/running.md` and the test fixture already do it: rename `Override` to `override` and convert line endings on Linux, `--force-install-list` with the recommended components, then check `WeiDU.log` against the list.

## What has to exist first

| Needed | State |
|---|---|
| A published iwd2r build for Windows and Linux | None yet. The CI builds them; a release job packs them. |
| The HD pack as downloads | Complete on our machines (2.9 GB: creatures 2.1, maps, movies and portraits 0.8). GitHub takes files up to 2 GB, so it ships in parts. |
| IWD2EE playable in iwd2r | In progress. Until then the wizard shows it as "coming". |

## Order of work

1. **Core, vanilla:** find, check, copy, settings, start. Tested on Linux with an unattended run.
2. **The window** on top of it.
3. **HD pack download**, with resume and checks.
4. **Release job:** a zip for Windows, an archive for Linux. Publishing the first one is the owner's call.
5. **IWD2EE,** when its rules run.

## Tests

- Unattended runs on Linux in a scratch folder: a clean game, a modded game, a wrong folder, a full disk, a download cut off halfway, a file with a wrong hash, a second run over a finished install.
- After each, the original install's files are compared with a list of hashes taken before: nothing may have changed.
- The Windows build runs the same unattended tests in the CI, on a made-up game folder, because the real game's data can't be there.

## Not in this version

Updating an existing iwd2r by itself, other mods, and installing from GOG's setup file without the game installed first (the tools for that exist and can be added).
