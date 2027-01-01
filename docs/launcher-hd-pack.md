# The HD pack in the launcher: how it is cut, sent and kept up to date

One page, written before the code. The code is `launcher/core/pack.*` here and `pipeline/pack_release.py` in [iwd2r-hd-pack](https://github.com/thierbig/iwd2r-hd-pack). Nothing is published yet: the launcher has no key and no address, and asks nobody.

## What it is

About 11,000 files and 8 GB now (28 December 2026), more every week. Measured: creatures 8,252 files, 5.4 GB; interface 2,385, 1.3 GB; 18 of 105 maps, 0.9 GB; 3 movies, 0.6 GB; portraits 167, 76 MB; chapter screens 7, 12 MB. Packing them smaller gains nothing (deflate leaves 99 to 100% of the large ones), so files travel as they are. 1,437 of them are the same as another one (430 MB); those are sent once.

## Parts, bundles, the index

- **A part** is what the player picks: maps, creatures (with effects and items on the ground), interface, portraits, chapter screens, movies, AI voices. A part whose entry says `"optional": true` is only fetched when the player marks it. Each part is one folder of the installed pack, `packs/hd/areas`, `packs/creatures` and so on, and the game uses its own art for a part that isn't there.
- **A bundle** is a file on the release page: many files of one part one after the other, at most 1 GB (GitHub takes less than 2 GiB). It never changes once it is out. It says nothing about itself; the list knows what lies where.
- **The index**, `iwd2r-hd-pack.txt`, is one small signed file: the pack's number, what changed, and for each part its name, size, version and the hash of its list. **A part's list** has each file's name, size, SHA-256, and its place: bundle and first byte. Only the index is asked for at the start (3 KB); a list (1 MB at most) when it is needed. The signature covers the index, the index the lists, a list its files, so nothing unsigned is ever used.

The launcher asks for **byte ranges** of a bundle: exactly the files it lacks, in one request as long as they lie together. GitHub's release files answer such requests (tried: 206, from the right byte).

## What an update costs

The tool compares with the pack before and puts only new and changed files into a new bundle. The old bundles stay where they are, in the older release, and are still used for everything else.

| What changed | To upload | A player who has it gets |
|---|---|---|
| Ten characters (about 250 files) | 160 MB and the creatures' list | the same 160 MB, one request |
| One map | 4 to 300 MB | the same |
| Nothing in a part | nothing | nothing |

Nobody has to ask for an update: at each start the launcher fetches what is newer or damaged among the parts that are there, and goes on with a download that was cut off, unless the look for updates is switched off (`App::KeepPackCurrent`).

A new player skips the outdated bytes in old bundles. When less than half of a bundle is still used, the tool sends its live files again in a new one; players who have them notice nothing, because files are compared, not bundles. The older releases must stay up as long as the lists name them; the tool says which.

## On the player's disk

New files go to `packs/new/<part>/`, each under a temporary name until its hash is right. The game never looks there. When the part is whole and flushed to the disk, `packs/new/<part>.json` says "ready", and only then the change begins: the part's folder is moved away, the new files are moved in, and it gets its name back. A power cut in the middle leaves the part missing for a moment (the game shows its own art), and the launcher finishes the change at its next start and before each Play. Files are never mixed under the game's feet, and unchanged files are not copied, so an update needs only the room of its new files.

| What goes wrong | What happens |
|---|---|
| Stopped, connection cut, PC off | What is here stays, also half a file. The next try checks it and asks for the rest |
| The server is slow | It keeps going, with speed and remaining time on the page. The player can play meanwhile: the parts go in when the game has ended |
| The server is silent | 30 seconds, then a new try; after five tries without a byte it says so and stops |
| A file is damaged on the way | It alone is fetched once more. Wrong twice: the part isn't changed, the other parts are |
| Wrong or no signature, an older index | Nothing of it is used |
| Not enough room | Said before the download. When the disk fills up later: said, and nothing is lost |
| A file on the disk gets damaged later | Repair finds it and takes it away (the game then uses its own); the next download brings it again |

**Removing** a part takes its folder away first and deletes it then. Its settings go with it.

**Settings.** With a part in place, the launcher writes `HD Pack`, `Creature Pack`, `Smooth Creatures=1`, `World Scale` (2 where the screen has room; the HD art doesn't show at 1) and `Zoom`. The pack can be switched off without removing it. The launcher doesn't offer a folder of the player's own; one written into `icewind2.ini` by hand is left alone while the pack is on.

## Left to decide by the owner

The index's address and the page it lies on; whether the pack is signed with the game's key or one of its own; which parts are marked at first.
