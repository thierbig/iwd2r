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

Status: COMPLETE (all 157 rows surveyed).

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
| 0x4fcf00 | CMessageDoorOpen::MarshalMessage | EMU | c504c40 (planted-this marshal record builder) | fixed-field stores over this + out-buffer, same family/shape as the SaveGame::MarshalMessage case (no stubs needed) |
| 0x4fd930 | CMessageContinueDialog::MarshalMessage | EMU | cites row 0x4fcf00 (c504c40) | same codec family, fixed fields |
| 0x4fdd30 | CMessageContinueDialog::UnmarshalMessage | EMU | c511f40 (planted pData wire buffer) | parses wire fields into a fresh message — the ProjectileTrailingVFX unmarshal case's exact pattern |
| 0x5009b0 | CMessageSpellHitEffectSecondaryProjectile::GetMsgSubType | SKIP-COVERED | tests/test_ai.cpp + tests/test_projectile.cpp (subtype 115) | per its own exemption: both tests check the returned value |
| 0x5009c0 | CMessageSpellHitEffectSecondaryProjectile::MarshalMessage | NEEDS-FIXTURE(G2: live CGameObjectArray + remote object array) | G2 | exemption: the body needs the object array and the remote object array (id translation) — not a pure record builder |
| 0x5017e0 | CMessageInsertResponse::MarshalMessage | EMU | cites row 0x4fcf00 (c504c40) | fixed-field record builder |
| 0x501fe0 | CMessageInsertResponse::UnmarshalMessage | EMU | cites row 0x4fdd30 (c511f40) | planted buffer parse |
| 0x502b40 | CMessageLoadDialog::MarshalMessage | EMU | cites row 0x4fcf00 (c504c40) | fixed fields (+CString via the landed CString fixtures) |
| 0x502d60 | CMessageLoadDialog::UnmarshalMessage | EMU | cites row 0x4fdd30 (c511f40) | planted buffer parse |
| 0x50d6f0 | CMessageSpriteUpdate::Run | SKIP-MP | ADR 0002 | network-sprite resync receive handler: needs a standing game + remote-player ids; the receive path is not ported and SP never receives |
| 0x514240 | CMessageChapterDone::MarshalMessage | SKIP-COVERED | tests/test_message_chapter_done.cpp (alongside 0x514360) | per its own exemption |
| 0x517510 | CMultiplayerSettings::CMultiplayerSettings | SKIP-COVERED | tests/test_network.cpp pins the field_B2 member-init | the ctor's one behavioral delta is test-pinned |
| 0x51ae40 | FUN_0051ae40 | SKIP-COVERED | tests/test_visual_projectiles.cpp [visualprojectile] | rule-table + video-mode mapping already checked by the visual-projectile test |
| 0x529660 | CProjectileBAM::SetAltPalette | NEEDS-FIXTURE(G4: planted CDimm/CRes — GetResObject + CRes::Request/CancelRequest stubs) | G4 | body drives the resource manager through g_pChitin->cDimm; the Task 98 port waived the 7 inlined SetResRef callees — an emu case needs the same res-stack stubs |
| 0x533de0 | CProjectileFollowUp::CallBack | BART | G2+G3 composite | fires the follow-up payload at live targets in the loaded area — game state as main input |
| 0x554b70 | CVisualEffect::AIUpdate | BART | G2+G3 composite | per-tick effect advance against live area/sprite state |
| 0x55a610 | IcewindCProjectileTargetMap::Service | BART | cites row 0x554b70 | walks live projectiles/targets |
| 0x56bf30 | CGameObject84F0DC_ctor | NEEDS-FIXTURE(unclear: ctor-arg shape unverified — likely stores live area/projectile pointers passed by the detonation site; verify stores-only before casing) | — | exemption reaches it only via a live detonation in a loaded area |
| 0x5752e0 | CProjectileArea850384::AIUpdate | BART | G2+G3 composite | area-projectile tick over the live area |
| 0x576150 | CProjectileArea8507C8::Fire | BART | cites row 0x5752e0 | fires into the live area |
| 0x5767a0 | CProjectileArea850864::ApplyToTargets | BART | G2 composite | applies payload to live targets |
| 0x5768c0 | CProjectileArea850900::ApplyToTargets | BART | cites row 0x5767a0 | same shape |
| 0x576ce0 | CProjectileDBFireball::OnArrival | BART | G2+G3 composite | arrival damage application in the live area |
| 0x57b1d0 | IcewindCProjectileScorcher::Fire | BART | cites row 0x576ce0 | rebuilds the 7-arg strike frame against live pArea/source/target (57B1D0.md byte-compare) |
| 0x57b780 | IcewindCProjectileScorcher::Render | SKIP-OS | — | drives the video/blit stack (needstate SKIP-VIDEO deliverables) |
| 0x57c1d0 | IcewindCProjectileScorcher::Strike | BART | G2+G3 composite | strike applies to live area/targets |
| 0x57ff80 | CProjectileWhirlwind::Fire | BART | cites row 0x576150 | same Fire family, live area |
| 0x5818f0 | CProjectile84DAD4::Fire | BART | G2+G4 composite | spawns five fixed 'corcat' sprites — needs the live area + CRE resources |
| 0x5838a0 | CLUAConsole::Execute | SKIP-COVERED | tests/test_cluaconsole.cpp (empty + ENABLECHEATKEYS lines end to end; 85d tests e9ff46270) | the entry test drives the dispatcher end to end |
| 0x583e60 | CLUAConsole::ResolveCommand | SKIP-COVERED | tests/test_cluaconsole.cpp (hit arms are pure field stores) | miss arm prints through CtrlAltDelete_DisplayText — console UI tail |
| 0x5840e0 | CLUAConsole::ParseArgs | SKIP-COVERED | tests/test_cluaconsole.cpp string-token cases | accept paths pinned; reject arms report via DisplayText |
| 0x5842c0 | CLUAConsole::AddTextArg | SKIP-COVERED | cites row 0x5840e0 | pure container append + counter bump, pinned via the ParseArgs cases |
| 0x584320 | CLUAConsole::CommandNotFound | SKIP-OS | — | all arms print through CtrlAltDelete_DisplayText into a live world screen |
| 0x584400 | CLUAConsole::GetCommandWord | EMU | c42aba0 (CString fixtures) | accessor returning the +0x4 command-word CString over planted this; the exemption's "unported Enter handler" is stale — 85h ported 0x77BF30 |
| 0x584420 | CLUAConsole::CountArgs | SKIP-COVERED | tests/test_cluaconsole.cpp value arms | pure field arithmetic pinned; the one printing arm (7) needs the console UI |
| 0x5847b0 | IcewindMisc::sub_5847B0 | SKIP-COVERED | tests/test_visual_projectiles.cpp (three 28-radius cases) | pure point math, test-pinned |
| 0x6b7660 | FUN_006b7660 | SKIP-COVERED | tests/test_creature_render.cpp (the files each sequence picks) | animation-cell/BAM mapping already checked |
| 0x6c8390 | CGameAnimationTypeCharacter::EquipWeapon | SKIP-COVERED | tests/test_sprite_actions.cpp animation case | loads animation resources by name; the test pins the two-handed transition |
| 0x6e8180 | CGameAnimationTypeMonsterIcewindNew::CGameAnimationTypeMonsterIcewindNew | SKIP-COVERED | 10GUTHE construction data test | ctor needs the resource manager + master palette; the construction test reaches it |
| 0x6ebba0 | CGameAnimationTypeMonsterIcewindNew::EquipWeapon | SKIP-COVERED | cites row 0x6e8180 (10GUTHE test) | reached by the same construction data test |
| 0x769bf0 | CSpawn::Read | SKIP-COVERED | the [spawn][data] test | per its exemption: covered with CMemINISection input and CAIObjectType from the engine |
| 0x77c350 | CLUAConsole::CLUAConsole | SKIP-COVERED | 85h ctor port + tests e88196b02 | no exe function exists at 0x77C350 — the address is the first store of an inline construction inside OnEditReturn; the 85h port pinned it as a real ctor with tests |
| 0x7828d0 | CDimm::CDSwitch | SKIP-OS | — | deliberate platform stub: the exe's insert-CD/retry loop (0x7828D0-0x7838F6) targets a platform with no CD drive — OS behaviour |
| 0x7909c0 | CChitin::ShutDown | SKIP-COVERED | tests/test_chitin_shutdown.cpp | per its exemption: ShutDown's waits/teardown covered there |
| 0x790fe0 | CChitin::InitApplication | SKIP-OS | — | runs at process start: Win32 instance/window-class bootstrap, not reachable from a headless fixture |
| 0x791610 | CChitin::OnDisplayChange | SKIP-OS | — | WM_DISPLAYCHANGE: needs a real window, a display-mode change and a live sound mixer |
| 0x796050 | CVidMode::DrawEllipse | SKIP-OS | representative for the render-dispatch-guard rows | render API dispatch guard — video stack (needstate SKIP-VIDEO) |
| 0x797a30 | CVidMode::DrawLine | SKIP-OS | cites row 0x796050 | render API dispatch guard |
| 0x797e70 | CVidMode::DarkenRect | SKIP-OS | cites row 0x796050 | CVidMode vtable slot 0xAC; darkens through the video stack |
| 0x7980e0 | CVidMode::DrawRect | SKIP-OS | cites row 0x796050 | render API dispatch guard |
| 0x798780 | CVidMode::DrawRecticle | SKIP-OS | cites row 0x796050 | render API dispatch guard |
| 0x799540 | CVidMode::OutlinePoly | SKIP-OS | cites row 0x796050 | locks DirectDraw surface 0; DrawLine16/24/32 pixel writes |
| 0x79a700 | CVidMode::SetPointer | SKIP-OS | cites row 0x796050 | sets the pointer cell under the pointer lock — video stack |
| 0x79b100 | CVidInf::ActivateVideoMode | SKIP-OS | — | sets the display mode and creates the surfaces — DirectDraw bring-up |
| 0x79b4a0 | CVidInf::CreateSurfaces | SKIP-OS | cites row 0x79b100 | creates the DirectDraw surfaces of the mode |
| 0x79c230 | CVidInf::FullScreenFlip | SKIP-OS | cites row 0x79b100 | flips the DirectDraw primary |
| 0x79cc90 | CVidInf::FXBltToBack | SKIP-OS | cites row 0x79b100 | blits through DirectDraw |
| 0x79d970 | CVidInf::FXTextOut | SKIP-OS | cites row 0x796050 | render API dispatch guard |
| 0x79de50 | CVidInf::BKRender | SKIP-OS | cites row 0x796050 | render API dispatch guard |
| 0x79e340 | CVidInf::BKTextOut | SKIP-OS | cites row 0x796050 | render API dispatch guard |
| 0x79e550 | CVidInf::LoadFogOWarSurfaces | SKIP-OS | cites row 0x79b100 | draws the fog-of-war BAM into DirectDraw surfaces 6 and 7 |
| 0x79e9f0 | CVidInf::SaveScreen | SKIP-COVERED | the PrintSurfaceToBmp test | per its exemption: behaviour is the file contents, covered there |
| 0x79f520 | CVidInf::RenderFlash | SKIP-OS | cites row 0x796050 | render API dispatch guard |
| 0x7a2590 | CNetworkWindow::FrameSend | SKIP-MP | ADR 0002 | sliding-window frame send over the DirectPlay transport — unmeasured in every SP scenario (WSO import) |
| 0x7a3b50 | CNetworkWindow::ReceiveCall | SKIP-MP | cites row 0x7a2590 | receive side of the same transport |
| 0x7a3df0 | CNetworkWindow::TimeoutCall | SKIP-MP | cites row 0x7a2590 | timeout side of the same transport |
| 0x7a3fd0 | CNetwork::CNetwork | EMU | planted-this ctor over CString/list members (c42aba0 CString fixtures + list_init; no network ctor case yet) | constructor zeroes/builds its own members + engine-global network state (G1 planted globals); DirectPlay contact happens later in InitializeConnectionToServiceProvider, not here |
| 0x7a4440 | CNetwork::~CNetwork | NEEDS-FIXTURE(unclear: whether the null-SP teardown derefs DirectPlay/winsock handles — verify handle-free before casing) | — | chitin teardown over engine-global network state; only decompile-checked so far |
| 0x7a4660 | CNetwork::AddModemAddressToList | SKIP-MP | ADR 0002 | modem service-provider address plumbing for the removed transport |
| 0x7a5340 | CNetwork::EnumerateServiceProviders | SKIP-MP | ADR 0002 | DirectPlay service-provider enumeration, inert under the null-SP path |
| 0x7a5600 | CNetwork::InitializeConnectionToServiceProvider | SKIP-MP | ADR 0002 | DirectPlay connection init, inert under the null-SP path |
| 0x7a5a60 | CNetwork::OnCloseSession | SKIP-MP | ADR 0002 | session close on the removed transport |
| 0x7a5d00 | CNetwork::CheckSessionStatus | SKIP-MP | ADR 0002 | DirectPlay session status poll, inert under the null-SP path |
| 0x7a6270 | CNetwork::HostNewSession | SKIP-MP | ADR 0002 | DirectPlay session host, inert under the null-SP path |
| 0x7a66e0 | CNetwork::SetInSessionOptions | SKIP-MP | ADR 0002 | session options on the removed transport |
| 0x7a6960 | CNetwork::CreatePlayer | SKIP-MP | ADR 0002 | DirectPlay player creation, inert under the null-SP path |
| 0x7a6f80 | CNetwork::EnumeratePlayers | SKIP-MP | ADR 0002 | DirectPlay player enumeration, inert under the null-SP path |
| 0x7a77d0 | CNetwork::SlidingWindowTimeouts | SKIP-MP | cites row 0x7a2590 | sliding-window timer walk over the MP transport |
| 0x7a7890 | CNetwork::FetchFrame | SKIP-MP | cites row 0x7a2590 | frame fetch from the MP transport |
| 0x7a7980 | CNetwork::HandleSystemMessage | SKIP-MP | cites row 0x7a2590 | session/player system messages of the MP transport |
| 0x7a7bf0 | CNetwork::AddMessageToWindow | SKIP-MP | cites row 0x7a2590 | network-window append fed by MP traffic |
| 0x7a8e20 | CSound::~CSound | SKIP-OS | — | destructor needs a live CSoundMixer and a DirectSound buffer |
| 0x7b7280 | CVidBlitter::SoftBlt | SKIP-OS | — | the software blit locks two DirectDraw surfaces and reads their descriptions |
| 0x7b74f0 | CVidBlitter::SoftSrcKeyBlt | SKIP-OS | cites row 0x7b7280 | keyed variant of the same DirectDraw-surface blit |
| 0x7b7da0 | GLSetupProbeDriver | SKIP-OS | — | OpenGL driver probe (video bring-up; unmeasured in SP scenarios) |
| 0x7bd9d0 | CVidMode::RenderBlackFade3d | SKIP-OS | — | sits behind g_pChitin->cVideo.m_bIs3dAccelerated and issues a raw OpenGL 1.x command stream |
| 0x7c8990 | CChitin::Init3d | SKIP-OS | — | 3d/GL renderer bring-up in the chitin bootstrap |
