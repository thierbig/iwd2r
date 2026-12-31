# The launcher's mod manager

Players bring any WeiDU mod; the launcher makes installing and removing it easy. We ship, host and list no mods.

## What the player sees

A **Mods** page, reached from the start page.

1. **Add a mod:** drop a .zip, an .iemod (a ZIP too) or an unpacked folder on the window, pick one with Browse, or paste a GitHub address. Other archives (.rar, .7z, an .exe) are refused with "Unpack it and drop the folder here".
2. **Its card:** name, author, one line about it, version, links to its readme and page. Then its choices, as WeiDU lists them: groups fold, choices that exclude each other are radio buttons.
3. **The list** of mods in the order they are installed. Each can be switched off, moved, configured or removed. Nothing happens to the game until **Apply**, which says what it will do.
4. **Apply** builds the modded game and says how it went, mod by mod. A failure names the mod, shows the end of what WeiDU printed, and offers "Go on without it".
5. The start page then plays the modded game, with "Play without mods" as a link.

Before the first mod: "Mods are programs made by other people. They can do anything on this computer. Only add mods you trust."

## How it works

- **The base stays clean.** `games/vanilla` and `games/iwd2ee` are never modded. The modded game is a copy of one of them, `games/vanilla-mods` or `games/iwd2ee-mods`, each with its own list of mods.
- **Every Apply builds afresh** from the base into `….new`, runs WeiDU for each mod in order, checks WeiDU.log against what was asked, and only then takes the place of the old one. Removing a mod is building without it, so WeiDU's uninstall is never needed. A stop, a crash or a power cut at any point leaves the modded game that was there. When the only change is mods added at the end, the copy may start from the current modded game instead of the base, as long as the result is the same.
- **Saves** of the modded game are its own and move along with each Apply. The first Apply offers to copy the base's saves. A warning says that a save made with a mod may not load without it, when a mod is removed.
- **Mods are kept** unpacked in `mods/<id>/`, with what is chosen in `mods.json`. `<id>` is the .tp2 name without `setup-`.
- **About a mod:** from `<id>.ini` beside the .tp2, section `[Metadata]`, the format mod authors already write for Project Infinity: Name, Author, Description, Readme, Forum, Homepage, Download, Before, After. Everything in it is optional; without it the .tp2's own name, author and version are used. We write our own reader and copy nothing from other managers.
- **Order:** as added, corrected by Before and After; a circle is named and left to the player. For the Enhanced Edition its own compatibility patch (iwd2ee_mod_compatibility_patch, which comes with it) runs after all mods, as its readme asks.
- **Choices** come from `weidu --nogame --list-components-json`. Its output has warnings before the JSON.
- **Questions a mod asks while it installs** (READLN) are shown with an input line, and the answer is remembered for the next Apply. An installer that waits must never look like one that hangs.
- **What can't work here** is said beforehand or afterwards, never silently: a mod that patches iwd2.exe or brings DLLs for it has no effect on iwd2r. Found by the .tp2 naming iwd2.exe and by its hash before and after. Mods for other games (GAME_IS without iwd2) are named as such.
- **GitHub:** the newest release's .zip for this system, else the source ZIP; no key, no account, the request says nothing about the player. "Look for new versions" asks for each mod that has a Download address on GitHub, only when pressed.
- **Share the list:** save it as a small text file (names, versions, addresses, choices, answers) and load one. Loading fetches what has an address and names what must be found by hand.
- **Repair, Uninstall, the locks, updates of iwd2r and of the Enhanced Edition** know the modded copies. A new Enhanced Edition or other parts of it mark the modded copy as out of date, with one button to build it again.

## Safety

- Everything in a mod is untrusted: archives go through `core/unzip` (safe names, limits), links in them are refused, the .ini's addresses are only opened when they are http or https, text is shown as text.
- WeiDU runs in the copy, with the job's stop, like the Enhanced Edition's installer. Nothing of the player's own installation is written.
- Removing deletes only what the launcher made, each by its name; no link is followed.

## Order of work

1. `core/mods`: add, read, list, order, Apply, with tests against small made-up mods and the tests' fake WeiDU; unattended steps for all of it.
2. Real mods, headless: the four of docs/mods.md on Linux, on the original and on the Enhanced Edition; then Windows.
3. The page, the start page's switch, drag and drop.
4. GitHub, sharing the list, questions of installers.
