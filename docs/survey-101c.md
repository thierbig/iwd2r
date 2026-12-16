# Survey: Task 101c — re-survey of the 186 rows survey-101a/b marked SKIP-COVERED

Input: `~/.local/share/iwd2r/driver-scripts/task-101c-rows.tsv` (186 rows). CORRECTION to
the Task 101 brief (from the run prompt, overrides SKIP-COVERED): an engine test in
tests/ runs only OUR code; it never compares against the exe, so it does not verify a
row. Every SKIP-COVERED row is re-rated on drivability ALONE. Rubric and precedents:
docs/survey-203-emu-4.md; fixture groups G1..G9 + NOW-LAYOUT:
docs/survey-emu-needstate.md §1-2 (G2 objarray + deny-clear sentinels LANDED); harness
surface: tools/emu/machine.py. SURVEY ONLY — no src/cases/evidence edits.

Verdicts: **EMU** (drivable now; closest case to clone named), **TRIVIAL** (EMU,
constant/≤~12-byte body; per the run prompt: empty compiler dtors and field-copy ctors
are TRIVIAL), **NEEDS-FIXTURE(x)** (one missing harness capability), **SKIP-MP**
(ADR 0002), **SKIP-OS** (DirectDraw/DirectSound/Win32/file/timing), **BART** (reads
CInfGame/CGameSprite/CRuleTables state as its main input — Bart's Windows-oracle lane).

| address | name | verdict | closest case / missing fixture | reason |
|---|---|---|---|---|
| 0x410b40 | CAIScriptFile::ParseTrigger | EMU | c511f40 (many-stub orchestration) | 410B40.md: callees are CAIScriptFile members, CString ops, CAICondition::Add and CAIObjectType/CAITrigger ctors — stub-by-map-name plus the CString fixtures (c42aba0), same shape as c511f40's stub set; input is a planted script blob |
| 0x44dc10 | CGameAIBase::ExecuteAction (290 and 291 arms) | EMU | c405f60 (G2 objarray) | arms 290/291 = GetTargetShareType walk over the live CGameObjectArray then a target method call (src/CGameAIBase.cpp:1892+); G2 landed with GetShare/GetDeny sentinels, target callee stubbed by map name |
| 0x44dc10 | CGameAIBase::ExecuteAction (action 294 arm) | EMU | cites row above | same G2 shape: GetTargetShareType then XEquipItem(string1, specifics, specifics2) stubbed by map name |
| 0x4525cc | CGameAIBase::WaitAnimation | EMU | c405f60 (G2) via owner 0x44dc10, action 0x143 arm | interior address (no clean ret/frame of its own), so drive the ExecuteAction entry with action 0x143 selected; the arm is a clear-flag branch + field stores on planted this — G2 supplies the dispatcher's share walk |
| 0x4641f0 | CMessageRemoveItem::GetMsgSubType | TRIVIAL | — | constant subtype byte load and return (representative for the GetMsgSubType family); one `mov`+`ret` pair |
| 0x466470 | CMessageDoorOpen::GetMsgSubType | TRIVIAL | cites row 0x4641f0 | same one-constant-getter shape |
| 0x4ec350 | CtrlAltDelete_EnableCheatKeys | TRIVIAL | — | 4EC350.md: a single m_bCheatKeysEnabled store; ≤12-byte body |
| 0x4f6890 | CMessage83::GetMsgSubType | TRIVIAL | cites row 0x4641f0 | same constant-getter shape |
| 0x4f69a0 | CMessage84::GetMsgSubType | TRIVIAL | cites row 0x4641f0 | same constant-getter shape |
| 0x4f6bb0 | CMessage95::GetMsgSubType | TRIVIAL | cites row 0x4641f0 | same constant-getter shape |
| 0x4f6cb0 | CMessageChapterDone::GetMsgSubType | TRIVIAL | cites row 0x4641f0 | same constant-getter shape |
| 0x4f6ee0 | CMessageStoreMarkup::GetMsgSubType | TRIVIAL | cites row 0x4641f0 | same constant-getter shape (subtype 108) |
| 0x5009b0 | CMessageSpellHitEffectSecondaryProjectile::GetMsgSubType | TRIVIAL | cites row 0x4641f0 | same constant-getter shape (subtype 115) |
| 0x514240 | CMessageChapterDone::MarshalMessage | EMU | c504c40 (SaveGame::Marshal) | 514240.md: planted this + ref arg copies obj+0x62/+0x66 (8 bytes) into the out buffer with an assert; the GetShare retry loop is now drivable via the landed G2 deny-clear sentinel; codec itself is the c504c40 field-copy pattern |
| 0x517510 | CMultiplayerSettings::CMultiplayerSettings | TRIVIAL | — | pure field-init ctor (defaults + field_B2) — per the run prompt's correction, field-copy/field-init ctors are TRIVIAL |
| 0x51ae40 | FUN_0051ae40 | BART | — | 51AE40.md: main inputs are the rule tables (level-up rules) and the video mode list — reads game/rule state as its main input (G6 composite, Bart lane) |
| 0x5838a0 | CLUAConsole::Execute | EMU | c405f60 (G1 planted globals) | 5838A0.md: encode+compare dispatch over the 364B jump table; needs g_pBaldurChitin planted (c405f60 does exactly this) with CtrlAltDelete_DisplayText / report callees stubbed by map name |
| 0x583e60 | CLUAConsole::ResolveCommand | EMU | c42aba0 (CString-arg fixtures) | 15-word match table, field_0 id, -1 on miss; hit arms are pure field stores; miss arm's report callee stubbed |
| 0x5840e0 | CLUAConsole::ParseArgs | EMU | c42aba0 + container-method stubs | token parse into the +0x10/+0x24 containers; CString scans (c42aba0) with the container append/count methods stubbed by map name |
| 0x5842c0 | CLUAConsole::AddTextArg | EMU | cites row 0x5840e0 | 96B container append + counter bump on planted this |
| 0x584420 | CLUAConsole::CountArgs | EMU | c42aba0 | 130B field arithmetic over planted this; one printing arm stubbed |
| 0x5847b0 | IcewindMisc::sub_5847B0 | EMU | c57f390 | already driven as a callee by an existing case; pure point math, no fixtures beyond planted this |
| 0x6b7660 | FUN_006b7660 | SKIP-OS | — | 6B7660.md: needs decoded animation cells + the game BAMs — decoded video state is the DirectDraw lane, below the emu harness |
| 0x6c8390 | CGameAnimationTypeCharacter::EquipWeapon | NEEDS-FIXTURE(G4-RES) | planted CRes + CDimm::GetResObject stub-by-address | 6C8390.md: loads animation resources by name; G4-RES is spec'd (docs/survey-emu-needstate.md §2) but not landed |
| 0x6e8180 | CGameAnimationTypeMonsterIcewindNew::CGameAnimationTypeMonsterIcewindNew | NEEDS-FIXTURE(G4-RES) | G4-RES + master-palette statics | 6E8180.md: 10GUTHE-style construction demands several resources plus master-palette statics |
| 0x6ebba0 | CGameAnimationTypeMonsterIcewindNew::EquipWeapon | NEEDS-FIXTURE(G4-RES) | cites row 0x6e8180 | same G4-RES shape (weapon BAM demands); cites the representative |
| 0x769bf0 | CSpawn::Read | EMU | c42aba0 + CMemINISection/CAIObjectType stubs | 769BF0.md: input is a CMemINISection (planted string table — CString fixtures cover the scan) with CAIObjectType ctors stubbed by map name |
| 0x77c350 | CLUAConsole::CLUAConsole | NEEDS-FIXTURE(interior-address entry) | — | 77C350.md: inline construction inside 0x77BF30 (no standalone exe entry); the owner path derefs the live TLK via Fetch, so no clean entryable boundary exists today |
| 0x7909c0 | CChitin::ShutDown | SKIP-OS | — | 7909C0.md: thread/service/engine teardown — Win32 thread and DirectDraw/DirectSound release path |
| 0x79e9f0 | CVidInf::SaveScreen | SKIP-OS | — | writes a screenshot file through the surface/DC path — Win32 file + surface lane |
| 0x4026b0 | CResStore::Demand | EMU | c402940 (CResBinary::Demand, NOW-LAYOUT planted-CRes) | same landed NOW-LAYOUT shape: planted CRes blob, signature check reads the blob's header bytes; c402940 proves the CRes-blob fixture pattern works today |
| 0x402760 | CResDLG::Demand | EMU | cites row 0x4026b0 (c402940 clone) | same planted-CRes shape with the DLG offsets walked instead of the binary signature |
| 0x409090 | CAIAction::CAIAction | TRIVIAL | — | copy ctor of three plain ids plus CStrings (409090.md: plain members + CString copies) — field-copy ctor, TRIVIAL per the run prompt's correction |
| 0x40fa30 | CAIResponseSet::CAIResponseSet | TRIVIAL | — | ctor body = CPtrList_Construct(10) + vtable store + one zero store (40FA30.md decompile) — field-init, ≤12 bytes of logic |
| 0x40fad0 | CResHelper_Construct | TRIVIAL | — | COMDAT: CResRef ctor + operator= from the empty string at 0x8c5cf8 + two field stores — field-init |
| 0x433310 | CBaldurMessage::RemoveSignalsFromQueue | EMU | c4a5c50 / c4c21e0 / c56a730 (list_init fixtures) | signal-queue compaction: walk a std::list, erase entries whose sender is 0xFF — the list_init sentinel fixture is landed and exercised by those three cases |
| 0x43b4c0 | CBaldurMessage::GetDeleteAreaString | EMU | c504c40 (planted this) | ballot/poll state lives on planted this (the SP host runs it — tests/test_sp_host.cpp drives the same path in SP); returns the poll CString pointer |
| 0x43b780 | CBaldurMessage::CancelDeleteAreaPoll | EMU | cites row 0x43b4c0 | ballot reset = field stores on planted this |
| 0x43b980 | CBaldurMessage::DeleteAreaBallotResult | EMU | cites row 0x43b4c0 | ballot read = field loads on planted this |
| 0x43c4a0 | CBaldurMessage::HandleBlockingMessages | NEEDS-FIXTURE(G5-NET) | session globals + send/peek stubs | pumps queued messages against a live session object; G5-NET is spec'd (docs/survey-emu-needstate.md §2) but not landed |
| 0x43e060 | CMessageDisplayText::GetMsgSubType | TRIVIAL | — | constant 16 loaded from 0x84CEE7 and returned; an oracle case (messages-43E060) already exists for the family shape |
| 0x453490 | CMessageSaveGame::CMessageSaveGame | TRIVIAL | — | stores its three arguments (453490.md) — field-copy ctor per the run prompt's correction |
| 0x453510 | CMessage95::GetCommType | TRIVIAL | — | one-line field getter (453510.md) |
| 0x45b290 | sub_45B290 (strcmp wrapper) | EMU | c42aba0 (CString/string fixtures) | two-line strcmp wrapper over two planted buffers; trivially drivable |
| 0x45c290 | CGameAIBase::sub_45C290 | EMU | c405f60 (G2 objarray) | resolves a share on the live object array (GetShare, landed sentinels) and hands it to SetTargetObject — stubbed by map name |
| 0x45fed0 | CGameAIBase::StartTimer | EMU | c4a5c50 (list walk) + preseed_heap | timer-id search over a CPtrList with operator_new + AddTail on miss (45FED0 callees); planted this + list fixture + new stub covers the whole body |
| 0x464eb0 | CGameAIBase::GiveItemCreate | EMU | c511f40 (stub-by-map orchestration) | planted chitin global (c405f60) + G2 target share, with FindKey / CMessageHandler::AddMessage / CInfGame::AddDisposableItem / PlaceItemInBlankSlot stubbed by map name — same many-stub shape as c511f40 |
| 0x46bad0 | FUN_0046bad0 (CGameArea target search) | NEEDS-FIXTURE(G3-AREA) | live CGameArea sorted/vertical sprite lists + visibility map | 46BAD0.md: GetNearest-style walk over the area's sprite lists with CheckLOS and the terrain table — G3 is spec'd but not landed |
| 0x475870 | CGameArea::OnActionButtonClickTravel | BART | — | needs an area and the selected party (edge search + GroupAction) — G6 composite, Bart lane per survey-101a precedent |
| 0x47bfa0 | CGameContainer::CGameContainer | EMU | c504c40 (planted this + field copies) | area-object ctor: field init from a planted ARE container record (default rectangle/polygon set-up); blob+field-copy shape |
| 0x480760 | CGameContainer::PlaceItemInBlankSlot | EMU | cites row 0x47bfa0 (c504c40 shape) | slot scan + insert on a planted container; the inlined CMessageContainerAddItem ctor (0x4807F0-0x480844) is field stores |
| 0x480c00 | CGameContainer::MarshalMessage | NEEDS-FIXTURE(G3-AREA) | live CGameArea | builds the container record from an area and its items — walks the area's object lists |
| 0x4839f0 | CGameDialogSprite::StartDialog | BART | — | needs a sprite, the DLG resource and the world screen (G4+G6 composite; music-thread priority on top) — Bart lane |
| 0x4c80e0 | CGameObject::FloatText | NEEDS-FIXTURE(G3-AREA) | live CGameArea text/object lists | allocates CGameText into the area-on-view's lists; G2 (object array) is landed, G3 is the one missing piece |
| 0x4ccab0 | CGameTrigger::CGameTrigger | NEEDS-FIXTURE(G3-AREA) | live CGameArea + planted ARE trigger record | registers into the area's object lists while copying ARE fields (strncpy script name etc.) |
| 0x4cecb0 | CGameTrigger::IsOverActivate | EMU | c57f390 (pure point/geometry math) | point-in-polygon over the planted trigger's polygon set plus the activation flag — planted this + a point arg, no engine state |
| 0x4ced10 | CGameTrigger::OnActionButton | BART | — | click gives the group its actions through the message handler — needs area + group + handler (G6 composite) |
| 0x4d0520 | GameSpyRc4KeySchedule | EMU | c42aba0 (planted buffers) | pure crypto on planted key/data buffers (RC4 KSA); drivable now even though ADR 0002 makes the GameSpy port inert — the primitive itself needs no session |
| 0x4d05a0 | GameSpyRc4Crypt | EMU | cites row 0x4d0520 | same planted-buffer crypto shape (PRGA swap/xor loop) |
| 0x4d0680 | GameSpyDecode6Bits | EMU | cites row 0x4d0520 | same planted-buffer crypto shape (6-bit decode table walk) |
| 0x4d06d0 | GameSpyEncode6Bits | EMU | cites row 0x4d0520 | same planted-buffer crypto shape (6-bit encode) |
| 0x4d0930 | CGameSpy::CGameSpy | TRIVIAL | — | ctor zeroes the ten members and deliberately leaves the sockets/address alone (4D0930.md) — field-init |
| 0x4d0960 | CGameSpy::~CGameSpy | TRIVIAL | — | one WSACleanup behind the +0x00==1 test (IAT stub) plus two field clears |
| 0x4d2310 | CGameSpy::sub_4D2310 | EMU | planted this + IAT stubs (add_stub kind:'iat') | closesocket ×2 + WSACleanup + the +0x00/+0x01 flag logic on a planted this; no engine state |
| 0x4f68a0 | CMessage83::CMessage83 | TRIVIAL | cites row 0x4f6c90 (representative) | field-copy ctor family |
| 0x4f6920 | CMessage84::CMessage84 | TRIVIAL | cites row 0x4f6c90 | field-copy ctor family |
| 0x4f69b0 | CMessageProjectileTrailingVFX::CMessageProjectileTrailingVFX | TRIVIAL | cites row 0x4f6c90 | field-copy ctor family |
| 0x4f6c90 | CMessageChapterDone::CMessageChapterDone | TRIVIAL | — | representative: ctor stores its arguments + vtable — field-copy ctor per the run prompt's correction |
| 0x4f6e50 | CMessageStoreMarkup::CMessageStoreMarkup | TRIVIAL | cites row 0x4f6c90 | field-copy ctor family (class evidence 515BA0/515C50) |
| 0x4f9150 | CMessageAddItem::Run | EMU | c511f40 (stub-by-map orchestration) | G2 deny-retry on the target, then planted-sprite inventory walk (24 slots from m_items[18]) with new CItem; Equip / CMessageSpriteEquipment / AddMessage / FeedBack / PutItemGround / UpdatePersonalItemStatus all stubbed by map name |
| 0x4fb800 | CMessageContainerItems::UnmarshalMessage | EMU | c511f40 (TrailingVFX::Unmarshal clone) | codec: planted this + buffer ref, named field stores; same many-stub pattern if it calls CString/list helpers |
| 0x4fe3d0 | CMessageEnterDialogMode::MarshalMessage | EMU | c504c40 (SaveGame::Marshal clone) | codec: planted this + out-buffer ref, field copies with SETS edge values |
| 0x4fe500 | CMessageEnterDialogMode::UnmarshalMessage | EMU | c511f40 | codec, decode direction of row above |
| 0x500960 | CMessageSpellHitEffectSecondaryProjectile::CMessageSpellHitEffectSecondaryProjectile | TRIVIAL | cites row 0x4f6c90 | field-copy ctor family |
| 0x500bb0 | CMessageSpellHitEffectSecondaryProjectile::UnmarshalMessage | EMU | c511f40 | codec (the closest case IS this message family's unmarshal pattern) |
| 0x500ce0 | CMessageSpellHitEffectSecondaryProjectile::Run | NEEDS-FIXTURE(G3-AREA) | live CGameArea object lists | fires the decoded projectile into the area (test stages sprite + area lists); G2 landed, G3 is the one missing piece |
| 0x500e10 | CMessageInsertAction::MarshalMessage | EMU | c504c40 | codec |
| 0x502570 | CMessageInsertResponse::Run | EMU | c511f40 (stub-by-map orchestration) | planted this (m_bInstantActions) + planted response; DLGINST table is a G1-planted CRuleTables global; ExecuteAction 0x44dc10 and InsertResponse stubbed by map name |
| 0x504070 | CMessageRemoveItem::MarshalMessage | EMU | c504c40 | codec |
| 0x504250 | CMessageRemoveItem::Run | EMU | c511f40 | G2 deny-retry + equipment walk on a planted sprite; the engine screens are touched only through the active engine's UpdatePersonalItemStatus-style vtable call, stubbed by map name |
| 0x506000 | CMessageSetDialogWait::MarshalMessage | EMU | c504c40 | codec |
| 0x5061d0 | CMessageSetDialogWait::UnmarshalMessage | EMU | c511f40 | codec |
| 0x50a820 | FUN_0050a820 (variable message Run) | BART | — | main input is the CInfGame variable map and the area/sprite locals store (GLOBAL falls through to LOCALS per 50A820.md) — G6 composite, Bart lane |
| 0x5117f0 | CMessage83::UnmarshalMessage | EMU | c511f40 | codec |
| 0x511950 | CMessage83/84::Run | NEEDS-FIXTURE(G5-NET) | session globals + dispatch stubs | the deny/release half is G2-landed; the live message dispatch needs a session (511950.md) |
| 0x511ba0 | CMessage84::UnmarshalMessage | EMU | cites row 0x5117f0 | same codec shape, different field set |
| 0x512ac0 | CMessage95::MarshalMessage | EMU | c504c40 | codec |
| 0x512c80 | CMessage95::UnmarshalMessage | EMU | c511f40 | codec |
| 0x512d50 | CMessage95::Run | EMU | c511f40 | two G2 object-array entries (landed sentinels) + the Icewind586B70 singleton planted/stubbed by map name; both guards and both type checks on planted this |
| 0x514360 | CMessageChapterDone::UnmarshalMessage | EMU | c511f40 | codec |
