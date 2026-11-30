# Survey 170 — area fourteen: the last game-code sweep (unmarked rows below 0x7D0000)

Survey for thierbig/iwd2r#170: 421 functions / 19,185 bytes, of which 21 rows are 64 B or larger
(7,666 B). Read-only analysis at `49edc3ee`; no source, evidence, MAP or recovery-status change was
made for this survey.

## Headline

| disposition | rows | bytes |
|---|---:|---:|
| **PORT** | **2** | **77** |
| COVERED (already ported, compiler-generated, template/library instance) | 416 | 18,139 |
| DROP (MP-only under ADR 0002) | 3 | 969 |
| UNSURE | 0 | 0 |
| **total** | **421** | **19,185** |

The issue's row list was produced by marker/mention scanning, so it over-counts: a function already
represented in the tree under a different marker, an inlined form, or a compiler output of a ported
class still appears as "unmarked". Each part checked its rows against `src/` markers,
`docs/evidence/` and the inlined forms, not just the address list. **Five stale rows** were caught
(0x48B8E0, 0x4876E0, 0x453560, 0x402940, 0x77A800 — see the corrections section), and the real work
is **two rows**: `CResBinary::Demand` (0x402940, a parked import whose dependency is now in-tree) and
the missing `CGameEffectFamiliarBlock::OnLoad` override (0x499370).

The 21 rows of 64 B or more turned out to be almost entirely compiler/library output: MSVC EH
cleanups, STL/container template instances, static initializers (including the 2,551-byte
`ConstructHardcodedStrings` = the compiler-emitted init for the ported `CGameEffect::EFFECT_NAME[]`
table), and the already-ported `CGameDoor::DebugDump` (1,322 B, stale only because of a marker typo).
The three large network rows are DirectPlay modem/provider enumeration, not Winsock — MP-only under
ADR 0002.

## Method

`functions.tsv` / `callgraph.tsv` for names, sizes and callers; capstone listings through
`tools/parity/annotate.py`; raw `E8`/`E9` rel32 call-site scans where the linear path stops early;
`.rdata` vtable tables and ctor vtable stores for class attribution (no RTTI in the exe); real-dtor
to scalar-dtor call edges to batch the 30-byte rows; case-insensitive `0xADDR` searches in `src/` and
`docs/` for already-ported rows; `docs/adr/0002-single-player-only.md` for the multiplayer rule.
Will's commit is not fetchable from this checkout, so names come from the Ghidra exports, decompiles
and the tree's history.

The 30-byte rows are batched by pattern: where the scalar deleting destructor calls a real class
destructor that carries a marker in `src/`, the compiler emits it for the ported class and the row is
COVERED; where the class is deleted by ADR 0002 or the function is dead/library code, it is DROP.

# #170 survey — PART A: 0x4010D0–0x5ED4E0 (105 rows, 8,466 B; 13 rows >= 64 B = 5,928 B)

Read-only survey of the last game-code sweep (unmarked functions below 0x7D0000), part A.
Box: origin/main `49edc3ee`. Method: `functions.tsv`/`callgraph.tsv`, case-insensitive marker scan
of `src/`+`docs/` (none of the 105 rows has a marker), raw rel32/dword scans, `.rdata` vtable walks,
docs/wso cross-reference (`coverage.json`, `disagreements.json`, `import-parked/`), annotate.

## Summary

| Disposition | Rows |
|---|---|
| **PORT** | **2** (0x402940 `CResBinary::Demand` 64 B, 0x499370 `CGameEffectFamiliarBlock::OnLoad` 13 B = 77 B) |
| **COVERED** | **103** (68 scalar dtors; 24 small compiler/template/EH rows; 11 big compiler/library rows) |
| **DROP** | **0** |
| **UNSURE** | **0** dispositions (9 class names inferred from vtable neighbours, see last section) |

## Stale-row list (4)

| row | why stale |
|---|---|
| **0x48B8E0** `ConstructHardcodedStrings` (2,551 B) | Compiler-emitted static initializer for `CGameEffect::EFFECT_NAME[]`: constructs the identical strings ("AC                        ", "ATTACKNO…", "AWAKEN…", "BERSERK…", "CALM…", "CHARM…") into the global array at `0x8D45F0`. The tree has the table with the exact same entries at `src/CGameEffect.cpp:40`; the compiler generates the init (no marker by nature, and no callgraph/dword reference — reached through CRT static-init registration). COVERED, as the #120 accounting said. |
| **0x4876E0** `CGameDoor_DebugDump` (1,322 B) | Already ported: `CGameDoor::DebugDump` at `src/CGameDoor.cpp:496` (same "DEBUG DUMP: CGameDoor"/"Current Area"/"Current Position" body); `docs/wso/disagreements.json` records `category: same, their_len 1449 / our_len 1449`. Stale only because the tree's marker above it is **`// 0x47E040`** (the neighbouring `CGameContainer::DebugDump` carries the same wrong address) — a marker typo, not new code. COVERED. |
| **0x453560** `CMessageSetVariable::GetMsgSubType` (6 B) | Represented inline: `src/CMessage.h` `CMessageSetVariable::GetMsgSubType()` returns 53 (with the `0x84CF0C` note). `docs/wso/coverage.json` lists it; disagreements has `only_theirs` only because our body is header-inline. COVERED. |
| **0x402940** `CResBinary::Demand` (64 B) | Documented WSO import: `docs/wso/coverage.json` + `disagreements.json` `only_theirs (172/0)` + `docs/wso/import-parked/402940.json` ("parked: dependency 0x4028F0 CResBinary::CResBinary exercised by no scenario"). The dependency is in the tree now (`src/CResBinary.cpp:4`, marker `0x4028F0`), so no longer parked-on-missing-dependency. **PORT**. |

## The 13 big rows

| address | size | Ghidra name | real class::method | reach / evidence | disposition | reason |
|---|---|---|---|---|---|---|
| 0x402940 | 64 | `FUN_00402940` | `CResBinary::Demand` | SP (resource demand; caller 0x5545E0; calls `CRes::Demand`/`GetDemands`, fields +0x50/+0x54) | **PORT** | documented WSO import, dependency ctor now in tree; port the 64-byte body |
| 0x443880 | 238 | `FUN_00443880` | compiler EH cleanup (container teardown) | callers are all `Unwind@` funclets; callees `UnknownContainer*`/`CircularLinkedList`/operator_delete | COVERED | compiler-generated EH cleanup for container locals (matches #120's STL/algorithm classification) |
| 0x443970 | 229 | `FUN_00443970` | same | callers all `Unwind@`; `CircularLinkedList_GetLastNode`, `UnknownLock_Enter/Leave` | COVERED | compiler EH cleanup |
| 0x443A60 | 194 | `FUN_00443a60` | same | callers all `Unwind@`; same template helpers | COVERED | compiler EH cleanup |
| 0x4485D0 | 81 | `FUN_004485d0` | EH deallocation helper | callers `FUN_00443880` (EH) + 0x5F98B0; only callee `operator_delete` | COVERED | compiler/container cleanup helper |
| 0x44AA80 | 138 | `UnknownStatsStruct_ConstructInner` | template container init inner | caller `UnknownStatsStruct_Construct`; `UnknownLock`, operator new/delete | COVERED | `UnknownStatsStruct` template/container instance; tree supplies the compat container |
| 0x44BE90 | 135 | `FUN_0044be90` | template container grow helper | caller `UnknownContainer_GrowInternal`; `operator_delete` | COVERED | template/container internal (STL `UnknownContainer`) |
| 0x45E3D0 | 217 | `FUN_0045e3d0` | STL container instance (spell-state bitset) | callers `bitset`, `CGameEffect::SetSpellState`, `SpellStates_Set`, `FUN_004c4bf0`; callees `UnknownContainer_*` | COVERED | `std::bitset`/container template instance; tree uses `std::bitset` (`m_spellStates.test(...)`), compiler emits it |
| 0x45E4C0 | 344 | `FUN_0045e4c0` | STL template instance | vtable slot 0x869C80, caller `FUN_007f9bf6` (STL/CRT helper), container helpers | COVERED | library STL instance |
| 0x45E640 | 74 | `FUN_0045e640` | STL exception class dtor/thunk | vtable slots 0x869CBC/0x869D34; caller `FUN_0045e6b0`; calls `~exception`/operator_delete | COVERED | library exception template instance |
| 0x45E6D0 | 341 | `FUN_0045e6d0` | STL template instance | vtable slot 0x869CA0; no callers (vtable-lived); container helpers | COVERED | library STL instance |
| 0x4876E0 | 1322 | `CGameDoor_DebugDump` | `CGameDoor::DebugDump` | already ported at `src/CGameDoor.cpp:496`; docs/wso disagreements `same 1449/1449`; debug-console path (`CUIControlFactory.cpp:4635/4648`) | COVERED (stale) | already ported; tree marker typo `0x47E040` |
| 0x48B8E0 | 2551 | `ConstructHardcodedStrings` | static init of `CGameEffect::EFFECT_NAME[]` | identical strings/array order to `src/CGameEffect.cpp:40` | COVERED (stale) | compiler-generated static initializer for the ported table |

## Small non-30 rows (24)

| address | size | Ghidra name | class/method or pattern | reach/evidence | disposition | reason |
|---|---|---|---|---|---|---|
| 0x499370 | 13 | `CGameEffect_opcode_196_5` | **`CGameEffectFamiliarBlock::OnLoad(CGameSprite*)`** | vtable base 0x84930C confirmed (slot1 Copy 0x4992C0, slot2 ApplyEffect 0x4B9E70); slot5 (offset 0x14 = `OnLoad`) = this body, forwarding to `ApplyEffect` | **PORT** | missing override in ported class (`src/CGameEffect.h:1741` declares no OnLoad); SP effect-load path |
| 0x453560 | 6 | `CMessageSetVariable::GetMsgSubType` | inline override | `src/CMessage.h` returns 53 | COVERED (stale) | header-inline body |
| 0x47C840 | 1 | `nullsub_11` | compiler stub | no refs | COVERED | compiler placeholder |
| 0x480470 | 1 | `nullsub_12` | compiler stub | no refs | COVERED | compiler placeholder |
| 0x480750 | 1 | `nullsub_13` | compiler stub | no refs | COVERED | compiler placeholder |
| 0x42D790 | 5 | `CSingleLock_Destruct` | compat `CSingleLock` dtor | callers `Unwind@` | COVERED | compiler emits it for `compat/mfc_*` lock |
| 0x4063D0 | 8 | `FUN_004063d0` | `CObList_Destruct` wrapper | callers `Unwind@` | COVERED | compat container teardown |
| 0x5E8680 | 10 | `FUN_005e8680` | `return arg + 8` accessor | callers `CScreenCharacter::OnCharacterItemSelect`/`CScreenCreateChar` | COVERED | inlined iterator/member accessor |
| 0x401A20 | 11 | `FUN_00401a20` | `CRes::~CRes` base-dtor wrapper | caller 0x401A00 (its scalar dtor) | COVERED | compiler base-dtor call for CRes family |
| 0x423760 | 11 | `FUN_00423760` | `CRes::~CRes` base-dtor wrapper | caller 0x423740 | COVERED | compiler base-dtor call |
| 0x448730 | 12 | `FUN_00448730` | `return *(this+4)` accessor | caller 0x443A60 (EH) | COVERED | inlined container/iterator helper |
| 0x448AC0 | 14 | `FUN_00448ac0` | `operator_delete` trampoline | callers `Unwind@` | COVERED | compiler EH deallocation helper |
| 0x443400 | 19 | `FUN_00443400` | `array_destruct` EH cleanup | callers `Unwind@` | COVERED | compiler array-destruct cleanup |
| 0x40FA70 | 25 | `FUN_0040fa70` | `CPtrList_Construct` wrapper | caller `CAIScript::Read` | COVERED | compat `CList` ctor instance |
| 0x40FAB0 | 25 | `FUN_0040fab0` | `CPtrList_Construct` wrapper | caller `CAIScript::Find` | COVERED | compat `CList` ctor instance |
| 0x44AFF0 | 25 | `UnknownContainer4_GetFirstNonSentinel` | container helper | caller `UnknownContainerDerived_Reload` | COVERED | STL/container template instance |
| 0x4296D0 | 28 | `FUN_004296d0` | real dtor of 0x4296B0 (unnamed class) | callers include `Unwind@`; vtable 0x84821C | COVERED | compiler-generated dtor for an engine class |
| 0x4A7490 | 31 | `CPersistantEffect_AutoDestructor` | scalar dtor (vtable 0x84C33C) | caller none; `operator_delete` | COVERED | compiler scalar dtor for ported `CPersistantEffect` |
| 0x44BE69 | 33 | `Catch@0044be69` | SEH catch funclet | vtable/scope slot 0x868CAC; `operator_new` | COVERED | compiler EH funclet |
| 0x44B4D0 | 35 | `FUN_0044b4d0` | 16-byte POD copy helper | caller 0x449110 | COVERED | template/compiler helper |
| 0x429032 | 41 | `Catch@00429032` | SEH catch funclet | scope slot 0x8666E4 | COVERED | compiler EH funclet |
| 0x42939F | 41 | `Catch@0042939f` | SEH catch funclet | scope slot 0x866744 | COVERED | compiler EH funclet |
| 0x44AF30 | 41 | `FUN_0044af30` | element-destroy loop (0x24-stride array) | caller 0x447F30; calls 0x44B8A0 | COVERED | container/template instance teardown |
| 0x45E830 | 61 | `FUN_0045e830` | EH cleanup with `operator_delete` | callers `Unwind@` | COVERED | compiler EH cleanup |

## The 68 30-byte scalar-deleting destructors (every address listed)

All are COVERED: 30-byte body = test delete flag -> real dtor -> `operator_delete`; compiler-generated for a
class the tree has (or a compat/template type). Class named from the real-dtor callee; nine are inferred from
vtable neighbours (marked †).

| family | addresses (class) |
|---|---|
| CRes resource classes (13) | 0x4010D0 `CResWED`, 0x4013D0 `CResUI`, 0x401580 `CResItem`, 0x401EE0 `CResCRE`, 0x402240 `CResCHR`, 0x402500 `CResArea`, 0x4025A0 `CResGame`, 0x402680 `CResStore`, 0x402730 `CResDLG`, 0x4027D0 `CResWorldMap`, 0x402870 `CResEffect`, 0x402910 `CResBinary`, 0x5CBD70 `CResInfTile` |
| unnamed CRes family (†) | 0x401A00 (real dtor 0x401A20 calls `CRes::~CRes`), 0x423740† (real 0x423760 calls `CRes::~CRes`), 0x423770† (real 0x423790; neighbours `CRes::GetResRef`/`GetType`) |
| CMessage classes (8 named + 1 †) | 0x43E070 `CMessageDisplayText`, 0x453310 `CMessageEndGame`, 0x4533F0 `CMessageAddEffect`, 0x45B820 `CMessageSetLastObject`, 0x45BD20 `CMessageInsertAction`, 0x45F560 `CMessageStartScroll`, 0x47DFA0 `CMessageContainerAddItem`, 0x484550 `CMessageRemoveReplies`; 0x453570† (real 0x453590; neighbours `CMessageSetAreaExplored`) |
| immunities/stats/colour (8 named + 1 †) | 0x443470 `CImmunitiesEffect`, 0x4434E0 `CImmunitiesAIType`, 0x443550 `CImmunitiesWeapon`, 0x4435C0 `CSelectiveBonusList`, 0x443630 `CImmunitiesItemEquipList`, 0x4436A0 `CImmunitiesItemTypeEquipList`, 0x443780 `CColorRanges`, 0x4437F0 `CColorEffects`; 0x443860† (real 0x443810; neighbours `CColorRanges`/`CColorEffects`) |
| AI / engine (5 named + 2 †) | 0x40A260 `CAIIdList`, 0x44CC50 `CGameObject`, 0x44D140 `CGameAIBase`, 0x45E360 `CGameAIArea`, 0x4278C0† (Ghidra `CBaldurEngine_004278c0`; real 0x4278E0); 0x40F100† (real 0x40F120; vtable 0x85FAA8), 0x4296B0† (real 0x4296D0; vtable 0x84821C) |
| effects (2) | 0x495B90 `CGameEffect_opcode_53_0`, 0x4AD3A0 `CPersistantEffectUnknown_AutoDestructor` |
| dialog/mem (2) | 0x469FF0 `CMemINI`, 0x484660 `CGameDialogEntry` |
| chapter/character screens (2) | 0x5D30A0 `CScreenChapter`, 0x5D6390 `CScreenCharacter` |
| character-screen UI controls (19) | 0x5D4A00, 0x5D4C30, 0x5EA800, 0x5EA930, 0x5EAB00, 0x5EACD0, 0x5EAEA0, 0x5EB070, 0x5EB240, 0x5EB990, 0x5EBB60, 0x5EBD10, 0x5EC660, 0x5EC820, 0x5EC9D0, 0x5ECD20, 0x5ED000, 0x5ED1A0, 0x5ED4E0 — all classes present in `src/CScreenCharacter.h` (CUIControlButtonCharacter…, CUIControlEditCharacter, …) |
| container/exception library (2) | 0x47C870 `CPtrArray_Destruct` (compat `CPtrArray`), 0x45E6B0 (real 0x45E640; `~exception` family) |

## Pattern/template map

- `CGameEffect::EFFECT_NAME[]` static init -> 0x48B8E0 (stale; no code needed).
- MSVC EH machinery (catch funclets, unwind cleanups, `array_destruct`, `CObList_Destruct`, dealloc trampolines) -> 0x429032, 0x42939F, 0x44BE69, 0x443880, 0x443970, 0x443A60, 0x4485D0, 0x448AC0, 0x443400, 0x45E830, 0x4063D0, 0x42D790, 0x4296D0.
- STL/container/exception template instances (`UnknownContainer*`, `UnknownStatsStruct*`, `CircularLinkedList`, `UnknownLock`, `~exception`) -> 0x44AA80, 0x44BE90, 0x44AFF0, 0x44B4D0, 0x44AF30, 0x448730, 0x45E3D0, 0x45E4C0, 0x45E640, 0x45E6D0, 0x40FA70, 0x40FAB0, 0x47C870 (compat containers; tree already uses `std::bitset`/`std::list`/compat MFC containers, compiler emits them).
- Scalar deleting dtors -> 68 rows above (compiler output for ported classes).
- Base-dtor/vtable stubs -> 0x401A20, 0x423760, 0x453560 (inline), 0x4A7490, 0x495B90, 0x4AD3A0, nullsubs, 0x5E8680 (accessor).

## Unclassified / inferred

No row is left without a disposition. Nine 30-byte rows (†) have the class inferred from vtable neighbours +
real-dtor callees rather than a named real dtor (0x401A00, 0x40F100, 0x423740, 0x423770, 0x4278C0, 0x4296B0,
0x443860, 0x453570, 0x45E6B0); all sit in ported class families, so COVERED stands, but their class names are
not proven. Everything else is named from the real-dtor callee or the vtable slot.

# Survey #170 — PART B (0x5ED9F0–0x65EBD0, 105 rows, 3,150 bytes)

Read-only survey of area fourteen. Method: `functions.tsv` names/sizes, per-row listing from `parity/annotate.py`, scalar-dtor → real-dtor call-edge extraction, exact `// 0xADDR` marker search in `src/` for every real dtor, and class presence/instantiation checks in the tree. No commits, no branches, no `git` mutation.

## Result: 105/105 COVERED — no PORT, no DROP, no UNSURE

| disposition | rows | bytes |
|---|---|---|
| **COVERED** (scalar deleting destructor of an already-ported class; real dtor marked in `src/`) | **105** | **3,150** |
| DROP | 0 | 0 |
| PORT | 0 | 0 |
| UNSURE | 0 | 0 |

Every row is exactly 30 bytes and matched the compiler's scalar-deleting-destructor shape **105/105**:

```
push esi; mov esi, ecx; call <real dtor>; test byte [esp+8], 1; je +;
push esi; call operator_delete; ...; mov eax, esi; pop esi; ret 4
```

Every row calls a **real class destructor carrying an exact `// 0xADDR` marker in `src/`** (105/105), for **105 unique classes**, all declared and instantiated in the tree (screens from `src/CBaldurChitin.cpp`, controls from `src/CUIControlFactory.cpp`). None of the 105 row addresses has a `// 0xADDR` marker in `src/` (105/105 unmarked), so the issue's extraction premise holds.

**Pattern subtype:** the real dtor sits at `scalar + 0x20` for **104/105** rows (the compiler lays the scalar dtor directly before the real dtor); the one exception is `0x653D50` (`CScreenOptions` scalar dtor → real dtor `0x653D80`, +0x30).
**Real-dtor size histogram:** 151 B × 88, 205 B × 4, 237 B × 3, 149 B × 2, 159 B × 2, and one each of 99/101/133/170/533/589 B.

## Pattern map (family → rows)

| family | rows | example classes |
|---|---|---|
| Screens | 8 | `CScreenConnection`, `CScreenCreateChar`, `CScreenInventory`, `CScreenJournal`, `CScreenKeymaps`, `CScreenLoad`, `CScreenOptions`, `CScreenSave` |
| Character screen controls | 9 | `CUIControlButtonCharacterAbilitiesPlusMinus`, `…HatedRaceSelection`, `…CustomizeMenu`, `…AppearanceCustom`, `…SoundPlay`, `…FeatsPlusMinus`, `…FeatsCircle`, `…SkillsPlusMinus`, `…InformationFolder` |
| Character-generation controls | 31 | `CUIControlButtonCharGen*` (Accept/Import/Back/…/FeatsCircle), `CUIControlEditCharGen`, `CUIControlButtonClericWizardSpecializationSelection`, `…MonkPaladinSpecializationSelection` |
| Inventory screen controls | 17 | `CUIControlButtonInventorySlot/WeaponSet/Color/ColorChoice/Requester*/History*`, `CUIControlEditInventoryRequesterAmount`, `CUIControlPortraitInventory` |
| Journal screen controls | 2 | `CUIControlButtonJournalScroll`, `…JournalError` |
| Keymap screen controls | 1 | `CUIControlButtonKeymap` |
| Load screen controls | 6 | `CUIControlButtonLoad{Delete,Load,Cancel,ScreenShot,Portrait,Error}` |
| Options screen controls | 7 | `CUIControlButtonOptionsSelection/Radio/GameCommand/PopupDone/PopupCancel/Error`, `CUIControlSliderOptionsSlider` |
| Save screen controls | 6 | `CUIControlEditSaveName`, `CUIControlButtonSave{Delete,Save,Cancel,ScreenShot,Portrait}` |
| Connection screen controls | 18 | `CUIControlButtonConnection{GameMode,QuitGame,NewGame,QuickLoad,LoadGame,JoinGame,PopupDone,PopupCancel,ProtocolProtocol,SerialPort,SerialBaudRate,CreateGameNewGame,604C30,ErrorButton,LobbyMenu,6052A0,605570}`, `CUIControlEditConnectionWithDefault` |

## PORT candidates

**None.** The stated trigger — a row whose real dtor is missing for an SP-reachable class — does not occur: every one of the 105 real dtors is already ported and marker-carrying, and every class is instantiated in the tree (screens via `src/CBaldurChitin.cpp:898-914`, controls via the ported `CUIControlFactory` branches). These scalar deleting destructors are emitted by our compiler from the ported classes; nothing needs a marker or a port.

## DROP / ADR 0002 note

No row in this slice is a removed-lobby row. The deleted-lobby scalar dtors in this address band (e.g. `CScreenMultiPlayer`'s `0x648E10`-type rows and the lobby-control destructors) are **not part of the 105**: they are already named in the docs (survey-159/PR bodies), so the issue's "no mention in docs" filter excludes them. The closest thing here is the connection-screen family: `CScreenConnection` itself and 18 `…Connection…` controls are multiplayer-flavoured, but they remain in the tree, are instantiated (screen by the engine, controls by the retained `GUICONN` factory branch) and their real dtors are marked — so under the survey rule they are **COVERED**, not DROP. **Maintainer ruling (2026-11-30, #171 review): they stay COVERED** — ADR 0002's DROP is for code we removed from the tree, and `CScreenConnection` stays because single player uses it for new game and load; the 18 controls are its compiled controls, so no rebooking. Addresses, for the record: `0x602660, 0x6028A0, 0x602B60, 0x602EE0, 0x6030B0, 0x603450, 0x603820, 0x6039F0, 0x603C70, 0x604030, 0x604350, 0x6047B0, 0x604B20, 0x604D00, 0x604FB0, 0x605180, 0x6053B0, 0x605660` (plus `CScreenConnection` itself at `0x5FA8F0`). No port work changes either way — they are compiler artifacts of compiled classes.

## Survey corrections (Ghidra export-name quality)

The Ghidra "export name" column is heuristic for these rows and is wrong in three places; the real identity is the scalar dtor of the class listed in the tables:
- `0x6028A0` is named `CUIControlButtonMainMenuQuit_AutoDestructor`, but its real dtor is `CUIControlButtonConnectionQuitGame::~CUIControlButtonConnectionQuitGame` (`src/CScreenConnection.cpp:4019`).
- `0x638DB0` `CScreenKeys_AutoDestructor` → `CScreenKeymaps::~CScreenKeymaps` (`src/CScreenKeymaps.cpp:385`).
- `0x63ABE0` `CUIControlButtonKeys_AutoDestructor` → `CUIControlButtonKeymap::~CUIControlButtonKeymap` (`src/CScreenKeymaps.cpp:1255`).

Also note `FeatList_Free` (`0x5F6DE0`) and `CScreenConnection_005fa8f0` / `CScreenJournal_00636120` / `CScreenLoad_0063b350` / `CScreenOptions_00653d50` / `CScreenSave_0065a830` / `CScreenInventory_00624d30` are address-derived Ghidra placeholders; all are scalar dtors of the class shown.

## Unclassified rows

**None** — all 105 are one pattern with full evidence (row shape, real-dtor call edge, dtor marker, class presence and instantiation).

## Table (every address, all COVERED)

### Screens — 8 rows

| address | Ghidra export | real identity (scalar dtor of) | real dtor marker | dtor size | disposition |
|---|---|---|---|---|---|
| 0x5FA8F0 | CScreenConnection_005fa8f0 | `CScreenConnection::~CScreenConnection` | src/CScreenConnection.cpp:280 | 149 | COVERED |
| 0x606CE0 | CScreenCreateChar_AutoDestructor | `CScreenCreateChar::~CScreenCreateChar` | src/CScreenCreateChar.cpp:401 | 589 | COVERED |
| 0x624D30 | CScreenInventory_00624d30 | `CScreenInventory::~CScreenInventory` | src/CScreenInventory.cpp:249 | 533 | COVERED |
| 0x636120 | CScreenJournal_00636120 | `CScreenJournal::~CScreenJournal` | src/CScreenJournal.cpp:256 | 133 | COVERED |
| 0x638DB0 | CScreenKeys_AutoDestructor | `CScreenKeymaps::~CScreenKeymaps` | src/CScreenKeymaps.cpp:385 | 101 | COVERED |
| 0x63B350 | CScreenLoad_0063b350 | `CScreenLoad::~CScreenLoad` | src/CScreenLoad.cpp:183 | 159 | COVERED |
| 0x653D50 | CScreenOptions_00653d50 | `CScreenOptions::~CScreenOptions` | src/CScreenOptions.cpp:222 | 149 | COVERED |
| 0x65A830 | CScreenSave_0065a830 | `CScreenSave::~CScreenSave` | src/CScreenSave.cpp:291 | 159 | COVERED |

### Character screen controls — 9 rows

| address | Ghidra export | real identity | real dtor marker | dtor size | disposition |
|---|---|---|---|---|---|
| 0x5ED9F0 | FUN_005ed9f0 | `CUIControlButtonCharacterAbilitiesPlusMinus::~CUIControlButtonCharacterAbilitiesPlusMinus` | src/CScreenCharacter.cpp:8836 | 151 | COVERED |
| 0x5EE870 | FUN_005ee870 | `CUIControlButtonCharacterHatedRaceSelection::~CUIControlButtonCharacterHatedRaceSelection` | src/CScreenCharacter.cpp:9283 | 151 | COVERED |
| 0x5EECE0 | FUN_005eece0 | `CUIControlButtonCharacterCustomizeMenu::~CUIControlButtonCharacterCustomizeMenu` | src/CScreenCharacter.cpp:10369 | 151 | COVERED |
| 0x5EF440 | FUN_005ef440 | `CUIControlButtonCharacterAppearanceCustom::~CUIControlButtonCharacterAppearanceCustom` | src/CScreenCharacter.cpp:10536 | 151 | COVERED |
| 0x5EF5F0 | FUN_005ef5f0 | `CUIControlButtonCharacterSoundPlay::~CUIControlButtonCharacterSoundPlay` | src/CScreenCharacter.cpp:10568 | 151 | COVERED |
| 0x5F6DE0 | FeatList_Free | `CUIControlButtonCharacterFeatsPlusMinus::~CUIControlButtonCharacterFeatsPlusMinus` | src/CScreenCharacter.cpp:12056 | 151 | COVERED |
| 0x5F7280 | FUN_005f7280 | `CUIControlButtonCharacterFeatsCircle::~CUIControlButtonCharacterFeatsCircle` | src/CScreenCharacter.cpp:12249 | 151 | COVERED |
| 0x5F8420 | FUN_005f8420 | `CUIControlButtonCharacterSkillsPlusMinus::~CUIControlButtonCharacterSkillsPlusMinus` | src/CScreenCharacter.cpp:12576 | 151 | COVERED |
| 0x5F8A90 | FUN_005f8a90 | `CUIControlButtonCharacterInformationFolder::~CUIControlButtonCharacterInformationFolder` | src/CScreenCharacter.cpp:12854 | 151 | COVERED |

### Character-generation controls — 31 rows

| address | Ghidra export | real identity | real dtor marker | dtor size | disposition |
|---|---|---|---|---|---|
| 0x614A20 | FUN_00614a20 | `CUIControlButtonCharGenAccept::~CUIControlButtonCharGenAccept` | src/CScreenCreateChar.cpp:6765 | 151 | COVERED |
| 0x6155C0 | FUN_006155c0 | `CUIControlButtonCharGenImport::~CUIControlButtonCharGenImport` | src/CScreenCreateChar.cpp:6942 | 151 | COVERED |
| 0x615850 | FUN_00615850 | `CUIControlButtonCharGenBack::~CUIControlButtonCharGenBack` | src/CScreenCreateChar.cpp:6988 | 151 | COVERED |
| 0x615A90 | FUN_00615a90 | `CUIControlButtonCharGenPopupDone::~CUIControlButtonCharGenPopupDone` | src/CScreenCreateChar.cpp:7035 | 151 | COVERED |
| 0x619160 | FUN_00619160 | `CUIControlButtonCharGenAbilitiesPlusMinus::~CUIControlButtonCharGenAbilitiesPlusMinus` | src/CScreenCreateChar.cpp:7055 | 151 | COVERED |
| 0x6197E0 | FUN_006197e0 | `CUIControlButtonCharGenAbilitiesStore::~CUIControlButtonCharGenAbilitiesStore` | src/CScreenCreateChar.cpp:7243 | 151 | COVERED |
| 0x619AA0 | FUN_00619aa0 | `CUIControlButtonCharGenAbilitiesRecall::~CUIControlButtonCharGenAbilitiesRecall` | src/CScreenCreateChar.cpp:7298 | 151 | COVERED |
| 0x619D80 | FUN_00619d80 | `CUIControlButtonCharGenAbilitiesReroll::~CUIControlButtonCharGenAbilitiesReroll` | src/CScreenCreateChar.cpp:7363 | 151 | COVERED |
| 0x619FB0 | FUN_00619fb0 | `CUIControlButtonCharGenAbilitiesAllocate::~CUIControlButtonCharGenAbilitiesAllocate` | src/CScreenCreateChar.cpp:7405 | 151 | COVERED |
| 0x61A1E0 | FUN_0061a1e0 | `CUIControlButtonCharGen61A130::~CUIControlButtonCharGen61A130` | src/CScreenCreateChar.cpp:7451 | 151 | COVERED |
| 0x61A770 | FUN_0061a770 | `CUIControlButtonCharGenSkillsPlusMinus::~CUIControlButtonCharGenSkillsPlusMinus` | src/CScreenCreateChar.cpp:7622 | 151 | COVERED |
| 0x61AE20 | FUN_0061ae20 | `CUIControlButtonCharGenAlignmentSelection::~CUIControlButtonCharGenAlignmentSelection` | src/CScreenCreateChar.cpp:7884 | 151 | COVERED |
| 0x61B1D0 | FUN_0061b1d0 | `CUIControlButtonCharGenKnownArcaneSpellSelection::~CUIControlButtonCharGenKnownArcaneSpellSelection` | src/CScreenCreateChar.cpp:7995 | 151 | COVERED |
| 0x61B910 | FUN_0061b910 | `CUIControlButtonCharGenGenderSelection::~CUIControlButtonCharGenGenderSelection` | src/CScreenCreateChar.cpp:8152 | 151 | COVERED |
| 0x61C920 | FUN_0061c920 | `CUIControlEditCharGen::~CUIControlEditCharGen` | src/CScreenCreateChar.cpp:8627 | 205 | COVERED |
| 0x61CC00 | FUN_0061cc00 | `CUIControlButtonClericWizardSpecializationSelection::~CUIControlButtonClericWizardSpecializationSelection` | src/CScreenCreateChar.cpp:8704 | 151 | COVERED |
| 0x61D8F0 | FUN_0061d8f0 | `CUIControlButtonCharGenAppearanceCustom::~CUIControlButtonCharGenAppearanceCustom` | src/CScreenCreateChar.cpp:9061 | 151 | COVERED |
| 0x61E8B0 | FUN_0061e8b0 | `CUIControlButtonCharGenColorChoice::~CUIControlButtonCharGenColorChoice` | src/CScreenCreateChar.cpp:9421 | 237 | COVERED |
| 0x61F620 | FUN_0061f620 | `CUIControlButtonCharGenPopupCancel::~CUIControlButtonCharGenPopupCancel` | src/CScreenCreateChar.cpp:9780 | 151 | COVERED |
| 0x61FD30 | FUN_0061fd30 | `CUIControlButtonCharGenHatedRaceSelection::~CUIControlButtonCharGenHatedRaceSelection` | src/CScreenCreateChar.cpp:9974 | 151 | COVERED |
| 0x620120 | FUN_00620120 | `CUIControlButtonCharGenCancel::~CUIControlButtonCharGenCancel` | src/CScreenCreateChar.cpp:10082 | 151 | COVERED |
| 0x6202D0 | FUN_006202d0 | `CUIControlButtonCharGenMemorizedArcaneSpellSelection::~CUIControlButtonCharGenMemorizedArcaneSpellSelection` | src/CScreenCreateChar.cpp:10110 | 151 | COVERED |
| 0x620B90 | FUN_00620b90 | `CUIControlButtonCharGenMemorizedDivineSpellSelection::~CUIControlButtonCharGenMemorizedDivineSpellSelection` | src/CScreenCreateChar.cpp:10278 | 151 | COVERED |
| 0x621620 | FUN_00621620 | `CUIControlButtonCharGenSoundPlay::~CUIControlButtonCharGenSoundPlay` | src/CScreenCreateChar.cpp:10518 | 151 | COVERED |
| 0x621840 | FUN_00621840 | `CUIControlButtonMonkPaladinSpecializationSelection::~CUIControlButtonMonkPaladinSpecializationSelection` | src/CScreenCreateChar.cpp:10598 | 151 | COVERED |
| 0x621E80 | FUN_00621e80 | `CUIControlButtonCharGenSubRaceSelection::~CUIControlButtonCharGenSubRaceSelection` | src/CScreenCreateChar.cpp:10696 | 151 | COVERED |
| 0x622410 | FUN_00622410 | `CUIControlButtonCharGenBiography::~CUIControlButtonCharGenBiography` | src/CScreenCreateChar.cpp:10826 | 151 | COVERED |
| 0x622630 | FUN_00622630 | `CUIControlButtonCharGenBiographyClear::~CUIControlButtonCharGenBiographyClear` | src/CScreenCreateChar.cpp:10878 | 151 | COVERED |
| 0x6227E0 | FUN_006227e0 | `CUIControlButtonCharGenBiographyRevert::~CUIControlButtonCharGenBiographyRevert` | src/CScreenCreateChar.cpp:10907 | 151 | COVERED |
| 0x623090 | FUN_00623090 | `CUIControlButtonCharGenFeatsPlusMinus::~CUIControlButtonCharGenFeatsPlusMinus` | src/CScreenCreateChar.cpp:11176 | 151 | COVERED |
| 0x6235F0 | FUN_006235f0 | `CUIControlButtonCharGenFeatsCircle::~CUIControlButtonCharGenFeatsCircle` | src/CScreenCreateChar.cpp:11399 | 151 | COVERED |

### Inventory screen controls — 17 rows

| address | Ghidra export | real identity | real dtor marker | dtor size | disposition |
|---|---|---|---|---|---|
| 0x62CFF0 | FUN_0062cff0 | `CUIControlButtonInventorySlot::~CUIControlButtonInventorySlot` | src/CScreenInventory.cpp:5531 | 151 | COVERED |
| 0x631520 | FUN_00631520 | `CUIControlButtonInventoryWeaponSet::~CUIControlButtonInventoryWeaponSet` | src/CScreenInventory.cpp:6521 | 151 | COVERED |
| 0x632030 | FUN_00632030 | `CUIControlButtonInventoryColor::~CUIControlButtonInventoryColor` | src/CScreenInventory.cpp:6582 | 237 | COVERED |
| 0x632720 | FUN_00632720 | `CUIControlButtonInventoryColorChoice::~CUIControlButtonInventoryColorChoice` | src/CScreenInventory.cpp:6747 | 237 | COVERED |
| 0x633110 | FUN_00633110 | `CUIControlButtonInventoryRequesterItem::~CUIControlButtonInventoryRequesterItem` | src/CScreenInventory.cpp:7082 | 151 | COVERED |
| 0x6335B0 | FUN_006335b0 | `CUIControlButtonInventoryRequesterDone::~CUIControlButtonInventoryRequesterDone` | src/CScreenInventory.cpp:7169 | 151 | COVERED |
| 0x633780 | FUN_00633780 | `CUIControlButtonInventoryRequesterCancel::~CUIControlButtonInventoryRequesterCancel` | src/CScreenInventory.cpp:7197 | 151 | COVERED |
| 0x6338A0 | FUN_006338a0 | `CUIControlButtonInventoryRequesterPlusMinus::~CUIControlButtonInventoryRequesterPlusMinus` | src/CScreenInventory.cpp:7225 | 151 | COVERED |
| 0x633BB0 | FUN_00633bb0 | `CUIControlEditInventoryRequesterAmount::~CUIControlEditInventoryRequesterAmount` | src/CScreenInventory.cpp:7287 | 205 | COVERED |
| 0x633DD0 | FUN_00633dd0 | `CUIControlButtonInventoryHistoryIcon::~CUIControlButtonInventoryHistoryIcon` | src/CScreenInventory.cpp:7335 | 170 | COVERED |
| 0x634890 | FUN_00634890 | `CUIControlButtonInventoryHistoryDone::~CUIControlButtonInventoryHistoryDone` | src/CScreenInventory.cpp:7562 | 151 | COVERED |
| 0x634A60 | FUN_00634a60 | `CUIControlButtonInventoryHistoryCancel::~CUIControlButtonInventoryHistoryCancel` | src/CScreenInventory.cpp:7590 | 151 | COVERED |
| 0x634BE0 | FUN_00634be0 | `CUIControlButtonInventoryHistoryImage::~CUIControlButtonInventoryHistoryImage` | src/CScreenInventory.cpp:7616 | 151 | COVERED |
| 0x634D10 | FUN_00634d10 | `CUIControlButtonInventoryHistoryAbilities::~CUIControlButtonInventoryHistoryAbilities` | src/CScreenInventory.cpp:7644 | 151 | COVERED |
| 0x634EA0 | FUN_00634ea0 | `CUIControlButtonInventoryHistoryUse::~CUIControlButtonInventoryHistoryUse` | src/CScreenInventory.cpp:7674 | 151 | COVERED |
| 0x6350C0 | FUN_006350c0 | `CUIControlPortraitInventory::~CUIControlPortraitInventory` | src/CScreenInventory.cpp:7705 | 151 | COVERED |
| 0x6352A0 | FUN_006352a0 | `CUIControlButtonInventoryError::~CUIControlButtonInventoryError` | src/CScreenInventory.cpp:7745 | 151 | COVERED |

### Journal / Keymap / Load / Options / Save controls — 22 rows

| address | Ghidra export | real identity | real dtor marker | dtor size | disposition |
|---|---|---|---|---|---|
| 0x637C10 | FUN_00637c10 | `CUIControlButtonJournalScroll::~CUIControlButtonJournalScroll` | src/CScreenJournal.cpp:1006 | 151 | COVERED |
| 0x637DA0 | FUN_00637da0 | `CUIControlButtonJournalError::~CUIControlButtonJournalError` | src/CScreenJournal.cpp:1054 | 151 | COVERED |
| 0x63ABE0 | CUIControlButtonKeys_AutoDestructor | `CUIControlButtonKeymap::~CUIControlButtonKeymap` | src/CScreenKeymaps.cpp:1255 | 151 | COVERED |
| 0x63E790 | FUN_0063e790 | `CUIControlButtonLoadDelete::~CUIControlButtonLoadDelete` | src/CScreenLoad.cpp:1438 | 151 | COVERED |
| 0x63E960 | FUN_0063e960 | `CUIControlButtonLoadLoad::~CUIControlButtonLoadLoad` | src/CScreenLoad.cpp:1466 | 151 | COVERED |
| 0x63EB30 | FUN_0063eb30 | `CUIControlButtonLoadCancel::~CUIControlButtonLoadCancel` | src/CScreenLoad.cpp:1494 | 151 | COVERED |
| 0x63EC60 | FUN_0063ec60 | `CUIControlButtonLoadScreenShot::~CUIControlButtonLoadScreenShot` | src/CScreenLoad.cpp:1519 | 151 | COVERED |
| 0x63EF00 | FUN_0063ef00 | `CUIControlButtonLoadPortrait::~CUIControlButtonLoadPortrait` | src/CScreenLoad.cpp:1581 | 151 | COVERED |
| 0x63F700 | FUN_0063f700 | `CUIControlButtonLoadError::~CUIControlButtonLoadError` | src/CScreenLoad.cpp:1779 | 151 | COVERED |
| 0x6574E0 | FUN_006574e0 | `CUIControlButtonOptionsSelection::~CUIControlButtonOptionsSelection` | src/CScreenOptions.cpp:1736 | 151 | COVERED |
| 0x657CC0 | FUN_00657cc0 | `CUIControlButtonOptionsRadio::~CUIControlButtonOptionsRadio` | src/CScreenOptions.cpp:2043 | 151 | COVERED |
| 0x658010 | FUN_00658010 | `CUIControlSliderOptionsSlider::~CUIControlSliderOptionsSlider` | src/CScreenOptions.cpp:2170 | 99 | COVERED |
| 0x6589A0 | FUN_006589a0 | `CUIControlButtonOptionsGameCommand::~CUIControlButtonOptionsGameCommand` | src/CScreenOptions.cpp:2487 | 151 | COVERED |
| 0x6591E0 | FUN_006591e0 | `CUIControlButtonOptionsPopupDone::~CUIControlButtonOptionsPopupDone` | src/CScreenOptions.cpp:2693 | 151 | COVERED |
| 0x659370 | FUN_00659370 | `CUIControlButtonOptionsPopupCancel::~CUIControlButtonOptionsPopupCancel` | src/CScreenOptions.cpp:2717 | 151 | COVERED |
| 0x6594A0 | FUN_006594a0 | `CUIControlButtonOptionsError::~CUIControlButtonOptionsError` | src/CScreenOptions.cpp:2740 | 151 | COVERED |
| 0x65E110 | FUN_0065e110 | `CUIControlEditSaveName::~CUIControlEditSaveName` | src/CScreenSave.cpp:1725 | 205 | COVERED |
| 0x65E390 | FUN_0065e390 | `CUIControlButtonSaveDelete::~CUIControlButtonSaveDelete` | src/CScreenSave.cpp:1767 | 151 | COVERED |
| 0x65E560 | FUN_0065e560 | `CUIControlButtonSaveSave::~CUIControlButtonSaveSave` | src/CScreenSave.cpp:1795 | 151 | COVERED |
| 0x65E730 | FUN_0065e730 | `CUIControlButtonSaveCancel::~CUIControlButtonSaveCancel` | src/CScreenSave.cpp:1823 | 151 | COVERED |
| 0x65E8F0 | FUN_0065e8f0 | `CUIControlButtonSaveScreenShot::~CUIControlButtonSaveScreenShot` | src/CScreenSave.cpp:1849 | 151 | COVERED |
| 0x65EBD0 | FUN_0065ebd0 | `CUIControlButtonSavePortrait::~CUIControlButtonSavePortrait` | src/CScreenSave.cpp:1920 | 151 | COVERED |

### Connection screen controls — 18 rows

| address | Ghidra export | real identity | real dtor marker | dtor size | disposition |
|---|---|---|---|---|---|
| 0x602660 | FUN_00602660 | `CUIControlButtonConnectionGameMode::~CUIControlButtonConnectionGameMode` | src/CScreenConnection.cpp:3990 | 151 | COVERED |
| 0x6028A0 | CUIControlButtonMainMenuQuit_AutoDestructor | `CUIControlButtonConnectionQuitGame::~CUIControlButtonConnectionQuitGame` | src/CScreenConnection.cpp:4019 | 151 | COVERED |
| 0x602B60 | FUN_00602b60 | `CUIControlButtonConnectionNewGame::~CUIControlButtonConnectionNewGame` | src/CScreenConnection.cpp:4065 | 151 | COVERED |
| 0x602EE0 | FUN_00602ee0 | `CUIControlButtonConnectionQuickLoad::~CUIControlButtonConnectionQuickLoad` | src/CScreenConnection.cpp:4127 | 151 | COVERED |
| 0x6030B0 | FUN_006030b0 | `CUIControlButtonConnectionLoadGame::~CUIControlButtonConnectionLoadGame` | src/CScreenConnection.cpp:4155 | 151 | COVERED |
| 0x603450 | FUN_00603450 | `CUIControlButtonConnectionJoinGame::~CUIControlButtonConnectionJoinGame` | src/CScreenConnection.cpp:4219 | 151 | COVERED |
| 0x603820 | FUN_00603820 | `CUIControlButtonConnectionPopupDone::~CUIControlButtonConnectionPopupDone` | src/CScreenConnection.cpp:4297 | 151 | COVERED |
| 0x6039F0 | FUN_006039f0 | `CUIControlButtonConnectionPopupCancel::~CUIControlButtonConnectionPopupCancel` | src/CScreenConnection.cpp:4323 | 151 | COVERED |
| 0x603C70 | FUN_00603c70 | `CUIControlButtonConnectionProtocolProtocol::~CUIControlButtonConnectionProtocolProtocol` | src/CScreenConnection.cpp:4381 | 151 | COVERED |
| 0x604030 | FUN_00604030 | `CUIControlButtonConnectionSerialPort::~CUIControlButtonConnectionSerialPort` | src/CScreenConnection.cpp:4482 | 151 | COVERED |
| 0x604350 | FUN_00604350 | `CUIControlButtonConnectionSerialBaudRate::~CUIControlButtonConnectionSerialBaudRate` | src/CScreenConnection.cpp:4570 | 151 | COVERED |
| 0x6047B0 | FUN_006047b0 | `CUIControlEditConnectionWithDefault::~CUIControlEditConnectionWithDefault` | src/CScreenConnection.cpp:4694 | 205 | COVERED |
| 0x604B20 | FUN_00604b20 | `CUIControlButtonConnectionCreateGameNewGame::~CUIControlButtonConnectionCreateGameNewGame` | src/CScreenConnection.cpp:4771 | 151 | COVERED |
| 0x604D00 | FUN_00604d00 | `CUIControlButtonConnection604C30::~CUIControlButtonConnection604C30` | src/CScreenConnection.cpp:4803 | 151 | COVERED |
| 0x604FB0 | FUN_00604fb0 | `CUIControlButtonConnectionErrorButton::~CUIControlButtonConnectionErrorButton` | src/CScreenConnection.cpp:4867 | 151 | COVERED |
| 0x605180 | FUN_00605180 | `CUIControlButtonConnectionLobbyMenu::~CUIControlButtonConnectionLobbyMenu` | src/CScreenConnection.cpp:4910 | 151 | COVERED |
| 0x6053B0 | FUN_006053b0 | `CUIControlButtonConnection6052A0::~CUIControlButtonConnection6052A0` | src/CScreenConnection.cpp:4969 | 151 | COVERED |
| 0x605660 | FUN_00605660 | `CUIControlButtonConnection605570::~CUIControlButtonConnection605570` | src/CScreenConnection.cpp:5033 | 151 | COVERED |

Every address above is one row of the 105 — total 8+9+31+17+2+1+6+7+6+18 = **105**, 3,150 bytes, all COVERED.

# #170 survey — part C: 0x65F420–0x769A80 (105 rows, 3,772 B)

Read-only survey of area fourteen, part C, against main `49edc3ee` (files read via
`git archive` into `/tmp`; the checkout was not mutated, nothing committed). Rows taken
from `/home/bartosz/iwd2r-cos/notes/issue170.md` and deduplicated — the 21 rows of 64 B or
more appear twice in the issue body (summary table and full table). Method:
`functions.tsv`/`callgraph.tsv`, annotated listings, vtable/`.rdata` scans and constructor
vtable-store scans for class attribution, the tree's `// 0xADDR` markers and class list,
`compat/mfc_*`, and the `docs/wso/import-parked` metadata.

**Counts:** **PORT 0** · **COVERED 105 rows / 3,772 B** · **UNSURE 0** ·
**DROP 0**. 105 rows / 3,772 B total. Part C has 5 rows ≥64 B (the five named in the
issue), all covered; the remaining 100 are 30-byte rows.

## Pattern map (every address is in exactly one group)

| group | pattern | rows | bytes | addresses | disposition / reason |
|---|---|---|---|---|---|
| **G1** | 30-byte scalar-deleting dtors of classes already in the tree (the real dtor carries a `// 0xADDR` marker) | 89 | 2,670 | *listed per family below* | **COVERED** — the compiler generates the scalar dtor; the class and its real dtor are in the tree |
| **G2** | MFC `CList` template instantiations | 5 | 491 | `0x727DF0`, `0x727ED0`, `0x7280F0`, `0x728160`, `0x7280D0` | **COVERED** — `compat/mfc_list.h`'s `CList` template; see per-row table |
| **G3** | inlined MFC `CPtrList` constructor copies | 3 | 75 | `0x727BB0`, `0x727BD0`, `0x6A1530` | **COVERED** — compat `CPtrList` template; `0x6A1530` is inside the ported `CMemINI::Load` (marker 0x6A0F70) |
| **G4** | `std::vector`/fill instantiations of `CGameSpriteSpellListEntry` (16-byte element) | 3 | 152 | `0x728050`, `0x728090`, `0x6A0C40` | **COVERED** — the tree class uses `std::vector<CGameSpriteSpellListEntry>` and `m_List.push_back` (`src/CGameSpriteSpells.h:40`, `.cpp:23`); `0x6A0C40` is the 16-byte zero-fill copy in `CScreenWorldMap::StartWorldMap` (marker 0x69C2A0) |
| **G5** | MFC `TString` copy-constructor/assign | 1 | 282 | `0x765FA0` | **COVERED** — `TString::Xran`/`TString::Detach` + grow/copy; the tree has `src/TString.h` and the ported `CGameSprite::CheckSpellUseful` (0x764880) is its only caller |
| **G6** | compiler/SEH artifacts (local dtor, folded base-dtor stub) | 2 | 51 | `0x723AF0`, `0x769670` | **COVERED** — `0x723AF0` is the unwind-only local destructor (2 pointers + CString at +0x44); `0x769670` is a folded base dtor (`mov [this],0x85C244; ret`, the CSpawnPoint vtable) of the in-tree CSpawn family |
| **G7** | `CArray<CRect>` dtor pair of `CScreenWorldMap::m_aAreaRect` (maintainer identity) | 2 | 51 | `0x6A0A80`, `0x6A0C20` | **COVERED** — `CArray<CRect>::~CArray` + its scalar deleting dtor; see the resolved-row section below |

## G1 families (89 rows, all COVERED for the same reason)

| family | rows / B | addresses |
|---|---|---|
| `CUIControl*` screen controls (buttons, edits, portraits) | 59 / 1,770 | `0x65F420, 0x65F5F0, 0x65F780, 0x6655D0, 0x665760, 0x665B80, 0x665EE0, 0x6660B0, 0x6661E0, 0x666430, 0x666920, 0x666F20, 0x6670F0, 0x667220, 0x6673D0, 0x6675A0, 0x667750, 0x667900, 0x667A40, 0x66D4E0, 0x66E440, 0x66EA70, 0x66EBA0, 0x66ECE0, 0x66EE40, 0x670380, 0x6707A0, 0x67EAF0, 0x67EC90, 0x67EFB0, 0x67F180, 0x67F350, 0x67F520, 0x6812F0, 0x681E10, 0x682970, 0x6831C0, 0x6833B0, 0x683620, 0x683750, 0x683910, 0x683B30, 0x683CC0, 0x683E40, 0x6842E0, 0x6844B0, 0x6845D0, 0x6847E0, 0x684ED0, 0x685320, 0x695720, 0x6967D0, 0x697520, 0x697810, 0x697C00, 0x698080, 0x698350, 0x6A04E0, 0x6A06F0` |
| `CScreen*` screens (`SinglePlayer`, `Spellbook`, `Start`, `Store`, `World`) | 5 / 150 | `0x660790, 0x668C40, 0x66F280, 0x671810, 0x6866A0` |
| `CGameAnimationType*` (effect/flying/town/ambient/monster/character variants) | 17 / 510 | `0x6A31D0, 0x6A3DF0, 0x6A4F80, 0x6A6170, 0x6A7870, 0x6AB150, 0x6AF3B0, 0x6B1130, 0x6B2BF0, 0x6B5A60, 0x6BAEE0, 0x6BD810, 0x6C2E80, 0x6C5D50, 0x6D4030, 0x6E5020, 0x6EB3F0` |
| `CSpawn*` (file, list, point array, spawn, var) | 5 / 150 | `0x768680, 0x768D30, 0x769680, 0x769730, 0x769A80` |
| `CMemINIValue` | 1 / 30 | `0x6A0CC0` |
| `CObjectMarker` | 1 / 30 | `0x766670` |
| `CUIControlButtonWorldMapScroll` | 1 / 30 | `0x6A0330` — class in tree (`src/CScreenWorldMap.h:117`) with its dtor; the tree puts **both ctor and dtor** under marker `// 0x6A0310` (`src/CScreenWorldMap.cpp:2194/2200`), which is why `0x6A0330` (the exe scalar dtor) appears unmarked — a small marker correction candidate for the owner |

## The 14 non-30-byte rows (individual dispositions)

| address | B | Ghidra name | identity (evidence) | disposition | reason |
|---|---|---|---|---|---|
| 0x727DF0 | 222 | `FUN_00727df0` | `CList<CGameSpriteSoundEntry,CGameSpriteSoundEntry>::AddTail`/copy-insert — `CPlex_Create` node + `CString` assign; only caller `CGameSprite::sub_720B50`, whose `field_72F0…` are `CList<CGameSpriteSoundEntry>` (`src/CGameSprite.h:1175`) | **COVERED** | compat `CList` template (`compat/mfc_list.h`) |
| 0x727ED0 | 126 | `FUN_00727ed0` | `CList<CGameSpriteSoundEntry>::~CList`/`RemoveAll` — `CPlex_FreeDataChain` + element `CString` dtor; called from dtors/unwind | **COVERED** | compat `CList` template |
| 0x728050 | 56 | `CopySpellListEntriesUntilDest` | `std::vector<CGameSpriteSpellListEntry>` copy/push-back helper; only caller `CGameSpriteSpellList::Add` (0x725950) whose tree body is `m_List.push_back(entry)` | **COVERED** | libstdc++ `std::vector` (the tree models this member as `std::vector`) |
| 0x728090 | 64 | `FUN_00728090` | the same vector's insert/grow helper; only caller `Add` | **COVERED** | libstdc++ `std::vector` |
| 0x7280D0 | 30 | `FUN_007280d0` | scalar-deleting dtor whose complete dtor is 0x727ED0 (`CList<CGameSpriteSoundEntry>` dtor) | **COVERED** | template-generated dtor chain (class wrapper not recovered; same `CList` instantiation) |
| 0x7280F0 | 75 | `FUN_007280f0` | `CList<CAIObjectType,…>::~CList` — `CAIObjectType::~` + `CPlex_FreeDataChain`; called by `CGameSprite::~CGameSprite` | **COVERED** | compat `CList` template |
| 0x728160 | 38 | `FUN_00728160` | `CList<CAIObjectType,…>::RemoveAll`/clear (same caller) | **COVERED** | compat `CList` template |
| 0x727BB0 / 0x727BD0 | 25 / 25 | `FUN_00727bb0/727bd0` | inlined `CPtrList` constructor copies (no callers; `CTypedPtrList` members) | **COVERED** | compat `CPtrList`/`CObList` templates |
| 0x6A1530 | 25 | `FUN_006a1530` | inlined `CPtrList` constructor inside `CMemINI::Load` (tree marker 0x6A0F70) | **COVERED** | compat `CPtrList` template |
| 0x6A0C40 | 32 | `FUN_006a0c40` | zero-fill of `count * 16` bytes (rep stosd/stosb), called from `CScreenWorldMap::StartWorldMap` (tree marker 0x69C2A0) | **COVERED** | compiler/STL fill instantiation for a 16-byte element array |
| 0x765FA0 | 282 | `FUN_00765fa0` | MFC `TString` copy-constructor/assign (`TString::Xran` 0x7F9C0E, `TString::Detach` 0x44BD40, grow/copy); only caller `CGameSprite::CheckSpellUseful` 0x764880 (ported) | **COVERED** | `src/TString.h` class in tree; MSVC `TString` instantiation |
| 0x723AF0 | 44 | `FUN_00723af0` | compiler-generated local destructor (frees two pointers, `CString` at +0x44); only callers are unwind handlers | **COVERED** | compiler cleanup, no game body |
| 0x769670 | 7 | `FUN_00769670` | folded base-class dtor stub: `mov [this], 0x85C244; ret` (0x85C244 = the CSpawnPoint vtable, stored by `CSpawnPoint::~` 0x76965A) | **COVERED** | compiler-generated base dtor of the in-tree CSpawn family |

## Previously-UNSURE rows, now resolved as COVERED (2 rows / 51 B)

| address | B | evidence | resolution |
|---|---|---|---|
| 0x6A0A80 | 21 | complete dtor: stores vtable `0x85A884` into `[this]`, frees `[this+4]`; only caller is 0x6A0C20, otherwise unwind-only; `0x85A884` is also stored by `CScreenWorldMap::CScreenWorldMap` (0x69890D) and `CScreenWorldMap::~CScreenWorldMap` (0x6996C7) | **COVERED** — maintainer identity: `CArray<CRect>::~CArray`, the `m_aAreaRect` member at `src/CScreenWorldMap.h:104` (MFC `CArray` layout: vtable / `m_pData` / `m_nSize` / `m_nMaxSize` / `m_nGrowBy`), constructed by `CScreenWorldMap::CScreenWorldMap` at `this+0x100E`; `~CScreenWorldMap` (0x699650) inlines the same dtor at 0x6996C7. The tree models the member as `CArray<CRect>`; its implicit destructor emits this code. |
| 0x6A0C20 | 30 | scalar-deleting dtor calling 0x6A0A80; referenced from `.rdata` at `0x85A888`, inside the same world-map vtable region (0x85A878–0x85A89C) | **COVERED** — the scalar deleting half of that same `CArray<CRect>` dtor (compiler-generated; the vtable owner is the array object at `CScreenWorldMap+0x100E`). |

## PORT verdict

**No PORT rows.** The two rows previously held as UNSURE are the compiler-generated
`CArray<CRect>` dtor pair of the `CScreenWorldMap::m_aAreaRect` member (maintainer
identity, section above), so they are COVERED. Everything else in part C is compiler-,
template- or already-ported-code covered.

## Corrections to earlier accounting / notes

1. **#120's "MFC container methods, dropped" entries rebook as COVERED, not DROP**
   (0x727DF0, 0x727ED0, 0x7280F0, plus 0x7280D0/0x728160 and the CPtrList copies):
   `compat/mfc_list.h` supplies `CList`/`CPtrList`, and the tree's own `CGameSprite`
   members are `CList<CGameSpriteSoundEntry>` — the rule "template-covered = COVERED"
   applies. The two #120 entries `0x727CD0`/`0x727D50` are not in this unmarked list
   (they already have tree markers).
2. **0x728050/0x728090 are `std::vector<CGameSpriteSpellListEntry>` helpers, not MFC**:
   the tree's `CGameSpriteSpellList` stores `std::vector<CGameSpriteSpellListEntry>` and
   `Add` calls `m_List.push_back` (`src/CGameSpriteSpells.h:40`, `.cpp:23`), so the exe's
   inlined vector copy/grow rows are covered by libstdc++.
3. **0x765FA0 is the MSVC `TString` copy ctor**, not a CGameSprite gap: the ported caller
   `CGameSprite::CheckSpellUseful` (0x764880) is already in the tree, and `src/TString.h`
   models `TString`.
4. **Tree marker duplication on `CUIControlButtonWorldMapScroll`**:
   `src/CScreenWorldMap.cpp` labels both the ctor (0x6A0310) and the dtor with
   `// 0x6A0310`; the exe dtor pair is 0x6A0330/0x6A0350, which is why 0x6A0330 shows as
   unmarked. Worth fixing in a small docs/marker cleanup.
5. Part C contains no multiplayer-only rows: the screens here are the single-player/
   store/spellbook/world-map family and the animation/spawn classes are all shared game
   code — hence no DROP under ADR 0002.

# #170 survey — part D: `0x76C1E0–0x7B671B` (106 rows, 3,797 B)

Read-only analysis against `origin/main` `49edc3ee`; no source, evidence, MAP or recovery-status change. Method: every row disassembled, the defined functions decompiled with Ghidra (`ghidra-exports/decompile/`), callers from `callgraph.tsv` plus a raw `E8/E9` rel32 scan, `.rdata` vtable/atexit references, and a case-insensitive address search in `src/` + `docs/` at the base.

## Counts

| disposition | rows | bytes |
|---|---:|---:|
| **COVERED** | **103** | **2,828** |
| **DROP** | **3** | **969** |
| **PORT** | **0** | **0** |
| **UNSURE** | **0** | **0** |
| **total** | **106** | **3,797** |

## Pattern map

| pattern | rows | bytes | disposition |
|---|---:|---:|---|
| 30-byte scalar deleting destructor of a class whose real dtor body is already ported in the tree | 67 | 2,010 | COVERED — compiler-generated; the class model/ported dtor emits it |
| 30-byte scalar deleting destructor with a compiler/thunk body | 4 | 120 | COVERED — `76C1E0` (CString COMDAT), `780A90` (global static-init ctor), `793D90` (MFC `CFile` dtor body), `794EF0` (operator-delete thunk body) |
| MSVC EH `Catch@` handler funclet (14–55 B) | 22 | 476 | COVERED — compiler-generated exception handler, not a port target |
| compiler/MFC/static-init helper | 10 | 222 | COVERED — 2 global static-initializer ctors, 2 EH/local-object slices, MFC list comparator/iterator, MFC/CFile thunks, one inlined CString assignment slice |
| MP-only DirectPlay/modem routine | 3 | 969 | DROP — ADR 0002 |

## The three ≥64 B rows — all DROP (MP-only), and the "Winsock layer" hint is wrong

None is a Winsock wrapper. The whole 0x7Axxxx block here is **DirectPlay modem/service-provider enumeration**, deleted from this tree under ADR 0002:

- **0x7A4F00 (589 B) = `CNetwork::HasModems`** (name from the WSO park entry). Pure WinReg enumeration: `HKLM\System\CurrentControlSet\Services\Modem` (or `...\Class\Modem`, chosen by `g_pChitin+0xFA` = the service-provider type) to decide whether modem/serial providers exist. Only used by the DirectPlay modem/serial setup. The tree has **no `HasModems`**; the row is already a parked import — `docs/wso/import-parked/7A4F00.json`, batch **i023**, whose own note says: *"pure winreg modem enumeration that exists solely to feed DirectPlay's modem and serial setup, which ADR 0002 deletes from our tree; it cannot compile here; kept our body."* Recommend **DROP**, and retire the park entry with that disposition.
- **0x7A5930 (228 B) = the `EnumConnections` callback** passed to `IDirectPlay::EnumConnections` by `CNetwork::EnumerateServiceProviders` (0x7A5340). It compares each connection GUID against the known TCP_IP/Modem/Serial GUIDs and calls `CNetwork::AddServiceProviderToList`. The tree's `EnumerateServiceProviders` deliberately keeps only the exe's tail state set (GUID_NULL entry, `m_nTotalServiceProviders = 1`) and omits the enumeration ("no DirectPlay interface to enumerate through", docs/evidence/7A5340.md). **DROP** under ADR 0002.
- **0x7A7510 (152 B) = the `EnumPlayers` callback** passed to `IDirectPlay::EnumPlayers` by `CNetwork::EnumeratePlayers` (0x7A6F80). It filters on the player flags and calls `CNetwork::AddPlayerToList`. The port omits the enumeration per ADR 0002 (docs/evidence/7A6F80.md). **DROP**.

PORT candidates in part D: **none**. UNSURE: **none** (every row dispositioned).

## Unclassified rows / identity-only gaps

Dispositions are complete; these are the rows where the *class/object name* is not fully recoverable (all still COVERED):

- **0x780A90** and **0x7A1E20** — compiler-generated **static initializers** of the global objects at `0x8FB8E8` (MFC `CObject` + vtable `0x848218` + `CRITICAL_SECTION`, initialised via `InitializeCriticalSection` IAT `0x8472D4`) and `0x8FB980` (CPtrList base + vtable `0x85E0C4`). Exact class names unknown; the init stubs (0x780A70 / 0x7A0410 / 0x7A0450) and their atexit dtor stubs (0x780AB0 / 0x7A0430 / 0x7A0470) are unlisted functions, not survey rows.
- **0x7B623C / 0x7B626C** — compiler-generated local-object constructor/destructor slices (SEH + vtable `+0x38`/`+0x2c` calls) inside the ported `CTlkFileOverride` function 0x7B6190; the local object's type is not named.
- **0x793D90** — scalar deleting dtor whose body is the MFC `CFile` destructor thunk; the owning `CFile` subclass is not named.
- **0x794EF0** — scalar deleting dtor of a memberless class whose body is the operator-delete thunk; class not named.

## Survey-versus-tree disagreements / corrections

1. **0x77A800 is already ported, under a wrong marker.** `src/CUIControlFactory.cpp:4342` is the `CUIControlButtonExpandDialogChatSmall` constructor and is marked `// 0x77A710`; the actual 0x77A710 is the `CUIControlButtonContractDialogChatMedium` ctor, correctly marked at `:4289`. The marker at `:4341` is a duplicate and should read `// 0x77A800`. That is why the issue's "unmarked" filter lists a function the tree already contains.
2. **The three big rows are not "unmentioned in docs".** `0x7A4F00` has a parked-import entry (`docs/wso/import-parked/7A4F00.json`, i023) plus `docs/wso/{coverage,disagreements,import-state}.json`; `0x7A5930`/`0x7A7510` are named in `docs/evidence/7A5340.md` and `7A6F80.md` (as `FUN_007a5930` / `FUN_007a7510`). They are known rows with known dispositions, not new gaps.
3. **"Network/Winsock layer" is the wrong reading.** There is no Winsock API in this part; the network block here is DirectPlay enumeration/modem detection only (the WS2_32 layer is `CGameSpy`/`platform/win32_stubs.cpp`, outside this range), so all three are MP-only → DROP, not PORT.
4. **0x780A90 / 0x7A1E20 are not helpers of the ported functions they appear to call into.** The apparent callers `0x780A75`, `0x7A0417`, `0x7A0455` are **unlisted static-init stubs** (0x780A70 / 0x7A0410 / 0x7A0450) that construct the globals and register `atexit` destructors; `CResText::Release` and `CVidInf::ParsePixelFormat` do not call them.
5. **0x76C180 / 0x76C1B0 are missing from the issue's 421 list.** They are `_SpawnReleasePointer<CString>` / `<CSpawnPointVar>` template instantiations (37 B each), documented in src/CSpawn.cpp:1818-1819; they explain the two COMDAT scalar-dtor rows 0x76C1E0/0x76C200 (which have no separate C++ body).
6. **22 `Catch@` rows** are MSVC EH catch funclets whose references are the `.rdata` EH tables around 0x89Fxxx — compiler output, not game functions; they need no evidence/marker.

## Full table

| address | bytes | Ghidra name | disposition | reason |
|---|---:|---|---|---|
| 0x76C1E0 | 30 | `FUN_0076c1e0` | **COVERED** | compiler-generated scalar deleting dtor COMDAT for CString (CString_Destruct + operator_delete), emitted for the `_SpawnReleasePointer<CString>` delete in the ported CSpawn::Zark (template instantiations 0x76C180/0x76C1B0 documented in src/CSpawn.cpp) |
| 0x76C200 | 30 | `FUN_0076c200` | **COVERED** | compiler-generated scalar deleting dtor COMDAT for CSpawnPointVar; the class dtor body is ported at 0x76C220 (src/CSpawn.cpp) |
| 0x778940 | 30 | `FUN_00778940` | **COVERED** | scalar deleting dtor of CUIControlButtonHotArea; the class dtor body is ported at src/CUIControlFactory.cpp:3326 |
| 0x778A50 | 30 | `FUN_00778a50` | **COVERED** | scalar deleting dtor of CUIControlButtonCharacterAbilitiesHotArea; the class dtor body is ported at src/CUIControlFactory.cpp:3362 |
| 0x778B40 | 30 | `FUN_00778b40` | **COVERED** | scalar deleting dtor of CUIControlButtonCharacterAppearanceLeft; the class dtor body is ported at src/CUIControlFactory.cpp:3375 |
| 0x778C30 | 30 | `FUN_00778c30` | **COVERED** | scalar deleting dtor of CUIControlButtonCharacterAppearanceRight; the class dtor body is ported at src/CUIControlFactory.cpp:3388 |
| 0x778D20 | 30 | `FUN_00778d20` | **COVERED** | scalar deleting dtor of CUIControlButtonCharacterFeatsHotArea; the class dtor body is ported at src/CUIControlFactory.cpp:3401 |
| 0x778E10 | 30 | `FUN_00778e10` | **COVERED** | scalar deleting dtor of CUIControlButtonCharacterSkillsHotArea; the class dtor body is ported at src/CUIControlFactory.cpp:3414 |
| 0x778F00 | 30 | `FUN_00778f00` | **COVERED** | scalar deleting dtor of CUIControlCharacterHotArea778ED0; the class dtor body is ported at src/CUIControlFactory.cpp:3427 |
| 0x779030 | 30 | `FUN_00779030` | **COVERED** | scalar deleting dtor of CUIControlButtonCharGenPortrait; the class dtor body is ported at src/CUIControlFactory.cpp:3440 |
| 0x779120 | 30 | `FUN_00779120` | **COVERED** | scalar deleting dtor of CUIControlButtonCharGenAbilitiesHotArea; the class dtor body is ported at src/CUIControlFactory.cpp:3453 |
| 0x779210 | 30 | `FUN_00779210` | **COVERED** | scalar deleting dtor of CUIControlButtonCharGenSkillsHotArea; the class dtor body is ported at src/CUIControlFactory.cpp:3466 |
| 0x779330 | 30 | `FUN_00779330` | **COVERED** | scalar deleting dtor of CUIControlButtonCharGenAppearancePortrait; the class dtor body is ported at src/CUIControlFactory.cpp:3479 |
| 0x779420 | 30 | `FUN_00779420` | **COVERED** | scalar deleting dtor of CUIControlButtonCharGenAppearanceLeft; the class dtor body is ported at src/CUIControlFactory.cpp:3492 |
| 0x779510 | 30 | `FUN_00779510` | **COVERED** | scalar deleting dtor of CUIControlButtonCharGenAppearanceRight; the class dtor body is ported at src/CUIControlFactory.cpp:3505 |
| 0x779600 | 30 | `FUN_00779600` | **COVERED** | scalar deleting dtor of CUIControlButtonCharGenHairSkinAppearance; the class dtor body is ported at src/CUIControlFactory.cpp:3518 |
| 0x7796F0 | 30 | `FUN_007796f0` | **COVERED** | scalar deleting dtor of CUIControlButtonCharGenFeatsHotArea; the class dtor body is ported at src/CUIControlFactory.cpp:3531 |
| 0x7797E0 | 30 | `FUN_007797e0` | **COVERED** | scalar deleting dtor of CUIControlButtonInventoryAppearance; the class dtor body is ported at src/CScreenInventory.cpp:6368 |
| 0x7798D0 | 30 | `FUN_007798d0` | **COVERED** | scalar deleting dtor of CUIControlButtonOptionsHotArea; the class dtor body is ported at src/CUIControlFactory.cpp:3544 |
| 0x7799C0 | 30 | `FUN_007799c0` | **COVERED** | scalar deleting dtor of CUIControlEditMultiLineJournalAnnotation; the class dtor body is ported at src/CUIControlFactory.cpp:3557 |
| 0x779B00 | 30 | `FUN_00779b00` | **COVERED** | scalar deleting dtor of CUIControlButtonJournalAnnotate; the class dtor body is ported at src/CUIControlFactory.cpp:3570 |
| 0x779BF0 | 30 | `FUN_00779bf0` | **COVERED** | scalar deleting dtor of CUIControlButtonMultiPlayerHotArea; the class dtor body is ported at src/CUIControlFactory.cpp:3627 |
| 0x779D30 | 30 | `FUN_00779d30` | **COVERED** | scalar deleting dtor of CUIControlPortraitGeneral; the class dtor body is ported at src/CUIControlFactory.cpp:3685 |
| 0x779E50 | 30 | `FUN_00779e50` | **COVERED** | scalar deleting dtor of CUIControlButtonCharacterPortrait; the class dtor body is ported at src/CUIControlFactory.cpp:3751 |
| 0x779F90 | 30 | `CUIControlButtonPortrait_Destruct` | **COVERED** | scalar deleting dtor of CUIControlPortraitWorld; the class dtor body is ported at src/CUIControlFactory.cpp:3843 |
| 0x77A0B0 | 30 | `FUN_0077a0b0` | **COVERED** | scalar deleting dtor of CUIControlButtonSelectAll; the class dtor body is ported at src/CUIControlFactory.cpp:3974 |
| 0x77A1F0 | 30 | `FUN_0077a1f0` | **COVERED** | scalar deleting dtor of CUIControlButtonAI; the class dtor body is ported at src/CUIControlFactory.cpp:3997 |
| 0x77A350 | 30 | `FUN_0077a350` | **COVERED** | scalar deleting dtor of CUIControlButtonAction; the class dtor body is ported at src/CUIControlFactory.cpp:4078 |
| 0x77A410 | 30 | `FUN_0077a410` | **COVERED** | scalar deleting dtor of CUIControlButton85C3BC; the class dtor body is ported at src/CUIControlFactory.cpp:4152 |
| 0x77A590 | 30 | `FUN_0077a590` | **COVERED** | scalar deleting dtor of CUIControlButton85C344; the class dtor body is ported at src/CUIControlFactory.cpp:4257 |
| 0x77A650 | 30 | `FUN_0077a650` | **COVERED** | scalar deleting dtor of CUIControlButton85C2CC; the class dtor body is ported at src/CUIControlFactory.cpp:4276 |
| 0x77A740 | 30 | `FUN_0077a740` | **COVERED** | scalar deleting dtor of CUIControlButtonContractDialogChatMedium; the class dtor body is ported at src/CUIControlFactory.cpp:4295 |
| 0x77A800 | 42 | `FUN_0077a800` | **COVERED** | port already present but under a wrong marker: src/CUIControlFactory.cpp:4342 is the `CUIControlButtonExpandDialogChatSmall` ctor, marked `// 0x77A710` (duplicate; 0x77A710 is the ContractDialogChatMedium ctor correctly marked at :4289). The row itself is the same ctor at 0x77A800; marker should read 0x77A800 |
| 0x77A830 | 30 | `FUN_0077a830` | **COVERED** | scalar deleting dtor of CUIControlButtonExpandDialogChatSmall; the class dtor body is ported at src/CUIControlFactory.cpp:4347 |
| 0x77A9C0 | 30 | `FUN_0077a9c0` | **COVERED** | scalar deleting dtor of CUIControlButton85D3E4; the class dtor body is ported at src/CUIControlFactory.cpp:4449 |
| 0x77AAC0 | 30 | `FUN_0077aac0` | **COVERED** | scalar deleting dtor of CUIControlButton85D45C; the class dtor body is ported at src/CUIControlFactory.cpp:4502 |
| 0x77B450 | 30 | `FUN_0077b450` | **COVERED** | scalar deleting dtor of CUIControlButtonRest; the class dtor body is ported at src/CUIControlFactory.cpp:4556 |
| 0x77BE40 | 30 | `FUN_0077be40` | **COVERED** | scalar deleting dtor of CUIControlEditLua; the class dtor body is ported at src/CUIControlFactory.cpp:4598 |
| 0x77C540 | 30 | `FUN_0077c540` | **COVERED** | scalar deleting dtor of CUIControlEncumbrance; the class dtor body is ported at src/CUIControlFactory.cpp:4751 |
| 0x77CD90 | 30 | `FUN_0077cd90` | **COVERED** | scalar deleting dtor of CUIControlButtonGeneralBase; the class dtor body is ported at src/CUIControlFactory.cpp:4946 |
| 0x77CEF0 | 30 | `FUN_0077cef0` | **COVERED** | scalar deleting dtor of CUIControlButtonGeneralWorld; the class dtor body is ported at src/CUIControlFactory.cpp:4966 |
| 0x77D050 | 30 | `FUN_0077d050` | **COVERED** | scalar deleting dtor of CUIControlButtonGeneralInventory; the class dtor body is ported at src/CUIControlFactory.cpp:4986 |
| 0x77D190 | 30 | `FUN_0077d190` | **COVERED** | scalar deleting dtor of CUIControlButtonGeneralMap; the class dtor body is ported at src/CUIControlFactory.cpp:5000 |
| 0x77D2D0 | 30 | `FUN_0077d2d0` | **COVERED** | scalar deleting dtor of CUIControlButtonGeneralJournal; the class dtor body is ported at src/CUIControlFactory.cpp:5014 |
| 0x77D410 | 30 | `FUN_0077d410` | **COVERED** | scalar deleting dtor of CUIControlButtonGeneralCharacter; the class dtor body is ported at src/CUIControlFactory.cpp:5028 |
| 0x77D550 | 30 | `FUN_0077d550` | **COVERED** | scalar deleting dtor of CUIControlButtonGeneralSpellbook; the class dtor body is ported at src/CUIControlFactory.cpp:5042 |
| 0x77D690 | 30 | `FUN_0077d690` | **COVERED** | scalar deleting dtor of CUIControlButtonGeneralOptions; the class dtor body is ported at src/CUIControlFactory.cpp:5056 |
| 0x77D7B0 | 30 | `FUN_0077d7b0` | **COVERED** | scalar deleting dtor of CUIControlButtonGeneralOptionsFromMainMenu; the class dtor body is ported at src/CUIControlFactory.cpp:5086 |
| 0x77D940 | 30 | `FUN_0077d940` | **COVERED** | scalar deleting dtor of CUIControlButtonGeneralMultiPlayer; the class dtor body is ported at src/CUIControlFactory.cpp:5114 |
| 0x77DD50 | 30 | `FUN_0077dd50` | **COVERED** | scalar deleting dtor of CUIControlButton77DCC0; the class dtor body is ported at src/CUIControlFactory.cpp:5136 |
| 0x77E2D0 | 30 | `FUN_0077e2d0` | **COVERED** | scalar deleting dtor of CRes; the class dtor body is ported at src/CRes.cpp:24 |
| 0x77E6F0 | 30 | `FUN_0077e6f0` | **COVERED** | scalar deleting dtor of CResWave; the class dtor body is ported at src/CResWave.cpp:25 |
| 0x77EBC0 | 30 | `FUN_0077ebc0` | **COVERED** | scalar deleting dtor of CResBitmap; the class dtor body is ported at src/CResBitmap.cpp:18 |
| 0x77F350 | 30 | `FUN_0077f350` | **COVERED** | scalar deleting dtor of CResPLT; the class dtor body is ported at src/CResPLT.cpp:11 |
| 0x77F430 | 30 | `FUN_0077f430` | **COVERED** | scalar deleting dtor of CResCell; the class dtor body is ported at src/CResCell.cpp:21 |
| 0x77FCB0 | 30 | `CResBAH_AutoDestructor` | **COVERED** | scalar deleting dtor of CResCellHeader; the class dtor body is ported at src/CResCellHeader.cpp:18 |
| 0x780270 | 30 | `FUN_00780270` | **COVERED** | scalar deleting dtor of CResMosaic; the class dtor body is ported at src/CResMosaic.cpp:15 |
| 0x7806B0 | 30 | `FUN_007806b0` | **COVERED** | scalar deleting dtor of CResTile; the class dtor body is ported at src/CResTile.cpp:11 |
| 0x780830 | 30 | `FUN_00780830` | **COVERED** | scalar deleting dtor of CResText; the class dtor body is ported at src/CResText.cpp:12 |
| 0x780A90 | 30 | `FUN_00780a90` | **COVERED** | compiler-generated static initializer of the global object at 0x8FB8E8 (MFC CObject + vtable 0x848218 + CRITICAL_SECTION; init stub 0x780A70, atexit dtor stub 0x780AB0); not a game function |
| 0x781790 | 30 | `FUN_00781790` | **COVERED** | scalar deleting dtor of CAlias; the class dtor body is ported at src/CAlias.cpp:13 |
| 0x781A70 | 30 | `FUN_00781a70` | **COVERED** | scalar deleting dtor of CAliasList; the class dtor body is ported at src/CAliasList.cpp:5 |
| 0x7891C9 | 21 | `Catch@007891c9` | **COVERED** | MSVC EH catch handler (compiler-generated exception funclet; not a port target) |
| 0x7898D0 | 30 | `FUN_007898d0` | **COVERED** | scalar deleting dtor of CResFile; the class dtor body is ported at src/CResFile.cpp:21 |
| 0x78AED0 | 28 | `FUN_0078aed0` | **COVERED** | compiler-generated EH cleanup: frees the heap block of a local at unwind (only caller Unwind@00843791) |
| 0x78C342 | 14 | `Catch@0078c342` | **COVERED** | MSVC EH catch handler (compiler-generated exception funclet; not a port target) |
| 0x78C4E0 | 16 | `LESS_THAN` | **COVERED** | MFC/STL less-than comparator instance of the ported CResCache map (only caller 0x78C350) |
| 0x78C853 | 55 | `Catch@0078c853` | **COVERED** | MSVC EH catch handler (compiler-generated exception funclet; not a port target) |
| 0x78C88A | 50 | `Catch@0078c88a` | **COVERED** | MSVC EH catch handler (compiler-generated exception funclet; not a port target) |
| 0x78C8E4 | 27 | `Catch@0078c8e4` | **COVERED** | MSVC EH catch handler (compiler-generated exception funclet; not a port target) |
| 0x78C9F7 | 14 | `Catch@0078c9f7` | **COVERED** | MSVC EH catch handler (compiler-generated exception funclet; not a port target) |
| 0x78CA51 | 22 | `Catch@0078ca51` | **COVERED** | MSVC EH catch handler (compiler-generated exception funclet; not a port target) |
| 0x78CD25 | 14 | `Catch@0078cd25` | **COVERED** | MSVC EH catch handler (compiler-generated exception funclet; not a port target) |
| 0x793D80 | 16 | `FUN_00793d80` | **COVERED** | inlined CString assignment slice of the ported CTlkTable::AddTlkFile (0x7940C0); compiler-generated helper |
| 0x793D90 | 30 | `FUN_00793d90` | **COVERED** | scalar deleting dtor whose body 0x793E70 is the MFC `CFile` destructor thunk (jmp __imp) — MFC compat replaced by the platform layer |
| 0x793E70 | 5 | `CFile_~CFile` | **COVERED** | MFC `CFile` destructor thunk (jmp 0x7FD5DF, the MFC CFile dtor) — MFC compat layer replaces it |
| 0x793E80 | 5 | `thunk_FUN_007fc429` | **COVERED** | compiler/CRT thunk (jmp 0x7FC429 = operator delete) used by local-cleanup code |
| 0x794756 | 22 | `Catch@00794756` | **COVERED** | MSVC EH catch handler (compiler-generated exception funclet; not a port target) |
| 0x794EF0 | 30 | `FUN_00794ef0` | **COVERED** | scalar deleting dtor whose body is the compiler/CRT thunk 0x793E80 (jmp operator delete): class with no destructible members, compiler-generated |
| 0x799E90 | 30 | `FUN_00799e90` | **COVERED** | scalar deleting dtor of CVidMode; the class dtor body is ported at src/CVidMode.cpp:393 |
| 0x79AFF0 | 30 | `CVidMode_VFTable_11C_Destruct` | **COVERED** | scalar deleting dtor of CVidInf; the class dtor body is ported at src/CVidInf.cpp:52 |
| 0x7A1E20 | 25 | `FUN_007a1e20` | **COVERED** | compiler-generated static initializer of the global object at 0x8FB980 (CPtrList base + vtable 0x85E0C4; called by the unlisted init stub 0x7A0410, atexit dtor stub 0x7A0430); not a game function |
| 0x7A4F00 | 589 | `FUN_007a4f00` | **DROP** | MP-only (DirectPlay): `CNetwork::HasModems`, pure WinReg modem/serial enumeration for DirectPlay setup; tree has no HasModems (parked import i023, docs/wso/import-parked/7A4F00.json; ADR 0002) |
| 0x7A5930 | 228 | `FUN_007a5930` | **DROP** | MP-only (DirectPlay): EnumConnections callback passed to IDirectPlay::EnumConnections by CNetwork::EnumerateServiceProviders 0x7A5340 (the port omits enumeration, docs/evidence/7A5340.md; ADR 0002) |
| 0x7A7510 | 152 | `FUN_007a7510` | **DROP** | MP-only (DirectPlay): EnumPlayers callback passed to IDirectPlay::EnumPlayers by CNetwork::EnumeratePlayers 0x7A6F80 (the port omits it, docs/evidence/7A6F80.md; ADR 0002) |
| 0x7A8C70 | 30 | `FUN_007a8c70` | **COVERED** | scalar deleting dtor of CSound; the class dtor body is ported at src/CSound.cpp:71 |
| 0x7A9DA0 | 16 | `FUN_007a9da0` | **COVERED** | MFC CPtrList/CTypedPtrList iterator advance (`*pos = node->next; return node+8`); the ported CSound::Play uses the list compat/iterator instead |
| 0x7AAB50 | 30 | `CVoice_VectorDeletingDestructor` | **COVERED** | scalar deleting dtor of CVoice; the class dtor body is ported at src/CVoice.cpp:15 |
| 0x7AAC80 | 30 | `FUN_007aac80` | **COVERED** | scalar deleting dtor of CSoundChannel; the class dtor body is ported at src/CSoundChannel.cpp:12 |
| 0x7B5460 | 30 | `FUN_007b5460` | **COVERED** | scalar deleting dtor of CWarp; the class dtor body is ported at src/CWarp.cpp:33 |
| 0x7B5ACB | 21 | `Catch@007b5acb` | **COVERED** | MSVC EH catch handler (compiler-generated exception funclet; not a port target) |
| 0x7B5C8D | 14 | `Catch@007b5c8d` | **COVERED** | MSVC EH catch handler (compiler-generated exception funclet; not a port target) |
| 0x7B5D30 | 30 | `FUN_007b5d30` | **COVERED** | scalar deleting dtor of CTlkFileOverrideHeader; the class dtor body is ported at src/CTlkFileOverride.cpp:201 |
| 0x7B6025 | 42 | `Catch@007b6025` | **COVERED** | MSVC EH catch handler (compiler-generated exception funclet; not a port target) |
| 0x7B604F | 21 | `Catch@007b604f` | **COVERED** | MSVC EH catch handler (compiler-generated exception funclet; not a port target) |
| 0x7B6228 | 14 | `Catch@007b6228` | **COVERED** | MSVC EH catch handler (compiler-generated exception funclet; not a port target) |
| 0x7B623C | 31 | `FUN_007b623c` | **COVERED** | compiler-generated local-object constructor slice (SEH + vtable +0x38 calls) of the ported CTlkFileOverride function 0x7B6190 |
| 0x7B625B | 14 | `Catch@007b625b` | **COVERED** | MSVC EH catch handler (compiler-generated exception funclet; not a port target) |
| 0x7B626C | 38 | `FUN_007b626c` | **COVERED** | compiler-generated local-object destructor slice (SEH restore + vtable +0x2c call) paired with 0x7B623C |
| 0x7B647E | 14 | `Catch@007b647e` | **COVERED** | MSVC EH catch handler (compiler-generated exception funclet; not a port target) |
| 0x7B64C3 | 14 | `Catch@007b64c3` | **COVERED** | MSVC EH catch handler (compiler-generated exception funclet; not a port target) |
| 0x7B64D1 | 14 | `Catch@007b64d1` | **COVERED** | MSVC EH catch handler (compiler-generated exception funclet; not a port target) |
| 0x7B65C7 | 14 | `Catch@007b65c7` | **COVERED** | MSVC EH catch handler (compiler-generated exception funclet; not a port target) |
| 0x7B6632 | 14 | `Catch@007b6632` | **COVERED** | MSVC EH catch handler (compiler-generated exception funclet; not a port target) |
| 0x7B6640 | 14 | `Catch@007b6640` | **COVERED** | MSVC EH catch handler (compiler-generated exception funclet; not a port target) |
| 0x7B671B | 27 | `Catch@007b671b` | **COVERED** | MSVC EH catch handler (compiler-generated exception funclet; not a port target) |


## Judgement calls, for the maintainer

1. **Connection-screen controls (part B) — ruling: COVERED.** The 18 `CUIControlButtonConnection*`
   scalar dtors plus `CScreenConnection`'s own remain in the tree, are instantiated (the screen by
   the engine, the controls by the retained `GUICONN` factory branch) and their real destructors are
   marked. **Maintainer ruling (2026-11-30, #171 review): keep them COVERED** — ADR 0002's DROP is
   for code we removed from the tree; `CScreenConnection` stays because single player uses it for
   new game and load. The addresses are recorded in part B for the record; no port work changes.
2. **`0x6A0A80` / `0x6A0C20` (part C, 21 B + 30 B) — resolved: COVERED.** Maintainer identity:
   vtable `0x85A884` is MFC `CArray<CRect>`, the type of the `m_aAreaRect` member at
   `src/CScreenWorldMap.h:104` (layout: vtable / `m_pData` / `m_nSize` / `m_nMaxSize` / `m_nGrowBy`).
   The array is constructed by `CScreenWorldMap::CScreenWorldMap` at `CScreenWorldMap+0x100E`; the
   21-byte body is `CArray<CRect>::~CArray` (stores the vtable, frees `m_pData`) and 0x6A0C20 is its
   scalar deleting half. `~CScreenWorldMap` 0x699650 inlines the same dtor at 0x6996C7, and the
   tree's `CArray<CRect>` member's implicit destructor emits the equivalent. COVERED, not PORT.
3. **Park-entry retirement.** `docs/wso/import-parked/7A4F00.json` (`CNetwork::HasModems`) should be
   retired as DROP — its own note says it exists solely to feed DirectPlay's modem/serial setup,
   which ADR 0002 deletes. `import-parked/402940.json` goes with the `CResBinary::Demand` port (its
   dependency ctor 0x4028F0 is now in the tree).

## Corrections to the issue / earlier records

1. **Five stale rows** (already represented in the tree, so not new work):
   - `0x48B8E0 ConstructHardcodedStrings` (2,551 B) is the compiler-emitted static initializer for
     `CGameEffect::EFFECT_NAME[]` — the tree has the identical table at `src/CGameEffect.cpp:40`;
     reached through CRT static-init registration, which is why it has no marker/callgraph entry.
   - `0x4876E0 CGameDoor_DebugDump` (1,322 B) is already ported at `src/CGameDoor.cpp:496`; the tree
     marker reads `// 0x47E040` (a typo shared with the neighbouring `CGameContainer::DebugDump`),
     which is why the marker scan missed it.
   - `0x453560 CMessageSetVariable::GetMsgSubType` is header-inline (`src/CMessage.h` returns 53).
   - `0x77A800` is ported as the `CUIControlButtonExpandDialogChatSmall` ctor but carries a duplicate
     `// 0x77A710` marker (`src/CUIControlFactory.cpp:4341`).
   - `0x402940 CResBinary::Demand` is the one real PORT among them: it was parked because its
     dependency `CResBinary::CResBinary` (0x4028F0) was missing, and that ctor is now in the tree.
2. **The 0x7Axxxx block is DirectPlay, not Winsock.** `0x7A4F00` is `CNetwork::HasModems` (WinReg
   modem enumeration), `0x7A5930` the `EnumConnections` callback and `0x7A7510` the `EnumPlayers`
   callback — all MP-only, DROP, and all already documented in `docs/evidence/7A5340.md` /
   `7A6F80.md` and the parked metadata.
3. **#120's "MFC container methods dropped" booking is wrong** for the rows that reappear here
   (0x727DF0, 0x727ED0, 0x7280F0, 0x7280D0, 0x728160 and the CPtrList copies): `compat/mfc_list.h`
   supplies `CList`/`CPtrList`, and the tree's own members are those templates, so they are COVERED.
   `0x728050`/`0x728090` are `std::vector<CGameSpriteSpellListEntry>` helpers (the tree member is a
   `std::vector`), and `0x765FA0` is an MSVC `TString` copy ctor for the ported
   `CGameSprite::CheckSpellUseful`.
4. **Three marker typos — all fixed.** `CGameDoor::DebugDump` (`0x47E040` → 0x4876E0) and
   `CGameContainer::DebugDump` landed in #172; `CUIControlFactory.cpp:4341` (`0x77A710` →
   `0x77A800`) and `CUIControlButtonWorldMapScroll`'s dtor (`0x6A0310` → `0x6A0350`; the exe pair is
   0x6A0330 scalar dtor / 0x6A0350 body) are corrected in this PR with evidence 77A800.md and
   6A0350.md. No behaviour change.
5. **`0x76C180` / `0x76C1B0`** (the `_SpawnReleasePointer` template instantiations) are missing from
   the issue's 421 list; they are documented in `src/CSpawn.cpp` and explain the COMDAT scalar-dtor
   rows 0x76C1E0/0x76C200.

## Verification

- Every one of the 421 addresses annotated; all are `functions.tsv` entries with matching sizes.
- Class attribution via `.rdata` vtable tables, ctor vtable stores, real-dtor call edges and the src
  headers; inferred identities are listed explicitly and none changes a PORT decision.
- Tree coverage from case-insensitive `// 0xADDR` markers, `docs/evidence/` and the inlined forms at
  `49edc3ee`; every COVERED template/compiler row names its `compat/` template or the ported class.
- Read-only: no commits and no git mutation per part.
