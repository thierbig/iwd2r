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
