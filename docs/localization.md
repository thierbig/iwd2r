# Testing localized game data (T18)

## French GOG 2.01

Tested on Linux with iwd2r `532331ceb`, GCC, 800×600, seed 1. The English
and French Windows downloads of GOG build `58012874571713370` contain
byte-identical `IWD2.exe` files (SHA-256
`ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e`).
Compare the original files from the same build before any compatibility
patches. The French data includes both `dialog.tlk` and `dialogF.tlk`.
Each has 41,422 entries, with different text at 236 indices.

Both downloads also ship the same `CHITIN.KEY`. It lists the English
sizes for two archives that are smaller in the French release. This
matters for the launcher's check before it copies the game.

| Archive | Bytes in KEY and English download | Bytes in French download |
| --- | ---: | ---: |
| `data/GUImos.bif` | 26,991,200 | 26,991,004 |
| `data/SNDvo.bif` | 102,721,547 | 91,648,108 |

| Check | Result |
| --- | --- |
| Start screen | French menu and accented labels. The start checkpoint matched. |
| Character creation | All 20 checkpoints in `chargen_replay` matched. Accents displayed in the race description and ability screens. |
| Opening dialogue | Male and female characters both finished the conversation with Hedron. File access monitoring confirmed reads from `dialogF.tlk` during the female character's conversation. |
| Speech | The prologue and all six voiced lines on this route through Hedron's dialogue played in French. |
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

For speech, leave the chapter screen open and let each line finish before
answering. I recorded the mix locally in a separate run with music,
ambients and effects muted. The opening of `NARR00P` and the six lines
(`HEDR001`, `002`, `018`, `019`, `020`, `021`) matched the French recordings
more closely than the English ones by their volume over time. Offline
speech recognition also identified French. This samples the opening.
Of the 593 WAV resources in `SNDvo.bif`, 586 differed between languages.

### Comparing the French original with iwd2r

I also replayed the adjusted save test on the French GOG executable under
Wine 11.23 (GDI, `fr-FR`) and on Linux with the extended replay recorder
and engine from `566b9ff9f`. Use the same volume settings on both sides.
The recorder mutes the game, and leaving the port unmuted changed the AI
random state from world entry onwards.

With both muted, the replay comparison matched all 12 checkpoints and
137 periodic dumps for each gender. The two runs ended at frame 4127.
In each pair, 13 of 16 screenshots matched pixel for pixel, including
the chapter and all six dialogue screens. The three remaining differences
were confined to the clock in the save and load lists.

Both showed English day and month abbreviations, with the in-game chapter
and time in French. The original screens use the same date format at
0x63CEAA and 0x65C253 (string at 0x8B42EC). Native French Windows remains
untested.

## French IWD2EE

I tested the [IWD2EE build](iwd2ee.md) with the launcher's pinned mod
revision `60de546` and WeiDU 251 on separate copies of the French game.
The stock `dialog.tlk` language ID is 1. In this revision of
`iwd2ee.tp2`, French is WeiDU language 3. With language 0 the core
detects the French game at string 32033, tries to apply the corrections
and rolls back with `No translation provided for @57000`.

With language 3, component 1000 installed and both TLKs grew to 41,784
entries. All 33 indices in the French correction block changed in both
files. The engine started the IWD2EE rules runtime and passed the start
screen and 20 character creation checkpoints with the core installed.

### Chapter 4 voice correction and its TLK reference

The prologue is row 0 in `CHAPTERS.2DA`. Row 3 uses string 19435
(`NARR003`), and row 4 uses title 16206 and narration 14450 (`NARR004`).

IWD2EE replaces the original narration to remove a redundant expression
about 19 seconds in. The French text and audio make the same correction.
The core copies the corrected `NARR004.wav` into `override`, byte for byte.

The issue is the link between the two. The original TLK entry at 14450
names `NARR004`. After `STRING_SET 14450 @57025`, both TLKs have the
corrected text but an empty sound name. The replacement WAV is present.

To reproduce, enable cheats in a test copy, finish Hedron's conversation,
open the console with Ctrl+Tab and enter `CTRLALTDELETE:SETCHAPTER(4)`.
The chapter text appeared in French, but the game never read the override.
With music, ambients and effects muted, the last 30 seconds of the audio
capture were silent. The same test played the original voice on stock data.

On a second copy, I reapplied the same translation at 14450 with
`[NARR004]` after the closing delimiter of `@57025` in the French
`typo.tra` entry. The same run read the override and played the corrected
French narration. The engine and the WAV were unchanged.
