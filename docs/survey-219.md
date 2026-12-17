# Survey: issue #219 area nineteen — screens and UI controls

2026-12-13 · `bartschneider` lane (Linux survey worker) · issue #219

Area nineteen is the UI layer: the `CScreen*` screens, the `CUIControl*` widgets and
`CInfButtonArray`, the action bar's button model. Every row here is still `read-only` on
`main` (`3c71396e`): the two layout findings of this area landed with PR #248
(`a02e96e6` CObject's three-slot vtable prefix, `8b31a7ab` the CUIManager/CBaldurEngine/
`CScreenMap`/`CUIControlButtonMapAreaMap` packing) and the `0x62D890`
`CUIControlButtonInventorySlot::OnLButtonUp` body fix (`add6e233`) is on `main`, but no
row has measured evidence. GLM is off both families, so these rows are this lane's only.

## What was surveyed

**265 rows** on `main` (`3c71396e`) matching the three named families — 176 `CScreen*`, 81
`CUIControl*`, 8 `CInfButtonArray*` — exactly the issue's 265. Each row was decided from
its evidence (`docs/evidence/<addr>.md`: what it reads/writes, the decompile/listing, the
WSO delta, the fork comparison), our body in `src/`, the in-tree tests, the runner/replay
contract (`oracle/replay/schema.json`) and the scenario set.

**Reconciliation.** The brief expected the ten input files to hold 404 rows against a
265-row scope. They hold **265 records**, not 404: after unwrapping the multi-line
rationales the ten files contain 416 physical lines — 265 records plus group preambles,
separator lines and trailing `---NOTES---` sections — and no duplicate address and no
out-of-scope row (every record's function is `CScreen*`, `CUIControl*` or
`CInfButtonArray*`; the three `CScreenSave` rows the group files labelled only
`SummonPopup`/`ResetSaveAsPanel`/`OnErrorButtonClick` are in scope, and `0x66BB00`'s
record had lost its function name in the group file — recovered as
`CScreenSpellbook::OnCancelButtonClick` from `docs/evidence/66BB00.md`). **Nothing was
dropped**: the files arrived already scoped, so the dedupe/out-of-scope pass was a
no-op. The group sizes are A1 38, B1 28, B2 15, A2 24, C 39, D 18, E 23, F 18, G 30,
H 32.

**ORACLE** (this issue's name for the #218 doc's CASEABLE) means a fixture can build
the input by hand: zeroed screen/control/sprite
blocks with the named members set, the shared `0x723EA0` chitin→engine-character
recipe already in `oracle/cases/ui_misc.cpp`, hand-built panels and controls with fake
vtables, 2DA text laid into both sides' `C2DArray`, and callees hooked where the case
must control them. **REPLAY** is the verdict when the row only makes sense in a running
game and its effect lands in a dumped field (`screen`, `slots`, `world.party[]`, inventory,
`game.party_gold`, `game.members[].xp/level/inventory`) or in the scenario's own shots;
the scenario that drives it is named per row.

**Emu cross-check (G/H plus the rest of the set).** `tools/emu/cases/` holds 458 case
files, 456 of which carry an `exe` address; 20 are on UI functions
(`CInfButtonArray::SetSelectedButton` 0x452C50, `CUIControlBase::SetInactiveRender`
0x4D25A0, `CUIControlScrollBar::OverThumb` 0x4E5000, `CInfButtonSettings` 0x587960,
`CInfButtonArray` subs 0x587F80/0x588CB0/0x594170/0x5959A0/0x595EB0,
`CScreenCharacter` 0x5DBC80/0x5EFCC0, the 0x5EBC60 character button ctor,
`CScreenInventory`'s two id maps 0x630BD0/0x630EB0, the history icon/image ctors
0x633D50/0x634B60, `CUIControlButton`'s own dtor 0x634390, `CUIControlButtonSavePopupDone`
0x65F350, `CScreenWorld::GetActivePanelID` 0x691130 and
`CUIControlButtonInventoryHistoryImage::Render` 0x799C90). **None of the 265 rows is
one of them** — every landed UI case is a sibling member of a class whose other methods
are here, and the address overlap is empty (all 265 addresses against every case's
`exe` field). So no row is `trace` by an existing emu case, and no G/H REPLAY
recommendation was downgraded: the 0x62D890 case is a *new* one and lands separately
(S3). G's emu audit did find dangling references: 0x5FED80, 0x654780, 0x661CC0 and
0x66FA90 cite WSO `dump-*`/`readout-*` fixtures that do not exist under
`tools/emu/cases/` (`docs/survey-203-emu-2.md`); the verdicts below do not rely on them.

The dump explains why whole screens come out ORACLE rather than REPLAY: it carries only
`screen`, `rng_state`, `globals`, the `chargen` block, `world`, `game` (gold/xp/level/
`class_levels`/inventory) and `slots` — **no screen engine fields at all** (0x106, 0x611,
0x64a, 0x7bc, 0x7f6, 0x846 and the rest). A screen row is REPLAY only when its visible
effect is a panel/engine state change a recorded scenario actually performs and a shot or
checkpoint pins, or a gold/inventory/xp transfer.

## Summary

| family | rows | ORACLE | REPLAY | NEEDS-STATE | SKIP |
|---|---:|---:|---:|---:|---:|
| `CScreen*` | 176 | 64 | 55 | 19 | 38 |
| `CUIControl*` | 81 | 36 | 23 | 3 | 19 |
| `CInfButtonArray*` | 8 | 0 | 4 | 0 | 4 |
| **Total** | **265** | **100** | **82** | **22** | **61** |

## Batches

Oracle cases first (they need no recording), then one replay batch per screen cluster.
One PR per batch.

### Oracle batches

| # | case file | rows | addresses |
|---|---|---:|---|
| 1 | `oracle/cases/ui_character.cpp` (new) | 42 | 0x5D5220, 0x5D72D0, 0x5D8B50, 0x5D8EA0, 0x5D97B0, 0x5DA200, 0x5DAA40, 0x5DBB20, 0x5DBDE0, 0x5DC9D0, 0x5E0B20, 0x5E0FD0, 0x5E1910, 0x5E1F50, 0x5E2210, 0x5E3B80, 0x5E4560, 0x5E5330, 0x5E71A0, 0x5E7790, 0x5E7C50, 0x5E87E0, 0x5E8B70, 0x5E94C0, 0x5EB5E0, 0x5EBFA0, 0x5EC420, 0x5ED6F0, 0x5EDD50, 0x5EE930, 0x5F6830, 0x5F6EA0, 0x5F6FD0, 0x5F7340, 0x5F7850, 0x5F7B00, 0x5F84E0, 0x5F88D0, 0x5F8B50, 0x5F8C10, 0x5F8C90, 0x5F91F0 |
| 2 | `oracle/cases/ui_screens.cpp` (new) | 15 | 0x5D3A80, 0x5FD0A0, 0x623EA0, 0x626140, 0x626880, 0x626AE0, 0x626C70, 0x629230, 0x629740, 0x62A060, 0x62C970, 0x62CD60, 0x631130, 0x631640, 0x659B10 |
| 3 | `oracle/cases/options_screen.cpp` (new) | 9 | 0x6543A0, 0x6551F0, 0x656090, 0x6565B0, 0x656B00, 0x6575A0, 0x657D80, 0x6580B0, 0x658760 |
| 4 | `oracle/cases/store_screen.cpp` (new) | 11 | 0x671FC0, 0x672E20, 0x676610, 0x676780, 0x676D80, 0x6774A0, 0x677610, 0x677980, 0x677AF0, 0x6817A0, 0x682D10 |
| 5 | `oracle/cases/ui_inventory.cpp` (new) | 4 | 0x62D4B0, 0x631E10, 0x632530, 0x632A70 |
| 6 | `oracle/cases/spellbook.cpp` (new) | 3 | 0x66A100, 0x66A8C0, 0x66C380 |
| 7 | `oracle/cases/ui_map.cpp` (new) | 2 | 0x643CC0, 0x644390 |
| 8 | `oracle/cases/ui_misc.cpp` (extend) | 14 | 0x5D76E0, 0x5D7B80, 0x5D9610, 0x5ED5A0, 0x5EDAB0, 0x5EE000, 0x5EE3F0, 0x5EE4F0, 0x5F6BD0, 0x5F9580, 0x5F9640, 0x5F9720, 0x6595A0, 0x69CB40 |

The eight batches sum to the 100 ORACLE rows. `ui_screens.cpp` also hosts the
`CScreenInventory` rows because their notes charter it there (`ui_inventory.cpp` takes the
inventory *controls*); the options rows charted `tests/test_options_screen.cpp` instead of
a case file — the batch is the case-file form of the same fixture, and either form is
acceptable if the author prefers the unit-test route.

### Replay batches

| scenario | existing? | rows | addresses |
|---|---|---:|---|
| `record_tour` | existing (green, re-recorded 2026-12-15 for W4 + follow-ups + journal Rest) | 24 | 0x617D80, 0x6285B0, 0x628D20, 0x628E70, 0x62A4B0, 0x62C4E0, 0x62DBF0, 0x62DDE0, 0x6305B0, 0x630930, 0x632C10, 0x632CE0, 0x633960, 0x633CA0, 0x634430, 0x6345A0, 0x636D40, 0x668D10, 0x6692A0, 0x66A750, 0x66BB00, 0x66BEE0, 0x66DC30, 0x66EF00 — **W4 leg landed 2026-12-15** |
| `inventory` | existing (green) | 16 | 0x626DD0, 0x6285B0, 0x628D20, 0x628E70, 0x62A4B0, 0x62C4E0, 0x62D890, 0x62E7D0, 0x62F360, 0x6305B0, 0x630930, 0x631790, 0x631A20, 0x633960, 0x633CA0, 0x6345A0 |
| `action_bar` | existing (green) | 5 | 0x588240, 0x58A340, 0x58FF20, 0x594720, 0x77B530 |
| `save_load_screens` | existing (green) | 10 | 0x63BE80, 0x63C940, 0x63D460, 0x63D720, 0x655910, 0x656FF0, 0x65BCF0, 0x65CAB0, 0x65DB30, 0x65E9B0 — **landed 2026-12-14 (W1a)** |
| `first_fight` | existing (green) | 2 | 0x614EF0, 0x620560 |
| `store` | existing pending `scenarios/pending/store.txt` — needs the post-`Dock_Goblin_Quest` save | 12 | 0x6740F0, 0x678050, 0x67A070, 0x67A130, 0x67ABF0, 0x67B030, 0x67C710, 0x67DEA0, 0x681500, 0x681EE0, 0x6913C0, 0x691B50 |
| `store_bag` | new (or a store extension) | 3 | 0x678900, 0x67A5B0, 0x685090 |
| `store_container` | new | 2 | 0x679170, 0x679810 |
| `store_identify` | new | 2 | 0x67B640, 0x6822F0 |
| `store_temple` | new (or a temple stop added to `store`) | 1 | 0x67B8A0 |
| `options` | existing `scenarios/options.txt`, checkpointed and recorded 2026-12-14 (#219 W2) | 3 | 0x653E20, 0x654780, 0x654E30 |
| `start_screen` | existing `scenarios/start_screen.txt`, recorded 2026-12-14 (#219 W2) — the boot menu is the **connection** screen, so neither row flips | 2 held | 0x66F510, 0x66FA90 |
| `party_selection` | existing `scenarios/party_selection.txt`, checkpointed and recorded 2026-12-14 (#219 W2) | 1 | 0x661CC0 |
| `level_up` | existing (recorded) — stops at the record screen; 0x5E56F0 and 0x5E6A30 are measured by `console_cheats` | 1 | 0x5E6A30 — **landed 2026-12-15 (W9)** |
| `chargen` | `chr_druid_cast` (pending, recorded) + a new `chargen_cancel` | 3 | 0x613B20, 0x615F50, 0x6175A0 |
| `world_map_travel` | **landed 2026-12-17**: `scenarios/world_map_travel.txt` + `.expect.json` (33 checkpoints, 160 frame dumps, 0 failures; AR1200 terrain-14 travel click -> state-1 world map -> AR2000) | 2 | 0x69ACF0, 0x69D0F0 |
| `container_loot` | new (green, recorded 2026-12-15) | 2 | 0x6957E0, 0x696140 — **landed 2026-12-15** |
| `console_cheats` | promoted to `scenarios/` in S4 W3; extended in W9 with the invalid-equipment leg (41 checkpoints, 170 frames, MATCH) | 2 | 0x5E56F0, 0x77BF30 |

The eighteen replay batches sum to the 82 REPLAY rows. The 22 NEEDS-STATE
rows have no scenario today (connection/DirectPlay, popup-only store rows, chargen summary
text, the encumbrance render, the level-up spell panel, party wipe/rest/straggler arms);
their blockers are in the row reasons.

**2026-12-14 (#219 S4 W1d) status — eight rows flipped, two held back.** The
`record_tour`, `first_fight` and `action_bar` captures were re-measured on the
Linux gate box at d588b7c8 (headless `build/linux-gcc/iwd2r`, seed 1):

- `action_bar` — 35 of 35 checkpoints and 120 of 120 periodic frame dumps
  match the capture's `original/`; 0x588240, 0x58A340, 0x58FF20 and 0x594720
  flip to `kind: replay` on that plus the eight bar shots, and 0x77B530 on a
  rule-2 crop of the twelve buttons (strip y 444..482: 0 of 17,328 pixels in
  all nine shots, 0 per cell). The capture predates ba6e7636 (2026-12-13), so
  `world.container` reads `<missing>` on the original's side everywhere —
  every pre-13-December recording has that skew, and it is the only field the
  comparison flags.
- `first_fight` — 39 of 39 checkpoints, 190 of 190 frame dumps for 0x614EF0
  (the Finish/accept click), which flips.
- `record_tour` — 0x617D80 (Auto Pick) flips: the run reaches
  `wizard_arcane_done` with the original's chargen block and agrees with all
  40 checkpoint expectations it reaches.
- **Held back**: 0x620560 kept `read-only` — **resolved 2026-12-15**: the
  2026-12-06 original ran without Auto Pause State=547; `first_fight` now
  carries `# auto-pause: 547`, its new rig recording compares 40 of 40
  checkpoints / 190 of 190 dumps (goblin hp 0, xp 37 at `projectile_arrived`
  and `spell`), and the row flips to `kind: replay`. 0x615F50 and 0x613B20 stay
  `read-only`: `chr_raise_druid`/`chr_druid_cast` were verified on our side
  (runs/20261103-045832) but the original's recording was never made, so no
  `.expect.json` exists. 0x77BF30 stays with the level-up run
  (`scenarios/pending/console_cheats.txt`) as its sibling.
- Two defects found while measuring, neither this batch's: `record_tour`'s
  two-character party dies in `CInfGame::LoadArea`
  (`pSprite->GetArea() == NULL`, InfGame.cpp:4774) at the Party Formation
  Done, identically on the 6 Dec main build; and the `stealth` shot of
  `action_bar` differs from the original in 331 pixels of the hidden party's
  sprite (one step in one channel).

**Landed (2026-12-14):** the six `record_tour` spellbook rows (0x668D10, 0x6692A0, 0x66A750,
0x66BEE0, 0x66DC30, 0x66EF00) are `kind: replay` on the re-recorded capture now in
`replay-runs/record_tour` (81 of 81 checkpoints, 254 of 254 periodic frame dumps, the four
spellbook shots pixel-identical), and `spellbook` is enabled in `oracle/replay/screens.json`.
0x66BB00 stays `read-only`: the capture has no popup-cancel click, so its switch is the
cluster's one open row.

**2026-12-14 (#219 S4 W2) status — four rows flipped, two corrected and held.**
Three scripts that existed without checkpoints (or without an `.expect.json`)
were given one and recorded on the rig from the W2 branch (Windows Sandbox, MSVC
x86 `injector`/`recorder`, seed 1); every capture was then compared on the
Linux gate box against `build/linux-gcc/iwd2r` at this branch:

- `options` — `scenarios/options.txt` gained five checkpoints. 5 of 5
  checkpoints and 7 of 7 periodic dumps match (`replay-runs/s6w2/s6w2-options`,
  injector exit 0, `frame=231`), all five shots pixel-identical, and `options`
  is now in `oracle/replay/screens.json` so every dump field at those
  checkpoints compares. 0x653E20, 0x654780 and 0x654E30 flip to `kind: replay`.
  One correction: the run's Graphics step now clicks **Done** (671,350), not
  Cancel — Cancel is `OnCancelButtonClick` (0x654960), and only Done reaches
  `OnDoneButtonClick`'s case-6 arm.
- `party_selection` — five checkpoints around the Modify round trip. 5 of 5
  checkpoints and 19 of 19 dumps match, six shots pixel-identical. 0x661CC0
  flips. Correction: the Select Party list is **popup 10 over the Party
  Formation main panel**, so the run drives `EnableMainPanel(FALSE)` at
  activation, `TRUE` on Modify's DismissPopup, `FALSE`/`TRUE` on the leave-game
  confirmation and its Cancel — not a "Modify popup".
- `start_screen` — recorded (1 of 1 checkpoint, 2 of 2 dumps, shot
  pixel-identical) but the checkpoint reads **`screen: "connection"`**, on the
  original's side too: the boot menu is `CScreenConnection`, not `CScreenStart`.
  Enabling `start` would list a screen no capture on either engine reaches.
  Four probed routes to a `CScreenStart` activation (boot Load Game cancelled
  by ESCAPE and by its Cancel button, in-game Quit Game confirmed, the
  party screen's leave-game Exit) all end back on `connection`, so 0x66F510 and
  0x66FA90 stay `read-only` with that finding written into their notes.
- `save_load_screens` — six saves instead of one, so `CScreenSave::StartSave`
  enters the save screen at `m_nTopGameSlot = 1` and the load screen at 1 as
  well. 6 of 6 checkpoints and 217 of 217 dumps match
  (`replay-runs/s6w2/s6w2-save_load_screens`, injector exit 0, `frame=6524`),
  the `slots` list identical; the four render rows' scrolled-arm note is in
  their evidence. The only differing pixels are the save file's wall-clock
  stamp line (x292..312, the machine clock at save time) and the world's
  message band, as on the one-save capture.

## Rows — `CScreen*` (176)

### CScreenCharacter (38)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x5D5220 | CScreenCharacter::CScreenCharacter | ORACLE | No readable inputs, so the case calls the ctor on zeroed storage and compares the stores: the (VK_DOWN, 4, 0) key-info push in the 90-entry table, the +0x14/+0x18 clear of each spell list, the 24/64-byte level-up arrays at 0x17A8/0x17C0/0x1800, and the kept one-past-the-table VK_PROCESSKEY write. New oracle/cases/ui_character.cpp (the shared CScreenCharacter fixture A2's 14 rows also need). |
| 0x5D6C60 | CScreenCharacter::EngineGameInit | NEEDS-STATE | The body's only writes are panel activations after m_cUIManager.fInit(CResRef("GUIREC")) builds the panel set from the key table, which a case cannot load; the dump has no panel state (record_tour's record_* checkpoints carry only screen and xp). |
| 0x5D72D0 | CScreenCharacter_OnKeyDown | ORACLE | Key dispatch on m_pVirtualKeysFlags with hand-built popups: the case sets the popup id and records which path ran, pinning Escape before CUIManager::OnKeyDown (cancel the popup, else SelectEngine(m_pEngineWorld)), Enter's popup-51 exception, and the portrait keys 1-6 only without a popup. GetManager()->GetPanel(18) at 0x5D72D0 is the +0xCC slot the #248 CObject prefix fix restored; ui_character.cpp. |
| 0x5D76E0 | CScreenCharacter::OnMouseMove | ORACLE | Pure IsOver rect math on four hand-built panels: on popup 57 the mouse over control 2 must pick scroll bar 3 and elsewhere 4 (ours had them swapped), while popups 11/16/56 pick 3/7, 9/1 and 91/104; extend oracle/cases/ui_misc.cpp. |
| 0x5D7B80 | CScreenCharacter::GetCurrentPortrait | ORACLE | Constant portrait tables plus a gender switch on the screen's +0x802 and the sprite's 0x3E4A; the case pins both tables and the empty CString after the 0x6E7 assert for an unknown gender. ui_misc.cpp. |
| 0x5D8B50 | CScreenCharacter::sub_5D8B50 | ORACLE | SRTABLE (column SRFILE, row the race name) to SRLIST column 0 to SRLIST column 3 shown in text 0 of panel 53; 2DA text plus a recording text display pin the atol/ToNumber path and the WORD constant 0x84EB2E, and the fork's dump-5D8B50 is decided here. ui_character.cpp. |
| 0x5D8EA0 | CScreenCharacter_LevelupStartAbilities | ORACLE | A sprite block plus 2DA rule tables pin every write: GetNextLevel, the three max(new-old,0) saving-throw raises, GetStartingHitPoints' roll (its rng draw order too), m_attackBase from sub_546B60, lay on hands, the 24/64-byte levelUp copies, and the always-roll quirk at sprite 0x7282..7284/0x728E around ProcessEffectList. ui_character.cpp. |
| 0x5D9610 | CScreenCharacter::ResetAbility | ORACLE | Pure ABRACERQ/ABRACEAD/ABCLASRQ math: the race adjustment is ToNumber's int (a -2 must not become 254), the minimum is the class requirement when race min + adjustment is below it and never below 1; 2DA text pins it. ui_misc.cpp. |
| 0x5D97B0 | CScreenCharacter::ResetAbilitiesPanel | ORACLE | Six ResetAbility calls and then every maximum set to 0x28 (40, not ResetAbility's 50) on hand-built label controls; ui_character.cpp. |
| 0x5D9970 | CScreenCharacter::ResetSpellsPanel | NEEDS-STATE | Reads the game's m_spellsByClass lists and Demands each CSpell to test usability (sub_725330) plus the KNOWN columns for a bard or sorcerer, and no dump field carries the spell popup; a case cannot build the game's SPL-backed lists. |
| 0x5DA200 | CScreenCharacter::ResetFeatsPanel | ORACLE | With a3: ProcessEffectList, m_nExtraFeats = m_nLevelUpFeats (0x64C), m_storedFeats[n] = GetFeatValue(n), m_nTopFeat to the first feat sub_763A40 allows, token NUMBER/help 36476 and the nine +/- pairs (14/15..30/31) gated per row 0..8; 2DA feats text. ui_character.cpp. |
| 0x5DAA40 | CScreenCharacter::UpdateAbilitiesPanel | ORACLE | Label strings, modifier colours and the +/- enable/disable on a hand-built panel over 2DA ability text; the corrected minus-button assert at line 3692 is the delta the case pins. ui_character.cpp. |
| 0x5DBB20 | CScreenCharacter::EnableMainPanel | ORACLE | Hand-built panels 2/0/1 and the -5..-2 border panels: the case records SetEnabled and pins the SCREENWIDTH/(field_4A28?2:1) != 800 gate and the trailing CheckEnablePortaits(1)/CheckEnableLeftPanel calls; the port's four null guards are the deliberate 13-screen layout infrastructure and the fork's unconditional deref is the disputed delta. |
| 0x5DBDE0 | CScreenCharacter::UpdateMainPanel | ORACLE | Pins the Level Up button (37) enabled by CanLevelUp (0x5E4E80) for a living creature, the race label 0x1000000F from GetRaceStringMixed (race 0 when not viewable) and the alignment assert; tests/test_character_screen.cpp drives the Level Up bit today and the case adds the rest of the page. ui_character.cpp. |
| 0x5DC9D0 | CScreenCharacter::UpdateGeneralInformation | ORACLE | Every line comes from sprite/derived fields plus 2DA: the per-class bonus spells under 10344, the damage reductions (generic first, then bludgeoning/piercing/slashing and 41404/41405, best from enchantment 5 down), the DEAD line followed by an empty line, and the double-intermediate weight allowance; a recording text display pins the text. ui_character.cpp. |
| 0x5DE2C0 | CScreenCharacter::UpdateEquipmentInformation | NEEDS-STATE | The combat page Demands the equipped CItems (main hand at equipment +0x4AD8[selected +0x4BA4], off hand through 0x726800) and reads their ITM abilities and multipliers, which a case cannot load; the combat-page test in tests/test_ui_misc.cpp is ours-side and the dump carries no page text. |
| 0x5E0200 | CScreenCharacter::UpdateMiscInformation | NEEDS-STATE | The fixed branch is the favourite spell's CSpell release (0x5E039B) and the favourite weapon's CItem (type to 10476/10477/10478/10479), both reachable only with a real SPL/ITM resref that a case cannot load; a zeroed-favourite fixture could pin the kill and percentage lines but not the fix. |
| 0x5E0B20 | CScreenCharacter::UpdatePopupPanel | ORACLE | The jump table (4, 6..13, 16..20, 50..57) sets panel activity and the scroll bar (11 to 3 when no script, 12/13 to 1, 51 to 3, 52/53 to 1) and calls the per-arm Reset/Update; hand-built panels with recorded SetActive/scroll-bar writes pin it and the other-id assert is the default delta. ui_character.cpp. |
| 0x5E0FD0 | CScreenCharacter_CheckSummonPopup | ORACLE | Pure class-level math on the sprite's derived stats plus 2DA: 6 (first wizard/monk/paladin/cleric level), 7 (new level/4 above the old level/4), 16 (ranger hated race, class level/5+1, slot below 8), 54 always, 55 (skill points), 56 (deity FEATS 14+deity then class+2); arm 8's KNOWN-table walk needs the game's spell lists and stays uncompared. ui_character.cpp. |
| 0x5E1910 | CScreenCharacter_SummonNextPopup | ORACLE | The walk 2 to 54 to 6 to 7 to 55 to 56 to 8 to 16 to 2, the bDismiss TRUE summon and the multiplayer unlock (CMessage120 / 0x518660) are observable as TopPopup transitions across hand-built popups, and the fork's dump-5E1910 rename-only reshape is decided here. ui_character.cpp. |
| 0x5E1F50 | CScreenCharacter::IsDoneButtonClickable | ORACLE | Per-popup predicates over the top popup's id and the screen's counters (spec masks 0x7FC0/7/0x38/0xFF8000, script index >= 0, skill points below 2, feat and spell counters), all fields a fixture sets; tests/test_character_screen.cpp pins 54/55/56 only and the case pins the rest. ui_character.cpp. |
| 0x5E2210 | CScreenCharacter::OnDoneButtonClick | ORACLE | The 19 popup arms each write screen or sprite fields on a hand-built screen (error ids to OnErrorButtonClick(0), 4/53/12/57/18/52 dismiss, 6 ORs the specialization, 7/54 count the level's feats and skill points off CRE 0x2FF, 11 stores a new CAIScript at level 3, 13 sanitises the export name, 17 broadcasts the portraits, 20 stores CRE 0x725A, 51 changes the biography); the fork's dump-5E2210 dropped body is decided here. ui_character.cpp. |
| 0x5E3B80 | CScreenCharacter::OnCancelButtonClick | ORACLE | The 22 arms restore from the kept copies (m_pTempBaseStats, m_pTempDerivedStats, m_pBeforeLevelUpDerivedStats): specialization, six abilities, the spell lists and the spells/domain copies, hated races, portraits/sounds/script, 54's AI type plus BStats/CDerivedStats, skills and feats by GetFeatId; hand-built screen and panels pin them and the fork's dumped body is decided here. ui_character.cpp. |
| 0x5E4560 | CScreenCharacter::sub_5E4560 | ORACLE | sub_5EFFD0's success and failure branches DisplayText 16801 in RGB(200,255,200) or 16802 in red on the world screen (0x692290, marker -1); a recording engine-world DisplayText pins the error branch that tests/test_ui_misc.cpp already drives ours-side. ui_character.cpp. |
| 0x5E5330 | CScreenCharacter::OnLevelUpButtonClick | ORACLE | When CanLevelUp: CMessageStopActions, ProcessEffectList, the kept AI type/spec (field_77C and m_nSpecialization)/base stats/derived twice plus the HP CON, then SummonNextPopup(2); tests/test_character_screen.cpp pins the three kept pointers and popup 54, the fixture pins the kept contents. ui_character.cpp. |
| 0x5E56F0 | CScreenCharacter::LevelUp | REPLAY | scenarios/console_cheats.txt (S4 W3, extended W9) finishes a level-up on a level-1 sorcerer: SETCURRENTXP(2000), the record screen's Level Up button, the class and skills popups, Done. leveled pins level 1 -> 2 and class_levels[9] 1 -> 2, world_end pins xp 2000 and world.party[0].hp/max_hp 4 -> 8; W9's belt/00SWDT97 equipment makes CheckDropEquipment drop the sword via CheckDropSlot(43) into inventory[19]. The class arms (spell tables, quick lists, animation slots, druid/barbarian/paladin arms) run their no-op paths on this character. |
| 0x5E6A30 | CScreenCharacter::CheckDropSlot | REPLAY | **Flipped to `kind: replay` 2026-12-15 (W9):** `scenarios/console_cheats.txt` equips 00SWDT97 in slot 43 at STR 16 (chargen STR 14 + the 11BELTMK belt's +2), takes the belt off (STR 14 < the sword's ITEMABIL.2DA minSTR 16) and levels up; `record` pins inventory[43] 00SWDT97 uses [2,1,0] flags 8, `leveled` pins the drop into inventory[19] and level 2, `world_end` carries it back to the world. CheckDropSlot(43)'s quick-weapon clearing and SwapItemPersonal/SwapItemPersonalInventory swap run; the inventory had free slots so the ground-pile arm is not reached. Compare 41/41 checkpoints, 170/170 frame dumps. |
| 0x5E71A0 | CScreenCharacter::ResetErrorPanel | ORACLE | The error text goes into control 3 of popups 9/10/50 (ours used control 0, the first button) and the button texts come from m_strErrorButtonText; a hand-built panel with recorded SetText/UpdateText pins it and the fork's dump-5E71A0 cosmetic cast is decided here. ui_character.cpp. |
| 0x5E7790 | CScreenCharacter::RefreshScripts | ORACLE | Empties the list (RemoveAll 0x7FB47C) before appending the standard scripts in ascending strcmp order and then the custom ones; a hand-built CStringList from the game (pGame->GetScripts()) plus 2DA script descriptions pins the order and the no-duplicates fix. ui_character.cpp. |
| 0x5E7C50 | CScreenCharacter::OnScriptItemSelect | ORACLE | Sets the selection colour at GetItemBossPosition(index * 2) because each script takes two lines, then shows the 2DA description in control 4 of panel 11; an object-array GetDeny entry plus a hand-built script list pin it. ui_character.cpp. |
| 0x5E87E0 | CScreenCharacter_UpdateFeatPanel | ORACLE | Label 0x1000000C (feats left), ProcessEffectList with the hit points kept, m_nTopFeat clamped to [0, 66], the nine feat names and scroll bar 104, then + by sub_763A40 and - by the stored value; 2DA feats text and hand-built controls. ui_character.cpp. |
| 0x5E8B70 | CScreenCharacter::UpdateClassSelectionPanel | ORACLE | Pins the fallen-monk (CRE 0x2FB bit 8 disables button 7) versus fallen-paladin (bit 4 disables 8) fix, the human/other-six-races/other gate and the per-class level labels from GetNextLevel; 2DA text and a sprite block. ui_character.cpp. |
| 0x5E94C0 | CScreenCharacter::CheckMultiPlayerViewableModifyable | ORACLE | Pins the fix that an unordered creature (Orderable(1) false) stays viewable and loses only modifiable, plus the network/single-player LEADER and CHAR_RECORDS fallback; an object-array GetShare entry plus a hand-built game block and sprite. ui_character.cpp. |
| 0x5F7850 | CScreenCharacter::ResetSkillsPanel | ORACLE | With a3: ProcessEffectList with the hit points kept, m_nExtraSkillPoints = m_nLevelUpSkillPoints (0x2BC), m_storedSkills by number, m_nTopSkill to the first skill with a cost, token NUMBER/help 17248 and the nine +/- pairs whose second control is the odd id; 2DA skills text. ui_character.cpp. |
| 0x5F7B00 | CScreenCharacter_UpdateSkillsPanel | ORACLE | Scroll bar 104, label 0x1000000C, m_nTopSkill clamped to [0, 7], names '%s (%d)' with the cost when positive (the id looked up twice), + by cost and points, - by the stored value, and the 0xFFFF00/disabled/normal colours; 2DA skills text. ui_character.cpp. |
| 0x5F8C90 | CScreenCharacter::sub_5F8C90 | ORACLE | Folders 0/1 list HELP01-02 column 0 from row 0, 2 the feat names from the scroll, 3/4 HELP03-04 from the scroll, 5 the skill names; the count at 0x184E is the constant 0x4B (75) or 0x10 (16), unused rows are emptied and the folder labels highlighted, and the fork's table-height, invented-assert and helper deltas are decided here. ui_character.cpp. |
| 0x5F91F0 | CScreenCharacter::sub_5F91F0 | ORACLE | Help text from HELP0x column 1 or the feat/skill description looked up by row, the 11-row highlight relative to the scroll and buttons 71..81 enabled below the count, all in text 2 of panel 57; 2DA text and hand-built controls, with the fork's invented asserts and no-op default arm decided here. ui_character.cpp. |
| 0x66A540 | CScreenCharacter::TimerAsynchronousUpdate | SKIP | Address-only row: 0x66A540 is the ICF-folded body CScreenSave, CScreenOptions, CScreenJournal and CScreenSpellbook already carry (world AsynchronousUpdate, UpdateCursorShape(0), the UI manager timer, CursorUpdate) and nothing in it is the character screen's; a case adds no evidence. |

### CScreenInventory (28)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x623EA0 | CScreenInventory::CScreenInventory | ORACLE | The body is the 90-entry key table (this+0x120) plus constant member defaults, and the one delta is the VK_ADD/VK_SUBTRACT repeat 0 at entries 59/61 (ours src/CScreenInventory.cpp:165/167, exe 0x623FA8..0x623FBF); a case calling 0x623EA0 on zeroed storage with CWarp::SetVideoMode/CVidFont/CPtrList_Construct hooked and byte-comparing m_pVirtualKeys pins it. Host it in the new oracle/cases/ui_screens.cpp with the CScreenSave::CScreenSave case. |
| 0x6257C0 | CScreenInventory::OnKeyDown | SKIP | The two fork deltas (a key-map loop that never advanced, and keymap case 5 -> OnLeftPanelButtonClick(4)) are ours and pinned by tests/test_screens_items.cpp "inventory: OnKeyDown runs the key map and its entry 5 opens the spellbook"; the rest of the dispatch (0xD/0x1B/0x31-0x36/0x6B/0x6D) follows the decompile unchanged. |
| 0x625E10 | CScreenInventory::TimerAsynchronousUpdate | NEEDS-STATE | The level-up branch needs a pending level-up (field_524 set, the sprite's wizard list at class index 6, 0x625F6E) on a live inventory screen before it summons popup 7 with 0x2A4E/0x2A4F; level_up.txt awards only 300 xp so nothing is ever pending, and the popup is in no dump field. |
| 0x626140 | CScreenInventory::GetPortraitByPosition | ORACLE | Rect hit test after subtracting the portrait panel's origin (+0x24/+0x28) and walking the party-sized control list; a zeroed screen block with a fake panel whose controls answer IsOver from their rects pins the id or -1. dump-626140 in ui_screens.cpp. |
| 0x626880 | CScreenInventory::UpdateCursorShape | ORACLE | Reads CInfGame::m_tempCursor (game+0x1BA1) and the held item's GetMaxStackable/GetUsageCount/GetItemIcon, ending in CInfCursor::SetCursor (0x5972E0) or SetCustomCursor (0x597C50); a case hooking those two on a hand-built item compares the pointer number, -1 for a non-stackable (the fix). cursor-626880 in ui_screens.cpp. |
| 0x626AE0 | CScreenInventory::FlushGroundPiles | ORACLE | Six pile slots, each queried one marshalled through CItem() into a CMessageContainerAddItem and handed to CMessageHandler::AddMessage (0x4F7500), then m_nGroundPileQueried cleared; a zeroed screen with the pile ids set and the handler hooked compares the message's item fields and the six flags. flush-626AE0 in ui_screens.cpp. |
| 0x626C70 | CScreenInventory::EnableMainPanel | ORACLE | The only delta is ours' deliberate GetPanel(-5..-2) NULL guards where the exe calls SetEnabled unguarded; a zeroed screen block plus fake panel vtables recording SetEnabled compares the three main enables, the border ones and the CheckEnablePortaits/CheckEnableLeftPanel tail. dump-626C70 in ui_screens.cpp. |
| 0x626DD0 | CScreenInventory::UpdateMainPanel | REPLAY | Fills panel 2's labels (name, class, race, AC, carried weight with the 0.33/0.66 colour ratio) from the shared sprite. `scenarios/inventory.txt` replays it (recorded 2026-12-14 on the rig; 39/39 checkpoints and 109/109 periodic dumps match) and its six inventory-screen shots are pixel-identical to the original's frames (0 of 480,000 px each), pinning the labels, the AC 11 and the `4 / 90 lb.` weight in the green `< 0.33` colour; the heavier-load colours and the HP<1 death fix need a load and a dead member the start party lacks. |
| 0x628200 | CScreenInventory::SelectItemAbility | NEEDS-STATE | Writes the chosen ability into the sprite's quick-item/quick-weapon button data (SetQuickItem/SetQuickWeapon, the exe's +0x3828/+0x2A18 tables) and calls CInfButtonArray::UpdateState; no dump field carries the quick buttons, and the abilities popup needs a live item with abilities. |
| 0x6285B0 | CScreenInventory::OnDoneButtonClick | REPLAY | Case 4 is the requester's Done: BeginSwap/SwapWithSlot(m_nRequesterButtonId, the count)/EndSwap, so the split stack's counts land in game.members[0].inventory[].uses; cases 3 and 6 (colour, abilities) are shots only. New scenario inventory_popups: right-click a stack, split it, Done. **Flipped to `kind: replay` 2026-12-15 (W4):** `scenarios/record_tour.txt`'s W4 leg double-clicks the five-potion stack (00POTN20) for panel 4, clicks plus twice, types 3 into the edit and clicks Done: `game.members[0].inventory[21].uses[0]` 5 -> 2 at `split_amount` and back to 5 after the re-join click (compare 112/112 checkpoints, 401/401 frame dumps). |
| 0x628D20 | CScreenInventory::OnCancelButtonClick | REPLAY | Switches on the open popup's panel id (+0x20) and dismisses it, with case 0x32 (the requester) in the dismiss group ours keeps and the fork dropped; the Cancel of the same inventory_popups requester step, shown in the following shot, is its reach. **Flipped to `kind: replay` 2026-12-15 (W4):** the requester Cancel (panel 4, 340,309) after the second double-click leaves `uses[0]` at 5 (`requester_cancelled`, pixel-identical to the original), and the abilities popup's Cancel (panel 6, 331,386) runs case 6. |
| 0x628E70 | CScreenInventory::ResetErrorPanel | REPLAY | Sets m_nErrorState (1/2/3) and the button labels from m_strErrorButtonText, plays the error sound and refills panel 7/8/9's text display; the fix is the button index, visible in the panel's shots. inventory_popups' wrong-slot step (a helm into a ring slot) raises it. **Flipped to `kind: replay` 2026-12-15 (W4):** the wrong-slot helm into a ring slot does NOT raise the popup here (it paints the info label, `wrong_slot` shot); ResetErrorPanel is reached by the rest refusal (panel 7, `inventory_rest`) and by the identify request (panel 9, `identify_popup`). |
| 0x629230 | CScreenInventory::IsAbilitiesButtonActive | ORACLE | Returns a BOOL from the item type (0xB scroll), the mode at +0x508 and GetItemUsages' count for the three weapon buttons or the eight quick-weapon buttons; a fixture with a hand-built item in the sprite's slot and the screen's selected button pins both arms. abilities-629230 in ui_screens.cpp. |
| 0x629740 | CScreenInventory::IsUseButtonActive | ORACLE | Modes 0/2/3/4 gate on the item type (9, 0x3A, 0x47) plus CheckIfPlayerInPortraitSlotCanUseItem, and mode 1 needs the scroll's 0x93 learn effect through CSpell::CheckUsableBy, GetSpellLevel(<9) and the sprite's class lists; the store_spell.cpp recipe (synthetic SPL buffer, hand-built lists) builds it. dump-629740 in ui_screens.cpp. |
| 0x62A060 | CScreenInventory::IsErrorButtonClickable | ORACLE | Gates button 0 on HasSpell(SPWI110) \|\| HasInnateSpell(SPIN285) and the scroll on FindItemPersonal("SPWI110Z") + CheckItemUsable, FALSE for every other state/button; hand-built spell lists and item slots reach both arms. dump-62A060 in ui_screens.cpp. |
| 0x62A4B0 | CScreenInventory::IdentifyWithSpell | REPLAY | The Oghma-innate, domain and memorised arms all end by setting the item's identified bit (pItem+0x20 \|= 1) and adding CMessageSpriteEquipment, so the flag lands in game.members[0].inventory[].flags; needs a new inventory_identify scenario (the premade party from party_selection, or an imported caster) holding SPWI110. **Flipped to `kind: replay` 2026-12-15 (W4):** the W4 leg ADDSPELLs SPWI110 (ten memorised uses), CREATEITEMs 00AX1HBA (unidentified), opens its history, takes Abilities -> panel 9 -> button 0 (Identify with spell): `inventory[18].flags` 8 -> 9 at `identified`. |
| 0x62AE70 | CScreenInventory::IdentifyWithScroll | SKIP | Pinned by tests/test_ui_misc.cpp "inventory: identifying with the last scroll uses it up" (the charge, CheckIfUsedUp 0x75D450, the reread through MapButtonIdToItemInfo); the WSO delta is an early-return reshape and renames. |
| 0x62B0B0 | CScreenInventory::CopySpell | SKIP | Pinned by tests/test_ui_misc.cpp "inventory: copying a scroll's last charge removes it and its quick item", which also compares CheckIfUsedUp's rand draws; the fork's restructure and the CAbilityId spelling are the only deltas. |
| 0x62C4E0 | CScreenInventory::CancelEngine | REPLAY | Drains the popups, swaps the held item back into an empty slot (0x1E-0x2D/0x49-0x50) or the character's ground pile, then flushes the piles; the reach is inventory with an ESCAPE pressed while the staff is held, and the slot it returns to is pinned by game.members[0].inventory. **Flipped to `kind: replay` 2026-12-15 (W4):** ESCAPE while the refused helm is in hand leaves for the world and CancelEngine returns it to the first free pack slot (`wrong_slot` inventory[19] absent, `escaped_held` world screen with inventory[19] = 00HELM01). |
| 0x62C970 | CScreenInventory::CheckMultiPlayerViewable | ORACLE | Writes only m_bMultiPlayerViewable (+0x518) from the party share, CGameSprite::Orderable and the chitin session/permission flags (0x96E/0x104C), with the no-session FALSE fix; a zeroed chitin with the session closed and a hand-built sprite pins the arms. viewable-62C970 in ui_screens.cpp. |
| 0x62CD60 | CScreenInventory::IsCharacterInRange | ORACLE | Two object shares, the area pointers and the virtual position (+0x1C), then the ellipse test (dy*dy*16/9 + dx*dx <= 0x40000) with the target's STATE_DEAD (0x800) excluded and the negative field_510 TRUE arm; a hand-built object array with two sprite blocks pins same-area, other-area and dead. range-62CD60 in ui_screens.cpp. |
| 0x62F360 | CScreenInventory::SwapWithSlot | REPLAY | The drag/drop core: every arm moves items through SwapItemPersonal/SwapItemPersonalInventory/SwapItemGround, converts MISC07 to party gold and rewrites the quick-weapon buttons. `scenarios/inventory.txt` is its recording (2026-12-14, 39/39 checkpoints and 109/109 periodic dumps match, screen enabled): the staff walks 43 -> 18 -> 47 -> 43 -> the ground -> 43 in game.members[0].inventory, one swap per arm, with game.party_gold unchanged at 36. No MISC07 in the party, so the gold conversion and the unusable refusal are unexercised. |
| 0x6305B0 | CScreenInventory::SwapWithPortrait | REPLAY | Drop on a portrait: FindEmptyItemPersonalInventory then SwapItemPersonalInventory, else 17999; inventory extended by a click on the character's own portrait while the staff is held puts it in the first free pack slot, which the dump's inventory pins. **Flipped to `kind: replay` 2026-12-15 (W4):** holding the axe (618,67) and clicking the party portrait (528,459) puts 00AX1HBA into the first free pack slot 18 (`to_portrait`, inventory[43] emptied, inventory[18] filled). |
| 0x630930 | CScreenInventory::SwapWithAppearance | REPLAY | Maps the held item's type to its equipment slot (helm 13, rings 14/15, quiver 21, the weapon and potion slots) and calls SwapWithSlot, so the equip lands in game.members[0].inventory; inventory extended with a drop on the paper doll (button 50). **Flipped to `kind: replay` 2026-12-15 (W4):** dropping 00HELM01 on the paper doll (button 50, 402,166) equips it: `helm_worn` inventory[6] = 00HELM01, pixel-identical to the original's frame. |
| 0x631130 | CScreenInventory::MapButtonIdToItemInfo | ORACLE | Button id -> MapButtonIdToInventoryId -> InventoryInfoPersonal, or InventoryInfoGround through FetchGroundPile, with the fixed "no ground pile gives a NULL item"; a fixture seeding one equipment slot and one pile compares pItem/description/icon/resref/count for ids 5, 101 and 68. map-631130 in ui_screens.cpp. |
| 0x631640 | CScreenInventory::UpdateRequesterPanel | ORACLE | Clamps m_nRequesterAmount to the stack count (the signed compare is the fix), sprintf's it into panel 4's edit control and sets the item button's resref; a zeroed screen with fake edit/button controls records SetText and compares the clamp and the resref. requester-631640 in ui_screens.cpp. **W4 fix (2026-12-15):** the resref it assigns to the requester item button is the item's ICON (`cResIcon`, matching the store's requester 0x67E890), not `cResItem`: the button renders through a CVidCell, so an item resref faulted `Render`'s `GetRes()` assert when the split requester opened (docs/evidence/631640.md). |
| 0x631790 | CScreenInventory::UpdateHistoryPanel | REPLAY | Fills panel 5's description and item picture from the selected item and labels it through UpdateLabel 0x10000000/0x1000000B (generic name, or 0x42D4 when unidentified). `scenarios/inventory.txt` replays it: the six inventory-screen shots are pixel-identical to the original (0 of 480,000 px each) and the `item_history` popup shows the filled panel (yellow title, description, picture) matching except the history picture's brightness (322 px; the 0x799C90 finding below). The unidentified label needs an unidentified item (W4). |
| 0x631A20 | CScreenInventory::UpdateAbilitiesPanel | REPLAY | Fills the three ability rows (controls 1..3) from the item's CButtonData and marks the selected one (m_nCurrentAbility). `scenarios/inventory.txt` opens the popup from the quarterstaff, so the measured arm is the empty list: zero rows, the three buttons disabled (`SetEnabled(m_pAbilities != 0)`), the popup shot equal apart from the history picture (699 px). The row-populating arm needs an ability-bearing item (W4 CREATEITEM); flipped on the exercised state. |

### CScreenStore (30)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x671FC0 | CScreenStore::OnKeyDown | ORACLE | The hang fix is pinned by tests/test_ui_misc.cpp "keys: an unbound key returns from the journal and the store and both maps", but the StopStore target delta is open (exe calls 0x691B50 CScreenWorld::StopStore with this = m_pEngineWorld at 672086; ours calls CScreenStore::StopStore); the named case trace-671FC0-stopstore-target belongs in a fresh oracle/cases/store_screen.cpp. |
| 0x672E20 | CScreenStore::EnableMainPanel | ORACLE | readout-672E20 is named for the one real delta: the exe dereferences the four border panels GetPanel(-5..-2) unconditionally where ours NULL-guards them (documented iwd2r adaptation); a zeroed CScreenStore block plus fake panel/control vtables on the store_chat.cpp recipe can compare the SetEnabled readout. |
| 0x6734F0 | CScreenStore::sub_6734F0 | SKIP | Naming-only WSO delta (his UpdateItemPanel / FormatItemDescription spellings and one dropped cast); both bodies match the exe per the disassembly check, so readout-6734F0 is a formality. |
| 0x6740F0 | CScreenStore::UpdateBuySellPanel | REPLAY | Writes the buy/sell panel's labels, encumbrance/volume controls, row tints and validity — observable only as the store capture's shots plus the buy/sell it feeds into game.party_gold and member inventory; the pending store scenario is the reach and no fixture builds the store's panels. |
| 0x675380 | CScreenStore::UpdateIdentifyPanel | SKIP | The WSO delta (Identify button gated on the selected flag at item+0xc, not m_pItem != NULL) is resolved in the evidence — "ours stands" — so dump-675380 is a formality; store_identify shots would exercise it but nothing is left to decide. |
| 0x675940 | CScreenStore::UpdateBuySpellPanel | SKIP | Corroborated by WSO at e8dd16a: every textual difference is behaviorally inert and the buy-button condition is character-for-character the same; checked against the disassembly, no delta pending. |
| 0x676610 | CScreenStore::GetGroupItem | ORACLE | Pure index→line copy (bounds against +0x454, CPtrList_FindIndex, nine dwords plus the resref, zeroed defaults out of range); a zeroed screen block with a seeded list on the store_spell.cpp fixture recipe decides both arms — host in a fresh oracle/cases/store_screen.cpp. |
| 0x676780 | CScreenStore::UpdateGroupItems | ORACLE | List builder (group lines with sell prices from the character's pack or the bag, selection carry-over); dump-676780 is named and the fixture reuses store_lists.cpp's CStore/CItem recipe plus store_spell.cpp's sprite-in-object-array to compare the built m_lGroupItems. |
| 0x676D80 | CScreenStore::GetStoreItem | ORACLE | Same nine-dword copy shape as GetGroupItem against the store list (bounds at +0x474); one parameterized store_screen.cpp case should cover all four Get*Item rows with one list fixture. |
| 0x676EF0 | CScreenStore::UpdateStoreItems | SKIP | Pinned by tests/test_screens_items.cpp "store: buying takes the gold and puts the item in a free slot" [store][data], which runs it on a live 11OSWALD store; the dump-676EF0 assert delta is resolved ("ours stands"). |
| 0x6774A0 | CScreenStore::GetSpellItem | ORACLE | Same pure list-copy shape as the other Get*Item rows (store spell list); folds into the same store_screen.cpp case matrix. |
| 0x677610 | CScreenStore::UpdateSpellItems | ORACLE | List builder over the store's spell list (count at m_pStore+0x120); seed a CStore's spell lines per the store_lists.cpp recipe and compare the built m_lSpellItems — store_screen.cpp. |
| 0x677980 | CScreenStore::GetIdentifyItem | ORACLE | Same pure list-copy shape (identify list); same store_screen.cpp case as the other three Get*Item rows. |
| 0x677AF0 | CScreenStore::UpdateIdentifyItems | ORACLE | List builder from the character's inventory (same shape as UpdateGroupItems); readout-677AF0 is named and the dump-676780 fixture extends to it at no extra cost. |
| 0x677E60 | CScreenStore_B3AUTO_00677e60 | SKIP | IsBuyItemButtonClickable is pinned by the store test in tests/test_screens_items.cpp (FALSE with nothing selected, TRUE with a selected line and cost); the WSO delta is stylistic (GetAt+GetNext spelling, >24 vs <25). |
| 0x678050 | CScreenStore::OnBuyItemButtonClick | REPLAY | The buy dispatcher runs the buy cases in sequence; the pending store scenario's buy step lands its effect in game.party_gold and member inventory (schema game section), the only surface that observes it. |
| 0x678110 | CScreenStore_OnStoreBuyItemButtonClick | SKIP | Pinned by tests/test_screens_items.cpp "store: buying takes the gold and puts the item in a free slot" [store][data] (BuyStoreItems on a live store: gold 100000−cost, one used slot, selection cleared). |
| 0x678900 | CScreenStore_OnBagBuyItemButtonClick | REPLAY | Buys into an open bag; needs the bag-open step that the proposed store_bag scenario provides (open a bag from a group line, then buy) — gold and inventory land in the dump. |
| 0x679170 | CScreenStore_OnContainerBuyItemButtonClick | REPLAY | Takes from a container store, one item when not stackable; the proposed store_container scenario is the only reach (no existing scenario opens a container store). |
| 0x679810 | CScreenStore_OnContainerBagBuyItemButtonClick | REPLAY | Takes from a container into a bag; the store_container scenario extended with an open bag covers it alongside 679170. |
| 0x67A070 | CScreenStore::OnSellItemButtonClick | REPLAY | The sell dispatcher (the "cases run in sequence as the original" fix); the pending store scenario's sell step lands gold and inventory in the dump. |
| 0x67A130 | CScreenStore::sub_67A130 | REPLAY | Sell case called at 0x67A0FB from OnSellItemButtonClick; the store sell step runs it and its group-list/top-row writes feed the sell transaction the dump observes. |
| 0x67A5B0 | CScreenStore::sub_67A5B0 | REPLAY | The sell-from-bag case (unselected entries advance the bag index, a failed RemoveItem stops); needs the bag open, so the proposed store_bag scenario is its reach. |
| 0x67ABF0 | CScreenStore::sub_67ABF0 | REPLAY | Sell case called at 0x67A0E3 from OnSellItemButtonClick; one store sell step exercises it with the dispatcher and its siblings. |
| 0x67B030 | CScreenStore::sub_67B030 | REPLAY | Sell case on the store-invalidation path (GetServerStore at 0x67A0D0's callee chain, "the original invalidates the store, not the bag"); the store sell step reaches it. |
| 0x67B640 | CScreenStore::OnIdentifyItemButtonClick | REPLAY | The identify flow (identified lines deselected, the last-line selection check the evidence records); needs an identify shop, so the proposed store_identify scenario is its reach; readout-67B640 is a formality since ours matches the exe. |
| 0x67B8A0 | CScreenStore::OnBuySpellButtonClick | REPLAY | The rule-2 probe parked itself pending "a store capture buying a spell" (the APPLYSPELL proprietor/customer order, the charge, strcmp not _stricmp); the proposed store_temple scenario — or a temple stop added to store — is that capture. |
| 0x67C710 | CScreenStore::OnBuyDrinkButtonClick | REPLAY | Drink purchase reached from CUIControlButtonStoreBuyDrinksDrink::OnLButtonClick (0x6839D0); store.txt already routes past Gohar (10GOHAR, "What do you have to drink?") at the Salty Dog, and a drink step lands gold and the item in the dump. |
| 0x67DEA0 | CScreenStore::RestParty | REPLAY | Tavern rest: the room-type cost through AddPartyGold plus the heal (unknown room type heals 0 after the assert, the fix the evidence records); party hp and party_gold are both dump fields, so a rest step in the store scenario decides it. |
| 0x67E560 | CScreenStore_CheckSpellUsable | SKIP | Already pinned twice: oracle/cases/store_spell.cpp (case store/check_spell_usable, 16-input arm matrix, PASS in runs/20261020-135732) and tests/test_screens_items.cpp "store: CheckSpellUsable greys the temple spells by the customer's state" [store][data]. |

### CScreenSave (12)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x659B10 | CScreenSave::CScreenSave | ORACLE | The body is the 93-entry key table (this+0x106..0x3EA) plus constant member defaults (0x44C..0x4AC, 0x113..0x12A): a case calling the original 0x659B10 on zeroed storage with CWarp::SetVideoMode/CVidFont/CPtrList_Construct hooked and byte-comparing the written blocks pins the six NUMPAD repeat-delay fixes. New file warranted (oracle/cases/ui_screens.cpp) — ui_misc.cpp is chartered for pure functions and this constructor needs hooked video/list callees; the GLM lane measured button constructors, not this one. |
| 0x65AEE0 | CScreenSave::UpdateMainPanel | SKIP | Button-enabled state and labels (controls 0x10000005+n, FetchString 15304/20670, +0x314 time) are in no dump field, and the popup tests in tests/test_save_screens.cpp cover the flow that calls it; the exe's non-empty-file-name rule for the delete button is still undecided in readout-65AEE0, so the case, not a run, owns that delta. |
| 0x65B580 | CScreenSave::IsDoneButtonClickable | SKIP | Pinned by tests/test_save_screens.cpp "save screen: the Save As popup checks the name and saves under it trimmed" ([save][data]), which drives the panel-id switch (0 asserts, 1 trimmed-edit check, 2/3 always); no dump field carries popup state. |
| 0x65B6A0 | CScreenSave::OnDoneButtonClick | SKIP | The same "Save As popup checks the name and saves under it trimmed" test pins the three fixes (TrimLeft/TrimRight 0x7FAF47/0x7FAEFB, the backslash in 0x8B2F80's FindOneOf set, m_strErrorButtonText[0]=11973 before SummonPopup(3)); the dump only sees its consequence, the saved slot carried by 0x65DB30. |
| 0x65B920 | CScreenSave::OnCancelButtonClick | SKIP | Covered by tests/test_save_screens.cpp "the delete popup's Cancel keeps the save and its Delete removes it" ([save][data]), which exercises the panel-1 dismiss/refresh path and the panel-0 assert fix (line 1268); dismiss/refresh produce no dump fields of their own. |
| 0x65BCF0 | CScreenSave::RefreshGameSlots | REPLAY | The dump's `slots` field is literally "as RefreshGameSlots (0x63C940, 0x65BCF0) read them"; save_load_screens' `save_screen` checkpoint pins the list including the trailing Empty slot, and the rule-2 note pins the `>= 4` max-slot rule at 0x65BF0F (the run made exactly Autosave - Prologue and 000000004-Probe Save). The two named [save][data] tests back the same loop. |
| 0x65CAB0 | CScreenSave::DrawPortrait | REPLAY | The save screen draws portraits through it (CUIControlButtonSavePortrait::Render, 0x65EE16) and save_load_screens reaches it at the save_screen/save_as checkpoints; the portrait-3 fix (arm at 0x65ccb4 tests +0x1C0, base +0x1B8) is pixel-only, so the replay's screenshot comparison is the channel. Flipped 2026-12-14 (W1a) on arm 0: the save folders carry PORTRT0 alone, so arms 1-5 take the NULL return and the portrait-3 fix waits for a save with a PORTRT3. |
| 0x65CEA0 | CScreenSave::EnableMainPanel | SKIP | Same shape as 63DB40: the sole deviation is the four commented border-panel null guards, a no-op wherever the panels exist, and the GetPanel(0) assert (0x72a), SetEnabled toggles and PlayGUISound land in no dump field; WSO case dump-65CEA0 decides the guard question. |
| 0x65CF70 | CScreenSave::SummonPopup | SKIP | Covered end-to-end by both popup tests ("the Save As popup checks the name and saves under it trimmed" and "the delete popup's Cancel keeps the save and its Delete removes it"); the popup stack (m_pPopupList at +0x44/+0x480) and panel-enabled state are in no dump field. |
| 0x65D360 | CScreenSave::ResetSaveAsPanel | SKIP | The "Save As popup checks the name and saves under it trimmed" test pins the label fix (UpdateLabel(pPanel, 0x10000004, "%s, %s", ...) at 0x65D618..0x65D62C) and the inlined GetName; the slot fields it writes (+0x308/+0x30c) are re-read from the save file by RefreshGameSlots, which the dump carries — and the protagonist-share-under-m_iPicked quirk stays a NOTE. |
| 0x65D970 | CScreenSave::OnErrorButtonClick | SKIP | Covered by "the delete popup's Cancel keeps the save and its Delete removes it", which pins the fixed break after the 15305 case (button 0 dismisses, deletes via CInfGame::DeleteSaveGame 0x5C0730, refreshes; button 1 dismisses); the post-delete slot list is carried by 0x65BCF0's dump fields, not this row's. |
| 0x65DB30 | CScreenSave::SaveGame | REPLAY | Its numbering — %09d at 0x8B4820, the m_nMaxSlotNumber+1/4 rule, digit retention when followed by '-' — lands in the dump's `slots` at save_load_screens' `load_screen` and the `saved` checkpoint pins the return to world; the two named [save][data] tests pin the same rules ours-only. Flipped 2026-12-14 (W1a): the green scenario saves over the occupied autosave slot, so its own arm is digit retention (`000000000-Autosave - PrologueProbe One`), and the 4-with-no-numbered-save arm is the rule-2 probe's (000000004-Probe Save) — both arms are measured, on the two captures. |

### CScreenLoad (5)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x63BE80 | CScreenLoad::LoadGame | REPLAY | Only meaningful in a running game: reads the slot's file string, calls CInfGame::LoadGame (0x5AB190) and switches engine, and the reloaded world (area/party/doors/dialog) lands in the dump — save_load_screens' `loaded` checkpoint pins it, and the rule-2 probe on the save_load capture already MATCHed 12/12 checkpoints with a pixel-perfect loaded_settled screenshot. The multiplayer engine-switch arms are dead under the oracle (SERV_PROV_NULL). |
| 0x63C940 | CScreenLoad::RefreshGameSlots | REPLAY | The dump's `slots` field is defined as exactly what 0x63C940/0x65BCF0 read from mpsave via CInfGame::GetSaveGames (0x5C0520) and CDimm; save_load_screens' `load_screen` checkpoint pins the enumerated slots and the rule-2 note records the slot records (name, character, chapter) equal on both sides. The ours-only test "saving a new slot and overwriting one and the load screen loads it" backs the same loop. |
| 0x63D460 | CScreenLoad::DrawScreenShot | REPLAY | Pixels only, but save_load_screens runs it every frame of the load screen (CUIControlButtonLoadScreenShot::Render at 0x63EE71) and is where the bDemanded=FALSE assert fix (push 0; push 0 at 0x63D68E) was found; the rule-2 screenshot probe on the same capture family is the comparison channel. |
| 0x63D720 | CScreenLoad::DrawPortrait | REPLAY | The load screen draws each slot's portrait through it (CUIControlButtonLoadPortrait::Render, 0x63F129) and save_load_screens reaches that every frame; the portrait-3 fix (+0x1C0, m_cBmpResPortrait3) is visible only in pixels, so the replay's screenshot comparison is the evidence and WSO case dump-63D720 is still pending. |
| 0x63DB40 | CScreenLoad::EnableMainPanel | SKIP | The only exe-vs-ours difference is the four border-panel null guards, a behavioral no-op wherever the panels exist (the note's own words, same shape as 0x5DBB20/0x66FA90), and panel-enabled state is in neither the dump nor a hand-built fixture; WSO case dump-63DB40 decides the guard question, not a case run. |

### CScreenWorld (10)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x685610 | CScreenWorld::CScreenWorld | SKIP | Constant-initialization ctor exercised by every engine-starting test; the last open gap (field_11F8/field_11FC/field_11EC from CInfinity::stru_8E79B8/8E79E0.bottom, exe 0x68659D..0x6865BA) was closed in M2 in the original's order, leaving nothing to compare. |
| 0x686DE0 | CScreenWorld::EngineGameInit | SKIP | Arbitrated against the sealed decompile and dump-verified store-for-store (WSO delta at e8dd16a: "ours stands" — the fork's renames/fabricated 0xF12/0xF1A tail stores cannot compile against our headers); the only ours-side addition is the ShiftPanels hook, inert at the four original sizes, and the ~60 reset fields are not in the replay dump. |
| 0x690820 | CScreenWorld::ConfigureContainer | NEEDS-STATE | No scenario opens a container (the exemption's nine recorded scenarios "not exercised"), and its writes — panel 8 activation, the two CUIControlScrollBarWorldContainer updates, the encumbrance/volume display and m_nTopContainerRow/m_nTopGroupRow — are UI state the dump does not carry, even where the proposed container scenario would reach it. |
| 0x6913C0 | CScreenWorld::StartStore | REPLAY | The store visit is the pending/store scenario (save-based, Salty Dog behind To1003 once Dock_Goblin_Quest > 0): the store engine becomes the active screen (the dump's screen field names CScreenWorld's m_pEngineStore at chitin+0x1C8C) and a purchase moves gold into game.party_gold. Cite as pending — scenarios/pending/store.txt has no .expect.json yet and needs the crossload re-base first. |
| 0x691B50 | CScreenWorld::StopStore | REPLAY | The same pending/store scenario exercises the exit: the pause lift (CTimerWorld::StartTime + m_bPaused) and the m_bHostPermittedStore reset precede the return to the world screen, which the dump's screen field pins; pending, no .expect.json yet. |
| 0x692A50 | CScreenWorld::StartDeath | NEEDS-STATE | No scenario kills the party (first_fight kills a goblin), so the death-popup state (field_EA4 = 0x11, StopTime, m_bPaused, panel 0x11 activation, the 0x4072/0x3652/0x3c39 labels) never runs; the exemption itself says "against the decompile, no run". Would land via a proposed party-wipe scenario's shots. |
| 0x6934F0 | CScreenWorld::SetPendingRest | SKIP | Four field stores (+0x1172/+0x1170/+0x1171/+0x1176) already pinned by tests/test_sp_host.cpp "sp-host: RestParty rests the party and returns TRUE" ([sp-host][rest][data]), which asserts all four after a hard-pause-deferred rest per the evidence Notes. |
| 0x693520 | CScreenWorld::StartRestMultiplayerHost | NEEDS-STATE | The null-provider gates are pinned (tests/test_sp_host.cpp [sp-host][data]) but the body past them — the per-member CMessage101 posts, RestPartyPrivate and the listen-to-join restore — needs a party that actually rests, and record_tour denies the rest and clicks cancel ("Nothing levels, exports, writes a file or rests"); no scenario rests. |
| 0x694510 | CScreenWorld::BeginChatMessage | NEEDS-STATE | Past its second gate the body needs a DirectPlay service provider other than the null one ([0x8CF6D8]+0x96E vs [0x85E65C]=0), which no fixture builds and no scenario opens; only the two gate returns run in-process, pinned by tests/test_sp_host.cpp "sp-host: the chat key's panel reset returns under the null provider" ([sp-host][chat][data]). |
| 0x694620 | CScreenWorld::LeaveAreaLuaPanic | NEEDS-STATE | The m_bLeaveAreaLuaPanicPending branch (AsynchronousUpdate caller) needs a live hosting session with a party member left in another area, the object array's share/deny states and the sprite's action queue; no replay scenario splits the party, so there is no run to point at (the evidence says exactly this). |

### CScreenWorldMap (6)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x699650 | CScreenWorldMap::~CScreenWorldMap | SKIP | Pure member teardown (three CVidFont/CVidCell/CVidMosaic destructors, CObList_Destruct, DeleteCriticalSection, one guarded operator_delete); the evidence Notes record the TODO as removed because the original only runs the members' destructors — nothing to compare. |
| 0x69A0A0 | CScreenWorldMap::OnKeyDown | SKIP | The keymap-loop index fix is pinned by the same tests/test_ui_misc.cpp "keys: an unbound key returns from the journal and the store and both maps" ([uimisc][keys][data] — "both maps" is this row and 0x640A70); the remaining arms (SetMapView on &/( , StopWorldMap on Enter/Escape) are screen state the dump does not carry. |
| 0x69A9D0 | CScreenWorldMap::OnMapAsyncUpdate | NEEDS-STATE | world_map reaches the screen (checkpoint world_map) but its writes — the hover-area fields (this+0xFCE/0xFD2/0xFD6), the cursor mode at game+0x1BA1 and the travel-time tooltip — are absent from the dump (the world_map checkpoint carries only screen and game.members[0].xp), and no scenario moves the mouse over a world-map area to make FindAreaHit return one. |
| 0x69ACF0 | CScreenWorldMap::OnAreaMouseClick | REPLAY | **landed 2026-12-17** via `scenarios/world_map_travel.txt`: the state-1 world map is reached by clicking AR1200's terrain-14 edge square (OnActionButtonClickTravel -> CGameSprite::LeaveArea), and clicking the AR2000 map rect lands the party at FRWMap (1176,2670); the marvin original and the Linux compare match all 33 checkpoints and 160 frame dumps (0 failures), pinning the rand()%101 encounter / rand()%n area draws in globals.ai_rng_state and world.area/party position (multiplayer client request 0x4356E0 stays unported). The slot-0x0104 vtable declaration landed in the same branch. |
| 0x69CB40 | CScreenWorldMap::sub_69CB40 | ORACLE | Pure arithmetic on the packed POINT and the zoom field (g_pBaldurChitin+0x190E >> 1 & 7 with the 3-x/x-4 fold and the 0x55555556 magic): a fixture sweeping that field against packed inputs pins every branch; host oracle/cases/ui_misc.cpp (it joins the existing ui/* rect-math cases like ui/ime_composition_rect). |
| 0x69D0F0 | CScreenWorldMap::MoveToArea | REPLAY | **landed 2026-12-17** through `scenarios/world_map_travel.txt`: the world-map click on AR2000 runs OnAreaMouseClick -> MoveToArea(FRWMap, AR2000, edge 0), and the arrived/arrived_settled checkpoints match the marvin original (world.area AR2000, party at 1176,2670; 33 checkpoints, 160 frame dumps, 0 failures). Also pinned by tests/test_screens_items.cpp "worldmap: MoveToArea takes the party into the area and passes the travel time with its fatigue" ([worldmap][data]) and tests/test_ui_misc.cpp "travel: a host session's MoveToArea places the party in the fixed order" ([uimisc][travel][data]); the multiplayer request paths are deliberately unported (parity waiver). |

### CScreenOptions (10)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x653E20 | CScreenOptions::EngineActivated | REPLAY (landed #219 W2) | options.txt, checkpointed and recorded 2026-12-14: the boot menu's Options click switches the engine and the `options` checkpoint reads `screen: "options"`; 5 of 5 checkpoints and 7 of 7 dumps match, `options` enabled in screens.json. `m_bFromMainMenu` is true, so the body runs the REALMS/STONESML preloads, SummonPopup(13) and the `v2.01 (101615)` version label, and all five shots are pixel-identical; its TogglePauseGame gate is dead without a session. |
| 0x6543A0 | CScreenOptions::OnKeyDown | ORACLE | Extend tests/test_ui_misc.cpp's "keys:" case with an m_pEngineOptions section pressing an unbound key — the same regression pin journal/store/maps already have — plus a bound key reaching OnLeftPanelButtonClick. |
| 0x654780 | CScreenOptions::OnDoneButtonClick | REPLAY (landed #219 W2) | options.txt's Graphics **Done** (671,350) drives case 6 (CheckGraphicModeOptions, PopOptions, DismissPopup, SaveOptions) and Return (612,350) drives case 13 (DismissPopup, ApplyVolumeSliders, SelectEngine(connection), landing as `screen: "connection"`); 5 of 5 checkpoints match. Cancel is a different vtable entry (OnCancelButtonClick 0x654960), so the old row's "clicks Cancel" would not have reached this body; cases 3/4/50 and 7-12 stay undriven. |
| 0x654E30 | CScreenOptions::EnableMainPanel | REPLAY (landed #219 W2) | EngineActivated's SummonPopup(13) on an empty stack runs EnableMainPanel(FALSE), the Graphics popup (612,81) a second FALSE, and Done/Return's DismissPopup the TRUE pair; 5 of 5 checkpoints and all five shots (pixel-identical) pin the enabled layout. |
| 0x6551F0 | CScreenOptions::ResetErrorPanel | ORACLE | Extend tests/test_options_screen.cpp: set the popup type/strref fields (cases 3/4/5/0x32 → m_nNumErrorButtons 1/2/3) and compare button captions plus the CSound SetChannel/SetFireForget/Play flags through a recording hook. |
| 0x655910 | CScreenOptions::LoadGame | REPLAY | save_load_screens (recorded, expect.json) drives "loads that save through Options", so the OnErrorButtonClick case 5 → DestroyGame → CScreenLoad::StartLoad handoff lands as dump screen "load"; its multiplayer ObjectControlRequest loop is dead headless per the exemption. |
| 0x656090 | CScreenOptions::UpdateSoundPanel | ORACLE | Extend tests/test_options_screen.cpp: pure clamp/percent math mapping the volume fields at game+0x4402/0x440a/0x440e to slider thumb +0x82 — a fixture sets the fields, calls, and compares. |
| 0x6565B0 | CScreenOptions::UpdateGamePlayPanel | ORACLE | Extend tests/test_options_screen.cpp; its existing "difficulty slider and weather button" test pins the 0x442a→control-1 arm, extend to the 0x43f2 speed-slider and 3-state button arms. |
| 0x656B00 | CScreenOptions::UpdateFeedbackPanel | ORACLE | Extend tests/test_options_screen.cpp: the 0x43fa/0x43fe clamps to controls 8/9 thumbs and the 0x4442 bit-mask SetSelected on controls 10/0xb are fixture-comparable settings→widget math. |
| 0x656FF0 | CScreenOptions::OnErrorButtonClick | REPLAY | save_load_screens drives the in-game Load arm (Load Game 612,81 → popup state 5 → button 0 → LoadGame; the load screen follows, so the exit is a dump screen change), flipped 2026-12-14 (W1a). Correction: it does **not** drive case 3 — the in-game Save Game button (control 6) calls CScreenSave::StartSave(0) directly, so the state-3 save-and-quit store of field_50D8 is still decompile-only; the dismiss/quit arms ride options.txt (pending expect.json). |

### CScreenSpellbook (13)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x668D10 | CScreenSpellbook::EngineActivated | REPLAY | record_tour: the `key S` activation runs the m_bInitialized-gated font preloads and UpdateMainPanel, whose result lands in the spellbook_fighter/spellbook_wizard shots (screen reads "spellbook"). The dump schema carries no spellbook fields, so the recorded shots are the evidence (rule-2 pixel-probe precedent, cf. 0x704D40). |
| 0x6692A0 | CScreenSpellbook::OnKeyDown | REPLAY | record_tour: the ESCAPE at spellbook_rest runs the CUIManager::OnKeyDown dispatch and the screen switch's 0x1b popup/engine-switch arm. Only that arm is recorded; the m_pVirtualKeysFlags loop and the remaining switch arms need the spellbook key extension proposed below. |
| 0x669830 | CScreenSpellbook::sub_669830 | SKIP | Pinned by tests/test_spellbook_screen.cpp: direct calls (lines 265/286/314) assert field_1654[0..1], field_1670, field_1650, m_nClassIndex/m_nSpellLevel and the domain-tab insertion; record_tour's portrait/tab clicks re-exercise it and WSO's dump-669830 already decided the e8dd16a delta. |
| 0x66A100 | CScreenSpellbook::SetSpellLevel | ORACLE | New case file warranted: oracle/cases/spellbook.cpp. A pure setter whose disputed arm is the exe's `nLevel < 0 \|\| nLevel >= 9` reject (the port had `&&`): a zeroed chitin/game/object-array fixture with a hand-built sprite pins the field_44e store and the sprite +0x3D39 write over nLevel {-1,0,8,9,255}; record_tour's level clicks (761,81/761,120) only ever pass 0..8. |
| 0x66A750 | CScreenSpellbook::EnableMainPanel | REPLAY | record_tour: SummonPopup/DismissPopup around popup 5, the rclick info popup and the rest error popup enable/disable the main panel on both sides, and the shots pin the enabled state (the test's popup-5 flow runs it too but asserts only the popup id). The WSO NULL-guard delta (panels -5..-2) is decided by readout-66A750. |
| 0x66A8C0 | CScreenSpell_Unknown14 | ORACLE | New case file warranted: oracle/cases/spellbook.cpp (hosts 66A100 and 66C380 too). A rule-table query: hand-built CRuleTables 2DA text plus a fake sprite vtable pins GetMaxKnownSpells' inputs and the domain tab's one-slot cap and bonus out-param — arms the test's cleric flow and record_tour's fighter/wizard never reach. |
| 0x66A980 | CScreenSpellbook::UpdateMainPanel | SKIP | Pinned by tests/test_spellbook_screen.cpp: UpdateMainPanel is called directly (lines 266/287/315/332) and its outputs asserted (pKnown's m_spellResRef/m_bEnabled, the slot resref, the emptied slot's disable); record_tour's spellbook_memorised/tabs shots re-exercise it. |
| 0x66BB00 | CScreenSpellbook::OnCancelButtonClick | REPLAY | record_tour extension: no recorded click deterministically cancels a popup (only Yes/Done/OK), and the ESCAPE at spellbook_rest hits the popup arm only if a popup is still up; an added cancel (popup 5's No button, or ESCAPE while popup 5 is up) pins the {3,4,5,50} switch and DismissPopup. WSO's dump-66BB00 already decided the assert/lock-destructor delta. **Flipped to `kind: replay` 2026-12-15 (follow-up):** the spellbook leg now selects Wiz's party portrait (577,459; the old 125,244 was the decorative portrait and never left Probe's empty book), clicks the first memorized slot (307,94) to raise popup 5 (`spellbook_popup`, shot pixel-identical) and presses ESCAPE: OnKeyDown's popup arm (0x66936A) calls OnCancelButtonClick -> DismissPopup, leaving `spellbook_popup_cancelled` on screen 'spellbook' with the slot still 1/1 and its shot pixel-identical (0/480,000 px); the click repeats and Remove (456,257) then unmemorizes. Re-recorded compare: **114/114 checkpoints, 403/403 frame dumps, 0 failures**. |
| 0x66BEE0 | CScreenSpellbook::ResetErrorPanel | REPLAY | record_tour: the spellbook_info shot pins the info-popup text ResetErrorPanel lays out, and popup 5's buttons come from it in the spellbook_level1 flow; the test runs it via SummonPopup(5) but asserts only the popup id, leaving the error mode (field_56e) and button text to the shots. |
| 0x66C380 | CScreenSpellbook::CheckMultiPlayerViewable | ORACLE | New case file warranted: oracle/cases/spellbook.cpp. The flag's four arms are pure field reads (chitin network stores DAT+0x96E/0x1032/0x1033/0x104c, the sprite's +0x62, Orderable 0x728460): a hand-built fixture pins the fixed "orderable but not this player's, no open session → not viewable" arm, which no single-player replay reaches and the test never asserts. |
| 0x66C4B0 | CScreenSpell_Unknown12 | SKIP | Pinned by tests/test_spellbook_screen.cpp: GetRemainingSpellSlots is asserted directly three times (nRemaining, the -1 after memorizing, the restore after unmemorizing); the bard/sorcerer field_18 arm is its only uncovered branch. |
| 0x66C790 | CScreenSpell_Unknown3 | SKIP | Pinned by tests/test_spellbook_screen.cpp: the memorize click asserts its outputs (field_1488 0→1, field_148C resref, field_154C/15AC 0/1 counts); the AddDomainSpell branch is its only uncovered arm. |
| 0x66CAF0 | CScreenSpellbook::UnmemorizeSpell | SKIP | Pinned by tests/test_spellbook_screen.cpp: direct UnmemorizeSpell calls assert m_bFlashUnmemorize, field_1488→0, the remaining-slot restore and the emptied slot's resref/disable; record_tour's popup-5 Yes flow re-exercises it and WSO's dump-66CAF0 decided the delta. |

### CScreenCreateChar (8)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x607A90 | CScreenCreateChar::EnableMainPanel | NEEDS-STATE | chargen_replay reaches the call, but the dump's chargen section carries only race/class/abilities/rolls/feats/portrait — no panel or button-enabled fields — and no UI fixture builds chargen panels (per the 0x696930 evidence), so the enable branch, the 0x8cd330 sound and the border-panel SetEnabled have nothing to compare; the null-guard deviation is identical on the vanilla panel set anyway. |
| 0x60F430 | CScreenCreateChar::UpdateMemorizeArcaneSpellsPanel | SKIP | Comment-only row: the 'unclear' TODO became a NOTE, and CheckF8 already carries the exe's two inlined UtilAsserts (0x60F520, 0x60F54F); there is no behavioural delta to compare. |
| 0x610DC0 | CScreenCreateChar_UpdateCharacterSummary | NEEDS-STATE | Verified line-by-line against the exe (CHR V2.2 header walk, the four __LINE__ asserts, the draw sequence), but the summary text control's content is not in the replay dump and no fixture stages a Characters folder plus TLK FetchString into a chargen panel; test_ui_misc's `[character]` text-sheet cases are the nearest fixture precedent if it is ever made caseable. |
| 0x613B20 | CScreenCreateChar::ImportCharacter | REPLAY | Flipped to `kind: replay` 2026-12-15 (#219 S8 chargen leftovers): `scenarios/chr_druid_cast.txt` (promoted from pending) imports the raised druid (provider NULL, bitfield 7). Recorded on marvin (Windows Sandbox, MSVC x86 injector/recorder, seed 1, injector exit 0, frame 7390) and compared on FW13Cachy: **31 of 31 checkpoints, 246 of 246 periodic frame dumps, 0 failures** (`replay-runs/chargen-druid-cast`); `imported_chargen` (771) carries the imported druid and `world`/`imported` (1321) reads level 7 / xp 21000. The fixture producer `scenarios/chr_raise_druid.txt` was recorded and compared clean too (38 of 38 checkpoints, 180 of 180 dumps). |
| 0x614E00 | CScreenCreateChar::IsNameOnExportList | SKIP | Pinned by tests/test_gam.cpp `[gam]` "character export overwrites a junk PROBE.CHR and numbers past a valid one" — the _mbsicmp-vs-CompareNoCase fix (0x614E76) is what it asserts; the remaining code-page difference is documented in the evidence. |
| 0x615F50 | CScreenCreateChar::OnDoneButtonClick | REPLAY | Flipped to `kind: replay` 2026-12-15 (#219 S8 chargen leftovers): `scenarios/chr_druid_cast.txt` drives the case-20 reload of nGameSprite at 0x616BAB (the imported-character deny leak fixed at task 52c) through `named` (frame 946) and the full cast leg to `cast_done`; compared **31 of 31 checkpoints, 246 of 246 frame dumps, 0 failures** (`replay-runs/chargen-druid-cast`). `scenarios/chr_raise_druid.txt` also drives the other Done-button arms and compares clean (38 of 38 checkpoints, 180 of 180 dumps). The ADR-0002 multiplayer branches stay unexercised offline. |
| 0x6175A0 | CScreenCreateChar::OnMainCancelButtonClick | REPLAY | Flipped to `kind: replay` 2026-12-15 (#219 S8 chargen leftovers): new `scenarios/chargen_cancel.txt` clicks the chargen main-menu Cancel (710,562) at step 0, engine state 3 (CancelCreateChar, StartSinglePlayer(1), SelectEngine(m_pEngineSinglePlayer)). Recorded on marvin (seed 1, frame 381) and compared **4 of 4 checkpoints, 12 of 12 frame dumps, 0 failures** (`replay-runs/chargen-cancel`): the dump screen reads `create_char` at `chargen` (316) and `single_player` at `cancelled` (381) — the survey's "→ start" guess is corrected to Party Formation. WSO's extra multiplayer branches are ADR 0002 single-player-only and never run offline. |
| 0x617D80 | CScreenCreateChar_sub_617D80 | REPLAY | Flipped to `kind: replay` 2026-12-14 (#219 S4 W1d): `scenarios/record_tour.txt`'s wizard leg clicks Auto Pick (398,357) and our engine reaches `wizard_arcane_done` (frame 2928) with the original's chargen block, agreeing with every one of the 40 checkpoint expectations that run reaches (81 declared; see the status note). The dump carries no spell list, so the picked set is not compared, and the run then dies at the two-character party load — a separate, pre-existing defect reported in the PR. |

### CScreenConnection (7)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x5FA8E0 | CScreenConnection_005fa8e0 | SKIP | Exe body is `lea eax,[ecx+0x3E2]` (GetVirtualKeysFlags vtable-0x00A override), trivially equal to ours; the row is a marker correction only, nothing to compare. |
| 0x5FD0A0 | CScreenConnection::OnNewGameButtonClick | ORACLE | Fixture builds the connection screen's panel with three edit controls; the multiplayer else is dead under SERV_PROV_NULL per the exemption, leaving the trim/compose strings + engine-switch path, captured with a recording engine subclass. Host: new oracle/cases/ui_screens.cpp. |
| 0x5FDB20 | CScreenConnection::OnDoneButtonClick | NEEDS-STATE | Needs a hosted network session and second player (session-type switch 0x13–0x17, IsDoneButtonClickable, DismissPopup); no scenario hosts a session headless. |
| 0x5FED80 | CScreenConnection::EnableMainPanel | NEEDS-STATE | The connection screen is never entered (Join Game disabled under SERV_PROV_NULL), so its SummonPopup/DismissPopup callers never fire; the WSO "case dump-5FED80" its evidence cites is dangling per docs/survey-203-emu-2.md. |
| 0x600B50 | CScreenConnection::HandleEMEvent | NEEDS-STATE | EM events need a live DirectPlay session (CNetwork::CreatePlayer/HostNewSession at 0x7A5A20-class callees); a comment-only port under ADR 0002's single-player tree with SERV_PROV_NULL. |
| 0x601AE0 | CScreenConnection::AutoStartDirectPlayLobby | NEEDS-STATE | Needs a DirectPlay lobby session and the multiplayer engine screens; still "undecided (fork)" in its Notes — ours stops after CInfGame::NewGame while the exe tail at 0x60208A–0x6020A6 (m_nLobbyMode=1, StartMultiPlayer, SelectEngine) is unported. |
| 0x602170 | CScreenConnection::OnLobbyNewGameButtonClick | NEEDS-STATE | Needs the connection screen in a lobby with six CMultiplayerSettings::SetCharacterControlledByPlayer slots and a StartArea/StartPoint rule-table read; same headless blocker as the family. |

### CScreenMap (2)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x640A70 | CScreenMap::OnKeyDown | SKIP | The keymap-loop index fix (the hang on any key unbound at index 0) is pinned by tests/test_ui_misc.cpp "keys: an unbound key returns from the journal and the store and both maps" ([uimisc][keys][data]); the rest dispatches to OnLeftPanelButtonClick, UI state the dump does not carry. |
| 0x6416A0 | CScreenMap::EnableMainPanel | SKIP | WSO delta settled at e8dd16a ("ours stands", case dump-6416A0): the body is the exe's GetPanel(2/0/1) assert trio (0x472/0x473/0x474), PlayGUISound, three SetEnabled and the !=800 gate, differing only by the documented 13-file border-panel null guard; panel enabled-state is not in the replay dump. |

### CScreenChapter (2)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x5D3A80 | CScreenChapter::ResetMainPanel | ORACLE | Hand-buildable: set m_pTextList/m_pMainPanel with control 2, hook CBaldurEngine::FetchString and CVidFont::GetFontHeight, and compare the line-count store at +0xab4 and the UpdateText sequence; world_entry/record_tour reach the chapter screen (checkpoint `chapter`) but the dump carries no text-line state. Host: new oracle/cases/ui_screens.cpp (the CScreen* screen-layout family has no case file; ui_misc.cpp is at 941 lines of miscellaenous UI). |
| 0x5D4190 | CScreenChapter::OnDoneButtonClick | SKIP | The ported parity arm — the case-4 CMessageChapterDone construction — is pinned end to end by tests/test_message_chapter_done.cpp; the remaining arms are pure chapter-screen teardown (StopText, DestroyGame 0x59FB50, CloseSession) that no dump field records. |

### CScreenJournal (2)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x636530 | CScreenJournal::OnKeyDown | SKIP | Already pinned by tests/test_ui_misc.cpp "keys: an unbound key returns from the journal and the store and both maps", which is exactly the keymap-loop-advance regression its Notes record. |
| 0x636D40 | CScreenJournal::EnableMainPanel | REPLAY | record_tour (recorded, expect.json) opens the journal; **Flipped to `kind: replay` 2026-12-15 (journal Rest):** after `journal_scrolled` the journal leg clicks Rest (718,512); the start area denies rest so OnRestButtonClick -> SummonPopup(7) -> EnableMainPanel(FALSE) disables panels 2/0/1 and raises GUIJRNL panel 7 (`journal_rest`, shot pixel-identical: "You may not rest at this time." / Done). The convention cancel miss (380,310) then the shared point (390,256) hits panel 7's OK -> OnErrorButtonClick(0) -> DismissPopup -> EnableMainPanel(TRUE) and `journal_rest_dismissed` is pixel-identical too (0/480,000 px each). The old `CScreenJournal.cpp:814` gate is gone with #273. Re-recorded compare: **116/116 checkpoints, 406/406 frame dumps, 0 failures**. |

### CScreenStart (2)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x66F510 | CScreenStart::UpdateMainPanel | read-only (corrected #219 W2) | **The premise was wrong**: start_screen.txt's recorded checkpoint reads `screen: "connection"` on both engines — the boot menu is CScreenConnection (GUICONN), not this engine. Four probed routes to a CScreenStart activation (boot Load Game cancelled by ESCAPE and by its Cancel button, in-game Quit Game confirmed, party_selection's leave-game Exit) all land back on connection, so its mode-0 caption writes are unmeasured; the scenario now gates the boot menu (checkpoint + pixel) as a regression pin. |
| 0x66FA90 | CScreenStart::EnableMainPanel | read-only (corrected #219 W2) | **The premise was wrong twice**: `quit` sends WM_CLOSE and the engine's Win32 confirmation answers it without a CScreenStart popup, and the boot menu is CScreenConnection. No capture reaches this screen (same four probed routes as 0x66F510), so the SummonPopup/DismissPopup pair has no recorded host. |

### CScreenSinglePlayer (1)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x661CC0 | CScreenSinglePlayer::EnableMainPanel | REPLAY (landed #219 W2) | party_selection.txt, checkpointed and recorded 2026-12-14: the Select Party list is popup 10 over the Party Formation main panel, so activation runs EnableMainPanel(FALSE), Modify's DismissPopup TRUE, the leave-game confirmation FALSE and its Cancel TRUE; 5 of 5 checkpoints and 19 of 19 dumps match, six shots pixel-identical. The WSO null-guard delta is not observable at 800x600 (no border panels), so the row rests on the calls being reached and the layout rendering identically. |

## Rows — `CUIControl*` (81)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x4D7130 | CUIControlEdit::OnKeyDown | SKIP | Pinned by tests/test_action_bar.cpp `[edit]` "the input history" (Enter/Up/Down history fix at 0x4D79C8-0x4D7B12) plus `[edit][editml]` "the IME's composition goes in at the cursor"; the DBCS steps run only on Windows (IsDBCSLeadByte is FALSE on Linux), so no further comparison is owed here. |
| 0x4D9D00 | CUIControlEditMultiLine::CalculateNewLines | SKIP | Pinned by tests/test_action_bar.cpp `[editml]` "typing and deleting reflow the lines" (modes 1/2/3 reflow, the field_87A quirk kept); the port is complete and the test drives every mode. |
| 0x4DAA10 | CUIControlEditMultiLine::GetText | SKIP | Pinned by tests/test_action_bar.cpp `[editml]` "the text wraps into the control" — the Mid(start, end-start) fix (soft-break pieces) is exactly what that test catches. |
| 0x4DABD0 | CUIControlEditMultiLine::OnLButtonDown | SKIP | Pinned by tests/test_action_bar.cpp `[editml]` "clicking and dragging" (capture, line/column walk, selection, field_888 drag start). |
| 0x4E05B0 | CUIControlEditMultiLine::OnMouseMove | SKIP | Pinned by the same tests/test_action_bar.cpp `[editml]` "clicking and dragging" case, which drags through the scroll-clamp and line/column logic at 0x4E05B0-0x4E09CD. |
| 0x4E1F00 | CUIControlTextDisplay::CopyDisplay | SKIP | Exemption's tests/test_dialog.cpp `[dialog][data]` covers StartDialog/EndDialog moving text between the world and dialog displays, and ours transcribes the decompile step for step; the fork disagreement is decided by the WSO wave case dump-4E1F00 (wave-state b015), the same "decided in the WSO wave" pattern survey-218 gave 0x703700. |
| 0x4E20F0 | CUIControlTextDisplay::DisplayString | SKIP | Pinned by tests/test_ui_misc.cpp "text display: a new string ends the scroll still to run" (field_A65 cleared at 0x4E2171, the scroll-still logic); the residual world_entry thumb offset is a log-copy question, see Findings. |
| 0x4E2790 | CUIControlTextDisplay::OnScroll | SKIP | Pinned by tests/test_action_bar.cpp `[textdisplay]` "paging and scrolling"; WSO corroborated the identical signed computation and wave case dump-4E2790 (b025) decides ours, so an oracle case would only re-confirm. |
| 0x4E28B0 | CUIControlTextDisplay::OnPageDown | SKIP | Fixed and pinned by tests/test_action_bar.cpp `[textdisplay]` "paging and scrolling", which pages a 10-line display with 4 and 0 visible lines — the exact unsigned-compare case at 0x4E28CE-0x4E28D6. |
| 0x4E2A00 | CUIControlTextDisplay::OnPageUp | SKIP | Fixed and pinned by the same `[textdisplay]` "paging and scrolling" test (step compare at 0x4E2A1E-0x4E2A26, max(top-step, 0)). |
| 0x4E3E70 | CUIControlTextDisplay::GetItem | SKIP | Pinned by tests/test_action_bar.cpp `[textdisplay]` "an item's first two lines come back joined" — the two-line join quirk and the NULL-tail fix at 0x4E3F44-0x4E3F62 are what it asserts. |
| 0x4E47C0 | CUIControlScrollBar::CUIControlScrollBar | SKIP | Comment-only row (the narrowing-cast TODO became a NOTE) already checked against the disassembly 0x4E48E0-0x4E4B74, and no fixture constructs a scrollbar: the 0x696930 evidence records that no test builds a panel or scrollbar, so there is nothing to run against. |
| 0x5EB5E0 | CUIControlButtonCharacterClassSelection::OnLButtonClick | ORACLE | Only undetermined delta is the default arm's help -1 after the UtilAssert at 0x31b4, reachable only by a crafted button id; a CScreenCharacter fixture (zeroed chitin→engine-character block, object-array entry for GetDeny 0x599C70, recorded UpdateHelp 0x5E6840 / UpdatePopupPanel 0x5E0B20) hosts it in a new oracle/cases/ui_character.cpp. A level_up extension clicking the class popup would complement it via game.members[].class_levels. |
| 0x5EBFA0 | CUIControlButtonCharacter5EBC60::OnLButtonClick | ORACLE | Selects/deselects a known spell on the sprite (extra picks at 0x7b6, grouped-list Add 0x725F20 / Remove 0x725F90); the fixture hooks CSpell::Demand/CheckUsableBy and loads rule-table text for GetMaxKnownSpells 0x5431E0. WSO corroborates no behavioral delta; the fork's dump-5EBFA0 case is the sibling verdict. New ui_character.cpp. |
| 0x5EC420 | CUIControlButtonCharacter5EBC60::Render | ORACLE | Pure rect math (IntersectRect/OffsetRect) plus icon-flag choice (2 disabled, 0 enabled); hook base CUIControlButton3State::Render 0x4D5B20 and record CIcon::RenderIcon 0x4E66E0's resref/rect/flags. New ui_character.cpp. |
| 0x5ED5A0 | CUIControlButtonCharacterSpecializationSelection::GetSpecialization | ORACLE | Pure class×button-id→bit map reading only engine+0x106; the zeroed chitin+engine-block fixture (ui_misc's 0x723EA0 recipe) extends oracle/cases/ui_misc.cpp and pins the evoker/illusionist 0x800/0x400 swap fix. |
| 0x5ED6F0 | CUIControlButtonCharacterSpecializationSelection::OnLButtonClick | ORACLE | ORs GetSpecialization into the sprite's 0x846 and maps the bit to a help strref; the assert-and-minus-one arm at 0x3765 is the delta. Shares the ui_character.cpp fixture with 5ED5A0 (recorded UpdateHelp/UpdatePopupPanel). |
| 0x5EDAB0 | CUIControlButtonCharacterAbilitiesPlusMinus::OnLButtonDown | ORACLE | ID→ability map plus CString_Format of TOKEN_MINIMUM/MAXIMUM (0x8F3B94/0x8F3B98) and the default arm's help -1 / min=max=0; string formatting is pure, so extend ui_misc.cpp (its OnMouseWheel 0x4289C0 case is the engine-UI-helper precedent), hooking or chaining base 0x4E6460. |
| 0x5EDD50 | CUIControlButtonCharacterAbilitiesPlusMinus::AdjustValue | ORACLE | Writes the sprite's CRE ability bytes (0x802..0x807) and the points counter at 0x1778 against the kept min/max; the fixture sets engine+0x177c/0x1782 and a sprite block. The effect never lands in a dump (chargen.abilities exists only on screen=create_char), so only the case decides. ui_character.cpp. |
| 0x5EE000 | CUIControlButtonCharacterAbilitiesHotArea::OnHotAreaClick | ORACLE | ID→min/max read into the token map plus UpdateHelp, with the default arm's -1 as the delta; same pure shape as 5EDAB0 — extend ui_misc.cpp. |
| 0x5EE3F0 | CUIControlScrollBarCharacterHatedRace::OnPageUp | ORACLE | Pure clamp math on engine+0x7f6 (page step is the line count, 11 when 0); hook InvalidateItems 0x5EE6D0 / AdjustScrollBar 0x4E4C80. record_tour reaches it but the dump carries no top position, so extend ui_misc.cpp. |
| 0x5EE4F0 | CUIControlScrollBarCharacterHatedRace::OnPageDown | ORACLE | Same pure arithmetic with the top capped at 5; ui_misc.cpp. |
| 0x5EE930 | CUIControlButtonCharacterHatedRaceSelection::OnLButtonClick | ORACLE | Writes the favored-enemies byte via engine+0x17a0/+0x253+index and maps race→help strref (unknown race -1); needs a sprite through GetDeny, so the shared CScreenCharacter fixture. ui_character.cpp. |
| 0x5F6830 | CUIControlButtonCharacterFeatsHotArea::OnHotAreaClick | ORACLE | ID 0x5D-0x65→0-8 map plus GetFeatId/GetFeatDescription over rule-table 2DA text and UpdateHelp; the default arm's -1 is the delta. The 2DA-text recipe applies; hosted in ui_character.cpp with the family (ui_misc.cpp would also work). |
| 0x5F6BD0 | CUIControlScrollBarCharacterFeats::OnScroll | ORACLE | Pure thumb→top-feat clamp 0..66 into engine+0x64a (the port subtracted the 9 visible slots first); extend ui_misc.cpp. |
| 0x5F6EA0 | CUIControlButtonCharacterFeatsPlusMinus::OnLButtonDown | ORACLE | ID map plus active/mouse gates, UpdateHelp, then the base chain; WSO corroborates token-equality and the fork's dump-5F6EA0 case is the sibling verdict. ui_character.cpp. |
| 0x5F6FD0 | CUIControlButtonCharacterFeatsPlusMinus::AdjustValue | ORACLE | SetFeatValue 0x762890 plus the feat-points counter at 0x646 and CanSelectFeat; the case must pin the id-31 decrement-group routing the fork's dump-5F6FD0 drops. ui_character.cpp. |
| 0x5F7340 | CUIControlButtonCharacterFeatsCircle::Render | ORACLE | Heaviest case in the batch: a fake DIMM CResBAH block plus a recording CVidCell::Render 0x7AEAD0 pin the frame choice (GetFeatValue/GetMaxFeatValue/sub_763A40 gates) and the exe-vs-fork delta (m_pEngineCharacter +0x1C60 vs CreateChar, no UpdatePopupPanel, TRUE only when a circle draws). ui_character.cpp. |
| 0x5F84E0 | CUIControlButtonCharacterSkillsPlusMinus::OnLButtonDown | ORACLE | Same id-map-plus-gate shape as 5F6EA0 on GetSkillId 0x545D80 / GetSkillDescription; WSO corroborates token-equality. ui_character.cpp. |
| 0x5F88D0 | CUIControlButtonCharacterSkillsHotArea::OnHotAreaClick | ORACLE | Same pure map-plus-2DA shape as 5F6830 on skills, default arm -1 as the delta. ui_character.cpp. |
| 0x5F8B50 | CUIControlButtonCharacterInformationFolder::OnLButtonClick | ORACLE | Sets folder id 0x611, calls the engine vtable slot 0xcc, then a hand-built CUIManager panel's control 0x2d with SetTopString and UpdateMainPanel 0x5DBDE0; the unknown-id assert (0x49f4) is the delta. record_tour drives it but the dump carries no folder id, so the fixture decides. ui_character.cpp. |
| 0x5F8C10 | CUIControlCharacterHotArea778ED0::OnHotAreaClick | ORACLE | Dispatches folder hot areas 27..37 / 71..81 to sub_5F8C90 / sub_5F91F0; the delta is the unconditional UpdatePopupPanel(57) the fork gates inside its branches. Needs the engine fixture with field_1852 — ui_character.cpp. |
| 0x5F9580 | CUIControlScrollbarCharacter5F9410::OnPageUp | ORACLE | Pure clamp math on engine+0x184e/0x1852 (step 0 returns, steps ≥11 become 10); the fork's dump-5F9580 drops the clamp and the early return. Extend ui_misc.cpp. |
| 0x5F9640 | CUIControlScrollbarCharacter5F9640::OnPageDown | ORACLE | Same family; the cap is 10 not 11 with a 0 floor and the count−11 step cut — the fork's dump-5F9640 pages one line larger. ui_misc.cpp. |
| 0x5F9720 | CUIControlScrollbarCharacter5F9720::OnScroll | ORACLE | top = position·max(count−11,0)/range clamped to [0, count−11]; the fork's count−1 scaling is an off-by-ten the case pins. ui_misc.cpp. |
| 0x614EF0 | CUIControlButtonCharGenAccept::OnLButtonClick | REPLAY | Flipped to `kind: replay` 2026-12-14 (#219 S4 W1d): `first_fight`'s Finish click (536,562) after `named` is GUICG panel 0 control 8, this handler; compare against the capture's original/ is 39 of 39 checkpoints and 190 of 190 frame dumps, with the wrapup's effects in the compared dumps either side of the click (party gold 0 -> 8, the member at level 1 with class_levels[9] = 1, equal ai_rng_state through fight_done). The ADR-0002 multiplayer else never runs offline. |
| 0x620560 | CUIControlButtonCharGenMemorizedArcaneSpellSelection::OnLButtonClick | REPLAY | Flipped to `kind: replay` 2026-12-15 (#246 A6/A7 branch): the four Arcane Spell Selection grid clicks replay at `spells_chosen` (frame 1321) and `spells_done` (1356) and the Magic Missile they feed kills the goblin — `first_fight` re-recorded on the rig with the `# auto-pause: 547` header directive (`a67-first-fight`) compares **40 of 40 checkpoints and 190 of 190 frame dumps, 0 failures** on the gate box; `projectile_arrived` (frame 5459), `spell` (5579) and `fight_done` (5729) pin `world.enemy_creatures[id=1179666].hp` 1 -> 0 and `game.members[0].xp` 0 -> 37. The 2026-12-14 held-back finding was the game copy's missing Auto Pause State=547 (Enemy Sighted/Attacked), not the missile path. |
| 0x62D4B0 | CUIControlButtonItemSlot_TimerAsynchronousUpdate | ORACLE | A dispatch over m_nID (+0x0A) whose own writes are only m_cVidCell FrameSet 0/1/2 plus the +0x50 dirty call: the pack arm (ids 0x1E-0x2D, 0x49-0x50) and the ground arm (0x44-0x48, 0x51) read nothing but pInventory+0x110 (m_pTempItem) and the mouse at +0x44C/+0x450, so a zeroed CScreenInventory with a control on a recording vtable builds the input; the personal (0x05-0x19) and weapon (0x0F-0x11, 0x65-0x6C) arms hand off to 0x62D0B0/0x62D1F0, already pinned by tests/test_screens_items.cpp 'a ring slot lights where the held ring can go'. Host: new oracle/cases/ui_inventory.cpp. |
| 0x62D890 | CUIControlButtonInventorySlot::OnLButtonUp | REPLAY | Delivered as `trace`, not replay: the `add6e233` body fix got its own emu case (PR #253, `tools/emu/cases/c62d890.py`, 13 input sets all EQUAL) and the row's evidence is `kind: trace` now. `scenarios/inventory.txt` drives the same BeginSwap/SwapWithSlot path, but this batch does not re-case or re-flip it. |
| 0x62DBF0 | CUIControlButtonInventorySlot::OnRButtonClick | REPLAY | `scenarios/inventory.txt` now right-clicks the staff in weapon slot 101 (rclick 618,67) after the pick-up: `MapButtonIdToItemInfo` 0x631130 then `SummonPopup(5)` 0x627700 raise the history panel, and the `item_history` checkpoint/shot (recorded 2026-12-14, 39/39 checkpoints and 109/109 dumps match) carries it on both engines, the 800x600 frame equal except the history picture's brightness (322 px). The ground-slot guard (0x44-0x48/0x51) is still only exercised on its passing side; a `rclick` on the ground row would close it. |
| 0x62DDE0 | CUIControlButtonInventorySlot::Render | REPLAY | The slot icons, placeholders, counts and the unidentified/unusable/magical tints. `scenarios/inventory.txt`'s six inventory-screen shots are pixel-identical to the original's frames (0 of 480,000 px each, recorded 2026-12-14), which compares the icons and the empty-slot placeholders on both assigned and empty slots; the stack-count, unusable and unidentified tints need an item the start party does not carry (W4). Ours is src/CScreenInventory.cpp:6058. |
| 0x62E7D0 | CUIControlButtonInventoryAppearance::Render | REPLAY | The paperdoll draw needs a live sprite, its animation object and a CGameArea (0x469B60, 0x7071F0, 0x77E370 and the 0x20000 blit at animation slot +0x90), so only a running inventory reaches it. `scenarios/inventory.txt`'s six inventory-screen shots are pixel-identical to the original's frames (0 of 480,000 px each) and carry the idle paperdoll on every frame, so the idle-sequence draw is compared; the colour-swatch palette refresh is record_tour's `inventory_colors` leg, not this scenario's. |
| 0x631E10 | CUIControlButtonInventoryColor::CUIControlButtonInventoryColor | ORACLE | A constructor whose every store is observable: the COLRAD decal at +0x666 with SequenceSet(0), the TYPE_RANGE palette at +0x66A and the tooltip strrefs 12007/12008/37560/37559 for ids 62/63/82/83 (0x4D26C0), over a hand-built panel and UI_CONTROL_BUTTON like effects_iwd/persistant_effect_ctor; the CObject three-slot vtable prefix and packed CUIManager just fixed on this branch are what make the member reads line up. Host: new oracle/cases/ui_inventory.cpp. |
| 0x632530 | CUIControlButtonInventoryColorChoice::CUIControlButtonInventoryColorChoice | ORACLE | Same ctor family: ids 0-0x21 allocate the COLRAD decal (+0x666) and the TYPE_RANGE palette (+0x66A) and assert past 0x21, all plain field stores a fixture compares; id 0x23 (35) instead takes strref 33479 through CTlkTable::Fetch (0x7941D0) and leaves both pointers NULL, so that arm needs the TLK loaded or stays outside the sweep. Host: the same new oracle/cases/ui_inventory.cpp. |
| 0x632A70 | CUIControlButtonInventoryColorChoice::GetColorRange | ORACLE | A pure colour-range lookup over field_11E (+0x11E) and the two hand-fillable 2D tables - m_tSkinColor at +0x1452 (m_pArray +0x146A, sizeX +0x1472, sizeY +0x1474) and m_tHairColor at +0x142E - which combat.cpp's 0x24-byte C2DArray recipe already builds on both sides. Sweeping m_nID 0..0xFFFFFFFF decides the WSO row's signed-vs-unsigned bound (the exe's `if (uVar2 < (uint)height)`); the two default-case asserts are reachable only through the assert hook. Host: new oracle/cases/ui_inventory.cpp. |
| 0x632C10 | CUIControlScrollBarInventoryGround::OnPageUp (Ghidra: OnPageDown) | REPLAY | The clamp on pInventory+0x454 (max(top - nLines, 0), the exe's sign mask) and the 14-button invalidate walk sit behind FetchGroundPile (0x626940), which walks the object array to the sprite's area and its container, and no fixture reaches that. `scenarios/inventory.txt` drops and picks the staff through the ground row, but with a one-item pile both paging arms are trivially satisfied (top stays 0). **W4 measured (2026-12-15):** stayed read-only on a pixel divergence (our up arrow scrolled on (661,308), page shots differed 430/454/1,726 px while dumps matched). **Flipped to `kind: replay` 2026-12-15 (follow-up):** the divergence was a vtable-slot swap, not geometry: the exe vtable puts 0x632DB0/0x632E60 at OnScrollUp/OnScrollDown (0x70/0x74) and 0x632C10/0x632CE0 at OnPageUp/OnPageDown (0x7c/0x80), so our four methods were on swapped slots. `src/CScreenInventory.cpp` moved each body to its slot; re-recorded (frame 12105, injector exit 0), compare **114/114 checkpoints, 403/403 frame dumps, 0 failures**, and `ground_five`/`ground_scrolled`/`ground_page_up`/`ground_page_down` are pixel-identical (0/480,000 px each; tops 0, 1, 4, 5). |
| 0x632CE0 | CUIControlScrollBarInventoryGround::OnPageDown (Ghidra: OnPageUp) | REPLAY | Mirror of OnPageDown: min(top + nLines, GetNumGroundSlots) stored at +0x454 (the exe keeps GetNumGroundSlots in a short and compares signed), the same FetchGroundPile (0x626940) gate, the same 14 invalidates and UpdateScrollBar (0x632FF0). `scenarios/inventory.txt`'s one-item pile leaves the clamp at 0. **W4 measured (2026-12-15):** stayed read-only for the same reason as 0x632C10. **Flipped to `kind: replay` 2026-12-15 (follow-up):** same vtable-slot fix (this body belongs in slot 0x80, OnPageDown); re-recorded compare **114/114 checkpoints, 403/403 frame dumps, 0 failures**, `ground_page_down`/`ground_page_up` pixel-identical (0/480,000 px each) and the clamp to top 5 pinned by the empty ground row. See 0x632C10's note and docs/evidence/632CE0.md. |
| 0x633960 | CUIControlButtonInventoryRequesterPlusMinus::AdjustValue | REPLAY | The +/- arithmetic writes m_nRequesterAmount (+0x488) and re-runs UpdateRequesterPanel (0x631640), and only the requester popup reaches it - SummonPopup(4) when a picked-up stack's GetUsageCount(0) exceeds 1 (src/CScreenInventory.cpp:5977), with MapButtonIdToItemInfo (0x631130) needing a real item. Proposed inventory_split: move a stack, click plus then Done, and the split stack's size in game.members[].inventory[..].uses[0] decides 'id 3 is plus, 4 is minus', the point the WSO row disagrees on; the amount itself is not dumped. **Flipped to `kind: replay` 2026-12-15 (W4):** two plus clicks (484,249) take the requester amount from 1 to 3, read back through Done's uses[0] 5 -> 2 (`requester_typed` edit shows 3); minus is not clicked. |
| 0x633CA0 | CUIControlEditInventoryRequesterAmount::KillFocus | REPLAY | Same requester popup: ToNumber of the edit's text (+0x864) writes m_nRequesterAmount (+0x488) only when 0 < n <= the item's stack, then UpdateRequesterPanel, and MapButtonIdToItemInfo (0x631130) again needs a real item. In the proposed inventory_split scenario the typed amount comes back as the swapped stack's uses[0] in the dump, once EXPECT_FIELDS carries game.members[].inventory. **Flipped to `kind: replay` 2026-12-15 (W4):** the edit (459,258) is clicked, cleared with BACK and typed to 3; the Done click's focus change runs KillFocus's atol("3") and Done moves 3 (`split_amount` uses[0] 5 -> 2). |
| 0x634430 | CUIControlButtonInventoryAbilitiesAbility::Render | REPLAY | Draws the ability icon over CUIControlButton3State::Render plus CIcon::RenderIcon from m_cButtonData.m_icon, which only UpdateAbilitiesPanel (0x631A20) fills from a real item's usages. `scenarios/inventory.txt` opens the popup from the quarterstaff; the `item_abilities` shot matches the original's frame except the history picture (699 of 480,000 px), so the three row buttons and their disabled draw are compared, while the icon path (and the `!m_bEnabled` flag at 0x6344CC) needs an ability-bearing item (W4). Ours is src/CScreenInventory.cpp:7460. |
| 0x6345A0 | CUIControlButtonInventoryAbilitiesAbility::OnLButtonClick | REPLAY | The 1/2/3 to 0/1/2 mapping writes the inventory's m_nCurrentAbility (piVar1[299]) and refreshes the panel of the button's parent id (3, 4, 5, 6, 7-9 and 0x32). Not exercised by `scenarios/inventory.txt`: the quarterstaff carries no ability rows, so the recording's abilities click (290,103) hits no row button. W4's ability-bearing item plus a shot after the click (and the item's charges in game.members[].inventory[..].uses) is what pins the mapping; the disputed `v1 = -1` after UTIL_ASSERT(FALSE) needs the combat.cpp ShutDownHook-style assert hook, not a scenario. **Flipped to `kind: replay` 2026-12-15 (W4):** the identified axe 00AX1HBA's three quick-slot-1 abilities fill panel 6's three rows; the click on row 2 (290,124) moves the highlight from Balance to Power (`ability_rows` -> `ability_selected`; the popup pixels match, only the slot behind the popup differs). |
| 0x643CC0 | CUIControlButtonMapAreaMap::Render | ORACLE | Now unblocked by the branch's layout fixes (field_7BC packs at +0x7BC, CObject vtable prefix with GetManager at +0xCC): a zeroed control block with m_rDirty (+0x22), field_71E, the map resref, field_132/field_75a/field_7BC set and recording CVidMosaic/CVidInf/CUIManager hooks pins the rect intersect/clamp math, the field_7BC notes-flag clear and the call order to RenderUndiscoveredFog/RenderCharacters/RenderViewRect. Host: new oracle/cases/ui_map.cpp (the CUIControlButtonMapAreaMap family has five more sibling rows — 0x644190, 0x6442F0, 0x644A80, 0x644B00, 0x645350 — that belong there too). |
| 0x644390 | CUIControlButtonAreaMapMap_RenderUndiscoveredFog | ORACLE | The fog pass is a list builder: sub-tile codes 7/11/13/14 emit triangle vertex pairs and 15 a square when unexplored, pure integer math over a hand-built CVisibilityMap (GetSubTileCode/IsTileExplored) with a recording CVidInf FX surface and the ApplyBrightnessContrast fog colour; same new oracle/cases/ui_map.cpp as 0x643CC0. |
| 0x6575A0 | CUIControlButtonOptionsSelection::OnLButtonClick | ORACLE | Extend tests/test_options_screen.cpp: the (panelType,id)→settings map (writes to game+0x441e/0x4462/0x4472/0x43ea with the 0x43ee gate) is a hand-built-button case; difficulty/weather buttons already partially pinned by the existing test. |
| 0x657D80 | CUIControlButtonOptionsRadio::OnLButtonClick | ORACLE | Extend tests/test_options_screen.cpp: radio mutual exclusion (the GetControl/SetSelected pairs for ids 5/6/7 and 8/9/10/0x3a–0x3c) plus the 0x4432/0x4436 settings stores are pure id-map behavior. |
| 0x6580B0 | CUIControlSliderOptionsSlider::OnThumbFinalChange | ORACLE | Extend tests/test_options_screen.cpp; the difficulty arm is pinned by its existing test — add the font-size arms (slider ids 3/0x16 → +0xa8/+0xa9 from thumb/max, hooking CVidFont Unload/Register and InvalidateRect). |
| 0x658760 | CUIControlButtonOptionsSummonPopup_Construct | ORACLE | Extend tests/test_options_screen.cpp: the (panelType,id)→strref switch is an id map, and the in-process options engine runs the ctor when its panels construct, so fetched labels are directly comparable; the GLM lane measured plain button constructors, not this map. |
| 0x6595A0 | CUIControlButtonOptionsHotArea::OnHotAreaClick | ORACLE | Pure panel-id×control-id→strref constant map over CScreenOptions::UpdateHelp 0x657360 (recorded); a zeroed panel block fixture extends ui_misc.cpp. Adding options.txt's expect.json is optional — the strref never lands in the dump anyway. |
| 0x65E9B0 | CUIControlButtonSaveScreenShot::Render | REPLAY | Reached every frame of the save screen and at the save_as popup (the m_nCurrentGameSlot arm) in save_load_screens, and the two layout fixes on this branch (CUIControlButtonMapAreaMap packing, compat CObject vtable prefix slots) unblock its button-field reads; the slot-index fix (m_nTopGameSlot + m_nID - 1) now has its non-zero arm: six saves put the save screen at m_nTopGameSlot 1 (checkpoint save_scrolled, frame 5469, 0 failures; 06_save_scrolled's four scrolled rows differ from the original only in the wall-clock stamp line, thumbnails pixel-identical). |
| 0x66D7E0 | CUIControlButtonSpellbookSpell::OnLButtonClick | SKIP | Pinned by tests/test_spellbook_screen.cpp: both arms are driven and asserted (known-spell click → memorize + flash; fully-memorized slot click → popup 5 with field_582==0); WSO's dump-66D7E0 decided the session-gate delta. |
| 0x66DC30 | CUIControlButtonSpellbookSpell::Render | REPLAY | record_tour: the spellbook_memorised/spellbook_info shots pin the FX-pipeline-rendered spell icon (WSO's readout-66DC30 FX-vs-CVidCell delta is decided); the field_676 darkening poly is unreachable in practice per the Notes, so the icon path is the whole comparison. |
| 0x66EF00 | CUIControlButtonSpellbookClassSelection::OnLButtonClick | REPLAY | record_tour: the class-tab clicks (324,31)/(432,31) drive the tab-shift switch (cases 0-3/4/5 with the class-index>=4 +4 shift), and the spellbook_tabs checkpoint plus shots pin the resulting selection and rebuilt class list. |
| 0x6813C0 | CUIControlButtonStoreStoreItem::OnLButtonClick | SKIP | Pinned by tests/test_screens_items.cpp's store test, which clicks control 5 of panel 2 twice and checks m_bSelected and m_nStoreCost both ways. |
| 0x681500 | CUIControlButtonStoreStoreItem::OnLButtonDoubleClick | REPLAY | The quantity popup for store lines (asks unless m_nStoreCount == 1, starts the requester at 1, sets field_14DE/14E2/14E6 before SummonPopup(0x14)); a double-click-then-buy-many step in the store scenario is its reach; readout-681500 is a formality (ours matches the exe). |
| 0x681690 | CUIControlButtonStoreStoreItem::OnRButtonClick | NEEDS-STATE | The body only opens SummonPopup(0xc); no dump field, no fixture and no planned step carries popup state — blocker: nothing scripts a right-click on a store line and no case builds the store's panels. |
| 0x6817A0 | CUIControlButtonStoreStoreItem::Render | ORACLE | The rule-3 probe names its decider: an oracle case hooking GetShare (0x599A50) and ReleaseShare (0x599E70) to compare the thread argument (ours THREAD_1 vs the exe's byte at 0x851874 at 0x681b73/0x681cbb), which pixels cannot show — store_screen.cpp. |
| 0x681EE0 | CUIControlButtonStoreGroupItem::OnLButtonClick | REPLAY | Group-line selection (panel 2 buy/sell toggle, panel 4 identify toggle without the count/value reset) starts every sell; the store sell step's selection feeds the cost and the sale that land in gold and inventory; readout-681EE0 is a formality. |
| 0x6821A0 | CUIControlButtonStoreGroupItem::OnRButtonClick | NEEDS-STATE | Naming-only delta (readout-6821A0 a formality) but the body's SummonPopup(12) and bag-popup gate state are unobservable — blocker: no dump field or panel fixture carries popup state, and survey-203-emu-3 already parked this row the same way. |
| 0x6822F0 | CUIControlButtonStoreGroupItem::Render | REPLAY | Render output is observable only as capture shots: the store capture shows the group lines and store_identify the identify panel's negative-index empty lines (ids 8..13); no delta is pending and no fixture draws. |
| 0x682D10 | CUIControlButtonStoreStoreSpell::Render | ORACLE | readout-682D10 is named for the one delta: ours applies the P4-10 bounds (RESREF zero-init, guarded SetAt('B') on an empty string) where the exe writes raw at index -1; a fixture with an empty icon resref compares the written state directly, no pixels needed. |
| 0x685090 | CUIControlButtonStoreGroupItem::OnLButtonDoubleClick | REPLAY | The bag-open double-click that clears the selection of both lists as the original; the store_bag scenario's bag-open step is its reach; readout-685090 is a formality (ours matches the exe otherwise). |
| 0x6957E0 | CUIControlButtonWorldContainerSlot::OnLButtonClick | REPLAY | The slot click's effect lands in the dump: ground/personal item moves write game.members[].inventory and the gold branch writes party_gold, and the MISC07 free-slot scan plus the encumbrance tail are pinned by the same run. **Flipped to `kind: replay` 2026-12-15:** `scenarios/container_loot.txt` opens AR1000's Sailor Club pile (container 8, 2217,1450, 00CLUB01 + MISC07), `gold_taken` clicks ground slot 1 and moves game.party_gold 20 -> 25 (the 3 + rand()%5 = 5 roll) while discarding the item, `club_taken` clicks ground slot 0 and puts 00CLUB01 into game.members[0].inventory[19], and `club_returned` clicks personal control 11 and returns it to the container (inventory[19] gone); compare 40/40 checkpoints, 277/277 frame dumps. |
| 0x696140 | CUIControlButtonWorldContainerSlot::Render | REPLAY | Icon rendering (STORTIN2/STORTINT/STORTIN3/STORTIN4 overlays, the usability ladder and the tooltip) is pixel-only: observable through the proposed container-loot scenario's shots, as the area_map/world_map shots do for the map screens; no dump field carries it. **Flipped to `kind: replay` 2026-12-15:** the shots pin the 00CLUB01/MISC07 icons and count, the emptied slots and the generic Ground Item / Personal  Item tooltips; `dialog`, `container_open` and `club_taken` are pixel-identical (0/480,000 px), `gold_taken` and `club_returned` differ only in 2 world px at (647,107), and the recording caught and fixed the missing default-tooltip pair (exe 0x69624b/0x6962fa) in this body. |
| 0x696930 | CUIControlScrollBarWorldContainer::CUIControlScrollBarWorldContainer | SKIP | The empty body IS the original — the compiler-emitted base call (0x4E47C0, ported) plus the vtable store — and the sibling 0x61A2E0 is the same two instructions; survey T80 §2.6 reaches the same no-fixture conclusion. Its CUIControlBase vtable is not shifted by the CObject prefix slots. |
| 0x6A0350 | CUIControlButtonWorldMapScroll::~CUIControlButtonWorldMapScroll | SKIP | Marker correction only (the tree body at src/CScreenWorldMap.cpp:2200 was mislabelled 0x6A0310): the tree's empty destructor is the exe's 0x6A0350 body, which merely runs the members' out-of-line destructors (array_destruct, CVidFont/CVidCell::~, CString_Destruct) — the exe body trivially equals ours; the deleting half 0x6A0330 is COVERED in survey-170 part C. |
| 0x77A800 | CUIControlButtonExpandDialogChatSmall::CUIControlButtonExpandDialogChatSmall | SKIP | Marker-correction row with no body change; the annotate.py listing pins vtable 0x85D36C and the one-line CUIControlButton(panel, controlInfo, LBUTTON, 0) delegation, which the tree at src/CUIControlFactory.cpp:4342 already matches. |
| 0x77B530 | CUIControlButtonActionbar_Render | REPLAY | Flipped to `kind: replay` 2026-12-14 (#219 S4 W1d): a rule-2 crop of the twelve buttons at y 463 — the strip x 8..464 by y 444..482 is 0 of 17,328 pixels different in every one of the capture's nine bar shots (`bar_00` .. `bar_07`, `stealth`), 0 in each of the twelve cells, against a strip that differs 8,113-15,254 pixels between shots (146-846 colours), so the grey-out copy, `sub_5957C0`'s frame and `sub_5950F0`'s icon are compared. |
| 0x77BD00 | CUIControlEditLua::CUIControlEditLua | SKIP | Pinned by tests/test_action_bar.cpp `[edit]` "the input history", which drives the console edit's ten entries — the hidden-member fix (history size 10 at 0x77BD56 loading String0-9 into the base's +0x874) is exactly what a one-entry history would fail. |
| 0x77BF30 | CUIControlEditLua::OnEditReturn | REPLAY | scenarios/console_cheats.txt (S4 W3) opens the console (CTRL+TAB), submits CTRLALTDELETE:SETCURRENTXP(2000) and CTRLALTDELETE:ADDGOLD(500) with RETURN, and the xp/gold checkpoints pin the dispatcher's effects; the history arm's [Lua Edit] write-back is in the run's copy, and the colon takes the whisper arm's name-lookup miss. Compare: 41 of 41 checkpoints, 170 of 170 frames, MATCH (W9 extension). |
| 0x77C670 | CUIControlEncumbrance::Render | NEEDS-STATE | Render output (BAM cells, NUMBER/NUMBER2/NUMBER3 digit runs) is not in the replay dump, and no recorded scenario opens a container or store — scenarios/pending/store.txt exists but its own header says it awaits the crossload save rebase, so the control never renders in a compared run. |
| 0x77DCC0 | CUIControlButton77DCC0::CUIControlButton77DCC0 | SKIP | Comment-only row: base-ctor delegation plus the frame-width low-byte store into field_668, already pinned by the disassembly NOTE ("the original keeps only the frame width's low byte … as ours does"); nothing the exe does that ours doesn't. |

## Rows — `CInfButtonArray*` (8)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x5879E0 | CInfButtonArray::CInfButtonArray | SKIP | Pinned by tests/test_action_bar.cpp `[actionbar]` "the constructor's defaults" (m_nSelectedButton 100, the nine customizable buttons, field_16E0 -1 at 0x587AC1), and the GLM lane already measured the button constructors. |
| 0x588240 | CInfButtonArray::GetSelectedQuickWeaponData | REPLAY | Flipped to `kind: replay` 2026-12-14 (#219 S4 W1d): `scenarios/action_bar.txt` clicks the quick weapon button (65,463) and right-clicks it, the two steps that run UpdateButtons' quick-weapon case (0x58CE79), this body's only caller; compare 35/35 checkpoints and 120/120 frame dumps, and those shots are 0 of 480,000 pixels different. |
| 0x588FF0 | CInfButtonArray::ResetState | SKIP | Pinned by tests/test_action_bar.cpp `[actionbar]` "the state stack" (pop-and-set semantics, field_19B2 count). |
| 0x589110 | CInfButtonArray::SetState | SKIP | Pinned by tests/test_action_bar.cpp `[actionbar]` "the state stack" and "the buttons of state 110" (states 110/108/109 with the push flag, GUIBTBUT/GUIBTACT loads, dword_8E6820 list builds). |
| 0x58A340 | CInfButtonArray::UpdateButtons | REPLAY | Flipped to `kind: replay` 2026-12-14 (#219 S4 W1d): every click `scenarios/action_bar.txt` makes on the bar ends in this body's twelve-button sweep, and the eight shots between the steps are pixel-identical to the capture's (0 of 480,000 each; compare 35/35 checkpoints, 120/120 frame dumps). tests/test_action_bar.cpp [actionbar] stays the hand-built comparison for the states this one-fighter party cannot reach. |
| 0x58FF20 | CInfButtonArray::OnLButtonPressed | REPLAY | Flipped to `kind: replay` 2026-12-14 (#219 S4 W1d): every left click `scenarios/action_bar.txt` makes on the bar reaches this dispatch (button 3 twice, pick-first, quick weapon, the Skills page to the modal row, search on/off, stealth); compare 35/35 checkpoints, 120/120 frame dumps, shots pixel-identical, and the modal-row checkpoints' `world.party[0].modal` 0/2/0/3/3 agree. A cleric's spontaneous-casting arm stays blocked (0x71ABA0). |
| 0x594720 | CInfButtonArray::OnRButtonPressed | REPLAY | Flipped to `kind: replay` 2026-12-14 (#219 S4 W1d): action_bar's right click on button 4 opens the customize menu (117), the right click on the quick weapon button opens the weapon choice (121) and ESCAPE closes it; compare 35/35 checkpoints, 120/120 frame dumps, and `bar_03_customize`/`bar_06_weapon_rclick`/`bar_07_escape` are 0 of 480,000 pixels different. Formation (108) and spell-class (119/102) arms are not reached by this one-fighter party. |
| 0x59E980 | CInfButtonArray::~CInfButtonArray | SKIP | Pinned in-tree by tests/test_action_bar.cpp `[actionbar]` "the destructor tears the global button list down" (dword_8E6820 nulled for a two-entry list), with the T84p asm waiver covering the compiler-generated member teardown. |

## Findings and notes

- **The save/load cluster is flipped (2026-12-14, W1a).** All ten REPLAY rows of the
  `save_load_screens` batch are `kind: replay` now: 0x63BE80, 0x63C940, 0x65BCF0,
  0x65DB30 (dump-decidable, `slots` and the world dumps), 0x655910 and 0x656FF0 (the
  Options load handoff), and 0x65CAB0, 0x63D720, 0x63D460, 0x65E9B0 (reached every
  frame, pixel-equal on the arms both captures exercise). What the flip does **not**
  cover, and the next recording should: the non-zero `m_nTopGameSlot` arm of the four
  render rows and of 0x65E9B0's slot index (needs 5+ saves), the portrait arms 1-5 of
  0x65CAB0/0x63D720 (a save folder carries `PORTRT0.BMP` alone, so no `PORTRT3` exists
  to draw), and 0x656FF0's state-3 save-and-quit arm (the in-game Save button never
  opens that popup). The green scenario saves over the autosave slot, so 0x65DB30's
  new-slot numbering rests on the `m3-end-save_load-b-20261017-183641` probe; its
  digit-retention arm is the green scenario's own.
- **W1c landed (2026-12-14).** `scenarios/inventory.txt` was extended with the
  popup leg (a right-click on the weapon slot, then the Abilities button) and
  re-recorded on the rig; `inventory` is now in `oracle/replay/screens.json`
  and the compare reads **39 of 39 checkpoints and 109 of 109 periodic dumps,
  0 failures**. Eight rows flip (626DD0, 62DBF0, 62DDE0, 62E7D0, 631790,
  631A20, 634430, 62F360); 6345A0, 632C10 and 632CE0 waited for W4 (see the
  W4 note below). The shots: `inventory`/`unequipped`/`second_set`/`first_set`/
  `dropped`/`picked_up`/`world` are pixel-identical to the original's frames
  (**0 of 480,000 px** each), and the two popup shots differ only inside the
  62x62 item picture behind the popup (322 and 699 px, max delta 145).
  **That picture is a real divergence**: ours renders the
  history panel's item picture dimmed where the original keeps it bright — the
  same control is pixel-identical in the six non-popup shots, so the difference
  only appears under a popup. It belongs to
  `CUIControlButtonInventoryHistoryImage::Render` (0x799C90, which already has
  an emu case) or the `CUIControlButton3State::SetInactiveRender` path, not to
  any row flipped here; it needs its own finding. `world_dropped` differs in
  one dialog line of the message log — the 0x4E20F0 `DisplayString` finding
  below, unchanged.
- **W4 landed (2026-12-15).** `scenarios/record_tour.txt` carries the W4
  inventory leg after its pick-up step (the cheat console's ADDSPELL /
  CREATEITEM items, identify through the history's spell button, the
  weapon-slot ability rows, the portrait and paper-doll drops, the
  wrong-slot refusal and the ESCAPE behind it, the split requester's plus,
  typed amount, Done and Cancel, and a five-item ground pile paged both
  ways), re-recorded on the rig (Windows Sandbox, seed 1, last frame 12046,
  injector exit 0) and compared: **112 of 112 checkpoints and 401 of 401
  periodic frame dumps, 0 failures**. `record_tour.expect.json` is
  regenerated from that capture and pins `game.members[].inventory[]
  .{resref,uses,flags}` (with the rest of the widened `EXPECT_FIELDS`) at
  every checkpoint. Ten rows flip (6285B0, 628D20, 628E70, 62A4B0, 62C4E0,
  6305B0, 630930, 633960, 633CA0, 6345A0); 632C10 and 632CE0 stay
  read-only on a measured reason. Findings: (1) **fixed in the same PR** —
  `CScreenInventory::UpdateRequesterPanel` (0x631640) assigned the item's
  resref (`cResItem`) to the requester's CVidCell picture, whose BAM request
  failed and tripped `Render`'s `GetRes()` assert the first time the
  requester opened; the store's sibling requester (0x67E890) assigns
  `GetItemIcon()` and the original's `requester_open` frame carries the
  potion icon there, so the fix is `cResIcon`. (2) The history popup's
  background corner renders differently behind a popup: our quick-weapon
  slot loses its icon behind panel 5/9 (564-1,122 px), the same
  popup-background family as the W1c picture-dimmed finding. (3) The
  requester's +/- buttons draw 251-266 px differently between the engines
  (the item picture and amount text are equal). (4) **Scrollbar input
  diverges**: our scrollbar's up/down arrow buttons take the (661,308)
  click the original ignores, and our trough click split point sits above
  the original's (the original's up button is >= 28 px tall, ours ~12 px),
  so the ground page positions cannot be pixel-matched and 632C10/632CE0
  cannot be flipped from this recording. The console also only takes
  quoted string arguments (`ParseArgs` atoi's an unquoted digit-leading
  token; `ADDSPELL(\"SPWI110\")`, `CREATEITEM(\"00AX1HBA\",1)`), and an
  item with one weapon ability leaves the Abilities button inactive.
- **W8 chargen leftovers landed (2026-12-15).** Three scripts were promoted out
  of `scenarios/pending/` and recorded on marvin (Windows Sandbox, MSVC x86
  injector/recorder, seed 1), then compared on FW13Cachy against this branch's
  headless `build/linux-gcc` (at 605dafb83):
  - `scenarios/chargen_cancel.txt` (new) — **4 of 4 checkpoints, 12 of 12 frame
    dumps, 0 failures** (`~/replay-runs/chargen-cancel`); timing codes:
    `menu` connection, `party_formation` single_player, `chargen` create_char,
    `cancelled` single_player. Flips 0x6175A0 and corrects the survey's
    `create_char → start` expectation: the engine-state-3 arm returns to Party
    Formation (`single_player`).
  - `scenarios/chr_druid_cast.txt` — **31 of 31 checkpoints, 246 of 246 frame
    dumps, 0 failures** (`~/replay-runs/chargen-druid-cast`; injector exit 0,
    last frame 7390). Flips 0x613B20 and 0x615F50; the import path reaches
    `named`, level 7 / xp 21000, and both casts land through `cast_done`.
    The scenario ends at `cast_done`: 150 frames of post-death aftermath
    (the old `fight_done` tail) diverge only in `rng_state` from frame 7500
    (original 373929026, ours 2745024), recorded in docs/followups.md.
  - `scenarios/chr_raise_druid.txt` — **38 of 38 checkpoints, 180 of 180 frame
    dumps, 0 failures** (`~/replay-runs/chargen-raise-druid`; injector exit 0,
    last frame 5410). The failed Task 77 Part B AR1006 walk was removed,
    restoring the Task 49 shape that produced `scenarios/chr/RYSDRD7C.CHR`
    and adding the `# fixtures:` line that stages the existing fixture as the
    export's overwrite target.
  All three `.expect.json` files were generated from the original dumps and
  pass `realinput.check_checkpoints` with 0 problems on both sides.
- **record_tour follow-up landed (2026-12-15).** `scenarios/record_tour.txt`
  gained the popup-5 cancel and a corrected Wiz portrait click (577,459:
  the party portrait control, not the decorative 125,244 portrait that
  kept the spellbook leg on Probe's empty book), and the ground
  scrollbar's four methods were moved to the exe vtable slots
  (0x632DB0 OnScrollUp 0x70, 0x632E60 OnScrollDown 0x74, 0x632C10
  OnPageUp 0x7c, 0x632CE0 OnPageDown 0x80; Ghidra/WSO labels for those
  four addresses are swapped). Re-recorded on the rig (Windows Sandbox,
  seed 1, last frame 12105, injector exit 0, 560 result files: 114
  checkpoints, 403 periodic dumps, 39 shots) and compared: **114 of 114
  checkpoints and 403 of 403 periodic frame dumps, 0 failures**;
  `record_tour.expect.json` regenerated (114 checkpoints) with
  `realinput.check_checkpoints` 0 problems on both sides. Rows 0x66BB00,
  0x632C10 and 0x632CE0 flip to `kind: replay` (all 24 `record_tour` rows
  are now replay); all six spellbook shots and all four ground shots are
  pixel-identical to the original's BMPs (0 of 480,000 px each). The W1c/
  W4 popup-background difference (564-1,122 px behind the inventory
  history/identify panels) and the requester +/- frames (251-266 px)
  remain as recorded findings.
- **record_tour journal Rest landed (2026-12-15).** `scenarios/record_tour.txt`
  now clicks the journal's Rest (718,512) after `journal_scrolled`: in the
  start area `OnRestButtonClick` takes the denied branch -> `SummonPopup(7)`
  (0x636EC0) -> `EnableMainPanel(FALSE)` (0x636D40) and raises GUIJRNL panel 7
  through `ResetErrorPanel` (0x637370, the #273 control-index fix); the popup's
  Done OK (390,256) runs `OnErrorButtonClick(0)` (0x6379C0) -> `DismissPopup`
  (0x637170) -> `EnableMainPanel(TRUE)`. Re-recorded on the rig (Windows
  Sandbox, seed 1, last frame 12200, injector exit 0, 567 result files: 116
  checkpoints, 406 periodic dumps, 42 shots) and compared: **116 of 116
  checkpoints and 406 of 406 periodic frame dumps, 0 failures**;
  `record_tour.expect.json` regenerated (116 checkpoints) with
  `realinput.check_checkpoints` 0 problems on both sides. `journal`,
  `journal_rest` and `journal_rest_dismissed` are pixel-identical to the
  original's BMPs (0 of 480,000 px each). Rows 0x636D40 and 0x637370 flip to
  `kind: replay` (all 24 `record_tour` rows are now replay). The W1c/W4
  popup-background, requester +/- and record-screen findings are unchanged.
- **container_loot landed (2026-12-15).** `scenarios/container_loot.txt`
  reuses containers.txt's chargen/route to leg 5, then walks the southern
  shore to AR1000's Sailor Club pile (container 8, the only container with
  an item and gold); the recording on the rig (seed 1, frame 8335) compared
  green on the gate: **40 of 40 checkpoints, 277 of 277 periodic frame dumps,
  0 failures** (world screen enabled). Both rows flip to `kind: replay`
  (0x6957E0 dump-decidable; 0x696140 via the shots). The recording also
  caught a Render divergence fixed in the same PR: an empty ground/personal
  slot's tooltip default is strref 12011 "Ground Item" / 12013 "Personal
  Item" (exe 0x69624b/0x6962fa), overwritten by the item's description only
  when `cResIcon != ""`; our imported body passed `description` (-1) directly
  and showed no tooltip. After the fix `dialog`, `container_open` and
  `club_taken` are pixel-identical (0/480,000 px) and `gold_taken`/
  `club_returned` differ only in 2 world px at (647,107).
- **W9 landed (2026-12-15).** `scenarios/console_cheats.txt` was extended
  with the invalid-equipment leg for 0x5E6A30 (`docs/evidence/5E6A30.md`):
  chargen STR 14 (two extra + clicks, 4 points left), 00SWDT97 (type 57,
  minSTR 16 in ITEMABIL.2DA, CREATEITEM counts 2,1,0, flags 8) and
  11BELTMK (equipped STR +2), the belt worn to reach 16 STR, the sword
  equipped in slot 43, then the belt taken off so STR falls to 14 and the
  level-up drops the sword into personal slot 19 (`record`/`leveled`/
  `world_end` dumps pin resref, uses and flags). Re-recorded on the rig
  (seed 1, injector exit 0, frame 5129) and compared on the gate box:
  **41 of 41 checkpoints and 170 of 170 periodic frame dumps, 0
  failures**. 0x5E6A30 flips to `kind: replay`; 0x5E56F0 and 0x77BF30
  keep their rows with the updated capture counts. Finding: a multiclass
  pick cannot make a worn item unusable (the class/kit usability test
  accepts any item one of the character's classes allows) and
  `40LYCANT`, the only alignment-changing item, has itemFlags 0x20 and
  cannot be removed from the pack; the strength requirement is the
  reachable invalid state.
- **#248 is the prerequisite for the render rows.** The layout fixes (`a02e96e6`,
  `8b31a7ab`) pack `CUIControlButtonMapAreaMap` to the exe layout and restore CObject's
  three vtable prefix slots (`GetManager` at +0xCC). That unblocks 0x643CC0 (whose
  evidence file has an empty `oracle_case:` key), the fog row 0x644390, the save-screen
  render rows (0x65E9B0, 0x63D720, 0x65CAB0) and the GLM lane's unlanded
  `0x47BBD0 CGameAreaNotes::DeleteANote` emu case. The branch is the survey's baseline.
- **0x62D890** was REPLAY here (the green `inventory` scenario's swap path); its body
  fix (`add6e233`) has since got its own emu case (PR #253, `c62d890`) and the row is
  `trace` now. Do not duplicate it as an oracle case.
- **0x659B10 `CScreenSave::CScreenSave`** is the only row with zero executable coverage
  anywhere: the 93-entry key table and the six NUMPAD repeat-delay fixes are pinned by no
  test, scenario or case. Its oracle case is the cheap close.
- **0x65D360 `ResetSaveAsPanel`** keeps an original bug: the protagonist's share is
  released under the visible area's `m_iPicked` instead of `nCharacterId` (its Notes flag
  it as TODO). Worth a fix PR with the save-screen batch.
- **0x66A100 / 0x66A8C0 / 0x66C380** need the new `oracle/cases/spellbook.cpp`:
  `test_spellbook_screen.cpp` never calls `SetSpellLevel` (it writes
  `m_nLastSpellbookSpellLevel` directly at line 264), calls `CheckMultiPlayerViewable` at
  line 262 but never asserts the flag, and covers `CScreenSpell_Unknown14` only
  transitively through the cleric arm. `spellbook` is also absent from
  `oracle/replay/screens.json`, and the dump carries no spellbook UI fields.
- **Stale exemptions the survey corrects.** 0x67E560's stronger decider is
  `oracle/cases/store_spell.cpp` (`store/check_spell_usable`, PASS in
  `runs/20261020-135732`), not just the store test; 0x6565B0/0x6580B0 claim
  `test_options_screen.cpp` covers them when it pins only the difficulty slider and
  weather button; 0x5EB5E0 cites a `level_up` capture that now exists under `scenarios/`;
  0x77C670's "no scenario opens a container or a store" predates
  `scenarios/pending/store.txt`; `scenarios/action_bar.txt`'s header still calls itself
  pending although it has an `.expect.json`; `docs/evidence/6175A0.md` is malformed (the
  WSO-delta paragraph sits above the title and the Notes section is empty).
- **Dangling WSO fixtures.** 0x5FED80, 0x654780, 0x661CC0 and 0x66FA90 cite
  `dump-*`/`readout-*` cases that do not exist under `tools/emu/cases/` (0x6416A0 and
  0x686DE0 cite `dump-*` under `oracle/cases/`, also absent). Re-point them at real
  oracle cases or materialize them; no verdict below rests on them.
- **0x69D0F0 / 0x69ACF0** — resolved 2026-12-17: `CScreenWorldMap` now declares the
  slot-0x0104 CancelEngine override (the empty ICF-folded 0x799CA0 body),
  `tools/parity/vtable_audit.py` reports the class clean, and `scenarios/world_map_travel.txt`
  (recorded on marvin, compared on FW13Cachy) matches 33 checkpoints and 160 frame dumps
  with 0 failures; both evidence files are `kind: replay`.
- **0x4E20F0 `CUIControlTextDisplay::DisplayString`** carries a real render divergence:
  the world_entry dialog-start message log sits 3 lines short (ours top 7-of-8 at 165px
  against the original 10-of-11 at 171px). Shots outside the checkpoint dumps; report
  separately.
- **Store row shape.** The four `Get*Item` rows (0x676610, 0x676D80, 0x6774A0, 0x677980)
  are one code shape (bounds, `CPtrList_FindIndex`, nine dwords plus resref, zeroed
  defaults) and should be one parameterized `store_screen.cpp` case. The three sell-case
  subs (0x67A130, 0x67ABF0, 0x67B030) all run from `OnSellItemButtonClick`; one sell step
  exercises all four rows.
- **Pending WSO named-case backlog** to triage: the store group's
  `trace-671FC0`/`readout-672E20`/`dump-675380`/`readout-677AF0`/`readout-677E60`/
  `readout-67B640`/`readout-681500`/`readout-681EE0`/`readout-6821A0`/`readout-682D10`, the
  save group's `dump-63BE80`/`dump-63D460`/`dump-63D720`/`dump-63DB40`/`dump-65AEE0` and
  the character group's twelve `dump-5E*`/`readout-5F*` cases — the cases must decide the
  deltas their notes name (0x5EBFA0, 0x5EC420, 0x5F6EA0, 0x5F6FD0, 0x5F8C10, 0x5F9580,
  0x5F9640, 0x5F9720 and the rest).
- **0x66A540 `TimerAsynchronousUpdate`** is an address-only row: it is the ICF-folded body
  the four other screens already carry; SKIP is correct and no case is owed.

## Not in this survey

- Rows already `kind: oracle/replay/trace` are not re-examined; this is the `read-only`
  set only. The `trace`/`oracle` UI rows the emu and WSO lanes already decided are
  outside the 265 (the 20 UI emu cases above are examples).
- No `src/` change is included here; each finding will come as its own PR with the case
  or scenario as its regression test, as in #211-#218.

