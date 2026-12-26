# The functions counted as not recovered

The recovery count finds 1,115 functions of the original without a counterpart in `src/`. This is what they are, read on 2026-12-26.
A row stands for all functions of the same shape; the address is the first one. The sorting was read, not run: a wrong row is worth an issue.

| Group | Functions | What it means |
|---|---|---|
| Missing | 3 | Behaviour of the original that iwd2r does not have. |
| Multiplayer | 94 | Only runs in a network game; iwd2r is single player ([ADR 2](adr/0002-single-player-only.md)). |
| Already in our source | 48 | Written, but without the address label the recovery count looks for. |
| Written inside its caller | 88 | The original calls a helper; ours has the same steps in the caller. |
| Compiler and library code | 882 | Container templates, string helpers, deleting destructors, static initialisers. Our toolchain makes its own. |

## Missing

| Address | Functions | Bytes (first) | Notes |
|---|---|---|---|
| 0x6FD9F0 | 1 | 6386 | CGameSprite::DebugDump override (vtable 0x85BDD4 slot 0x30, dispatched from debug console 0x77C037-0x77C041); ours has no override so captured-creature dumps hit the empty base src/CGameObject.cpp:228 |
| 0x7BE5A0 | 1 | 1239 | exe 3d-accelerated PrintSurfaceToBmp variant reading the OpenGL frame buffer, called from CVidInf::PrintSurfaceToBmp 0x79EC20 when m_bIs3dAccelerated; ours refuses 3d mode by spec 4.3 and returns FALSE/NULL data there, so the behaviour is deliberately absent |
| 0x4B34F0 | 1 | 835 | deleting dtor of the opcode-53 CGameEffectAnimationChange: exe restores the saved original animation (effect+0x18C) via SetAnimationType 0x6A1800 + UnequipAll 0x71B460/EquipAll 0x71B5E0 + searchmap Remove/Add 0x548020/0x547E60 + JumpToPoint/SetIdleSequence on GetShare'd target, guarded by CGameObjectArray type bytes 0x851870/0x851871; ours has the class (src/CGameEffect.h:763) and saves field_18C in ApplyEffect (src/CGameEffect.cpp:9009 "the animation to go back to") but no dtor/OnRemove override ever reads it back (CGameEffectList.cpp:92 delete path), so a timed animation change never reverts on expiry |

## Multiplayer

| Address | Functions | Bytes (first) | Notes |
|---|---|---|---|
| 0x64C600 | 1 | 4177 | CScreenMultiPlayer::OnMainDoneButtonClick (lobby Done button; CBaldurMessage resource demand + signal wait/kick) |
| 0x64E2C0 | 1 | 3502 | multiplayer-screen character-list refresh (FetchString/GetBestClass/GetGenericName into CUIControlTextDisplay) |
| 0x6481C0 | 1 | 3152 | CScreenMultiPlayer::Construct, called by CBaldurChitin::Init |
| 0x64B340 | 1 | 2472 | multiplayer party-control settings refresh (CMultiplayerSettings::GetCharacterControlledByPlayer) |
| 0x649990 | 1 | 1887 | CScreenMultiPlayer lobby settings handler (vtable 0x856D28; SendFullSettingsToClients/DemandCharacterSlot) |
| 0x7A4780 | 1 | 1547 | CNetwork::AttemptToSetDirectPlayLobbyObject (DirectPlay lobby provider setup) |
| 0x6490F0 | 1 | 1537 | CScreenMultiPlayer::EngineInitialized (vtable 0x856C88; panel setup) |
| 0x651E30 | 1 | 1122 | CScreenMultiPlayer OnSettingsFullSet handler (vtable 0x8575E0) |
| 0x431560 | 1 | 1112 | client->server item-swap request via CBaldurMessage; ours documents and dropped it with multiplayer (ADR 0002) |
| 0x784470 | 1 | 1036 | CResourceManager::CopyMPTempFiles, called only from multiplayer Done button |
| 0x64BE30 | 1 | 989 | multiplayer permission/character-control UI refresh (GetPermission/GetPlayerName) |
| 0x43D8D0 | 1 | 876 | save-time object hand-off to owning player via CNetwork; ours documents the address and omits it (multiplayer removed) |
| 0x651950 | 1 | 837 | CScreenMultiPlayer character-status handler (vtable 0x857568; StartCreateChar path) |
| 0x438F90 | 1 | 697 | CBaldurMessage network sync helper under CInfGame::sub_5C4AD0; ours cites the address and omits the behaviour (ADR 0002) |
| 0x64B090 | 1 | 681 | checks CMultiplayerSettings::GetPermission/GetCharacterControlledByPlayer/GetCharacterReady/GetCharacterStatus + CNetwork player lookup in the CScreenMultiPlayer TU; omitted under ADR 0002 |
| 0x7A38B0 | 1 | 672 | called by CNetwork::ThreadLoop; routes CNetworkWindow incoming/outgoing DirectPlay messages (0x9B/0x9C); omitted under ADR 0002 |
| 0x64A4B0 | 1 | 625 | called by CScreenMultiPlayer_00649990 and FUN_0064a8b0/0064aa10/0064d970; multiplayer screen panel update; omitted under ADR 0002 |
| 0x437D70 | 1 | 593 | exe sends the LEAVEAREALUA 88/65 broadcast (CNetwork::SendSpecificMessage) from LeaveAreaLUA; ours notes the whole broadcast "Not ported: there is no other player" per ADR 0002 |
| 0x649700 | 1 | 591 | CScreenMultiPlayer::OnKeyDown (vtable 0x856D14); multiplayer screen; omitted under ADR 0002 |
| 0x7A4F00 | 1 | 589 | called by CNetwork's DirectPlay B3 auto-handler; message plumbing; omitted under ADR 0002 |
| 0x64C3B0 | 1 | 580 | CScreenMultiPlayer lobby button enable per CMultiplayerSettings::GetCharacterControlledByPlayer/GetCharacterStatus; omitted under ADR 0002 |
| 0x64DDB0 | 1 | 536 | multiplayer twin of CScreenSinglePlayer::StartSinglePlayer (GetPanel0/GetControl25/FetchString(10314)/DisplayString proved identical); MP screen removed per ADR 0002 |
| 0x64DB90 | 1 | 533 | CScreenMultiPlayer text-update method (FetchString/UpdateText/GetControl/RemoveAll/CSound); MP screen removed per ADR 0002 |
| 0x64A270 | 1 | 529 | CScreenMultiPlayer panel/button switching (PlayGUISound/SetEnabled/SetActive); MP screen removed per ADR 0002 |
| 0x64D970 | 1 | 516 | arbitration lock/kick/CloseSession handler of the multiplayer screen; ADR 0002 |
| 0x7A5150 | 1 | 494 | CNetwork DirectPlay B3 auto-handler (FillDirectPlayCOMObject chain); ADR 0002 |
| 0x434BA0 | 1 | 469 | client-side chapter query to the host via SendSpecificMessage; ours notes it not ported (ADR 0002) |
| 0x4356E0 | 1 | 453 | travel-request broadcast via SendSpecificMessage; ours notes only the send is unported |
| 0x435C30 | 1 | 453 | same send-only profile called from MoveToArea; pure network message construction |
| 0x512310 | 1 | 446 | CMessageAddSummonLink::Marshal (vtable 0x84D360); ours deliberately omits network marshal, unreachable single-player |
| 0x648ED0 | 1 | 420 | CScreenMultiPlayer chat display refresh (vtable 0x856C7C); MP screen removed per ADR 0002 |
| 0x436290 | 1 | 417 | client rest request to the server (nHP, bRenting); ours documents it not ported, rest happens on the announcement |
| 0x64C210 | 1 | 416 | multiplayer button enable via GetPermission/GetPlayerID/GetPlayerName; ADR 0002 |
| 0x64ADB0 | 1 | 398 | multiplayer chat/player-list refresh; ADR 0002 |
| 0x64E160 | 1 | 352 | multiplayer character-list text builder (GetClassLevel/GetClassStringMixed/Format/FetchString), reached only from the 0x64A270 MP screen TU |
| 0x516B70 | 1 | 349 | CMessage117::Run walks the deny-shared target sprite appending a COnHitSpell to its stats; ours keeps the class but leaves Run unported (MP broadcast lane, ADR 0002) |
| 0x64D7F0 | 1 | 344 | CanSaveGame + CSingleLock on the multiplayer screen save path, reached only via its vtable slot |
| 0x64A750 | 1 | 341 | GetPlayerReady/GetCharacterReady/GetCharacterStatus polling for the multiplayer lobby |
| 0x7A7670 | 1 | 341 | CNetwork frame pump: ReceiveCall/FetchFrame/HandleSystemMessage on the network thread |
| 0x64AF40 | 1 | 333 | multiplayer screen panel/button helper (CUIPanel::GetControl/CUIManager::GetPanel/UtilAssert) inside the CScreenMultiPlayer TU, reached only from 0x648ED0/0x64A130 |
| 0x64AC60 | 1 | 326 | multiplayer lobby permission buttons (CMultiplayerSettings::GetPermission + CNetwork::FindPlayerLocationByID) on the MP screen |
| 0x64A8B0 | 1 | 312 | SaveMultiPlayerPermissions + CSingleLock reached from CScreenMultiPlayer::OnKeyDown, multiplayer lobby persistence |
| 0x64BCF0 | 1 | 309 | multiplayer chat pane (CChatBuffer::UpdateTextDisplay + permission buttons) on the multiplayer screen |
| 0x431F10 | 1 | 306 | parses a network-message byte stream (cursor 0x85E670) into a new CItem, reached only when Chitin+0x1032 cNetwork.m_bConnectionEstablished is set - MP item sync; ours has no network lane (ADR 0002) |
| 0x64F3B0 | 1 | 281 | multiplayer screen helper (SetCapture + panel controls) reached only from 0x64A270/0x64A4B0 in the CScreenMultiPlayer TU |
| 0x64A130 | 1 | 278 | multiplayer chat refresh (CChatBuffer::UpdateTextDisplay + ScrollToBottom + helpers 0x64AF40/0x64DB90/0x64E2C0/0x64F2A0) inside the CScreenMultiPlayer TU |
| 0x64AB40 | 1 | 276 | multiplayer screen panel handler (PlayGUISound + chat UpdateTextDisplay + ScrollToBottom) reached only from 0x64A270/0x64A4B0 |
| 0x64F4D0 | 1 | 266 | multiplayer screen helper whose vtable sits at 0x856D78 inside the CScreenMultiPlayer TU, no direct callers |
| 0x64F2A0 | 1 | 263 | multiplayer chat reset (CBaldurEngine::UpdateText + RemoveAll + CTlkTable::Fetch + CSound) reached from CUIControlButtonMultiPlayerHotArea::OnHotAreaClick |
| 0x436500 | 1 | 262 | rest-party notification via CNetwork::SendSpecificMessage from CInfGame::RestPartyPrivate; ours ports RestPartyPrivate without the network send (ADR 0002) |
| 0x64AA10 | 1 | 262 | SaveMultiPlayerPermissions + CSingleLock from the CScreenMultiPlayer key/click handlers |
| 0x436C00 | 1 | 257 | network broadcast of dialog/store state (CNetwork::SendSpecificMessage from RestPartyPrivate, CMessageEnterDialog::Run, CScreenWorld::StopStore); ours has no network lane (ADR 0002) |
| 0x7A4D90 | 1 | 230 | FillDirectPlayCOMObject: DirectPlay COM setup for the service-provider enumeration, network lobby only |
| 0x7A5930 | 1 | 228 | builds the DirectPlay service-provider list via CNetwork::AddServiceProviderToList; network lobby only |
| 0x64DFD0 | 1 | 220 | CScreenMultiPlayer::OnKeyDown handler (panel/capture plumbing) |
| 0x64F090 | 1 | 216 | multiplayer-screen helper over CMultiplayerSettings/GetCharacterSlot/CNetwork::FindPlayerLocationByID |
| 0x5124D0 | 1 | 203 | CMessageAddSummonLink::Unmarshal; ours omits the marshal halves deliberately - only network send/receive reach them (ADR 0002) |
| 0x6500A0 | 3 | 193 | GUIMP multiplayer-screen control constructors dispatched by CreateControl's GUIMP section (0x76EB90..0x76F351); ours documents the whole GUIMP section as removed per ADR 0002 |
| 0x651420 | 3 | 193 | more GUIMP control constructors in the same CreateControl section; omitted under ADR 0002 |
| 0x64D730 | 1 | 182 | CMultiplayerSettings::GetPermission/CanSaveGame/FindPlayerLocationByID guard over multiplayer actions |
| 0x6525D0 | 1 | 180 | vtable slot 0x8576D0: sets CMultiplayerSettings::SetCharacterControlledByPlayer (character-control handover screen) |
| 0x64F5E0 | 1 | 175 | CScreenMultiPlayer vtable slot 0x856D7C: panel/capture handler |
| 0x64E0B0 | 1 | 172 | CSingleLock around the multiplayer-screen state (0x64a270 helper) |
| 0x64F200 | 1 | 160 | CSingleLock ops + 0x64a270 helper, no direct callers - 0x64xxxx multiplayer-screen cluster, same shape as 0x64E0B0 |
| 0x64FC30 | 3 | 158 | three GUIMP screen button-control ctors (call sites 0x76ec63/0x76ec95/0x76f236 all inside the removed GUIMP dispatch section) |
| 0x7A7510 | 1 | 152 | CNetwork::AddPlayerToList cluster - DirectPlay lobby player list, multiplayer only. |
| 0x64D690 | 1 | 150 | chat text clear: ClearChatMessages/OnMultiplayerSessionOpen drive CUIControlTextDisplay::RemoveAll. |
| 0x652D10 | 1 | 150 | CUIControlButtonMultiPlayerHotArea::OnHotAreaClick (slot 0x85C59C), calls the MP helper 0x64f2a0. |
| 0x648E30 | 1 | 149 | CScreenMultiPlayer teardown wrapper releasing CUIManager/CVidFont/CWarp members. |
| 0x64F170 | 1 | 136 | CUIControlButtonMultiPlayerPortrait::OnLButtonClick helper (CSingleLock + 0x64a270) - multiplayer portrait screen. |
| 0x4F6E50 | 1 | 135 | CResRef construction inside the exe network dispatch half of CMessageHandler::AsynchronousUpdate; ours omits that half per docs/adr/0002. |
| 0x4F59D0 | 1 | 133 | builds a CAIResponse (ctor + Set) in the exe network message dispatch; omitted with the multiplayer half per ADR 0002. |
| 0x7A4E80 | 1 | 118 | FillDirectPlayCOMLobbyObject builds the DirectPlay lobby COM object for WndProc; lobby connect is multiplayer-only (ADR 0002) |
| 0x4F5A90 | 1 | 116 | CString-assign helper called only from CMessageHandler::AsynchronousUpdate network-dispatch half, omitted per docs/adr/0002 |
| 0x649080 | 1 | 103 | CScreenMultiPlayer vtable slot 0x856C80 override querying font unload/music position; multiplayer-screen cluster |
| 0x7A58D0 | 1 | 83 | import ordinal 38 + CNetwork::AddModemAddressToList; modem address book is multiplayer-only (ADR 0002) |
| 0x453590 | 1 | 80 | CString-dtor helper called from CMessageHandler::AsynchronousUpdate network-dispatch half, omitted per docs/adr/0002 |
| 0x4F6AA0 | 1 | 67 | CString-dtor helper called from CMessageHandler::AsynchronousUpdate network-dispatch half, omitted per docs/adr/0002 |
| 0x64FBF0 | 1 | 62 | CUIControlButtonMultiPlayerPortrait::OnLButtonClick (vtable 856E64, calls MP-screen helper 0x64f170); multiplayer-only |
| 0x516FD0 | 1 | 42 | operator_new under CMessageHandler::AsynchronousUpdate dispatch half; omitted per docs/adr/0002-single-player-only |
| 0x4F6B20 | 1 | 39 | under CMessageHandler::AsynchronousUpdate dispatch half; omitted per docs/adr/0002-single-player-only |
| 0x436D10 | 1 | 35 | under CMessageHandler::AsynchronousUpdate dispatch half; omitted per docs/adr/0002-single-player-only |
| 0x4F5C70 | 1 | 34 | under CMessageHandler::AsynchronousUpdate dispatch half; omitted per docs/adr/0002-single-player-only |
| 0x4F53E0 | 1 | 32 | under CMessageHandler::AsynchronousUpdate dispatch half; omitted per docs/adr/0002-single-player-only |
| 0x4F54F0 | 1 | 32 | under CMessageHandler::AsynchronousUpdate dispatch half; omitted per docs/adr/0002-single-player-only |
| 0x64D950 | 1 | 31 | CScreenMultiPlayer virtual (slot 856D6C) calling MP-screen helper 0x64aa10; multiplayer-only screen |
| 0x4F4F30 | 1 | 21 | 20B member-zero helper called only from CMessageHandler::AsynchronousUpdate; network-dispatch plumbing ours omits (0002-single-player-only) |
| 0x516FC0 | 1 | 13 | 13B CPtrList_AddTail under CMessageHandler::AsynchronousUpdate only; network-dispatch plumbing ours omits (0002-single-player-only) |

## Already in our source

| Address | Functions | Bytes (first) | Notes |
|---|---|---|---|
| 0x540330 | 1 | 5387 | ~CRuleTables already in our source, exe address mark absent |
| 0x5D6650 | 1 | 1069 | ~CDerivedStats already marked 0x5D6650 in ours; row list entry stale |
| 0x4218F0 | 1 | 776 | exe WinMain; ours runs the same startup via its own WinMain calling CBaldurChitin::WinMain |
| 0x533600 | 1 | 769 | CProjectileBAM::SpawnSprayCells documented with the address; input row's caller list missed real callers 0x5331DE/0x5338D2/0x5338E7 |
| 0x4291F0 | 1 | 431 | WinMain command-line option walker; ours ports it as CChitin::ParseCommandLine (no address mark) |
| 0x440270 | 1 | 385 | ~CCacheStatus destroying the cached CVidMosaic[4]/CVidMosaic/CVidFont members; ours has the same dtor and members |
| 0x4C26A0 | 1 | 334 | CGameEffectBase ctor (EFF V2.0 memset + CResRef) called by CheckModal/CompressTime/death/petrify; ours spells it as CGameEffectBase::CGameEffectBase() marked NOTE: Inlined |
| 0x642B80 | 1 | 267 | ~CUIControlButtonMapAreaMap (CVidFont/CVidCell/CVidMosaic teardown behind the 0x642B60 deleting entry); ours spells the dtor out-of-line |
| 0x699650 | 1 | 262 | ~CScreenWorldMap (CUIManager/CVidFont/CVidCell/CVidMosaic/CWarp teardown); ours spells the dtor out-of-line |
| 0x4EC250 | 1 | 252 | CtrlAltDelete_MoveToArea cheat (GetScreenWorld + MoveToArea + CDimmKeyTable::FindKey); ours ports it address-marked at 0x4EC250 |
| 0x4C1B00 | 1 | 248 | ~CPersistantEffect84C4B4 behind the auto-dtor table entry; ours declares and defines the same dtor |
| 0x4C2BB0 | 1 | 248 | ~CPersistantEffect84C4D4 (ShroudOfFlame family) behind its auto-dtor entry; ours declares and defines the same dtor |
| 0x7B2DB0 | 1 | 221 | ours marks and spells ~CVidBitmap (ours also cites 0x7B2DB0 at src/CRes.h:61) |
| 0x7B0B20 | 1 | 205 | ours marks and spells ~CVidMosaic |
| 0x421820 | 1 | 202 | exe IsSupportedOS; ours documents its deliberate removal with the OS version check |
| 0x55D2E0 | 1 | 190 | ours declares and defines ~CGameAnimationType84EEB8 |
| 0x45B890 | 1 | 154 | CMessageSetVariable seven-arg ctor (vtable 0x84882c), called by the TriggerSetGlobal arm 0x45A265; in tree per task-84j evidence. |
| 0x766690 | 1 | 148 | ~CObjectMarker, marked in ours. |
| 0x429720 | 1 | 145 | ~CBaldurMessage, marked in ours (Task 224 confirmed with an emu case). |
| 0x4F6FC0 | 1 | 137 | ~CMessageColorUpdate, marked 0x4F6FC0 in ours. |
| 0x78E8A0 | 1 | 133 | ~CImm, spelled in ours. |
| 0x4EC1C0 | 1 | 132 | CtrlAltDelete_DisplayText, marked 0x4EC1C0 in ours; CLUAConsole and cheat handlers call it. |
| 0x572080 | 1 | 129 | CProjectileArea::SetTravelAnimation, spelled in ours; called by the five travelling-projectile ctors. |
| 0x7C25B0 | 1 | 126 | CUnknown2::sub_7C25B0 (buffer-list cleanup during CSoundMixer::Initialize), named and spelled in ours. |
| 0x4C2160 | 1 | 119 | ~CPersistantEffect84C4C4, spelled in ours. |
| 0x448A50 | 2 | 102 | CDamageReduction::GetEffectiveAmount (two TU clones 0x448A50/0x570620), shared by IsGeneric/Apply/GetBest and the projectile secondary paths; ours spells it once and calls it from GetBest :1650 |
| 0x4F7050 | 1 | 100 | ~CMessageWeaponImmumityUpdate (CColorRanges::ClearAll + CObList teardown); ours spells it at src/CMessage.cpp:28119 |
| 0x517580 | 1 | 100 | ~CMultiplayerSettings called from ~CInfGame; ours spells it at src/CMultiplayerSettings.cpp:70 |
| 0x4ED250 | 1 | 97 | CtrlAltDelete_AddItemPack (97B, builds cheat AddItem entries via CtrlAltDelete_AddItem); ours marks it at src/CtrlAltDelete.cpp:480 |
| 0x586B70 | 1 | 90 | Icewind586B70 singleton ctor (lazily new-ed from sub_5872C0); ours spells it at src/Icewind586B70.cpp:14 |
| 0x7BB940 | 1 | 88 | recursive GL driver probe (GLSetupEnumDrivers/GLSetupProbeDriver, retry on next driver); ours spells the whole GLSetup section in src/CChitin3d.cpp (enum at :542) |
| 0x7BB9A0 | 1 | 83 | recursive GL driver probe (slot 8BBCE0), sibling of 0x7BB940/0x7BB8F0; ours spells the GLSetup section in src/CChitin3d.cpp |
| 0x7817B0 | 1 | 80 | ~CAlias; ours spells it at src/CAlias.cpp:14 |
| 0x7BB8F0 | 1 | 78 | recursive GL driver probe (slot 8BBCD8), sibling of 0x7BB940/0x7BB9A0; ours spells the GLSetup section in src/CChitin3d.cpp |
| 0x4821C0 | 2 | 76 | empty ~CCreatureFile, marked in ours; 0x7B5370 is a duplicate clone. |
| 0x452BD0 | 1 | 61 | CVariable::CVariable (_strncpy name/value) used by 17 trigger/action sites; ours spells it at src/CVariableHash.cpp:49 |
| 0x4D6B80 | 2 | 55 | CUIControlEdit::OnEditReturn override pair (vtable slots 84CB4C/855710/85A0F0); ours spells the virtual at src/CUIControlEdit.cpp:65 with subclass overrides |
| 0x4ECA80 | 1 | 37 | lua EXPLOREAREA cheat calling CVisibilityMap::SetAreaExplored; ours spells CtrlAltDelete_SetAreaExplored with the address comment at src/CtrlAltDelete.cpp:456 |
| 0x4EDF60 | 2 | 31 | CtrlAltDelete_JeffKAttacks cheat (spawns creature groups via CtrlAltDelete_CreateCreature); ours marks it at src/CtrlAltDelete.cpp:858/861 |
| 0x4EC370 | 2 | 25 | CtrlAltDelete_SetCurrentXP + CtrlAltDelete_AddGold lua cheats; ours spells both (src/CtrlAltDelete.cpp:153/:156 and :464, header marks :25/:37) |
| 0x4EC350 | 1 | 24 | lua ENABLECHEATKEYS cheat; ours spells CtrlAltDelete_EnableCheatKeys with the address comment at src/CtrlAltDelete.cpp:144 |
| 0x4ED230 | 1 | 22 | lua ADDGOLD wrapper calling CScreenWorld::AddGold; ours spells CtrlAltDelete_AddGold(field_10.GetAt(0)) at src/CLUAConsole.cpp:452 |
| 0x453560 | 1 | 6 | CMessageSetVariable::GetMsgSubType virtual (slot 848838); ours has the class at src/CMessage.h:1431 with the base getter at src/CMessage.cpp:10424 |

## Written inside its caller

| Address | Functions | Bytes (first) | Notes |
|---|---|---|---|
| 0x56DB30 | 1 | 836 | exe CProjectileAreaPoints::InsertPoint(count,1,Point) - hand-rolled push_back over a 10-byte-element growable array (new 0x7FC95B, 10-byte shift-copy, delete 0x7FC984); ours appends via std::vector m_points.push_back in AIUpdate at :293/:301 |
| 0x7B3FF8 | 1 | 562 | shared blit-tail helper (with 0x7B3F66) of CVidBitmap::BltBmp24To16Tint; ours' BltBmp24To16Tint (src/CVidBitmap.cpp:496) implements the tail inline and cites this helper |
| 0x447F30 | 1 | 506 | shared CDamageReduction build+insert helper; ours inlines the same block in each ApplyEffect (StoneSkins/DamageReduction/ProtectionFromArrows) |
| 0x55FF40 | 1 | 498 | summon spawn helper (grid, allegiance, AddCharacterToAllies); ours inlines all of it in SpawnFromResRef |
| 0x78C90B | 1 | 312 | CResCache::CopyFile worker (copy into cache dir, stamp epoch, AddFileToCache, delete source); ours folds the whole behaviour into CResCache::CopyFile |
| 0x765FA0 | 1 | 282 | TString copy-assign helper (clamped at 0x8485C0, SetLength/PrepareAssign/Detach) called from CheckSpellUseful; ours spells the copy assignment inline in the header |
| 0x570690 | 1 | 230 | shared target-gather helper both CProjectileArea::GetTargets variants call (0x570E00/0x571070); ours spells the gather and the m_targetHits prune inline inside GetTargets |
| 0x5F98B0 | 1 | 226 | empty-the-lists helper (sentinel ds:0x8d13e8 walk, delete each node) called from ~CDerivedStats/CheckStatsChange/level-up screens; ours folds the same walk into Reload here and into the ctor clear block at :68 |
| 0x78D860 | 1 | 212 | second caller of CGamePathsList_AddPath building the directory CString list; ours spells the container and its fills inside CDimm (AddToDirectoryList :120, the loop caller :175) |
| 0x650270 | 1 | 193 | CreateControl switch arm building a CUIControlButton with TLK text + sound; ours spells the same arm inline in the factory switch |
| 0x6504B0 | 1 | 193 | CreateControl switch arm (button + TLK + sound variant) |
| 0x650BC0 | 1 | 193 | CreateControl switch arm (button + TLK + sound variant) |
| 0x650E00 | 1 | 193 | CreateControl switch arm building CUIControlButton3State; ours spells that ctor at src/CUIControlButton3State.cpp:4 |
| 0x6517C0 | 1 | 193 | CreateControl switch arm (button + TLK + sound variant) |
| 0x651CA0 | 1 | 193 | CreateControl switch arm (button + TLK + sound variant) |
| 0x652860 | 1 | 193 | CreateControl switch arm (button + TLK + sound variant) |
| 0x78D730 | 1 | 192 | CGamePathsList_AddPath, the directory-list add called by CDimm::AddToDirectoryList; ours spells the list handling inline in AddToDirectoryList |
| 0x652B60 | 1 | 175 | CreateControl switch arm with CBaldurEngine::FetchString text |
| 0x4293CB | 1 | 163 | Ghidra fragment of the exe WinMain helper FUN_004291f0 (CString traffic); ours spells the startup chain in main() plus CChitin::WinMain. |
| 0x428F90 | 1 | 162 | WinMain glue (called at 0x42190a/0x42197d): one virtual dispatch plus helper 0x429170; behaviour lives in ours startup path. |
| 0x429061 | 1 | 156 | WinMain glue: CString helpers plus one virtual call - startup chain spelled in ours main/WinMain. |
| 0x570D50 | 1 | 138 | lock+alloc helper inside the CProjectileArea ctor; ours spells it inline in the ctor. |
| 0x429170 | 1 | 119 | WinMain glue helper (CString traffic) called by the 0x428f90/0x4291f0 startup pair. |
| 0x5F6710 | 1 | 113 | assert-guarded At() over a 16-byte-element vector (two UtilAssert 0x780C00 bail-outs); VC6 inlined it into ours sub_5EFFD0 sheet-export filename builder |
| 0x7891E1 | 1 | 109 | write glue (import ordinal 9B, _chdir, CFile open/close) of CDimm::WriteFile; ours spells the whole sequence in WriteFile at src/CDimm.cpp:3064 |
| 0x44A3F0 | 1 | 107 | recursive free-all of the UnknownContainer4 lists called from BonusInit/operator=/Reload paths; ours folds the clears into the ctor clear block and Reload |
| 0x587660 | 1 | 107 | clones an array of 10-byte records into a fresh operator-new block for sub_5872C0; ours spells sub_5872C0 inline at src/Icewind586B70.cpp:283 |
| 0x5867D0 | 1 | 100 | CircularLinkedList CopyChainToAfter used by GetTargets/CollectDueStrikes/GetSpellResrefEffects; ours spells the circular-list walk inline (comment names CircularLinkedList_NewNode) at src/CProjectileArea.cpp:348 |
| 0x4C4B90 | 1 | 96 | SpellStates_Set: set/clear one of 256 spell-state bits (index assert via 0x45e3d0); ours inlines m_spellStates.set() in every ApplyEffect ("NOTE: Uninline" comments acknowledge it) |
| 0x4C4C30 | 1 | 93 | ModifyBit on the 32-bit visual-effect bitfield (index assert 0x4c5790); ours inlines m_visualEffects.set() in the ApplyEffects |
| 0x60BB80 | 1 | 90 | shared clear of spell-memorization arrays used by CGameSprite::ClearMarshal, ResetClassPanel and the divine-spell button; ours spells the clears per site (button at src/CScreenCreateChar.cpp:10357) |
| 0x650830 | 1 | 87 | CreateControl factory branch constructing a CUIControlButton3State; ours spells the factory switch inline at src/CUIControlFactory.cpp:36 |
| 0x6511B0 | 1 | 87 | CreateControl factory branch constructing a CUIControlButton3State; ours spells the factory switch inline at src/CUIControlFactory.cpp:36 |
| 0x652DD0 | 1 | 87 | CreateControl factory branch constructing a CUIControlButton3State; ours spells the factory switch inline at src/CUIControlFactory.cpp:36 |
| 0x55C7A0 | 1 | 86 | 86B no-call helper under Scorcher::AIUpdate; ours spells the Scorcher implementation inline (GatherTargets at src/CProjectile.cpp:5359) |
| 0x56BE50 | 1 | 86 | allocates the when-struck list node for Fireshield::ApplyEffect; ours spells push_back into m_whenStruckList (src/CDerivedStats.h:651) at src/IcewindCGameEffects.cpp:4159 |
| 0x5371C0 | 1 | 83 | CircularLinkedList_InsertNewNodeAfter (operator_new + link) used by CheckModal/DeliverEffects/hold-projectile ApplyToTargets; ours spells the circular-list insert inline (comment names CircularLinkedList_NewNode) at src/CProjectileArea.cpp:348 |
| 0x5F9810 | 1 | 82 | shared clear of the arcane/domain memorization arrays (~CGameSprite, panel resets); ours spells the clears per site (ResetArcaneSpellsPanel at src/CScreenCreateChar.cpp:1636) |
| 0x55CC70 | 1 | 81 | 81B no-call helper under FUN_0055bbc0 in the Scorcher TU; ours spells the Scorcher implementation inline |
| 0x571070 | 1 | 81 | 81B no-call helper under FUN_00570690 in the CProjectileArea TU; ours spells the class inline (GetTargets at src/CProjectileArea.cpp:292) |
| 0x4C5E80 | 1 | 80 | StringContainer_Compare (resref compare for immunity-to-resource lookups); ours spells the compare inline in ApplyEffect at src/IcewindCGameEffects.cpp:1461 |
| 0x4436C0 | 2 | 79 | shared CDerivedStats clear helper (CColorRanges::ClearAll + oblists) called from ~CGameSprite, ability completion and 38 unwind sites; ours folds the clear block into the ctor. |
| 0x64F690 | 1 | 78 | CreateControl factory branch constructing a CUIControlButton3State; ours spells the factory switch inline at src/CUIControlFactory.cpp:36 |
| 0x448680 | 1 | 72 | CopySpellListEntriesUntilCopy under CGameSpriteSpellList::Add; ours spells the copy loop inline in Add at src/CGameSpriteSpells.cpp:23 |
| 0x4537F0 | 1 | 70 | CSound-ctor glue for ExecuteAction/DisplayTextRef/CreateControl sound sites; ours spells each sound call site inline (DisplayTextRef at src/CGameSprite.cpp:12591) |
| 0x452F80 | 1 | 68 | 68B CompareStrings helper under CGameAIBase::ExecuteAction; ours spells the arm inline at src/CGameAIBase.cpp:335 |
| 0x5CAE90 | 1 | 64 | 64B no-call helper under ResetClassPanel and ComputeCreatureFileV21ToV22Delta; ours spells the work inline in ComputeCreatureFileV21ToV22Delta at src/CInfGame.cpp:13599 |
| 0x728090 | 1 | 64 | 64B no-call helper under CGameSpriteSpellList::Add; ours spells the list work inline at src/CGameSpriteSpells.cpp:23 |
| 0x727C90 | 1 | 63 | CopySpellListEntries under CGameSpriteSpellList::Add; ours spells the copy inline at src/CGameSpriteSpells.cpp:23 |
| 0x449800 | 1 | 60 | 60B no-call helper under CDamageReduction::IsGeneric; ours spells IsGeneric inline at src/CDerivedStats.cpp:1581 |
| 0x4C5AE0 | 1 | 60 | UnknownStatsStruct_Get under CGameEffectDamage::ApplyEffect and 0x4a3310; ours spells the fetch inline in ApplyEffect at src/CGameEffect.cpp:3786 |
| 0x582230 | 1 | 56 | 56B small-vector erase/move-down (copies 8B elems to [ecx+8]) used by Scorcher InitializeOffsets; ours names the thunk family (0x582210 size/0x57AB70 insert/0x582230 erase) and spells the moves inline |
| 0x5F9870 | 1 | 56 | shared clear-effects-list helper (~CDerivedStats/CheckStatsChange/CanLevelUp/LevelUpStartAbilities/OnDoneButtonClick); ours spells the clears per site, e.g. LevelUpStartAbilities at src/CScreenCharacter.cpp:1304 |
| 0x728050 | 1 | 56 | CopySpellListEntriesUntilDest under CGameSpriteSpellList::Add; ours spells the copy inline at src/CGameSpriteSpells.cpp:23 |
| 0x4C4BF0 | 1 | 52 | SpellStates_Get (index<0x100 assert 0x45e3d0, test-bit to bool) under 16 effect/sprite sites; ours inlines m_spellStates.test at each site (NOTE: Uninline block) |
| 0x727C30 | 1 | 49 | 49B invalid_bitset spell-list validation under CGameSprite::Unmarshal; ours spells Unmarshal inline at src/CGameSprite.cpp:9107 |
| 0x577D60 | 2 | 45 | sorted CircularLinkedList position-walker pair used by Scorcher AIUpdate/GatherTargets/CreateSecondary; ours spells the walk inline in GatherTargets at src/CProjectile.cpp:5359 |
| 0x44ADC0 | 1 | 45 | 45B no-call helper under CDamageReduction::IsGeneric; ours spells IsGeneric inline at src/CDerivedStats.cpp:1581 |
| 0x720490 | 1 | 43 | GetDataSize helper (CResCHR::Demand/CResBIO::Release) under ImportCharacter/UpdateCharacterSummary; ours notes Uninline at src/CScreenCreateChar.cpp:4136 and Inlined at src/CInfGame.cpp:1702 |
| 0x650A90 | 2 | 42 | CreateControl factory branches constructing a CUIControlButton; ours spells the factory switch inline at src/CUIControlFactory.cpp:36 |
| 0x727DC0 | 1 | 39 | container Find under AIUpdate/CompressTime/MoveToBack/RemoveFromArea/RemoveReplacementFromArea; ours spells the walk inline in those paths (RemoveFromArea at src/CGameSprite.cpp:1620) |
| 0x76C180 | 2 | 37 | 37B operator_delete + CString pair under CSpawn::Zark; ours spells Zark at src/CSpawn.cpp:712 |
| 0x5297B0 | 1 | 32 | DecodeProjectile explode-type arm constructing CProjectileExploding; ours spells the switch inline in DecodeProjectile at src/CProjectile.cpp:120 |
| 0x6A0C40 | 1 | 32 | 32B no-call helper under CScreenWorldMap::StartWorldMap; ours spells StartWorldMap at src/CScreenWorldMap.cpp:1799 |
| 0x7B623C | 1 | 31 | TLK-write arm under CTlkFileOverrideHeader::Marshal (writes TLK-space magic); ours spells Marshal at src/CTlkFileOverride.cpp:400 |
| 0x452B20 | 1 | 30 | 30B no-call arm under CGameAIBase::ExecuteAction; ours spells the arm inline at src/CGameAIBase.cpp:335 |
| 0x5A9660 | 1 | 28 | 28B CString parse under CInfGame::Unmarshal; ours spells Unmarshal inline at src/CInfGame.cpp:2678 |
| 0x452B00 | 1 | 23 | 23B dword-to-two-signed-shorts unpack used only by ExecuteAction; ours spells the unpack inline at src/CGameAIBase.cpp:335 |
| 0x4D35D0 | 1 | 21 | CPoint_Negate under CUIPanel::Render; ours has no CPoint class and negates inline in Render at src/CUIPanel.cpp:320 |
| 0x582210 | 1 | 19 | 19B size thunk ours names at src/CProjectileSingleTarget.h:158; work spelled in IcewindCProjectileScorcher::InitializeOffsets at src/CProjectile.cpp:5322 |
| 0x5F66F0 | 1 | 19 | CSpellListArray_GetSize read by the spell/domain/innate quick-button getters; ours has no CSpellListArray and reads the list inline (GetSpellQuickButtons at src/CGameSprite.cpp:37640) |
| 0x452C10 | 1 | 18 | zero_0x37C_byes_at_ecx clears the 0x37C-byte action struct for ExecuteAction only; ours initializes it inline in ExecuteAction at src/CGameAIBase.cpp:335 |
| 0x5467E0 | 1 | 18 | 18B rounding average (a+b)/2 used by Hide and CScreenCharacter; ours spells it inline at src/CGameSprite.cpp:30530 |
| 0x68BFA0 | 1 | 18 | 18B key-handling arm under CScreenWorld::OnKeyDown only; ours spells OnKeyDown at src/CScreenWorld.cpp:629 |
| 0x7A9DA0 | 1 | 16 | 16B pop-node-off-list glue (head-advance, node+8) under CSound::Play; ours spells the pool pop inline at src/CSound.cpp:592 |
| 0x720480 | 2 | 15 | 15B CResCHR::Demand twins (0x720480/0x722520) under ImportCharacter/UpdateCharacterSummary; ours notes the Demand-bounded size read at src/CInfGame.cpp:1702 |
| 0x587650 | 1 | 14 | 14B entry-equality (first-dword compare) under Icewind586B70::sub_5872C0; ours spells the compare inline in sub_5872C0 at src/Icewind586B70.h:34 |
| 0x68BFC0 | 1 | 13 | 13B key-handling arm under CScreenWorld::OnKeyDown only; ours spells OnKeyDown at src/CScreenWorld.cpp:629 |
| 0x5E8680 | 1 | 10 | 10B getter under OnCharacterItemSelect/OnCharacterExportItemSelect; ours spells it inline at src/CScreenCharacter.cpp:7422 |
| 0x452C40 | 1 | 7 | 7B arm under ExecuteAction only; ours spells it inline in ExecuteAction at src/CGameAIBase.cpp:335 |
| 0x453070 | 1 | 7 | 7B arm under ExecuteAction only; ours spells it inline in ExecuteAction at src/CGameAIBase.cpp:335 |
| 0x68BF90 | 1 | 7 | 7B arm under CScreenWorld::OnKeyDown only; ours spells OnKeyDown at src/CScreenWorld.cpp:629 |
| 0x58FE70 | 1 | 4 | 4B getter under CInfButtonArray::UpdateButtons only; ours spells it inline at src/CInfButtonArray.cpp:1461 |

## Compiler and library code

| Address | Functions | Bytes (first) | Notes |
|---|---|---|---|
| 0x48B8E0 | 1 | 2551 | static-init stub constructing global CString EFFECT_NAME[] at 0x8D45F0 (called from TU init stub 0x48B8C0; ours is compiler-generated init of the same marked array) |
| 0x449ED0 | 1 | 1061 | std::map/list erase internals (UnknownContainerDerived_Remove) used by CDerivedStats |
| 0x449400 | 4 | 1017 | std::list sentinel-walk copy helpers (VC6 std::list internals) used by CDerivedStats::BonusInit/operator= |
| 0x570780 | 1 | 1017 | same std-container helper, template clone in projectile-AoE region |
| 0x582270 | 1 | 1017 | same std-container helper, template clone (identical 1017B) in WallOfFire/WallOfMoonlight region |
| 0x449B80 | 1 | 835 | std::map copy/merge internals inside CDerivedStats::Reload |
| 0x449110 | 1 | 752 | std::map internals inside the CopySpellListEntries cluster (FUN_00444ea0) |
| 0x5962E0 | 1 | 662 | VC6 std::deque<INT> internals (deque block math) operating on the member at +0x1986 = the state stack; ours keeps m_stateStack explicitly and drives it via sub_589FF0 (0x589110 family, src/CInfButtonArray.cpp:692) |
| 0x4C5870 | 1 | 619 | VC6 std::set<std::string> insert internals (TString copy + StringContainer_Compare + node new) filling the resource-immunity set from IcewindCGameEffectImmunityToResource::ApplyEffect; ours is ExeSet<std::string> m_resourceImmunities |
| 0x449910 | 2 | 611 | std::map red-black-tree insert internals (RedBlackTree_AddValueInternal) shared by CDamageReduction/SpellStates |
| 0x44AB10 | 2 | 611 | std::map red-black-tree insert internals (SetP1ToP2 shape) called from ApplyEffect containers |
| 0x55C800 | 1 | 611 | VC6 std::map _Tree node alloc (0x1C-byte node, shared _Nil sentinel 0x8E28C0) for IcewindCProjectileTargetMap::m_targets; ours inserts via std::map directly |
| 0x570E00 | 1 | 611 | VC6 std::map _Tree node alloc (0x18-byte node, sentinel 0x8E3E38) for the CProjectileAreaExplosion-family ExeMap<LONG,LONG> m_targetHits |
| 0x4C4C90 | 1 | 607 | same VC6 std::set<std::string> insert family called from CGameEffectImmunitySpell::ApplyEffect; ours: std::set ops on m_resourceImmunities |
| 0x55B5E0 | 1 | 585 | VC6 std::map::insert internals (value copy 0x517000, red-black color flips, rotations 0x55cb50/0x55cbb0) shared by both GatherTargets; ours inserts into std::map directly |
| 0x448740 | 2 | 572 | std::map insert wrapper (calls RedBlackTree_AddValueInternal + Rotate) used by CDerivedStats::Reload |
| 0x448DD0 | 2 | 572 | std::map insert wrapper (calls 0x44AB10 family) used by CDerivedStats::Reload |
| 0x55BBC0 | 1 | 572 | VC6 std::map::insert internals for m_targets (_Nil 0x8E28C0, node alloc 0x55cb30, value copy 0x55ccd0) called by CollectDueStrikes; ours uses m_targets[id] there |
| 0x57AB70 | 1 | 570 | VC6 std::vector::insert (grow+shift, new/delete only), shared by CGroupedSpellList::Load/CProjectile850DDC::Fire/Scorcher::InitializeOffsets; ours notes "Inlined std::vector::insert (0x57AB70)" |
| 0x5876D0 | 1 | 516 | VC6 std::vector<int> growth internals (begin/end/cap at +4/+8/+0xc, sar 2, operator new) for sub_587510 return-by-value, ours ports the logic |
| 0x56F1F0 | 1 | 507 | CProjectileArea dtor = compiler-generated member destruction; ours documents it and has the empty dtor |
| 0x444EA0 | 1 | 505 | VC6 std::vector operator= for 16-byte spell-list entries (assign 0x448630, new+copy 0x448680); ours spells the copy at the FIXME block |
| 0x44B2D0 | 1 | 471 | CDerivedStats copy-internals helper called by our ported operator= |
| 0x44B6C0 | 1 | 465 | damage-reduction container copy helper family, called by the row-70 shared builder |
| 0x44B8A0 | 1 | 453 | container copy helper family with lock guards, per-TU std internals |
| 0x44B500 | 1 | 438 | container copy helper family, same TU shape as rows 75/77/81 |
| 0x44BF20 | 1 | 411 | damage-reduction container copy family helper called by BonusInit/operator= |
| 0x4450A0 | 1 | 401 | spell-list vector resize/rebuild (array_destruct + new) shared by Reload/operator=/spell screens |
| 0x444D10 | 1 | 391 | vector-of-vectors spell-list assign/resize (calls row-71 helper 0x444EA0 and 16-byte copy 0x448630) |
| 0x44C0C0 | 1 | 368 | copy-family helper called only by the 0x449B80 copy/assign cluster, same family as 0x44BF20 |
| 0x52F600 | 1 | 351 | projectile dtor body (RemoveFromArea + CVidCell/CVidBitmap/CVidPalette teardown) behind the 0x52F5E0 deleting entry |
| 0x45E4C0 | 1 | 344 | basic_string assign/grow internals (Tidy/SetLength/PrepareAssign/Detach) with the std length_error vtable 0x869C80 |
| 0x45E6D0 | 1 | 341 | basic_string clone of 0x45E4C0; the 0x869CA0 pointer is another std exception-class vtable, not a game vtable |
| 0x583550 | 1 | 337 | deleting dtor of the atexit-registered static global 0x8E52F8 (vtable 0x8516F0), reached only at process exit, static-exit machinery |
| 0x529800 | 2 | 332 | CProjectileBAM-family dtor pair (deleting dtor 0x5297E0/0x52EB10 + base dtor) destroying members only (CVidCell/CVidPalette/CSound/CObList); ours' compiler-generated dtors cover it, TU sits next to ctor 0x5297B0 |
| 0x52E380 | 1 | 332 | projectile dtor body (RemoveFromArea + CSound/CVidCell/CVidBitmap/CVidPalette/CObList teardown) behind the 0x52E360 deleting entry, compiler member teardown |
| 0x582790 | 1 | 329 | static-init ctor of the atexit-registered global 0x8E52F8 (EH-state cookies, CString-family lib calls, sub-object vtables), called only from the 0x582730 static-init stub |
| 0x57F780 | 1 | 324 | scalar dtor body behind the 0x57F760 deleting entry; ours deletes with empty braces and notes the body is the compiler member teardown |
| 0x596670 | 1 | 303 | CString-array element destructor called in a counted loop from 0x589FF0, whose m_stateStack unwind ours spells as inlined |
| 0x531230 | 1 | 300 | projectile dtor body behind the 0x531210 deleting entry, same RemoveFromArea + video/sound teardown as 0x52E380 |
| 0x534790 | 1 | 300 | projectile dtor body (RemoveFromArea + CSound/CVidCell/CVidBitmap/CVidPalette/CObList teardown) behind the 0x534770 deleting entry, compiler member teardown |
| 0x5751B0 | 1 | 297 | projectile dtor body behind the 0x575190 deleting entry, driving the wall target-map helpers 0x55BAF0/0x55C040/0x55C4D0, compiler member teardown |
| 0x57C680 | 1 | 297 | projectile dtor body behind the 0x57C660 deleting entry (std-node dealloc 0x4C4B20/0x4C5010/0x4C54A0 + CProjectileSingleTarget teardown) |
| 0x57D5D0 | 1 | 297 | rebounding-bolt scalar dtor body behind the 0x57D4C0 deleting thunk; ours documents the thunk and deletes with empty braces |
| 0x580770 | 1 | 297 | wall-family scalar dtor body behind the 0x580750 deleting thunk; ours notes the body stays parked |
| 0x57B0A0 | 2 | 297 | 297B projectile-target-list teardown (node dtors, CircularLinkedList walk, UnknownLock enter/leave, operator_delete) under FUN_0057b080/0x580cc0; ours spells the container teardown inline, thunks named at src/CProjectileSingleTarget.h:158 |
| 0x529AD0 | 17 | 281 | projectile-family implicit dtor bodies (vtable 0x84d9c4 then base 0x84d7b8); ours implicit per src/CProjectileBAM.h:246 |
| 0x532140 | 1 | 281 | projectile dtor body behind the 0x532120 deleting entry, same RemoveFromArea + video/sound teardown family |
| 0x582BA0 | 1 | 269 | TString::Tidy internals of the static-global 0x8E52F8 TU, called only from the static-init stub 0x582730 and the 0x5835xx static-exit dtor |
| 0x426500 | 1 | 246 | res-cache emptier (CRes::CancelRequest + CDimm::ReleaseResObject + array_destruct) called from ~CRuleTables and 397 unwind fdes, compiler member teardown |
| 0x443880 | 1 | 238 | container cleanup (0x4485D0 + list frees) whose only callers are EH unwind fdes, exception-unwind machinery |
| 0x44A950 | 3 | 235 | std::list/map copy-construction internals (SetP1ToP2 shape) shared by operator=/effect Copy |
| 0x44A300 | 1 | 235 | copy-family helper called from CDerivedStats::operator= (TString::ConstructCopy + operator_new), same family as 0x44BF20/0x44C0C0 |
| 0x44C230 | 1 | 235 | point-set helper behind the 0x448B00 copy cluster (0x44C320 + SetP1ToP2 + operator_new), compiler copy code |
| 0x445240 | 2 | 230 | per-TU element-copy helper with UnknownLock + list walk (clone 0x57D4E0 in Icewind effect TU) |
| 0x4C45A0 | 1 | 230 | std::map insert (red-black helpers 0x4C54E0/0x4C5BF0) shared by the persistant-effect ApplyEffect clones; ours spells the container as std::map in the effect classes |
| 0x443970 | 4 | 229 | std-container EH cleanup helper, called only from Unwind thunks |
| 0x43E190 | 1 | 228 | per-instantiation clone of the CResHelper<T,nType>::SetResRef template (CancelRequest/Request/GetResObject dance) reached from the CBaldurMessage TU; ours spells the template once |
| 0x4428A0 | 1 | 228 | exe clone of ours CResHelper<CResCell,nType>::SetResRef template instantiation; behaviour lives once in ours at src/CRes.h:83 |
| 0x442990 | 1 | 228 | exe clone of ours CResHelper<CResBAH,nType>::SetResRef template instantiation, 63 callers over the animation/equip path |
| 0x442A80 | 1 | 228 | exe clone of ours CResHelper<CResMosaic,nType>::SetResRef template instantiation (mosaics on screens/controls) |
| 0x4699F0 | 1 | 228 | exe clone of ours CResHelper<CResSpell,nType>::SetResRef template instantiation, 49+ callers over ApplySpell/FireSpell |
| 0x4C5D90 | 1 | 228 | exe clone of ours CResHelper<CResEffect,nType>::SetResRef template instantiation behind the apply-effect-equp-item effects |
| 0x4EC030 | 1 | 228 | exe clone of ours CResHelper<CResItem,nType>::SetResRef template instantiation, called from CItem::CItem |
| 0x47A5C0 | 1 | 225 | exe clone of ours CResHelper<CResBitmap,nType>::SetResRef template instantiation, 13+ callers over animation/area/portrait paths |
| 0x4EBF40 | 1 | 225 | exe clone of the SetResRef template for the sound res (CProjectile::OnArrival/Fire, CWeather::SetRainSound/SetWind call it); ours spells the template once |
| 0x5836F0 | 1 | 224 | static-init cluster of the TString-global TU: called by 0x582790/0x582ba0 (rows 113/134) and a CRT tail; helper plumbing |
| 0x727DF0 | 1 | 222 | MFC container node helper (CPlex_Create + CString ops) called only from CGameSprite::sub_720B50 |
| 0x5299B0 | 1 | 218 | scalar dtor body of CProjectile84D8B8 (deleting thunk 0x529990): stamps base vtable 0x84D7B8 and tears down members; ours declares no dtor, implicit teardown suffices |
| 0x448470 | 3 | 217 | std/MFC container destructor clones: 0x5370C0 is the VC6 std::set<LONG> _Tree dtor we cite in DecodeProjectile's chain-lightning case; 0x448470/0x5F99A0 are the same-shaped node-freeing dtors for CDerivedStats/CGamesprite containers |
| 0x45E3D0 | 2 | 217 | VC6 std::string (TString) assign internals with length_error throw (__CxxThrowException), two per-TU clones |
| 0x448C70 | 1 | 214 | UnknownContainerDerived_Reload called by CDerivedStats ctor+Reload; ours spells the same list-emptying inline inside Reload (0x4440F0) |
| 0x448980 | 5 | 204 | std::list clear/destruct wrappers (calls 0x449400 walker) used by CDerivedStats ctor/Reload + effect dtors |
| 0x448B00 | 1 | 195 | whole-range erase of the damage-reduction vector from CDerivedStats::Reload; ours cites the call site and spells m_damageReductions.clear() |
| 0x443A60 | 1 | 194 | EH-unwind-only cleanup (13 Unwind@ callers): CircularLinkedList_GetLastNode + lock + operator_delete teardown |
| 0x4F5400 | 1 | 185 | CMessage-subclass ctor stamping the base CMessage vtable 0x847B40 with member copies; built where the exe inlines it into the message pump |
| 0x529E50 | 2 | 183 | area-projectile dtor body (RemoveFromArea + CSound/CObList teardown) behind the 0x529E30 deleting entry, compiler member teardown |
| 0x4C4EF0 | 1 | 176 | UnknownContainerDerived_Find (StringContainer_Compare) called from CheckSpellUseful and a CGameEffect helper; ours spells the lookups over CImmunitiesEffect members |
| 0x7C8830 | 1 | 169 | zlib compress2 worker statically linked in the exe; ours calls the system zlib from CUtil::Compress (comment cites the 0x780b25 call site). |
| 0x5961A0 | 1 | 162 | EH-unwind cleanup reached from three Unwind@ sites that only runs operator_delete - compiler teardown. |
| 0x537010 | 1 | 161 | VC6 std::list out-of-line node/sentinel init called by CProjectile::DecodeProjectile (self-referential 20-byte head node via ds:0x8d48b4); ours spells the std::list member via the header. |
| 0x537220 | 1 | 156 | TString set helper (Tidy/Grow via 0x7f9ac2) with 26 callers across CProjectile spell lists - container plumbing; ours spells the containers per header. |
| 0x7C88E0 | 1 | 156 | zlib uncompress worker; ours calls the system zlib from CUtil::Uncompress with the retry loop documented there. |
| 0x64F700 | 26 | 151 | EH-scoped UI-control dtor bodies (CVidFont/CVidCell/CString/array_destruct cleanup) for multiplayer-screen controls |
| 0x7B3F66 | 1 | 146 | mid-function fragment (starts on flag tests, colour-scale imul/shr chain) of the CVidMosaic-TU rescaler; entered only by fall-through from neighbour FUN_007b3ff8 |
| 0x44AF60 | 1 | 139 | recursive CDerivedStats copy helper (TString ConstructCopy + operator new), part of the 0x448B00 copy family ours cites in Reload. |
| 0x596250 | 1 | 139 | CInfButtonArray operator_delete glue called from OnLButtonPressed/sub_589FF0 - the state-stack teardown ours inlines. |
| 0x5968C0 | 1 | 139 | same CInfButtonArray operator_delete cluster (called from FUN_005962e0). |
| 0x449880 | 4 | 138 | std-container copy/assign internals with CSingleLock UnknownLock guards, per-TU clones (CDerivedStats::Reload, CPersistantEffect::Copy, CProjectileArea ctor callers) |
| 0x44A460 | 1 | 138 | UnknownContainer construct plumbing (lock+new/delete) behind the immunities/bounce members; ours spells the containers via headers. |
| 0x44B010 | 4 | 135 | VC6 per-TU node alloc/init helpers for the damage-reduction container TU (incl. 0x55C440 clone in IcewindCProjectileTargetMap TU) |
| 0x44BE90 | 1 | 135 | TString::Grow cleanup (operator_delete only) - container plumbing. |
| 0x5969F0 | 1 | 132 | CInfButtonArray state-stack cluster (called by sub_589FF0, no own calls). |
| 0x596A80 | 1 | 132 | same CInfButtonArray state-stack cluster. |
| 0x59EBD0 | 1 | 129 | CGameObjectArray-region node cleanup (CObList/CPtrList RemoveAt + delete); ours spells the array with std containers. |
| 0x727ED0 | 1 | 126 | CPlex_FreeDataChain + CString teardown reached from 21 unwind sites - MFC allocator plumbing. |
| 0x727CD0 | 1 | 124 | MFC CPlex::Create wrapper used by CGameSprite::AIUpdate/AddToArea/CompressTime for AI-node pools; ours spells the pools via std containers. |
| 0x40AC60 | 1 | 118 | constructs a CAIObjectType with no code refs and no data pointers - CRT static-init stub (init-table refs are data, invisible in exe.asm). |
| 0x56BDD0 | 1 | 118 | TString Grow/SetLength helper called from the 0x7F9xxx TString internals and one effect ApplyEffect; the TString family ours spells at src/TString.h:16 |
| 0x596580 | 1 | 114 | operator_delete-only helper of the CInfButtonArray state-stack cluster (caller FUN_005962e0) |
| 0x78D7F0 | 1 | 108 | MFC CPlex FreeDataChain teardown of the CDimm key-table chains; ours spells the table lifecycle in DestroyKeyTable at src/CDimm.cpp:678 |
| 0x56F180 | 1 | 107 | operator_delete-only, called from 9 EH-unwind thunks; VC6 unwinding glue in the CProjectile TU |
| 0x727D50 | 1 | 104 | CPlex::FreeDataChain teardown of the CGameSprite AI-node pools (AIUpdate/CompressTime/MoveToBack callers); ours spells the pools with std containers |
| 0x7C1D70 | 1 | 104 | no direct callers; constructs CRes substruct2 + CPtrList - static-init stub (init-table refs are data, invisible in exe.asm) |
| 0x4C4FA0 | 4 | 102 | tiny per-TU std list/map accessors behind GetTargets/CollectDueStrikes/BarbarianRage::OnRemove |
| 0x5967A0 | 1 | 102 | new/delete pair helper under CInfButtonArray::SetState (state-stack cluster) |
| 0x794050 | 1 | 102 | EH-unwind-only cleanup (~CTlkFileOverrideHeader + CString + CFile) in the TLK override loader |
| 0x596980 | 1 | 101 | call-less helper of the CInfButtonArray state-stack cluster (sub_589FF0/FUN_005962e0 callers) |
| 0x596600 | 1 | 98 | call-less helper under CInfButtonArray::OnLButtonPressed (state-stack cluster) |
| 0x429100 | 1 | 97 | EH-unwind-only cleanup (CString helpers 0x7f964a/0x7f9a0e) in the WinMain startup TU |
| 0x596810 | 1 | 96 | call-less helper under CInfButtonArray::sub_589FF0 (state-stack cluster) |
| 0x5477A0 | 3 | 95 | CPlex_FreeDataChain callers (0x5477A0/0x646940/0x767260 plus unwind fdes), MFC fixed-allocator chain free, library template code |
| 0x547800 | 1 | 93 | CPlex::Create pool allocation inside MFC list plumbing (MoveToFront/GetChapterText/FindPath/GetAllLinks callers); ours spells the lists with std containers |
| 0x4EDA50 | 1 | 90 | EH-unwind-only CStringArray/CString teardown in the CtrlAltDelete TU |
| 0x583820 | 1 | 88 | initializes five embedded self-referential list heads of the Icewind586B70 target-map singleton; VC6 std::list member init ours spells with std containers |
| 0x44AE70 | 5 | 86 | VC6 _Tree tiny helpers incl. 0x55CBB0=_RotateRight (proven by the row-55 insert dis), per-TU clones |
| 0x44A4F0 | 1 | 86 | 86B no-call helper under CDerivedStats::operator= (copy-family clone) |
| 0x4C5CB0 | 1 | 86 | std::list node splice/relink (sentinel ds:0x8d13e8) under the ApplyEffectList caller; VC6 list internals - ours spells the list (m_whenStruckList) at src/CDerivedStats.h:651 |
| 0x7A6840 | 1 | 85 | no direct callers, CString_Destruct only; unreferenced dtor stub (CNetwork TU), static-init |
| 0x402A50 | 1 | 84 | CString-array teardown glue (array_destruct + operator_delete + CString_Destruct) shared by 12 sites incl. GetChapterText/LoadLines; ours spells the arrays with std::vector<CString> |
| 0x44ADF0 | 5 | 82 | VC6 _Tree tiny helpers incl. 0x55CB50=_RolateLeft (proven by the row-55 insert dis), per-TU clones |
| 0x4C5C50 | 1 | 82 | std::list node unlink/relink (sentinel ds:0x8d13e8), sibling of 0x4C5CB0; VC6 list internals under the ApplyEffectList caller |
| 0x44AED0 | 4 | 81 | VC6 std red-black tree rotations (_Rotate) for the std::map containers; ours spells the damage-reduction container as CDamageReductionList over std::vector |
| 0x4485D0 | 1 | 81 | operator_delete-only helper under FUN_00443880/FUN_005f98b0 (CDerivedStats container free family) |
| 0x4C5D30 | 1 | 81 | std::list node navigation (find first/last vs sentinel ds:0x8d13e8) under ApplyEffectList + ImmunityToResource::ApplyEffect; VC6 list internals |
| 0x596870 | 1 | 78 | call-less helper under CInfButtonArray::sub_589FF0 (state-stack cluster) |
| 0x448580 | 1 | 77 | operator_delete-only shared helper with 70 callers (~CGameSprite, screens, AsynchronousUpdate); CDerivedStats container deletion glue |
| 0x5402E0 | 1 | 77 | CResRef ctor+operator= pair clone under CRuleTables::CRuleTables; per-instantiation clones of the CResRef helpers ours spells at src/CRes.h:83 |
| 0x582980 | 1 | 77 | UnknownLock Enter/Leave guard with 4 EH-unwind cleanup paths under FUN_005834e0 (Icewind586B70 TU); lock-glue ours spells with RAII |
| 0x425B80 | 1 | 76 | ~CSound + CString member-cleanup glue shared by 269 callers (ExecuteAction, CGameSprite ctor, CreateControl); VC6 merged member-dtor helper |
| 0x4278E0 | 1 | 76 | ~CUIManager + ~CWarp member-cleanup glue under CBaldurEngine_004278c0 and 41 unwind thunks; VC6 merged member-dtor helper |
| 0x448630 | 1 | 76 | 76B helper (operator_delete family) shared by ClearMarshal/screen-reset/creature-file callers; CDerivedStats container deletion glue |
| 0x5837D0 | 1 | 76 | UnknownLock Enter/Leave + CRT-thunk callers (FUN_005836f0/0x7f85db...) in the Icewind586B70 TU; lock-guard glue ours spells with RAII |
| 0x4D3D90 | 1 | 75 | ~CUIPanel + CObList_RemoveAll member-cleanup glue shared by three screens EngineDestroyed/GameUninit; VC6 merged member-dtor helper |
| 0x7280F0 | 1 | 75 | ~CAIObjectType + CPlex_FreeDataChain under ~CGameSprite; MFC AI-node pool teardown, ours spells the pools with std containers |
| 0x45E640 | 1 | 74 | ~exception + operator_delete with function-table slots 869CBC/869D34; EH state cleanup glue |
| 0x55BB40 | 1 | 68 | CircularLinkedList_DeleteAllNodesAtAndBefore shared by 17 sites (Reload/CheckModal/persistant effects); container internals ours spells in ExeList |
| 0x44B1E0 | 6 | 67 | tiny per-TU std container helper (67B, no calls) behind 39 container-op call sites |
| 0x4670C0 | 2 | 67 | CString-destructor-only helper called from AsynchronousUpdate/message sites and unwinds - compiler cleanup traffic. |
| 0x44B230 | 1 | 67 | UnknownContainer4_GetPrevious (list prev-walk) under BonusInit/Reload family; CDerivedStats container plumbing |
| 0x40F120 | 1 | 63 | CString-dtor helper under FUN_0040f100 + unwind thunk; EH cleanup glue in the CBaldurMessage TU |
| 0x4464A0 | 1 | 61 | 61B no-call helper shared by BonusInit/spell-list Remove/chargen buttons; CDerivedStats container glue |
| 0x45E830 | 1 | 61 | operator_delete-only helper under 51 unwind thunks; EH cleanup glue |
| 0x449840 | 6 | 59 | 59B per-TU std-node dealloc helper (recursive + operator_delete), 39 callers incl. both wall projectile dtors |
| 0x5836B0 | 1 | 59 | UnknownLock Enter/Leave glue with CRT-init-thunk callers in the Icewind586B70 TU; lock-guard plumbing ours spells with RAII |
| 0x448C00 | 1 | 56 | 56B copy plumbing under CDerivedStats::operator= (calls 0x44b8a0); CDerivedStats container glue |
| 0x582930 | 1 | 56 | UnknownLock Enter/Leave glue shared by five Icewind586B70-TU callers incl. CRT thunks; lock-guard plumbing |
| 0x40FAD0 | 2 | 55 | CResRef ctor+operator= pair clone used by 39 res-creating sites; per-instantiation clones of the CResRef helpers ours spells at src/CRes.h:83 |
| 0x44AD80 | 1 | 52 | CircularLinkedList_DeleteNode shared by 14 sites (CheckModal/SetModalState/ApplyEffect/operator=); container internals ours spells in ExeList |
| 0x45E390 | 1 | 51 | compiler-emitted std::bitset<256>::test (assert 0x45e3d0) under EvaluateStatusTrigger/UpdateButtons; ours spells .test inline and names these helpers in the src/CGameAIBase.cpp:8975 comment |
| 0x596B10 | 1 | 51 | 51B no-call helper under FUN_005962e0 in the CInfButtonArray state-stack cluster |
| 0x596B50 | 1 | 49 | 49B no-call helper under FUN_005962e0 in the CInfButtonArray state-stack cluster |
| 0x583030 | 1 | 48 | 48B virtual at slot 0x8610F4 of the tiny helper class whose vptr 0x8610E4 is stored by CRT static-init thunk 0x7f861f and ctor 0x582790; byte-peek through two pointers — library/lock plumbing, not player-facing behaviour |
| 0x583440 | 1 | 47 | 47B virtual at slot 0x86110C of the same 0x8610E4-vptr CRT-init helper class; only callee is CRT thunk FUN_007e9196 — library plumbing |
| 0x723AF0 | 1 | 44 | operator_delete + CString_Destruct reachable only from unwind thunks; EH cleanup glue |
| 0x401000 | 1 | 42 | element-loop glue (calls [ebx] per element with stride) under CGameSprite::CGameSprite; eh vector ctor/destructor iterator |
| 0x4490E0 | 1 | 42 | 42B operator_new node alloc for the whenStruck list; container glue — ours documents the 0x24-byte node and this address at src/CDerivedStats.h:537 |
| 0x55BB90 | 1 | 42 | CircularLinkedList_NewNode shared by 16 effect/projectile/modal sites; container internals ours spells via its own list and names in the src/CProjectileArea.cpp:348 comment |
| 0x44AF30 | 1 | 41 | 41B copy plumbing under FUN_00447f30 calling 0x44b8a0; CDerivedStats container glue |
| 0x448700 | 3 | 40 | three 40-byte container-loop clones called from the CDerivedStats ctor/Reload; ours folds them into the ctor clear block. |
| 0x5829E0 | 1 | 40 | 40B virtual at slot 0x861130 of the 0x86111C-vptr helper class (ctor 0x582980, CRT static-init thunk 0x7f85fa); no calls — library plumbing |
| 0x728160 | 1 | 38 | ~CAIObjectType teardown under ~CGameSprite; VC6 merged member-dtor glue (sibling of 0x7280F0) |
| 0x7B626C | 1 | 38 | EH-resume fragment of the TLK-writing function at 0x7b623c (stores TLK-space magic 0x204b4c54); row generator split at the EH boundary |
| 0x5828E0 | 1 | 37 | UnknownLock Enter/Leave glue under FUN_00582790 and CRT thunk 0x7f9ccb; lock-guard plumbing |
| 0x44B4D0 | 1 | 35 | 35B under FUN_00449110; CDerivedStats container glue |
| 0x57AB40 | 1 | 34 | CSummonLimitStruct_Destruct (operator_delete) under ~CGameSprite/chargen button/Icewind586B70::Destroy/unwind; ours keeps the summon registry as plain vector<Entry> (src/Icewind586B70.h:13) so no per-node dtor exists |
| 0x596950 | 1 | 34 | 34B under CInfButtonArray::SetState; state-stack cluster |
| 0x448550 | 1 | 33 | 33B under CDerivedStats::operator=; copy plumbing |
| 0x448AD0 | 1 | 33 | 33B under CDerivedStats::operator=; copy plumbing |
| 0x448BD0 | 1 | 33 | 33B under BonusInit/operator=/FUN_00447f30 calling 0x445240; CDerivedStats container glue |
| 0x4D35F0 | 1 | 32 | CRect_Construct under CUIPanel::Render; trivial ctor glue ours inlines at each render site |
| 0x4051F0 | 3 | 31 | ~CMessage deleting-dtor trio (vtable slots 847B40/84C33C/85C244); scalar/vector deleting-dtor thunks are compiler-generated |
| 0x7D9850 | 1 | 31 | audioOpen (Interplay MVE movie-audio library) with vtable 8BE3D0 + _strrchr; third-party static-linked |
| 0x4010D0 | 505 | 30 | scalar deleting destructor thunks (call inner dtor, test flag bit0, operator delete 0x7fc984, ret 4) |
| 0x6F2CC0 | 2 | 30 | scalar deleting dtor (calls ~CGameSprite + operator_delete) shared at vtable slots 85BDD4/85DD7C/85DDD0 across CGameSprite-derived vtables; ctor EH-unwind caller; B3AUTO compiler-generated |
| 0x47C870 | 1 | 30 | CPtrArray_Destruct + operator_delete with vtable slots 848EDC/848FD4/848FE0; merged dtor glue |
| 0x780A90 | 1 | 30 | CRes_UnknownSubstruct2_Construct with no direct callers; CRes framework glue ours spells inline in the CRes read paths |
| 0x55CCD0 | 1 | 29 | 29B no-call helper in the CircularLinkedList TU (0x55B-0x55C range); container plumbing |
| 0x4296D0 | 1 | 28 | 28B under FUN_004296b0 plus 46 unwind thunks; EH cleanup glue |
| 0x45B270 | 1 | 28 | CString_operator== (strcmp wrapper) under EvaluateStatusTrigger; ours compares via its own CString operators inline at the trigger sites |
| 0x78AED0 | 1 | 28 | _free under a single unwind thunk; EH cleanup glue |
| 0x44B4B0 | 1 | 27 | 27B under the 0x44b2d0/0x44b500/0x44b6c0 cluster; CDerivedStats container glue |
| 0x4C5770 | 1 | 27 | 27B operator_new under CPersistantEffect84C4D4 ctor plus 14 others; persistant-effect node alloc glue |
| 0x4C5D10 | 1 | 27 | NewUnknownContainer4 under FUN_004c4c90 (ApplyEffectList); container glue ours spells via ExeList |
| 0x55CB30 | 1 | 27 | 27B operator_new under FUN_0055bbc0; CircularLinkedList TU plumbing |
| 0x59EB40 | 1 | 27 | operator_delete under 8 unwind thunks; EH cleanup glue |
| 0x40A110 | 28 | 25 | 25-byte CPtrList member-init/EH helpers shared by CAIGroup/CAIResponseSet call sites |
| 0x44AE50 | 5 | 25 | five 25-byte no-call clones shared by CDerivedStats/CGameEffect/CProjectileArea paths - compiler-cloned tail helper. |
| 0x44AFF0 | 1 | 25 | UnknownContainer4_GetFirstNonSentinel under UnknownContainerDerived_Reload; container internals ours spells in ExeList |
| 0x44BA70 | 1 | 24 | 24B under CDerivedStats::operator= and IcewindCGameEffectWhenStruck::ApplyEffect; whenStruck-list glue |
| 0x582910 | 1 | 24 | 24B guarded virtual-Release glue called from CRT init thunks (0x7f8d57/0x7f8eff/0x7f9570/0x7f98b8) and unwind thunks; plumbing of the 0x8610E4/0x86111C helper singletons ours keeps as plain members |
| 0x4486D0 | 1 | 23 | 23B shared by CDerivedStats/CGameSprite/CMessageSpriteUpdate ctors; member-ctor glue |
| 0x5710D0 | 1 | 23 | 23B null-guarded 8-byte member copy under FUN_00570e00; copy glue |
| 0x4C4B70 | 1 | 22 | 22B 5-byte {dword,byte} copy beside SpellStates_Set/Get (0x4C4B90/0x4C4BF0); ours stores m_spellStates as std::bitset and copies inline |
| 0x6A0A80 | 1 | 21 | operator_delete under FUN_006a0c20 plus unwind thunks in the CScreenWorldMap region; EH cleanup glue |
| 0x56E1F0 | 1 | 20 | 20B under 12 unwind thunks; EH cleanup glue |
| 0x582B50 | 1 | 20 | lock-class virtual (vptr 0x86111C slot 0x20) calling lock glue 0x5836b0 with -1; ours Icewind586B70.h keeps the singleton lock-free with no virtuals |
| 0x582B70 | 1 | 20 | twin lock-class virtual (vptr 0x86111C slot 0x24), same shape; ours has no such virtuals |
| 0x443400 | 1 | 19 | array_destruct under 17 unwind thunks; EH cleanup glue |
| 0x45B1E0 | 1 | 19 | 19B strcmp wrapper under EvaluateStatusTrigger; CString-compare family ours spells inline |
| 0x45B220 | 1 | 19 | 19B CString_operator== wrapper under EvaluateStatusTrigger; same family |
| 0x45B250 | 1 | 19 | 19B CompareStrings wrapper under EvaluateStatusTrigger; same family |
| 0x45EA80 | 1 | 19 | VC6 min(int) template instantiation under EvaluateStatusTrigger/ExecuteAction; std template glue |
| 0x45EAA0 | 1 | 19 | min(byte) variant, same family |
| 0x45EAC0 | 1 | 19 | min(short) variant, same family |
| 0x51DE20 | 1 | 18 | 18B two-dword copy (CPoint-ish ctor/assign) shared by 10 callers; copy code ours spells inline |
| 0x517000 | 1 | 17 | 17B SetP1ToP2 assign glue across 30 AoE/projectile callers; copy code ours spells inline |
| 0x547880 | 1 | 17 | 17B rep-stosd dword-array zero under GetChapterText/GetAllLinks; zero-init glue ours spells as memset |
| 0x55F6F0 | 1 | 17 | CGameEffect_opcode_411_Destruct calling CSound::~CSound; merged member-dtor glue |
| 0x409800 | 1 | 16 | CNode_PopNext shared by AI/trigger/damage callers; linked-list plumbing ours spells via its own containers |
| 0x45E380 | 1 | 16 | Construct_bitset_Struct (std::bitset ctor); ours comment names these std helpers at src/CGameAIBase.cpp:8975 |
| 0x78C4E0 | 1 | 16 | LESS_THAN sort comparator under CResCache::AddFileToCache; std sort glue ours spells inline |
| 0x793D80 | 1 | 16 | 16B CString-compare glue under CTlkTable::AddTlkFile (tables 85DD94/85DDE8/85E800); comparator glue |
| 0x4C5B20 | 1 | 15 | CircularLinkedListNode_GetPreviousAndSelf; container glue ours spells in ExeList |
| 0x582970 | 1 | 15 | 15B under two unwind thunks; EH cleanup glue |
| 0x448AC0 | 1 | 14 | operator_delete under FUN_00443a60 plus 88 unwind thunks; EH cleanup glue |
| 0x5F9AA0 | 1 | 14 | CircularLinkedList_GetLastNode across 38 callers; container glue ours spells in ExeList |
| 0x65F8F0 | 1 | 13 | 13B base+i*4 array-index helper shared by trigger eval/lua/save screens; indexing glue ours spells inline |
| 0x448730 | 1 | 12 | 12B under FUN_00443a60; CDerivedStats container glue |
| 0x401A20 | 4 | 11 | 11-byte ~CRes call-thunk clones at 0x401A20/0x423760/0x5776D0/0x582780 under FUN wrappers + unwind thunks; merged member-dtor glue |
| 0x403310 | 1 | 11 | 11B stores global 0x8C1758 into the object, under EvaluateStatusTrigger/ExecuteAction/DecodeEffect; static-accessor glue ours spells inline |
| 0x4486F0 | 1 | 9 | CDerivedStatsUnknown_Construct shared by CDerivedStats/CMessageSpriteUpdate ctors; member-ctor glue |
| 0x4063D0 | 1 | 8 | 8B CObList_Destruct under three unwind thunks; EH cleanup glue |
| 0x40A100 | 3 | 7 | three 7B shape-clones (0x40A100/0x54FAC0/0x769670), vptr-only ctors called from 436 EH unwind thunks; ctor glue |
| 0x41E160 | 1 | 6 | CString_GetLength; CString getter glue ours spells inline |
| 0x7BB5C0 | 1 | 6 | KERNEL32.DLL DebugBreak import thunk with no direct callers; CRT/debug plumbing |
| 0x42D790 | 7 | 5 | CSingleLock_Destruct 5-byte clones at 0x42D790/0x557FB0/0x575B20/0x57E1A0/0x59EC80/0x653D70/0x793E70 with 828+ callers; lock glue ours spells with RAII |
| 0x45B200 | 1 | 4 | CPtrList_GetCount; container getter glue ours spells inline |
| 0x45B210 | 1 | 4 | 4B member getter shared by trigger eval/button array/character screen; getter glue |
| 0x45B240 | 1 | 3 | 3B this-return getter shared by four callers; getter glue |
| 0x47C840 | 3 | 1 | three 1B nullsubs (0x47C840/0x480470/0x480750); vtable padding |
