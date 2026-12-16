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
| 0x5143d0 | CMessageChapterDone::Run | BART | — | chapter-screen message: sets game chapter state and drives the screen path — G6 composite, Bart lane |
| 0x515ba0 | CMessageStoreMarkup::MarshalMessage | EMU | c504c40 | codec: planted this + out-buffer ref |
| 0x515c50 | CMessageStoreMarkup::UnmarshalMessage | EMU | c511f40 | codec, decode direction |
| 0x518560 | CMultiplayerSettings::sub_518560 | TRIVIAL | — | constant-bounded six-slot count over field_AC (0xFF slots skipped) on planted this |
| 0x51c330 | FUN_0051c330 (particle list dtor) | EMU | c4a5c50 (list walk) | walk-delete over the planted particle list; CParticle empty dtor / operator delete / CGameObject dtor (RemoveFromArea) stubbed by map name |
| 0x51c6e0 | FUN_0051c6e0 (particle AIUpdate) | EMU | planted particles + stub callees | per-particle fade-colour/velocity/gravity math on planted this; AddToArea/RemoveFromArea/delete stubbed, video-mode global via G1; the test pins the draw counts so the case mirrors them |
| 0x52b150 | FUN_0052b150 (CProjectileBAM::SetColorRange) | EMU | planted globals (G1) + stubbed CVidPalette | reads the master-bitmap colour from CInfGame+0x3672 (planted global) and calls the palette-range setter — stub by map name; no rand |
| 0x530010 | CProjectile84DE94::Fire | EMU | cites row 0x535d20 | same Fire shape: G2 add + position/flag sets, AddToArea and sound stubbed |
| 0x530300 | FUN_00530300 (CProjectile84DFA4 ctor) | EMU | planted globals (G1) + stubbed video methods | SPBOOM ctor: palette range 0 ← master bitmap colour 67, field clears, no rand; video callees stubbed |
| 0x530510 | FUN_00530510 (CProjectile84DFA4::PlayAt) | EMU | c405f60 (G2 objarray) | position + area field sets, object-array add (landed sentinels), AddToArea and the inlined PlaySound stubbed by map name |
| 0x5348c0 | CProjectileShaft_Construct | EMU | planted args + stubbed SetResRef helpers | ctor: CVidCell/CVidPalette wrap + palette range from the master-bitmap global; CResHelper SetResRef / palette methods stubbed; no decode needed at construction |
| 0x535100 | CProjectileShaft_Fire | EMU | cites row 0x530510 | G2 add + DeliverEffects/CallBack/AddToArea stubbed; planted source/target |
| 0x535320 | FUN_00535320 (CProjectile84E940 ctor) | EMU | planted args + stubbed SetResRef helpers | same ctor shape as 0x5348c0 (CVidCell + CVidBitmap + strings) |
| 0x5357b0 | FUN_005357b0 (CProjectile84E940::AIUpdate) | EMU | planted this + stubbed cell/sound | the 0→5 state machine is pure logic on planted fields; IsEndOfSequence / SetCoordinates stubbed; no rand |
| 0x535d20 | FUN_00535d20 (CProjectile84E940::Fire) | EMU | c405f60 (G2 objarray) | representative Fire row: G2 add (landed sentinels), AddToArea / GetSourcePosition / CancelRequest / sound stubbed by map name |
| 0x535f20 | FUN_00535f20 (CProjectile84E9C0 ctor) | EMU | cites row 0x535320 | same ctor shape (adds the sound-resource setup) |
| 0x536380 | FUN_00536380 (CProjectile84E9C0::AIUpdate) | EMU | cites row 0x5357b0 | end-of-sequence state machine, sound follows position; stubbed callees |
| 0x5366f0 | FUN_005366f0 (CProjectile84E9C0::Fire) | EMU | cites row 0x535d20 | same Fire shape |
| 0x54a510 | CSpell_DecodeEffect | EMU | c402940 (planted-CRes blob) + c42aba0 | CSpell::GetAbilityEffect decode walks the planted SPL blob's effect table (NOW-LAYOUT) with the sprite arg a G2 entry |
| 0x54d5a0 | CSwitchCDStatus::Update | SKIP-OS | — | 3.2KB CD/media status machine — the CD-media lane |
| 0x5525c0 | CVisibilityMap::GetSubTileCode | EMU | planted visibility map (c504c40 this-planting) | four-visibility bit math over the planted sub-tile map; no engine state |
| 0x557c30 | CRainStorm::GenerateDrops | EMU | planted storm + IAT-stubbed rand | drop z/y/x rolls into the planted drops array; rand is an IAT stub we seed |
| 0x557fc0 | CSnowStorm::AsynchronousUpdate | EMU | cites row 0x557c30 | flake melt/respawn rolls; visible-area rect via a planted global, timer/rand via IAT stubs |
| 0x5581b0 | CSnowStorm::GenerateFlakes | EMU | cites row 0x557c30 | same planted-storm + seeded-rand shape |
| 0x558960 | CWorldMap::SetResRef | TRIVIAL | — | resref/name field stores on planted this (the three-port-error fix body) |
| 0x558f40 | FUN_00558f40 (CWorldMap::Marshal) | EMU | c504c40 | builds the world-map record from planted this; the CRes::Write tail is stubbed by map name |
| 0x559b40 | FUN_00559b40 (CWorldMap::FindPath) | EMU | planted world map (c504c40) | Dijkstra over planted area/link arrays — pure graph walk, no engine state |
| 0x55cd70 | FUN_0055cd70 (Fireball) | EMU | cites row 0x535d20 | Fireball Fire: same G2-add + stubbed AddToArea/sound shape |
| 0x55d260 | FUN_0055d260 (IsEndOfSequence forward) | TRIVIAL | — | one-line forward: assert then the cell's IsEndOfSequence (stubbed) |
| 0x55d2a0 | CGameAnimationTypeEffect::IsMirroring | TRIVIAL | — | three-instruction direction comparison (movzx/cmp/setg) |
| 0x55d2e0 | FUN_0055d2e0 (member dtor) | TRIVIAL | — | compiler dtor deleting planted members only |
| 0x55d3a0 | FUN_0055d3a0 (Fireball res setup) | EMU | cites row 0x535320 | ctor-shape: CRes Celler/BAH SetResRef helpers stubbed by map name, visual-effect/animation ctors on planted args |
| 0x55d800 | FUN_0055d800 (one-line setter) | TRIVIAL | — | single field store |
| 0x56d9b0 | FUN_0056d9b0 | EMU | c405f60 | G2-only: walks the landed CGameObjectArray |
| 0x56da10 | TString::Delete | EMU | c42aba0 | pure string math (range/clamp/detach) on a planted TString; no engine state |
| 0x56df00 | FUN_0056df00 (Fireball area step) | NEEDS-FIXTURE | G3-AREA | body queries a loaded area (its lists) plus the objarray — one harness capability short |
| 0x56e280 | FUN_0056e280 (Fireball area step) | NEEDS-FIXTURE | cites row 0x56df00 | same area dependency |
| 0x56e580 | FUN_0056e580 (points dtor) | TRIVIAL | — | dtor deleting the planted points buffer |
| 0x56ecf0 | FUN_0056ecf0 | EMU | c405f60 | G2-only objarray walk |
| 0x5705d0 | SendScreenShakeMessage | EMU | c504c40 | send factory: planted args → message ctor + queue; AddMessage stubbed by map name |
| 0x571a60 | CProjectileCircleOfDeath::sub_571A60 | EMU | c405f60 (+ IAT rand stub) | G2 source sprite (planted entry supplies derived stats); the body's rand draws come from a seedable IAT stub |
| 0x572080 | FUN_00572080 (two-line setter) | TRIVIAL | — | two field stores |
| 0x575cd0 | FUN_00575cd0 | NEEDS-FIXTURE | G3-AREA | representative of the 575cd0-575df0 quartet: resolves the sprite through a loaded area's lists |
| 0x575cf0 | FUN_00575cf0 | NEEDS-FIXTURE | cites row 0x575cd0 | same shape |
| 0x575dd0 | FUN_00575dd0 | NEEDS-FIXTURE | cites row 0x575cd0 | same shape |
| 0x575df0 | FUN_00575df0 | NEEDS-FIXTURE | cites row 0x575cd0 | same shape |
| 0x579b30 | CProjectile850D54::DeliverEffects | NEEDS-FIXTURE | G3-AREA | representative of the 579b30-579e50 quartet: radius walk over a loaded area from a projectile already in it |
| 0x579b40 | FUN_00579b40 | NEEDS-FIXTURE | cites row 0x579b30 | same shape |
| 0x579dc0 | FUN_00579dc0 | NEEDS-FIXTURE | cites row 0x579b30 | same shape |
| 0x579e50 | FUN_00579e50 | NEEDS-FIXTURE | cites row 0x579b30 | same shape |
| 0x57a530 | CProjectile850DDC::OnArrival | NEEDS-FIXTURE | G3-AREA | representative with 0x57a970: arrival effects against the loaded area |
| 0x57a970 | CProjectile850DDC::sub_88 | NEEDS-FIXTURE | cites row 0x57a530 | same shape |
| 0x57e860 | CProjectileSunrayX_Construct | EMU | cites row 0x535320 | ctor family: planted args + stubbed CRes SetResRef helpers; no decoding at construction |
| 0x5844e0 | CLUAConsole::EncodeCommandWord | EMU | c42aba0 | pure string transform on planted args — the encoder cases in tests/test_cluaconsole.cpp give the expected byte vectors |
| 0x586220 | GetSpellResrefEffects | EMU | cites row 0x54a510 | planted SPL blob (NOW-LAYOUT) + G2 game object |
| 0x5868e0 | FUN_005868e0 (Fireball ctor) | EMU | cites row 0x535320 | ctor family |
| 0x586d60 | Icewind586B70::sub_586D60 | EMU | c405f60 | sprites resolve through the landed objarray |
| 0x586f20 | Icewind586B70::sub_586F20 | EMU | cites row 0x586d60 | same shape |
| 0x59add0 | CGameRemoteObjectArray::~CGameRemoteObjectArray | TRIVIAL | — | compiler dtor freeing the planted buckets |
| 0x59b7a0 | CGameRemoteObjectArray::UnmarshalControlChanges | EMU | c511f40 | buffer-cursor decode on a planted packet; ChangeControl stubbed by map name |
| 0x5c9300 | CGameObjectArray::AnySpriteIsDiseased | EMU | c405f60 | scans the landed objarray's planted sprite entries for the disease flag |
| 0x5d1890 | CInfinity::SetDawn | TRIVIAL | — | two colour stores on planted this |
| 0x5d1a40 | CInfinity::SetDusk | TRIVIAL | — | same shape as 0x5d1890 |
| 0x6a5a10 | CGameAnimationTypeAmbientStatic::CGameAnimationTypeAmbientStatic | NEEDS-FIXTURE | G4-RES | ctor builds per-facing cells through the resource manager and master palette — needs planted CRes + a GetResObject stub |
| 0x6b0a00 | CGameAnimationTypeMonsterLarge::CGameAnimationTypeMonsterLarge | NEEDS-FIXTURE | cites row 0x6a5a10 | same resource-manager ctor shape |
| 0x6b23b0 | CGameAnimationTypeMonsterLarge16::CGameAnimationTypeMonsterLarge16 | NEEDS-FIXTURE | cites row 0x6a5a10 | same shape |
| 0x6b5d80 | FUN_006b5d80 | NEEDS-FIXTURE | G4-RES | reads the animation's decoded BAM cells — drivable only with planted resource blobs |
| 0x6c00d0 | CGameAnimationTypeMonsterLayeredSpell::~CGameAnimationTypeMonsterLayeredSpell | TRIVIAL | — | empty compiler dtor (the whole body) |
| 0x6c5fb0 | CGameAnimationTypeCharacter::CalculateFxRect | EMU | planted this (c504c40) | rect math over the planted stance/frame fields; no resource or engine state |
| 0x6c6320 | CGameAnimationTypeCharacter::ChangeDirection | EMU | planted this + stubbed cell methods | direction swap on a planted character animation; the per-cell callees stub by map name |
| 0x6e7df0 | CGameAnimationTypeMonsterIcewind::SetSequence | EMU | planted this (c504c40) | sequence-table pick on planted animation fields |
| 0x70f4f0 | CGameChunk_Construct | EMU | cites row 0x535d20 | G2 add (landed sentinels) + CGameObject ctor; AddToArea and the CRes Request/GetResObject callees stubbed by map name |
| 0x70f740 | FUN_0070f740 (one-line virtual) | TRIVIAL | — | single-line forward |
| 0x70f770 | FUN_0070f770 (member dtor) | TRIVIAL | — | compiler dtor over planted members |
| 0x70fa90 | FUN_0070fa90 (chunk render) | SKIP-OS | — | render lane |
| 0x70fcf0 | FUN_0070fcf0 | EMU | c405f60 | G2-only objarray walk |
| 0x70fd50 | FUN_0070fd50 (cloud explosion) | NEEDS-FIXTURE | G3-AREA | queries a loaded area plus objarray/data |
| 0x710000 | FUN_00710000 (member dtor) | TRIVIAL | — | compiler dtor |
| 0x710330 | FUN_00710330 (cloud piece render) | SKIP-OS | — | render lane |
| 0x710550 | FUN_00710550 | EMU | c405f60 | G2-only objarray walk |
| 0x7105b0 | FUN_007105b0 (cloud explosion render prep) | NEEDS-FIXTURE | G3-AREA | area plus video-mode global; the area is the missing capability |
| 0x711cb0 | FUN_00711cb0 (dtor) | TRIVIAL | — | compiler dtor |
| 0x712310 | FUN_00712310 | EMU | c405f60 | G2-only objarray walk |
| 0x75aac0 | CAIAction::CAIAction(SHORT, LONG) | TRIVIAL | — | field-init ctor on planted this |
| 0x784a50 | CResourceManager_B3AUTO_00784a50 | SKIP-OS | — | packs/unpacks directories through the engine file system |
| 0x789250 | CDimm::WriteResourceWithData | EMU | c504c40 (planted this + stubbed CRes::Write) | resref/format writes on a planted CDimm; the file-write tail stubs by map name |
| 0x789a20 | CResFile::GetCachingRequirement | SKIP-OS | — | CD-cache lane: the substantive arms need a CD drive; only the guard early-returns run without one |
| 0x789ce0 | CResFile::LoadCache | SKIP-OS | — | copies a CD-resident BIF into the cache — file-system lane, and the copy arms must never run against the install |
| 0x78a0f0 | CResFile::GetFileName | EMU | planted KEY entries (c504c40) | path-strip loop over a planted key table + planted this; failure arm from an out-of-range entry |
| 0x78c4f0 | CResCache::CopyFile | SKIP-OS | — | real BIF file copy into the cache |
| 0x792d40 | CVidFont::GetStringLength | EMU | c402940 (planted blob) | glyph-advance sum over a planted font's width table |
| 0x7ae010 | CVidCell::IsEndOfSequence | EMU | planted CVidCell (c504c40) | frame/sequence-count comparison on planted cell fields |
| 0x7b5550 | CWarp::TimerUpdate | EMU | c4a5c50 (list_init) | pump over a planted timer list; per-entry callees stub by map name |
| 0x7b6780 | CVidBlitter::CVidBlitter | TRIVIAL | — | field-init ctor (Soft flags, two DDSURFACEDESC blocks, row pointers) |
| 0x7c0e40 | CVidPoly::IsPtInPoly | EMU | c57f390 | pure point-in-polygon over planted args |
| 0x7ccb20 | CVidBitmap::BltBmp8To24 | SKIP-OS | — | pixel blit lane |
