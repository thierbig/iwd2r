# Survey 101b: re-rating the 226 NEEDS-STATE/SKIP rows against today's emu harness

Input: `~/.local/share/iwd2r/driver-scripts/task-101-rows-b.tsv` — 226 rows that
docs/survey-203-emu*.md + docs/survey-emu-needstate.md rated NEEDS-STATE or SKIP.
Worktree p3-emu-c, branch `p3-emu-c` (base `first`). SURVEY ONLY — no src/cases/evidence edits.

Re-rate against the harness as it stands (481 cases in tools/emu/cases). Landed since the
203 surveys: planted globals resolved from the build map, PDB layout offsets
(layout.our_offsets / nested_offset), live CGameObjectArray GetShare/GetDeny sentinels
(c405f60 fixture), CString/CVariable fixtures, std::list sentinels (`list_init`),
interlocked/strstr stubs, mini-vtables — and, not in that list but landed:
CDimm::GetResObject stubbed by map name over g_pChitin+0x542 (c40a280, the G4-RES fixture).

Verdicts: EMU / TRIVIAL / NEEDS-FIXTURE(<what>) / SKIP-MP (ADR 0002) / SKIP-OS /
SKIP-COVERED (named engine test or case) / BART. "Old" = the row's line in the earlier
survey docs (found by grep); "no old line" = the row never appeared in those tables.

cNetwork-session guard representative: **0x430BE0 OnObjectControlRequest** — every
CBaldurMessage send/receive row below guards on the chitin cNetwork bytes +0x1032
(m_bConnectionEstablished) / +0x1033 (m_bIsHost); in single player those are never set,
so the passing-guard body is dead under ADR 0002 → SKIP-MP. Where a Catch2 test drives
the guards/wire bytes the test is named too.

| 0x4026b0 | CResStore::Demand | SKIP-COVERED | tests/test_rest_store.cpp [store][data] | signature check ('STOR'/'STOO' V9.0) pinned by the store test; drivable in principle (c40a280 GetResObject/CRes-blob shape) but already pinned |
| 0x402760 | CResDLG::Demand | SKIP-COVERED | tests/test_dialog.cpp [dialog][data] | same shape as 0x4026b0 ('DLG ' V1.0); dialog-load test pins it |
| 0x409090 | CAIAction::CAIAction | SKIP-COVERED | tests/test_ai.cpp (copy ctor copies all three specific ids) | copy ctor of plain members + CStrings; test pins the id copies (incl. the m_specificID3 fix); CString fixtures would make it EMU but it is covered |
| 0x40f940 | CResRef::operator== | TRIVIAL | clone a pure-args u32-return case (trivial bulk lane) | 8-byte two-dword compare, no callees; ≤12 bytes; no old line |
| 0x40fa30 | CAIResponseSet::CAIResponseSet | SKIP-COVERED | tests/test_ai_script.cpp [ai] | vtable + CPtrList_Construct(10) + zero field; covered |
| 0x40fad0 | CResHelper_Construct | SKIP-COVERED | src/CRes.h:85 template (84n survey) | inlined into CScreenWorld::DeleteArea everywhere; standalone COMDAT unused, no standalone port |
| 0x425fb0 | CBaldurChitin::SynchronousUpdate | SKIP-OS | — | main-loop pump: vidmode sync, CVidBlitter::Reset, timing; ours adds replay hooks by design so the sides diverge anyway; no old line |
| 0x42df50 | CBaldurMessage::DemandCharacterSlotUpdate | SKIP-MP | tests/test_network.cpp | session +0x1032 guard + GetPlayerName + SendSpecificMessage; unchanged (203-emu-2: SKIP, test-covered) |
| 0x430720 | CBaldurMessage::ObjectControlSuggestion | SKIP-MP | tests/test_network.cpp | session+host guards + GetShare + two listed players; unchanged (203-emu-2: SKIP) |
| 0x430910 | CBaldurMessage::OnObjectControlSuggest | SKIP-MP | tests/test_message_object.cpp [msg][network] | session guard + CGameRemoteObjectArray::Find; no old line |
| 0x430be0 | CBaldurMessage::OnObjectControlRequest | SKIP-MP | tests/test_message_object.cpp | representative: session+host guards then ChangeControl; SP-dead; no old line |
| 0x430c50 | CBaldurMessage::ObjectControl | SKIP-MP | tests/test_ui_misc.cpp [uimisc][msg][data] | session+host+party guards + MarshalControlChanges + SendSpecificMessage; unchanged (203-emu-2: SKIP) |
| 0x430d40 | CBaldurMessage::OnObjectControl | SKIP-MP | tests/test_message_object.cpp | session+host guards + UnmarshalControlChanges; no old line |
| 0x431020 | CBaldurMessage::OnObjectControlStatus | SKIP-MP | tests/test_message_object.cpp | session+host guards + Find/GetShare + OBJECT/68 answer; unchanged (203-emu-2: SKIP) |
| 0x4324e0 | CBaldurMessage::OnCharacterPartyOrderRequest | SKIP-MP | tests/test_network.cpp | host+session guards + ApplyPartyRoster; unchanged (203-emu-2: SKIP) |
| 0x433310 | CBaldurMessage::RemoveSignalsFromQueue | SKIP-COVERED | tests/test_save_load.cpp [msg][data] | local signal-queue compaction vs 0xFF senders, no callees, no session; no old line |
| 0x434eb0 | CBaldurMessage::ChapterAnnounceStatus | SKIP-MP | tests/test_network.cpp | session+host guards; SPEC_MSG CHAPTER/97 wire bytes read by the test; no old line |
| 0x435150 | CBaldurMessage::SendMapWorldStartRequest | SKIP-MP | tests/test_network.cpp | all three guards + wire bytes pinned by the test; unchanged (203-emu-4: SKIP) |
| 0x435360 | CBaldurMessage::SendMapWorldCancelRequestToServer | SKIP-MP | tests/test_network.cpp | session + not-host guards + SendSpecificMessage; unchanged (203-emu-2: SKIP) |
| 0x435470 | CBaldurMessage::OnMapWorldCancelRequest | SKIP-MP | tests/test_network.cpp (guards) | MP-only handler, needs live CScreenWorldMap; exemption says so verbatim; no old line |
| 0x4355f0 | CBaldurMessage::OnMapWorldAnnounceStatus | SKIP-MP | tests/test_network.cpp (guards) | MP-only; StartWorldMap/StopWorldMap need the live world-map screen; no old line |
| 0x436440 | CBaldurMessage::OnRestRequestToServer | SKIP-MP | tests/test_network.cpp (guards) | MP-only host rest: CScreenWorld::StartRestMultiplayerHost; no old line |
| 0x436610 | CBaldurMessage::OnRestAnnounce | SKIP-MP | tests/test_network.cpp (guards) | MP-only rest announce (client-side guard shape); no old line |
| 0x436b60 | CBaldurMessage::OnMovieAnnounce | SKIP-MP | tests/test_network.cpp (guards) | MP-only movie announce; no old line |
| 0x436df0 | CBaldurMessage::SendReformPartyAnnounceStatus | SKIP-MP | tests/test_network.cpp wire-byte pins | MP reform-party send; unchanged (203-emu-2: SKIP) |
| 0x436ef0 | CBaldurMessage::OnReformPartyAnnounce | SKIP-MP | tests/test_network.cpp (guards) | MP-only handler (session+host guards), CheckEnableLeftPanel on live UI; no old line |
| 0x437050 | CBaldurMessage::OnWeatherBroadcast | SKIP-MP | tests/test_network.cpp (guards) | MP-only weather broadcast → CWeather::SetCurrentWeather; no old line |
| 0x4371b0 | CBaldurMessage::OnTimeSynchBroadcast | SKIP-MP | tests/test_network.cpp (guards) | MP-only time synch → CTimerWorld::CheckForTriggerEventPast; no old line |
| 0x437390 | CBaldurMessage::OnTimeChangeToServer | SKIP-MP | tests/test_network.cpp (guards) | MP-only time change → CTimerWorld::AdvanceCurrentTime; no old line |
| 0x437d20 | CBaldurMessage::OnLeaveAreaLuaCancel | SKIP-MP | tests/test_network.cpp (guards) | exemption: "only a network client gets" the message; SP-dead per ADR 0002; no old line |
| 0x4381c0 | CBaldurMessage::SendLeaveAreaLuaPanic | SKIP-MP | tests/test_network.cpp | first guard m_bConnectionEstablished; unchanged (203-emu-4: SKIP, dead in SP) |
| 0x438f40 | CBaldurMessage::OnLeaveAreaNameCancel | SKIP-MP | tests/test_network.cpp (guards) | client-only LEAVEAREANAME permit reply; no old line |
| 0x43b380 | CBaldurMessage::OnDeleteAreaResult | SKIP-MP | tests/test_sp_host.cpp (guards) | host-only DELETEAREA 114 vote; exemption cites ADR 0002 directly; no old line |
| 0x43b4c0 | CBaldurMessage::GetDeleteAreaString | SKIP-COVERED | tests/test_sp_host.cpp [sp-host][data] | poll-string engine state; poll checks covered; no old line |
| 0x43b780 | CBaldurMessage::CancelDeleteAreaPoll | SKIP-COVERED | tests/test_sp_host.cpp [sp-host][data] | host-pair guard + ballot reset ported; test pins it; no old line |
| 0x43b980 | CBaldurMessage::DeleteAreaBallotResult | SKIP-COVERED | tests/test_sp_host.cpp [sp-host][data] | ballot state + GetPlayerID; test pins it; no old line |
| 0x43c4a0 | CBaldurMessage::HandleBlockingMessages | SKIP-COVERED | tests/test_message_character_update.cpp | poll loop with a queued MG frame; unchanged (203-emu-4: SKIP) |
| 0x43dc40 | CBaldurMessage::OnDemandCharacterUpdate | SKIP-MP | tests/test_message_character_update.cpp | live MP session + object/remote arrays; no old line |
| 0x43de50 | CBaldurMessage::OnCharacterUpdate | SKIP-MP | tests/test_message_character_update.cpp | live session + remote mapping + GetDeny sprite; no old line |
| 0x43e060 | CMessageDisplayText::GetMsgSubType | SKIP-COVERED | oracle case messages-43E060 | constant return (BYTE 0x84CEE7 = 16); an oracle case already compares it; unchanged (203-emu-4: SKIP) |
| 0x43f900 | FUN_0043f900 (CBaldurProjector subtitle teardown) | SKIP-OS | — | releases through pVidMode->pSurfaces[8] (DirectDraw surface); semantics pinned by tests/test_projector.cpp; no old line |
| 0x453490 | CMessageSaveGame::CMessageSaveGame | SKIP-COVERED | tests/test_save_screens.cpp | 3-arg store ctor; covered; no old line |
| 0x453510 | CMessage95::GetCommType | SKIP-COVERED | tests/test_message_link_95.cpp | one-line getter pinned through CMessage95; unchanged (203-emu-4: SKIP) |
| 0x45b290 | sub_45B290 (strcmp wrapper) | SKIP-COVERED | tests for EvaluateStatusTrigger arms 0x40B5/B6/B7 | two-line strcmp helper of covered callers; strstr/strcmp stubs exist so it would be EMU, but covered; no old line |
| 0x45c290 | CGameAIBase::sub_45C290 | SKIP-COVERED | tests for the calling arms (SetTargetObject path) | share resolve + SetTargetObject; covered; no old line |
| 0x45d560 | CGameAIBase::GetReaction | BART | CInfGame::GetRuleTables (+0x1C54) + GetReputation | reads CInfGame rule tables/reputation as its main input (C2DArray::GetAtLong); no old line |
| 0x45fed0 | CGameAIBase::StartTimer | SKIP-COVERED | tests/test_ai.cpp [ai][data] | timer-list AddTail; scripts using it run under the test; no old line |
| 0x464eb0 | CGameAIBase::GiveItemCreate | SKIP-COVERED | tests/test_combat.cpp | driven end-to-end; unchanged (203-emu-4: SKIP) |
| 0x466750 | CGameAIBase_MultiPlayerSync | SKIP-MP | — | MP only, ACTION_DONE in single player (exemption states it); no old line |
| 0x466910 | CGameAIBase::LeaveAreaLUAPanic | SKIP-MP | connected-branch test pins both arms | connected branch needs an established session; no old line |
| 0x46bad0 | FUN_0046bad0 (CGameArea target search) | SKIP-COVERED | tests/test_combat.cpp | needs sorted sprite list + visibility map; test pins it; unchanged (203-emu-4: SKIP) |
| 0x475870 | CGameArea::OnActionButtonClickTravel | SKIP-COVERED | tests/test_ui_misc.cpp [uimisc][travel] | drives it; unchanged (203-emu-4: SKIP) |
| 0x47bfa0 | CGameContainer::CGameContainer | SKIP-COVERED | tests/test_creature_render.cpp | pile search-square + AR1000 polygon pins; unchanged (203-emu-4: SKIP) |
| 0x47f580 | CGameContainer_Render | SKIP-OS | — | USER32 rects + visibility map + blit path; shim-surface pin tests/test_creature_render.cpp; unchanged (203-emu-4: SKIP) |
| 0x480760 | CGameContainer::PlaceItemInBlankSlot | SKIP-COVERED | tests/test_gam.cpp | compress-flag case covers slot fill + inlined CMessageContainerAddItem ctor; unchanged (203-emu-4: SKIP) |
| 0x480c00 | CGameContainer::MarshalMessage | SKIP-COVERED | tests/test_ui_misc.cpp [uimisc][container] | container record build; unchanged (203-emu-4: SKIP) |
| 0x481a10 | CGameContainer_FillPoly | SKIP-OS | — | CInfinity::FXBlt/FXPrep/FXLock blit path; shim-surface pin tests/test_creature_render.cpp; unchanged (203-emu-4: SKIP) |
| 0x481c50 | CGameContainer::CountItemExcept | NEEDS-FIXTURE | — | plain item-list walk + resref compare, but callers (six 0x453840 container arms) unported; needs planted container with items; no old line |
| 0x481d30 | CGameContainer::DropInventoryEXExclude | NEEDS-FIXTURE | — | same container-with-items family as 0x481c50; caller is ExecuteAction case-278 container branch (no capture); no old line |
| 0x482040 | CGameContainer::SpellHitEffect | NEEDS-FIXTURE | — | same family as 0x481c50; caller is ExecuteAction case-290 container branch (no capture); no old line |
| 0x4839f0 | CGameDialogSprite::StartDialog | SKIP-COVERED | tests/test_dialog.cpp [dialog][data] | Hedron conversation drives it; unchanged (203-emu-4: SKIP) |
| 0x4c80e0 | CGameObject::FloatText | SKIP-COVERED | tests/test_sprite_actions.cpp | text object over speaker; unchanged (203-emu-4: SKIP) |
| 0x4ccab0 | CGameTrigger::CGameTrigger | SKIP-COVERED | tests/test_sprite_actions.cpp | AR1000 trigger DoAIUpdate + script-name pins; unchanged (203-emu-4: SKIP) |
| 0x4cecb0 | CGameTrigger::IsOverActivate | SKIP-COVERED | tests/test_creature_render.cpp | "creature inside a travel region sets it off"; pure PtInRect/IsPtInPoly body; no old line |
| 0x4ced10 | CGameTrigger::OnActionButton | SKIP-COVERED | tests/test_ui_misc.cpp [uimisc][travel] | region click → group actions; unchanged (203-emu-4: SKIP) |
| 0x4cfa60 | FUN_004cfa60 (CGameTrigger::Render) | SKIP-OS | — | OutlinePoly/PackColor render; shim-surface pin tests/test_creature_render.cpp; unchanged (203-emu-2: SKIP, covered by test_creature_render) |
| 0x4d0520 | GameSpyRc4KeySchedule | SKIP-COVERED | tests/test_gamespy.cpp | pure key schedule, pinned through the validate answer; dead servers/ADR 0002; no old line |
| 0x4d05a0 | GameSpyRc4Crypt | SKIP-COVERED | tests/test_gamespy.cpp | pure stream step, pinned; no old line |
| 0x4d0680 | GameSpyDecode6Bits | SKIP-COVERED | tests/test_gamespy.cpp | pure 3→4-byte unpack, pinned; would also be a trivial EMU, but covered; no old line |
| 0x4d06d0 | GameSpyEncode6Bits | SKIP-COVERED | tests/test_gamespy.cpp | pure digit table, pinned; no old line |
| 0x4d0930 | CGameSpy::CGameSpy | SKIP-COVERED | tests/test_gamespy.cpp | heartbeat state it leaves; no old line |
| 0x4d0960 | CGameSpy::~CGameSpy | SKIP-COVERED | tests/test_gamespy.cpp | WSACleanup-when-started guard checked; no old line |
| 0x4d2310 | CGameSpy::sub_4D2310 | SKIP-COVERED | tests/test_gamespy.cpp | socket closes recorded through the fake table; no old line |
| 0x4f5bf0 | CMessage112::CMessage112 | SKIP-MP | tests/test_message_112.cpp | only the receive dispatcher's network branch + omitted MP send branch construct it (ADR 0002); no old line |
| 0x4f6170 | CMessage51::CMessage51 | SKIP-MP | tests/test_message_51.cpp | unreachable in SP — dispatcher network branch omitted (ADR 0002); no old line |
| 0x4f68a0 | CMessage83::CMessage83 | SKIP-COVERED | tests/test_network.cpp (83/84 round-trip) | ctor pinned by the round-trip test; live use needs a session; no old line |
| 0x4f6920 | CMessage84::CMessage84 | SKIP-COVERED | tests/test_network.cpp (83/84 round-trip) | same as 0x4f68a0; no old line |
| 0x4f69b0 | CMessageProjectileTrailingVFX::CMessageProjectileTrailingVFX | SKIP-COVERED | tests/test_projectile.cpp | trivial field-copy ctor, exercised by the message test; no old line |
| 0x4f6c90 | CMessageChapterDone::CMessageChapterDone | SKIP-COVERED | tests/test_message_chapter_done.cpp | alongside 0x514360; no old line |
| 0x4f6e50 | CMessageStoreMarkup::CMessageStoreMarkup | SKIP-COVERED | class evidence 515BA0/515C50 | construction already ported + covered; live store announce needs a session; no old line |
| 0x4f7110 | CMessageHandler::PostAsynchronousUpdate | SKIP-MP | — | multiplayer-hosting-only path, unreachable in SP (ADR-0002); no old line |
| 0x4f9150 | CMessageAddItem::Run | SKIP-COVERED | tests/test_combat.cpp | needs sprite + handler, checked; no old line |
| 0x4fb800 | CMessageContainerItems::UnmarshalMessage | SKIP-COVERED | tests/test_message_container.cpp [msg][data] | sparse-list decode + unresolved-target quirk driven; no old line |
| 0x4fe3d0 | CMessageEnterDialogMode::MarshalMessage | SKIP-COVERED | tests/test_message_dialog_store.cpp [msg] | body driven; SP never sends it (ADR 0002); no old line |
| 0x4fe500 | CMessageEnterDialogMode::UnmarshalMessage | SKIP-COVERED | tests/test_message_dialog_store.cpp [msg] | decode + unresolved-target quirk driven; no old line |
| 0x500960 | CMessageSpellHitEffectSecondaryProjectile::CMessageSpellHitEffectSecondaryProjectile | SKIP-COVERED | tests/test_projectile.cpp round-trip | pins ctor type+1 store and seven wire fields; unchanged (203-emu-4: SKIP) |
| 0x500bb0 | CMessageSpellHitEffectSecondaryProjectile::UnmarshalMessage | SKIP-COVERED | tests/test_projectile.cpp round-trip | stages a remote-array entry, Marshal→Unmarshal; no old line |
| 0x500ce0 | CMessageSpellHitEffectSecondaryProjectile::Run | SKIP-COVERED | tests/test_projectile.cpp "Run fires its decoded projectile" | staged party sprite; no old line |
| 0x500e10 | CMessageInsertAction::MarshalMessage | SKIP-COVERED | tests/test_message_action_codec.cpp [msg] | marshal driven; SP send branch omitted (ADR 0002); no old line |
| 0x502570 | CMessageInsertResponse::Run | SKIP-COVERED | tests/test_dialog.cpp [dialog][data] | through the message handler; unchanged (203-emu-4: SKIP) |
| 0x504070 | CMessageRemoveItem::MarshalMessage | SKIP-COVERED | action 223 test [ai][data] | exercised with a party member; unchanged (203-emu-4: SKIP) |
| 0x504250 | CMessageRemoveItem::Run | SKIP-COVERED | action-223 message test (tests/test_sprite*) | needs live sprite + equipment + screens; unchanged (203-emu-4: SKIP) |
| 0x506000 | CMessageSetDialogWait::MarshalMessage | SKIP-COVERED | tests/test_message_set_dialog.cpp [msg] | SP never sends; body driven; unchanged (203-emu-2: SKIP) |
| 0x5061d0 | CMessageSetDialogWait::UnmarshalMessage | SKIP-COVERED | tests/test_message_set_dialog.cpp [msg] | rejection rules + round trip driven; no old line |
| 0x50a820 | FUN_0050a820 (variable message Run) | SKIP-COVERED | SetGlobal/IncrementGlobal script tests | runs the variable message; no old line |
| 0x50b9a0 | CMessageSpriteEquipment::UnmarshalMessage | SKIP-MP | native hand-built-record test | only caller is AsynchronousUpdate subtype-55, needs connected provider (ADR 0002); no old line |
| 0x50bbc0 | CMessageSpriteEquipment::Run | SKIP-MP | native hand-built-record test | receive handler, connected provider only (ADR 0002); no old line |
| 0x50c550 | CMessageSpriteUpdate::MarshalMessage | SKIP-MP | native round trips through the ported decoder | only caller is the omitted network send path (ADR 0002); no old line |
| 0x5117f0 | CMessage83::UnmarshalMessage | SKIP-COVERED | tests/test_network.cpp round-trip | mapped + unknown pairs pinned; live session not driven; no old line |
| 0x511950 | CMessage83/84::Run | SKIP-COVERED | tests/test_network.cpp round-trip | deny/release body exercised; live dispatch needs a session; no old line |
| 0x511ba0 | CMessage84::UnmarshalMessage | SKIP-COVERED | tests/test_network.cpp round-trip | same as 0x5117f0; no old line |
| 0x512ac0 | CMessage95::MarshalMessage | SKIP-COVERED | tests/test_message_link_95.cpp | both share outcomes + 16-byte wire order; no old line |
| 0x512c80 | CMessage95::UnmarshalMessage | SKIP-COVERED | tests/test_message_link_95.cpp | both unknown-id arms + codec round trip; no old line |
| 0x512d50 | CMessage95::Run | SKIP-COVERED | tests/test_message_link_95.cpp | both guards, type checks, registry call, denies; no old line |
| 0x514360 | CMessageChapterDone::UnmarshalMessage | SKIP-COVERED | tests/test_message_chapter_done.cpp | resolve/reject arms + round trip; unchanged (203-emu-4: SKIP) |
| 0x5143d0 | CMessageChapterDone::Run | SKIP-COVERED | tests/test_message_chapter_done.cpp | alongside 0x514360; no old line |
| 0x514f00 | CMessage120::Run | SKIP-MP | native stub-network test | host-only: body returns unless GetSessionHosting() (ADR 0002); test pins it; no old line |
| 0x515ba0 | CMessageStoreMarkup::MarshalMessage | SKIP-COVERED | tests/test_ai.cpp [ai][data] session test | pins store resref + three markups + subtype 108; no old line |
| 0x515c50 | CMessageStoreMarkup::UnmarshalMessage | SKIP-COVERED | tests/test_ai.cpp [ai][data] session test | inverse of 0x515BA0 on the same built message; no old line |
| 0x518560 | CMultiplayerSettings::sub_518560 | SKIP-COVERED | unit test of 0x437950 | six-slot viewed-character byte count; unchanged (203-emu-4: SKIP) |
| 0x51c330 | FUN_0051c330 | SKIP-COVERED | tests/test_visual_projectiles.cpp [visualprojectile] | needs object array + area; no old line |
| 0x51c6e0 | FUN_0051c6e0 | SKIP-COVERED | tests/test_visual_projectiles.cpp [visualprojectile] | rand counts pinned; no old line |
| 0x51cc00 | FUN_0051cc00 | SKIP-OS | — | rendering into shim surfaces (test_visual_projectiles.cpp pins it); no old line |
| 0x51eaf0 | CProjectile_DecodeProjectile | NEEDS-FIXTURE | — | partial port, builds engine classes for every hit; needs G4-RES planted projectile BAM/palette blobs; no old line |
| 0x52a1a0 | CProjectile::DeliverEffects | NEEDS-FIXTURE | — | needs a target sprite + message-handler queue (G2 landed, handler fixture missing); no old line |
| 0x52b150 | FUN_0052b150 | SKIP-COVERED | tests/test_visual_projectiles.cpp [visualprojectile] | master palette bitmap; no old line |
| 0x52b190 | FUN_0052b190 | SKIP-OS | — | rendering into shim surfaces (test pins it); no old line |
| 0x530010 | CProjectile84DE94::Fire | SKIP-COVERED | tests/test_visual_projectiles.cpp searing light | unchanged (203-emu-2: SKIP) |
| 0x530300 | FUN_00530300 | SKIP-COVERED | tests/test_visual_projectiles.cpp SPBOOM | unchanged (203-emu-2: SKIP) |
| 0x530510 | FUN_00530510 | SKIP-COVERED | tests/test_visual_projectiles.cpp PlayAt | unchanged (203-emu-4: SKIP) |
| 0x5348c0 | CProjectileShaft_Construct | SKIP-COVERED | tests/test_visual_projectiles.cpp [visualprojectile] | BAM + master palette; no old line |
| 0x535100 | CProjectileShaft_Fire | SKIP-COVERED | tests/test_visual_projectiles.cpp Fire | unchanged (203-emu-4: SKIP) |
| 0x535320 | FUN_00535320 | SKIP-COVERED | tests/test_visual_projectiles.cpp | DDoorH BAMs via shims; unchanged (203-emu-4: SKIP) |
| 0x5357b0 | FUN_005357b0 | SKIP-COVERED | tests/test_visual_projectiles.cpp [visualprojectile] | DDoorH BAMs + area; no old line |
| 0x535a40 | FUN_00535a40 | SKIP-OS | — | rendering into shim surfaces (test pins it); no old line |
| 0x535d20 | FUN_00535d20 | SKIP-COVERED | tests/test_visual_projectiles.cpp [visualprojectile] | object array + target in area; no old line |
| 0x535f20 | FUN_00535f20 | SKIP-COVERED | tests/test_visual_projectiles.cpp [visualprojectile] | BAM + palette bitmaps; no old line |
| 0x536380 | FUN_00536380 | SKIP-COVERED | tests/test_visual_projectiles.cpp [visualprojectile] | object array + area; no old line |
| 0x5363f0 | FUN_005363f0 | SKIP-OS | — | rendering into shim surfaces (test pins it); no old line |
| 0x5366f0 | FUN_005366f0 | SKIP-COVERED | tests/test_visual_projectiles.cpp [visualprojectile] | object array + target in area; no old line |
| 0x536f40 | CProjectile::CompressTime | NEEDS-FIXTURE | — | WSO-imported body never exercised; needs a planted projectile with animation-timing fields; no old line |
| 0x537010 | std::set<LONG>::_Tree ctor (type-210 carrier) | TRIVIAL | clone a pure-args case | constant nil-sentinel init (G9-STL family); changed — old 203-emu-4 SKIP "STL helper", G9 landed since |
| 0x54a510 | CSpell_DecodeEffect | SKIP-COVERED | [spell][data] Catch2 test | needs loaded SPL + sprite; no old line |
| 0x54d5a0 | CSwitchCDStatus::Update | SKIP-COVERED | tests/test_gam.cpp [data] | resource branches driven; draw arm needs a video surface; no old line |
| 0x5525c0 | CVisibilityMap::GetSubTileCode | SKIP-COVERED | tests/test_vid.cpp sub_tile_code | reads only the visibility map; no old line |
| 0x557c30 | CRainStorm::GenerateDrops | SKIP-COVERED | tests/test_ui_misc.cpp rain drop | height-before-width rand pin; no old line |
| 0x557fc0 | CSnowStorm::AsynchronousUpdate | SKIP-COVERED | tests/test_ui_misc.cpp melted flake | visible area + world timer; no old line |
| 0x5581b0 | CSnowStorm::GenerateFlakes | SKIP-COVERED | tests/test_ui_misc.cpp snow flake | height-before-width rand pin; no old line |
| 0x558310 | CSnowStorm::Render | SKIP-OS | — | back-buffer draw; pin tests/test_creature_render.cpp scaled snow colour; unchanged (203-emu-2: SKIP) |
| 0x558960 | CWorldMap::SetResRef | SKIP-COVERED | tests/test_save_load.cpp [worldmap][data] | WORLDMAP read/write byte-identical; unchanged (203-emu-4: SKIP) |
| 0x558f40 | FUN_00558f40 (world map write) | SKIP-COVERED | tests/test_save_load.cpp [worldmap][data] | CRes::Write byte-identical pin; no old line |
| 0x559b40 | FUN_00559b40 | SKIP-COVERED | tests/test_screens_items.cpp [worldmap][data] | no old line |
| 0x55cd70 | FUN_0055cd70 | SKIP-COVERED | tests/test_visual_projectiles.cpp Fireball | no old line |
| 0x55d260 | FUN_0055d260 (one-line forward) | SKIP-COVERED | tests/test_visual_projectiles.cpp | no old line |
| 0x55d2a0 | CGameAnimationTypeEffect::IsMirroring | SKIP-COVERED | tests/test_visual_projectiles.cpp | one-line comparison, run by the test; no old line |
| 0x55d2e0 | FUN_0055d2e0 (member dtor) | SKIP-COVERED | tests/test_visual_projectiles.cpp | no old line |
| 0x55d3a0 | FUN_0055d3a0 | SKIP-COVERED | tests/test_visual_projectiles.cpp Fireball | no old line |
| 0x55d690 | FUN_0055d690 | SKIP-OS | — | Fireball render path (pin test_visual_projectiles); no old line |
| 0x55d800 | FUN_0055d800 (one-line setter) | SKIP-COVERED | tests/test_visual_projectiles.cpp | no old line |
| 0x55d810 | FUN_0055d810 | SKIP-OS | — | piece draws (pin test_visual_projectiles); no old line |
| 0x56d730 | FUN_0056d730 | SKIP-OS | — | render function (Fireball renders pin it); no old line |
| 0x56d9b0 | FUN_0056d9b0 | SKIP-COVERED | tests/test_visual_projectiles.cpp | object array; no old line |
| 0x56da10 | TString::Delete | SKIP-COVERED | tests/test_tstring.cpp | range/clamp/throw/empty/detach paths pinned in-tree; no old line |
| 0x56df00 | FUN_0056df00 | SKIP-COVERED | tests/test_visual_projectiles.cpp Fireball | area + data + object array; no old line |
| 0x56e280 | FUN_0056e280 | SKIP-COVERED | tests/test_visual_projectiles.cpp Fireball | area + data + object array; no old line |
| 0x56e580 | FUN_0056e580 (points dtor) | SKIP-COVERED | tests/test_visual_projectiles.cpp | last ember deletes the points; no old line |
| 0x56ea90 | FUN_0056ea90 | SKIP-OS | — | render function (Fireball renders pin it); no old line |
| 0x56ecf0 | FUN_0056ecf0 | SKIP-COVERED | tests/test_visual_projectiles.cpp | object array; no old line |
| 0x5705d0 | SendScreenShakeMessage | SKIP-COVERED | tests/test_projectile.cpp | send factory builds + queues the message; exe caller 0x575C99 unported (note); no old line |
| 0x571a60 | CProjectileCircleOfDeath::sub_571A60 | SKIP-COVERED | tests/test_visual_projectiles.cpp | draws + budget pinned; no old line |
| 0x572080 | FUN_00572080 (two-line setter) | SKIP-COVERED | tests/test_visual_projectiles.cpp | SetTravelAnimation; unchanged (203-emu-2: SKIP) |
| 0x575cd0 | FUN_00575cd0 | SKIP-COVERED | tests/test_effects_iwd.cpp | sprite in a loaded area; no old line |
| 0x575cf0 | FUN_00575cf0 | SKIP-COVERED | tests/test_effects_iwd.cpp | same shape as 0x575cd0; no old line |
| 0x575dd0 | FUN_00575dd0 | SKIP-COVERED | tests/test_effects_iwd.cpp | same shape as 0x575cd0; no old line |
| 0x575df0 | FUN_00575df0 | SKIP-COVERED | tests/test_effects_iwd.cpp | same shape as 0x575cd0; no old line |
| 0x579b30 | CProjectile850D54::DeliverEffects | SKIP-COVERED | tests/test_projectile.cpp | projectile in a loaded area; no old line |
| 0x579b40 | FUN_00579b40 | SKIP-COVERED | tests/test_projectile.cpp | same family as 0x579b30; no old line |
| 0x579dc0 | FUN_00579dc0 | SKIP-COVERED | tests/test_projectile.cpp | same family as 0x579b30; no old line |
| 0x579e50 | FUN_00579e50 | SKIP-COVERED | tests/test_projectile.cpp | same family as 0x579b30; no old line |
| 0x57a530 | CProjectile850DDC::OnArrival | SKIP-COVERED | tests/test_projectile.cpp | same family as 0x579b30; no old line |
| 0x57a970 | CProjectile850DDC::sub_88 | SKIP-COVERED | tests/test_projectile.cpp | same family as 0x579b30; no old line |
| 0x57cac0 | FUN_0057cac0 (850F9C ctor) | NEEDS-FIXTURE | — | needs CVidCell + CSound fixtures; no old line |
| 0x57e860 | CProjectileSunrayX_Construct | SKIP-COVERED | tests/test_visual_projectiles.cpp + tests/test_effects_iwd.cpp | game data + area; no old line |
| 0x57ed30 | FUN_0057ed30 | SKIP-OS | — | sunray render (pin test_visual_projectiles); no old line |
| 0x5820b0 | CProjectileWallOfMoonlight::OnArrival | NEEDS-FIXTURE | tests/test_wall_projectile.cpp pins parts | full oracle needs an install-built wall projectile + live CSound mixer/area (G4-RES now covers the res side, CSound remains); no old line |
| 0x5844e0 | EncodeCommandWord | SKIP-COVERED | tests/test_cluaconsole.cpp encoder cases | pure string transform, returned bytes pinned; no old line |
| 0x586220 | GetSpellResrefEffects | SKIP-COVERED | [spell][data] Catch2 test | needs a loaded SPL anyway; unchanged (203-emu-4: SKIP) |
| 0x5868e0 | FUN_005868e0 (ctor) | SKIP-COVERED | tests/test_visual_projectiles.cpp Fireball | no old line |
| 0x586d60 | Icewind586B70::sub_586D60 | SKIP-COVERED | tests/test_effects_save.cpp | needs sprites; no old line |
| 0x586f20 | Icewind586B70::sub_586F20 | SKIP-COVERED | tests/test_effects_save.cpp | needs sprites; no old line |
| 0x59add0 | CGameRemoteObjectArray::~CGameRemoteObjectArray | SKIP-COVERED | tests/test_message_object.cpp buckets + suite shutdown | no old line |
| 0x59b7a0 | CGameRemoteObjectArray::UnmarshalControlChanges | SKIP-COVERED | tests/test_message_object.cpp [msg][network] | poison-byte block + ChangeControl resolution; no old line |
| 0x5c9300 | CGameObjectArray::AnySpriteIsDiseased | SKIP-COVERED | tests/test_rest_store.cpp [rest][data] | no old line |
| 0x5d1890 | CInfinity::SetDawn | SKIP-COVERED | tests/test_vid.cpp dawn_and_dusk | no old line |
| 0x5d1a40 | CInfinity::SetDusk | SKIP-COVERED | tests/test_vid.cpp dawn_and_dusk | no old line |
| 0x6a5a10 | CGameAnimationTypeAmbientStatic::CGameAnimationTypeAmbientStatic | SKIP-COVERED | tests/test_creature_render.cpp (cow) | cell pointers per facing + drawn; no old line |
| 0x6ac310 | CGameAnimationTypeMonster::Render | SKIP-OS | — | shim-surface pixels + AR1000 world shot pin (test_creature_render); no old line |
| 0x6b03e0 | CGameAnimationTypeMonsterOld_Render | SKIP-OS | — | shim-surface pin (test_creature_render); no old line |
| 0x6b0a00 | CGameAnimationTypeMonsterLarge::CGameAnimationTypeMonsterLarge | SKIP-COVERED | the 12OGR construction data test | resource manager + master palette; no old line |
| 0x6b23b0 | CGameAnimationTypeMonsterLarge16::CGameAnimationTypeMonsterLarge16 | SKIP-COVERED | tests/test_creature_render.cpp (wyvern) | no old line |
| 0x6b5d80 | FUN_006b5d80 | SKIP-COVERED | tests/test_creature_render.cpp | files/sequence each direction picks; no old line |
| 0x6b71f0 | CGameAnimationTypeMonsterMulti::Render | SKIP-OS | — | shim-surface pin (test_creature_render); no old line |
| 0x6c00d0 | CGameAnimationTypeMonsterLayeredSpell::~CGameAnimationTypeMonsterLayeredSpell | SKIP-COVERED | tests/test_creature_render.cpp construct/destroy cycle | empty-body compiler dtor; no old line |
| 0x6c3910 | CGameAnimationTypeMonsterAnkheg::Render | SKIP-OS | — | shim-surface pin (test_creature_render); no old line |
| 0x6c5fb0 | CGameAnimationTypeCharacter::CalculateFxRect | SKIP-COVERED | tests/test_sprite_actions.cpp (stance/READY inputs) | no direct input/output pair; inputs covered; no old line |
| 0x6c6320 | CGameAnimationTypeCharacter::ChangeDirection | SKIP-COVERED | tests/test_gam.cpp | needs a helmeted character sprite; pinned; no old line |
| 0x6e7df0 | CGameAnimationTypeMonsterIcewind::SetSequence | SKIP-COVERED | tests/test_combat.cpp | loaded monster animation; checked vs disassembly; no old line |
| 0x70f4f0 | CGameChunk_Construct | SKIP-COVERED | tests/test_visual_projectiles.cpp [visualprojectile] | area + object array; no old line |
| 0x70f740 | FUN_0070f740 | SKIP-COVERED | tests/test_visual_projectiles.cpp | one-line virtual; same family as 0x70f4f0; no old line |
| 0x70f770 | FUN_0070f770 | SKIP-COVERED | tests/test_visual_projectiles.cpp | members-only dtor; same family; no old line |
| 0x70fa90 | FUN_0070fa90 | SKIP-COVERED | tests/test_visual_projectiles.cpp | chunk render; same family; no old line |
| 0x70fcf0 | FUN_0070fcf0 | SKIP-COVERED | tests/test_visual_projectiles.cpp | object array; same family; no old line |
| 0x70fd50 | FUN_0070fd50 | SKIP-COVERED | tests/test_visual_projectiles.cpp cloud explosion | area + data + object array; no old line |
| 0x710000 | FUN_00710000 | SKIP-COVERED | tests/test_visual_projectiles.cpp | members-only dtor, ours empty body; unchanged (203-emu-2: SKIP covered) |
| 0x710330 | FUN_00710330 | SKIP-COVERED | tests/test_visual_projectiles.cpp cloud piece | render; unchanged (203-emu-2: SKIP covered) |
| 0x710550 | FUN_00710550 | SKIP-COVERED | tests/test_visual_projectiles.cpp | object array; unchanged (203-emu-2: SKIP covered) |
| 0x7105b0 | FUN_007105b0 | SKIP-COVERED | tests/test_visual_projectiles.cpp cloud explosion | area + video mode + data + object array; no old line |
| 0x711cb0 | FUN_00711cb0 | SKIP-COVERED | tests/test_visual_projectiles.cpp | dtor; no old line |
| 0x7122e0 | FUN_007122e0 | TRIVIAL | — | assert-only body; clone a pure-args case; no old line |
| 0x712310 | FUN_00712310 | SKIP-COVERED | tests/test_visual_projectiles.cpp | object array; unchanged (203-emu-2: SKIP covered) |
| 0x75aac0 | CAIAction::CAIAction(SHORT, LONG) | SKIP-COVERED | tests/test_ai.cpp | pins every field the ctor writes; parity waiver in 75AAC0.md; no old line |
| 0x784a50 | CResourceManager_B3AUTO_00784a50 | SKIP-COVERED | tests/test_save_load.cpp [dimm][data] | packs a temp folder, UncompressDirectory restores; no old line |
| 0x789250 | CDimm::WriteResourceWithData | SKIP-COVERED | tests/test_save_load.cpp WMP round trip | drove the port, caught the 8-char resref bug; unchanged (203-emu-4: SKIP) |
| 0x789a20 | CResFile::GetCachingRequirement | SKIP-COVERED | tests/test_gam.cpp (caller pins the BIFC size probe) | the two no-CD arms (refcount guard, hd0/directory-resident → 0) pinned in-tree; unchanged (203-emu-4: SKIP) |
| 0x789ce0 | CResFile::LoadCache | SKIP-COVERED | in-tree test pins the three no-copy early returns | CD-copy arms undrivable by rule (tests must never write the install cache); unchanged (203-emu-4: SKIP) |
| 0x78a0f0 | CResFile::GetFileName | SKIP-COVERED | in-tree test drives the real success path vs the install KEY (+ failure arm) | no capture reaches the resource-manager layer for an emu case; unchanged (203-emu-4: SKIP) |
| 0x78c4f0 | CResCache::CopyFile | SKIP-COVERED | tests/test_gam.cpp world_entry | first area load pins the cache copy; no old line |
| 0x7928e0 | MainAIThread | TRIVIAL | — | one-call forward to CChitin::MainAIThread; clone a pure-args case; no old line |
| 0x792d40 | CVidFont::GetStringLength | SKIP-COVERED | the text tests | measures via the font's BAM frames; no old line |
| 0x7a1bb0 | CVidFont::TextOutEx3d | SKIP-OS | — | 3D path not reached — Init3d is refused in iwd2r; no old line |
| 0x7ae010 | CVidCell::IsEndOfSequence | SKIP-COVERED | unit test on a synthetic BAM | reads the cell's resource; no old line |
| 0x7b5550 | CWarp::TimerUpdate | SKIP-COVERED | tests/test_warp.cpp pumps a synthetic list (maintainer ruling, issue #40) | nothing in iwd2.exe ever adds to CWarp::lTimers — nothing beyond the empty-list return is observable on the original; no old line |
| 0x7b6780 | CVidBlitter::CVidBlitter | SKIP-COVERED | tests/test_ddraw.cpp [ddraw] | member init only, exercised through the software blits; no old line |
| 0x7c0e40 | CVidPoly::IsPtInPoly | SKIP-COVERED | unit test | pure function of its arguments; no old line |
| 0x7c20e0 | CSoundProperties::Init | SKIP-OS | QuerySupport tests checked vs disassembly at 0x7C20E0 | EAX path dead in iwd2r (GetEAXActive 0x78E6E0 returns FALSE unconditionally); property-set objects are the platform shim's; unchanged (203-emu-4: SKIP) |
| 0x7ccb20 | CVidBitmap::BltBmp8To24 | SKIP-COVERED | unit test | reads the bitmap's colour table; no old line |
