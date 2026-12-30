# The iwd2r launcher: install, play, update

Date: 2026-12-26. Implements T14 of [docs/TODO.md](../../TODO.md) and the wizard described in the README's IWD2EE section. The owner decided on 2026-12-26 that the installer is also the launcher and handles updates.

## Goal

A player who owns Icewind Dale II downloads one file, answers three questions and plays. The same program starts the game every time after that and keeps it current. No Python, no compiler, no command line, no INI editing.

## What the player sees

**The first time**, three questions:

1. **Your game.** The launcher finds the install itself (GOG's registry entry, the usual folders, or the folder the player picks) and says what it found: clean, or already modded.
2. **What to play.** Two cards with a picture each. Vanilla always comes along; IWD2EE is chosen at first and can be put away. (An install that has IWD2EE in it gives IWD2EE alone.) IWD2EE says who made it and links to [its own page](https://github.com/RedChimera/IWD2EE).
3. **HD pack.** On or off, with the download size.

Then progress, with what is being downloaded and from where. It can be stopped and picked up again.

**Every time after**, one page:

- a big **Play** button, with the choice between vanilla and IWD2EE when both are installed;
- a line for updates: "Up to date", or "Version X is ready", what changed in a few lines, and **Update**;
- **Settings:** resolution, full screen, UI size, HD pack, smooth creatures, sound, auto-pause;
- **Repair:** checks every installed file and fetches the damaged ones again;
- after a crash: "The game stopped. Save a report?" It writes the crash report to a file the player can attach to an issue. Nothing is sent by itself.

## Updates

- At start the launcher asks GitHub for the newest release, in the background. **Play works at once, offline too**; a failed check only says so in small print.
- An update is offered, never forced. It downloads next to the installed version, is checked, and is switched to in one step. The previous version stays, and **Go back** returns to it.
- The game is never updated while it runs. Saves and settings are outside the version's folder and stay untouched.
- The launcher updates itself the same way: the new one takes over at the next start.
- The HD pack updates in parts: only the parts that changed are downloaded.
- IWD2EE is finished, so it is fetched once, at the final release.
- A save made with a newer version may not load in an older one. **Go back** says so first when the save format changed between the two.

## Rules it keeps

- **The player's own install is only read.** iwd2r plays on a copy in its own folder (1.4 GB for vanilla), so saves, INI files and mods of the original stay as they are. The player can choose to bring the saves over.
- **iwd2r hosts no game data and no IWD2EE.** IWD2EE comes from RedChimera's release, WeiDU from its own; both are named on screen while they download.
- **Nothing is upscaled or built on the player's machine**, apart from what WeiDU itself does when it installs IWD2EE.
- **Only our own releases are ever run.** Each release has a manifest with every file's size and SHA-256, signed with a key (Ed25519) whose public half is inside the launcher. The private half is a secret of the release job. An unsigned or changed file is not used.
- **No tracking.** The launcher talks to GitHub to look for updates and to fetch what the player chose, and says so. The check can be switched off.

## The folder

```
iwd2r/
  launcher            the program itself
  versions/1.0.3/     the game program, one folder per version (two are kept)
  games/vanilla/      the copy of the player's game, with its saves and INI
  games/iwd2ee/       a second copy with IWD2EE installed
  packs/hd/           the HD pack's parts
  settings.json       the choices made
```

## How it is built

- `launcher/` in the iwd2r repository, C++ like the rest. The window uses SDL3, which iwd2r already has, with Dear ImGui (MIT) for the controls. The same code runs on Windows, Linux and macOS.
- The work is in a library without a window (`launcher/core`): find the game, check it, copy it, download with resume, verify, unpack, switch versions, run WeiDU, write the settings, start the game. The window only calls it. `--unattended <answers file>` uses the same library and is what the tests use.
- Downloads use what each system has (WinHTTP; libcurl on Linux and macOS). No own TLS code.
- IWD2EE is installed as the test fixture already does it: rename `Override` to `override` and convert line endings on Linux, `--force-install-list` with the recommended components, then check `WeiDU.log` against the list.
- The game gets its folder through `IWD2_DATA` and its settings through the INI in the copy, as `tools/play.py` does today. The engine needs no change to be started.

## What has to exist first

| Needed | State |
|---|---|
| A published iwd2r build for Windows and Linux | None yet. Everything for it is there and was tried against a server on the same PC: `.github/workflows/release.yml` builds, packs and signs, started by hand, and leaves a draft; the launcher updates, goes back and repairs (step 3). Missing: the key pair, the first run of the job, the release itself. |
| The HD pack as downloads | On our machines (2.9 GB: creatures 2.1; maps, movies and portraits 0.8) and still growing. GitHub takes files up to 2 GB, so it ships in parts. The launcher fetches, updates and removes them (step 4, [how](../../launcher-hd-pack.md)), tried with the real pack against a server on the same PC. Missing: the address, the key, the upload. |
| IWD2EE playable in iwd2r | In progress. The launcher installs it (step 5) and starts it with a game program built with IWD2EE; with another one it says so. |

## Order of work

1. **Core, vanilla:** find, check, copy, settings, start. Tested on Linux with unattended runs.
2. **The window** on top of it.
3. **Releases and updates:** the release job, the signed manifest, update, go back, repair.
4. **HD pack** in parts.
5. **IWD2EE,** when its rules run.

Publishing the first release is the owner's call.

## Tests

- Unattended runs on Linux in a scratch folder: a clean game, a modded game, a wrong folder, a full disk, a download cut off halfway, a file with a wrong hash, a second run over a finished install.
- Updates against a local stand-in for GitHub: newer version, same version, no network, a wrong signature, power cut between download and switch, going back, the launcher replacing itself, a save made before the update still loading after it.
- After each run the original install is compared with a list of hashes taken before: nothing may have changed.
- The Windows build runs the same unattended tests in the CI, on a made-up game folder, because the real game's data can't be there.

## Not in this version

Other mods, and installing from GOG's setup file without the game installed first (the tools for that exist and can be added).
