# Survey: Task 101a — emu re-survey of the 157 never-emu-surveyed rows (list a)

Input: `~/.local/share/iwd2r/driver-scripts/task-101-rows-a.tsv` (157 rows; rows already
cased, Bart's classes, the multiplayer screen, library code and Bart-claimed rows
filtered out). Rubric and precedents: docs/survey-203-emu-4.md; fixture groups
G1..G9 + NOW-LAYOUT: docs/survey-emu-needstate.md §1-2; harness surface:
tools/emu/machine.py (480 cases in tools/emu/cases). SURVEY ONLY — no src/cases/
evidence edits.

Verdicts: **EMU** (drivable now; closest case to clone named), **TRIVIAL** (EMU,
constant/≤~12-byte body), **NEEDS-FIXTURE(x)** (one missing harness capability),
**SKIP-MP** (ADR 0002), **SKIP-OS** (DirectDraw/DirectSound/Win32/file/timing),
**SKIP-COVERED** (named test/replay already pins it), **BART** (reads
CInfGame/CGameSprite/CRuleTables state as its main input — Bart's Windows-oracle lane).

Status: in progress (rows 1-70 of 157).

| address | name | verdict | closest case / missing fixture | reason |
|---|---|---|---|---|
| 0x410b40 | CAIScriptFile::ParseTrigger | SKIP-COVERED | tests/test_dialog.cpp [dialog][data] | exemption says it parses dialog scripts through the resource manager's IDS lists; the dialog test pins the parse (same block as 0x4102B0 ParseOneLine) |
| 0x41df20 | CAIScriptFile::ReadToChar | EMU | c42aba0 (CString-arg fixtures) | body is a pure CString scan: (this unused, const CString& src 3-arg ret 0xc, char stop), walks src's buffer inline and appends via CString_operator_plus_equ 0x7FCFE6; only callees are CString_* — CString fixtures landed |
| 0x41dfe0 | CAIScriptFile::ReadAfterChar | EMU | c42aba0 (CString-arg fixtures) | cites row 0x41df20 (representative): same signature/body shape, callees CString_Find 0x7FD095 / CString_Right 0x7FA9F6 / operator= 0x7FCD57 only |
| 0x423800 | CBaldurChitin::Init | SKIP-OS | — | exemption: run-once engine bootstrap, not reachable from a headless fixture (window/DDraw/resource-manager bring-up) |
| 0x4242b0 | CBaldurChitin::MainAIThread | SKIP-OS | — | exemption: the AI thread's main loop; no fixture can run it (never-terminating thread loop) |
| 0x4258d0 | CBaldurChitin::OnMultiplayerSessionOpen | SKIP-MP | ADR 0002 | exemption: needs g_pBaldurChitin with a live session; session-open is the multiplayer path MP-removed under ADR 0002 |
| 0x44dc10 | CGameAIBase::ExecuteAction (290 and 291 arms) | SKIP-COVERED | 44DC10 kind: replay + tests/test_ai.cpp [ai][data] | row is kind: replay — the dispatcher's handlers are pinned by replay compare and the ai test; an emu case would re-pin a covered arm |
| 0x44dc10 | CGameAIBase::ExecuteAction (action 294 arm) | SKIP-COVERED | 44DC10 kind: replay + tests/test_ai.cpp [ai][data] | cites row above (same dispatcher row) |
| 0x4525cc | CGameAIBase::WaitAnimation | SKIP-COVERED | 44DC10 kind: replay (case 323 body) | not a function start: falls inside ExecuteAction — case 318 clear-flag branch + case 323 (action 0x143) body per 4525CC.md i072; covered by the dispatcher's replay row |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 83s arms) | BART | representative for rows 11-30 | exemption: needs the game, its areas and the party; arms read CInfGame state (var map/party/stats/area) as main input = G6 composite = Bart lane |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 83t arms) | BART | cites row 10 (representative) | same dispatcher, arms read CInfGame state |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 83u arms) | BART | cites row 10 | same |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 83v arms) | BART | cites row 10 | same |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 83w arms) | BART | cites row 10 | same |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 83x arms) | BART | cites row 10 | same |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 83y arms) | BART | cites row 10 | same |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 83z arms) | BART | cites row 10 | same |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 84a arms) | BART | cites row 10 | same |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 84b arms) | BART | cites row 10 | same |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 84c arms) | BART | cites row 10 | same |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 84d arms) | BART | cites row 10 | same |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 84e arms) | BART | cites row 10 | same |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 84f arms) | BART | cites row 10 | same |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 84g arms) | BART | cites row 10 | same |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 84h arms) | BART | cites row 10 | same |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 84i arms) | BART | cites row 10 | same; 84i detect/detect-cone additionally deref the caller's area first (GetVisualRange) |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 84j arms) | BART | cites row 10 | same; 84j TriggerSetGlobal/InParty read the CInfGame var map + party |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 84k arm) | BART | cites row 10 | same; 84k GlobalBitGlobal reads the CInfGame global-variable map |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 84l arms) | BART | cites row 10 | same (84l EvaluateStatusTrigger 0x4067/0x40E6 arms) |
| 0x453840 | CGameAIBase_EvaluateStatusTrigger | BART | cites row 10 (representative) | the function as a whole: exemption "needs the game, its areas and the party"; only the Global/GT/LT arms are test_ai-pinned, everything else reads CInfGame state |
| 0x4641f0 | CMessageRemoveItem::GetMsgSubType | SKIP-COVERED | tests/test_sprite_actions.cpp (queued action 223) + c464170 if ever cased | one-line subtype getter; the sprite-actions test pins the message through the queue, an emu case would re-pin a constant |
| 0x466470 | CMessageDoorOpen::GetMsgSubType | SKIP-COVERED | tests/test_ai.cpp (knock/door-open test) | same shape: subtype getter exercised via the door-open message test |
| 0x471630 | CGameArea_Marshal | NEEDS-FIXTURE(G3: planted CGameArea with populated object/sprite/item lists) | G3 | exemption: needs a loaded area and its objects (save-game record walk, run by SaveGame in world_entry); no live-area fixture is landed yet |
| 0x4d0980 | CGameSpy::sub_4D0980 | SKIP-MP | ADR 0002 | GameSpy master-server talk; winsock is inert and the master server is gone — unreachable in any run; tests/test_gamespy.cpp drives the fake-socket paths |
| 0x4d0b20 | CGameSpy::sub_4D0B20 | SKIP-MP | cites row 0x4d0980 | same |
| 0x4d0b80 | CGameSpy::sub_4D0B80 | SKIP-MP | cites row 0x4d0980 | same |
| 0x4d0c70 | CGameSpy::sub_4D0C70 | SKIP-MP | cites row 0x4d0980 | same |
| 0x4d0da0 | CGameSpy::sub_4D0DA0 | SKIP-MP | cites row 0x4d0980 | same |
| 0x4d0f40 | CGameSpy::sub_4D0F40 | SKIP-MP | cites row 0x4d0980 | same |
| 0x4d1220 | CGameSpy::sub_4D1220 | SKIP-MP | cites row 0x4d0980 | same |
| 0x4d15d0 | CGameSpy::sub_4D15D0 | SKIP-MP | cites row 0x4d0980 | same |
| 0x4d1ec0 | CGameSpy::sub_4D1EC0 | SKIP-MP | cites row 0x4d0980 | same |
| 0x4d2060 | CGameSpy::sub_4D2060 | SKIP-MP | cites row 0x4d0980 | same |
| 0x4d2210 | CGameSpy::sub_4D2210 | SKIP-MP | cites row 0x4d0980 | same |
| 0x4ec1c0 | CtrlAltDelete_DisplayText | SKIP-OS | — | exemption: output channel is the console text UI (DisplayTextRef into the engine's display stack); nothing observable off-screen |
| 0x4ec250 | CtrlAltDelete_MoveToArea | BART | G2+G3 composite | party area jump: reads/writes the live game, its area and the party — Bart lane |
| 0x4ec350 | CtrlAltDelete_EnableCheatKeys | SKIP-COVERED | in-tree unit test pins the single m_bCheatKeysEnabled store (per 4EC350.md) | one-flag store, already pinned by the port's own unit test |
| 0x4ec370 | CtrlAltDelete_SetCurrentXP | BART | cites row 0x4ec250 | writes live party XP; needs the game + party |
| 0x4ec390 | CtrlAltDelete_CreateCreature | BART | G2+G4 (object array + CRE res) | spawn into the live area via CGameObjectArray + CRE resource — needs game state |
| 0x4ec870 | CtrlAltDelete_CreateItem | BART | cites row 0x4ec390 | item handout into live party inventory |
| 0x4eca80 | CtrlAltDelete_SetAreaExplored | BART | G3 | needs the loaded area's visibility map |
| 0x4ecab0 | CtrlAltDelete_AddGold | BART | cites row 0x4ec250 | live party gold write |
| 0x4ecad0 | CtrlAltDelete_SetGlobal | BART | G6 piece (CInfGame var map) | game+area variable set — reads CInfGame state as main input |
| 0x4ecc70 | CtrlAltDelete_AddSpell | BART | cites row 0x4ec250 | live party + spell tables (85g port; class-add arm test-pinned 7f078b6c6) |
| 0x4ed230 | CtrlAltDelete_AddGold500 | BART | cites row 0x4ecab0 | constant-500 wrapper over AddGold |
| 0x4ed250 | CtrlAltDelete_AddItemPack | BART | cites row 0x4ec870 | item-pack handout, live party inventory |
| 0x4ed2c0 | CtrlAltDelete_Hans | BART | cites row 0x4ec250 | party jump; GetWorldCoordinates 0x5CDFC0 reads the live viewport |
| 0x4ed500 | CtrlAltDelete_AddItem | BART | cites row 0x4ec870 | helper called from AddItemPack; live party inventory |
| 0x4ed730 | CtrlAltDelete_CheckVar | BART | cites row 0x4ecad0 | reads the game/area/local variable maps |
| 0x4eda50 | CLUAConsole::~CLUAConsole | EMU | c4670c0 (dtor + CString release family) | member teardown over planted this: CDWordArray + CStringArray (per-element CString dtor loop 0x7FB9FF, array dtor vtable 0x85FD00 → mini-vtables) + plain CString at +0x4; stack local, no delete path |
| 0x4edab0 | CtrlAltDelete_SetChapter | BART | cites row 0x4ec250 | chapter write + world-screen refresh on the live game |
| 0x4edca0 | CtrlAltDelete_AddSpellClass | BART | cites row 0x4ecc70 | class-add arm is test-pinned (85g, test 7f078b6c6); resref arms need the CDimm KEY table — game state either way |
| 0x4edf60 | CtrlAltDelete_JeffKAttacks | BART | cites row 0x4ec390 | one-liner funnel into CreateCreature; spawn needs the loaded area |
| 0x4edf80 | CtrlAltDelete_JeffKDefends | BART | cites row 0x4ec390 | same |
| 0x4f2ab1 | CMessageHandler::AsynchronousUpdate subtype 95 factory arm | SKIP-MP | ADR 0002 | receive-dispatcher arm; SP never receives network messages and the dispatcher is not ported; the message's construct/Unmarshal side is covered by tests/test_message_link_95.cpp |
| 0x4f6890 | CMessage83::GetMsgSubType | SKIP-COVERED | round-trip tests pin MSG_SUBTYPE_CMESSAGE_83 | three-instruction accessor, constant already verified by the 83 round-trip + vtable audit |
| 0x4f69a0 | CMessage84::GetMsgSubType | SKIP-COVERED | round-trip tests pin MSG_SUBTYPE_CMESSAGE_84 | cites row 0x4f6890 (same shape) |
| 0x4f6bb0 | CMessage95::GetMsgSubType | SKIP-COVERED | tests/test_message_link_95.cpp | subtype byte verified there |
| 0x4f6cb0 | CMessageChapterDone::GetMsgSubType | SKIP-COVERED | tests/test_message_chapter_done.cpp | covered alongside the chapter-done message's own test |
| 0x4f6ee0 | CMessageStoreMarkup::GetMsgSubType | SKIP-COVERED | store/session round-trip tests pin subtype 108 | same accessor shape; pinned by the session/store tests |
