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
