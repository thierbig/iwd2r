# Testing localized game data (T18)

## French GOG 2.01

Tested on Linux with iwd2r `532331ceb`, GCC, 800×600, seed 1. The English
and French Windows downloads of GOG build `58012874571713370` contain
byte-identical `IWD2.exe` files (SHA-256
`ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e`).
Compare the original files from the same build before any compatibility
patches. The French data includes both `dialog.tlk` and `dialogF.tlk`.
Each has 41,422 entries, with different text at 236 indices.

| Check | Result |
| --- | --- |
| Start screen | French menu and accented labels. The start checkpoint matched. |
| Character creation | All 20 checkpoints in `chargen_replay` matched. Accents displayed in the race description and ability screens. |
| Opening dialogue | Male and female characters both finished the conversation with Hedron. File access monitoring confirmed reads from `dialogF.tlk` during the female character's conversation. |
| Save and load | Both characters could save, walk away and reload. The party moved from (2328, 905) to (2216, 918) and returned to (2328, 905) in AR1000 after loading. |

### Replaying the checks

Use a private copy of the French game with an empty `mpsave` and set
`IWD2_DATA` to its root. With the Linux GCC build available, run
`python3 tools/play.py --linux --headless --no-build --script scenarios/text_screens.txt`
to capture the menu, options and character screens. Repeat with
`--set "Program Options/Text Renderer=scalable" --shot-presented` to inspect
the scalable text in the `*-presented.png` files.

For the save test, use a temporary copy of [save_load.txt](../scenarios/save_load.txt).
Hedron's opening line wraps onto an extra line in French. The first English
click at (300, 399) falls above reply 1, which moves down to about y=412.
In the opening conversation only, replace the five reply clicks with
`key 1`, `key 4`, `key 1`, `key 1`, then `key 1` after Continue. Keep
the Continue click at (398, 583). Add `wait 1` after each replacement
to account for the cursor movement frame and keep all existing waits.
For a female character, change the gender click from (400, 286) to (400, 321).

In replay mode the adjusted English run still matched all 12 checkpoints in
[save_load.expect.json](../scenarios/save_load.expect.json). On French data
only four values differed. The autosave's localized name changes both
`slots[0].name` and `slots[0].file` on the save and load screens.

### Open question

The file timestamp still shows English day and month abbreviations with
`LC_ALL=fr_FR.UTF-8`. The in-game chapter and time are in French. Both
original screens push the same date format at 0x63CEAA and 0x65C253
(string at 0x8B42EC). Check the original on French Windows before changing
how the port formats file dates.
