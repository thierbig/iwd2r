# Icewind Dale II on my Mac

My private copy of [iwd2r](https://github.com/thierbig/iwd2r) with a Mac app on top. The project's own page is [README.md](../README.md).

No game files are in here, and none may be added: the game and the HD pack stay in `~/Games/IcewindDale2`.

## Set up

```
git clone https://github.com/paulonezero/iwd2-mac
cd iwd2-mac
mac/setup.sh
```

It builds the game and puts **Icewind Dale II** into `/Applications`. Run it again after any change; saved games are never touched. It says what is missing, if anything. On a new Mac that is:

- `xcode-select --install` and `brew install cmake ninja python innoextract`
- GOG's installer for Icewind Dale II (the `.exe` with its `-1.bin`) in `~/Games/IcewindDale2/installer`
- about 18 GB for the HD pack, which it downloads (`mac/setup.sh --no-hd` leaves it out)

## The game folder, `~/Games/IcewindDale2`

| | |
|---|---|
| `game/mpsave` | **Saved games. Only here: back them up.** |
| `settings.txt` | Options: filter, scale, Smooth Motion, V-Sync. Read when the game starts |
| `game` | The game |
| `hd-pack` | The HD pack; setup fetches what is missing |
| `installer` | GOG's installer, to make `game` again |
| `old-saves` | The saves of the first test copy |
| `game.log` | What the game said the last time |

This checkout can be deleted at any time. The app and the game folder work without it.

## Keys while playing

| Key | |
|---|---|
| **Ctrl+Shift+O** | **A panel with all of these switches, to click** |
| Mouse wheel | Zoom |
| Ctrl+Shift+H | Everything as close to the original as it gets, and back |
| Ctrl+Shift+S | Smooth Motion |
| Ctrl+Shift+F | Next scaling filter |
| Ctrl+Shift+V | V-Sync |
| Ctrl+Shift+P | Smooth pointer |
| Ctrl+Shift+R | Metal or the classic presenter |
| Ctrl+Shift+T | Smooth or original letters |
| Ctrl+Shift+M | HD or original maps |
| Ctrl+Shift+C | Smooth and HD creatures on or off |
| Ctrl+Shift+B | Bug report |

It is the Control key, not Command. The game names each switch on the screen. Nothing is saved: the next start follows `settings.txt`. Resolution and interface scale change only there. For the original sizes as well, set `Resolution=800`, `Scale=1` and `Zoom=off`.

## My own changes

`main` is my version: the project plus everything of mine. Each change gets a branch and comes into `main` when it works:

```
git switch -c wasd-panning main
mac/setup.sh                 # build it and try it
git commit -am "WASD moves the view"
git switch main && git merge --no-ff wasd-panning && git push
```

- `git revert -m 1 <merge commit>` takes one change out again.
- New code in files of its own, with small calls from the project's files, keeps updates easy to merge.
- A change gets an option in `settings.txt`, so it can be off.
- **Nothing here reaches the project.** This repository is private and no fork, and `mac/update.sh` turns pushing to `upstream` off. To offer one change after all, put it on a branch from `upstream/main` (`git cherry-pick`) and push that to the public fork, `paulonezero/iwd2r`.

## Updates from the project

```
mac/update.sh && mac/setup.sh
git push
```

## What is different here

- The pull request [416](https://github.com/thierbig/iwd2r/pull/416) (Metal and Retina), merged. 414 and 415 are in the project now.
- `mac/`: the setup, the app and the working notes.

- In-game switches (`platform/window.cpp`, `LookKey`): keys for Smooth Motion, V-Sync, the filter and the pointer, a note on the screen for each, and Smooth Motion off in the original look. `platform/options_panel.cpp` is the panel with all of them. Not in a pull request yet.

## Decisions

- **Game files stay out of git.** They are copyrighted, and 40 files of the HD pack are over GitHub's limit of 100 MB.
- **The HD pack's index must carry the project's signature**, as in its launcher; every file is checked against it.
- **GitHub Actions are off** for this repository: the project's checks would use up private minutes.
- **The app is signed for this Mac only.** Build it on each Mac.

## Verification

1 January 2027, on a MacBook with an M3 and macOS 27:

- The whole test suite with the game's files (`ctest --preset macos-clang`): 1,635 tests, none failed, 3 skipped.
- Every key above in a loaded game, by a script in a Metal window, with pictures of each. The motion trace has no extra frames while Smooth Motion is off or the original look is on, and has them again after.
- `mac/hdpack.py`: all 11,964 files match; five missing or damaged ones in a copy were fetched and the copy was whole again; an index with a changed text or signature is refused.
- GOG's installer made the same game files as the copy played with.
- `mac/setup.sh` from a fresh clone of this repository, and the app it made, started without a screen.
- Not tested: another Mac, a second display, downloading the whole HD pack with this script, and the code's formatting (clang-format).
