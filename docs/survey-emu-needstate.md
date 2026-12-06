# NEEDS-STATE rows -> emu cases: re-check, fixture groups, batch plan (Task 96)

Planning survey only — no emu cases were added by this change.

Inputs: the NEEDS-STATE rows of docs/survey-203-emu.md, -2, -3 and -4,
GLM lane only. 66 rows are Bart's lane (CGameSprite*, CGameEffect*,
IcewindCGameEffect*, CPersistantEffect*, CScreen*, CUIControl*,
CInfButtonArray*) and out of scope per the brief. Rows classified: **313**.

Headline: every surveyed blocker was re-checked against the current tree.
**228 of the 313 rows become emu-caseable** under 8 fixture groups plus a
zero-fixture bucket; 85 stay
SKIP (82 host-bound video/OS/audio/movie rows + 3 TLK-self rows). The re-check
flipped whole blocker families because four layout fixes landed on main since
the surveys:

| Fix | Commit(s) | Retires |
|---|---|---|
| CList/CPtrList/CObList in MFC member order (m_pNodeHead/m_pNodeTail/m_nCount+0xC/m_pNodeFree/m_pBlocks/m_nBlockSize+0x18) | ae989a6df | every "CList 16B vs 28B" / container-layout blocker |
| CRITICAL_SECTION shim == exe RTL_CRITICAL_SECTION (24 B); CCriticalSection pinned 32 B | 42560cefa, 591c81062, 03f5eaee0, 4c86454c0 | every critical-section blocker |
| CChitin pack(2), sizeof == 0x1C50 (static_assert src/CChitin.h:282) | 532e51c32 | chitin-layout blockers |
| CRes fully annotated (src/CRes.h:41-54) | (annotation, verified vs 0x402940) | every bare "CRes offsets" blocker |

Also stale: survey-4's "static-CRT operator_new is not IAT-hookable" — add_stub
hooks direct/static-CRT calls by code address, so VC6 STL-internal rows are not
auto-SKIP (they move to G9-STL with a risk note instead).

Row address in the tables = exe address; "blocker" = the surveyed blocker text,
kept verbatim so a re-check can be audited.

## 1. Every row, grouped by the fixture it needs

### NOW-LAYOUT (6 rows)

Blocker re-check: **every blocker in this bucket was a layout bug fixed on main** since the surveys were written — CList/CPtrList/CObList back in MFC member order (ae989a6df), CRITICAL_SECTION shim = the exe's 24-byte RTL_CRITICAL_SECTION (42560cefa) with CCriticalSection pinned at 32 B (591c81062, 03f5eaee0, 4c86454c0), CChitin pack(2) sizeof == 0x1C50 (532e51c32, static_assert src/CChitin.h:282), and CRes fully annotated (src/CRes.h:41-54). **CASEABLE now, zero fixture.**

| Address | Function | Surveyed blocker (verbatim) |
|---|---|---|
| `0x00402940` | CResBinary::Demand | CResBinary::Demand - CRes offsets blocker |
| `0x005CBC80` | CResInfTile::CResInfTile | CResInfTile ctor - CRes offsets differ |
| `0x00554870` | CVisualEffect::CVisualEffect | 3 MFC CPtrList members via 0x7FB239; container layout blocker |
| `0x005549D0` | CVisualEffect::~CVisualEffect | dtor tears down 3 MFC CPtrList members - container layout blocker |
| `0x0077E8A0` | CResWave::ParseNormalWave | parses through a loaded CRes (CRes/CChitin offset blocker); synthetic RIFF does not reach it |
| `0x00782020` | CDimm::~CDimm | dtor walks MFC CObList members (CList 16B/28B blocker); evidence file is comment-only |

### G1-GLOBALS (31 rows)

Re-check: no blocker stands. These rows deref engine globals (pGame / BaldurChitin / named statics); the c405f60 precedent (CAIGroup::AddToSearch) already plants g_pBaldurChitin + CInfGame + CGameObjectArray constants on both sides, and image-region global writes do not force DIFF in machine.py — only global READS must be planted per-side. **CASEABLE, fixture effort S.**

| Address | Function | Surveyed blocker (verbatim) |
|---|---|---|
| `0x0051EAB0` | CProjectile_AddEffect2 | DAT_008cf6d8 bytes +0x1032/+0x1033 |
| `0x0054D460` | CSwitchCDStatus::Init | statics + screen size |
| `0x007ACC40` | CVidImage dtor | DAT_009068f8 refcount + statics |
| `0x0052E9F0` | CProjectileExplodingFlame::CProjectileExplodingFlame | derefs game singleton master bitmap at game+0x1C54 |
| `0x00432BA0` | CBaldurMessage::OnCharacterPartyOrderReply | world-screen singleton branch; tests drive guards only |
| `0x004282C0` | CBaldurEngine::OnLeftPanelButtonClick | engine screen singletons plus vtable dispatch, StartSinglePlayer |
| `0x00580B30` | CProjectileLightningBolt::Fire | reads g_pBaldurChitin game objectArray chain |
| `0x005300E0` | FUN_005300e0 | palette range set from master bitmap singleton; untested |
| `0x0052E230` | CProjectileExplodingWeapon::CProjectileExplodingWeapon | palette range from master bitmap singleton |
| `0x00532CA0` | CProjectileSPBRNHND::CProjectileSPBRNHND | derefs pGame+0x1c54 for the palette source (CInfGame layout) |
| `0x0043A470` | CBaldurMessage::OnSendAreaMapNote | direct DAT_008cf6d8 deref + GetArea/GetAreaNotes chain |
| `0x0043A7C0` | CBaldurMessage::OnAnnounceAreaMapNote | GetObjectGame + DAT_008cf6d8 singleton chain |
| `0x00502EB0` | CMessageLoadDialog::Run | GetScreenWorld → live dialog chain (0x4FE5B0 precedent) |
| `0x00432A10` | CBaldurMessage::OnCharacterPartyOrderStatus | DAT_008cf6d8/dc derefs + CBaldurEngine::CheckEnableLeftPanel |
| `0x00534C10` | FUN_00534c10 | direct pGame deref in AIUpdate tail |
| `0x0057EB30` | FUN_0057eb30 | direct DAT_008cf6dc deref in the Sunray AIUpdate tail |
| `0x00578AB0` | CProjectileSingleTarget_AIUpdate | direct pGame deref |
| `0x0052E4D0` | CProjectileExplodingWeapon::AIUpdate | direct pGame deref |
| `0x0056D0A0` | FUN_0056d0a0 | direct pGame deref in AIUpdate |
| `0x00515CC0` | CMessageStoreMarkup::Run | DAT_008cf6d8/dc derefs + CScreenStore::Update* panels |
| `0x005E1B20` | FUN_005e1b20 | direct BaldurChitin + pGame derefs |
| `0x005ECE70` | FUN_005ece70 | direct pGame deref |
| `0x0059AEF0` | CGameRemoteObjectArray::Add | direct BaldurChitin deref |
| `0x00587DF0` | CButtonArray_GetFeatQuickButtons | direct pGame deref + runtime-parsed 2DA statics (0x8f8e70/74, 0x8f9338/3c) |
| `0x00587F80` | FUN_00587f80 | direct pGame deref |
| `0x005596A0` | CWorldMap::GetAreaIndex | direct deref `*(pGame + 0x1c54)` (DAT_008cf6dc) |
| `0x004668B0` | CGameAIBase::StartMusic | music start; ours NOTE stub |
| `0x005760B0` | CProjectileArea8507C8::AIUpdate | AIUpdate = 3 virtual calls via vtable slots |
| `0x0047BBD0` | CGameAreaNotes::DeleteANote | needs live map screen controls |
| `0x00503E60` | CMessage112::Run | needs a live CSound and game |
| `0x0062D1F0` | FUN_0062d1f0 | needs the inventory screen with a party |

### G2-OBJARRAY (48 rows)

Re-check: c405f60 already plants the object-array constants, a sprite vtable+fields, and GetDeny/ReleaseDeny stubs — this fixture is that case generalized into a shared helper. All rows below are **CASEABLE under one fixture (M)**; per-row variety is which member types the planted objects need (sprites, doors, containers, projectiles).

| Address | Function | Surveyed blocker (verbatim) |
|---|---|---|
| `0x0042E0C0` | CBaldurMessage::OnUpdateDemandCharacterSlot | character slots / object array / party sprite |
| `0x005749A0` | CProjectileArea850078::ApplyToTargets | walks game object array |
| `0x00574AA0` | CProjectileArea850114::ApplyToTargets | walks game object array |
| `0x00529950` | CProjectile84D8B8::Fire | walks game object array |
| `0x0057D230` | CProjectile850F9C::Fire | walks game object array |
| `0x005306F0` | FUN_005306f0 | g_game global chain, CSound, object-array delete |
| `0x00509B80` | CMessage51::Run | GetDeny/ReleaseDeny global array, virtual on fetched sprite |
| `0x004CEBE0` | CGameTrigger::IsOver | g_game area fields, CAIGroup party leader, poly state |
| `0x005114D0` | CMessageVisualEffect::Run | needs standing game and sprite share state; no test drives Run |
| `0x0055B1B0` | IcewindCProjectileWallTargetMap::GatherTargets | needs live CGameArea object array via GetAllInPoly |
| `0x005884B0` | FUN_005884b0 | g_pBaldurChitin GetDeny needs real party sprites |
| `0x00588760` | FUN_00588760 | same singleton/deny state as 0x5884B0 |
| `0x00405A10` | CAIGroup::GetFormationFaces | GetShare/ReleaseShare need the live CGameObjectArray singleton |
| `0x00588300` | FUN_00588300 | needs selected party sprite; g_game chain GetShare |
| `0x00595C80` | FUN_00595c80 | g_game chain; GetShare live object; exemption says party sprite |
| `0x00595D60` | FUN_00595d60 | g_game chain; GetShare; group spell check |
| `0x004313E0` | CBaldurMessage::OnObjectDelete | remote array walk plus GetDeny/Delete/ReleaseDeny |
| `0x0052F9E0` | CProjectileSkullTrap::AIUpdate | g_game gate, sparkle new, audio, object array delete |
| `0x005170F0` | FUN_005170f0 | needs global object array, sprites and effect lists |
| `0x0045C030` | CGameAIBase_GetTargetShareAIType | target-chain GetShare walk needs real sprites |
| `0x0045BDD0` | CGameAIBase_GetTargetShareType | target-chain GetShare walk needs real sprites |
| `0x0046D7E0` | CGameArea::GetAllInPoly | area list walk, GetShare plus virtual dispatches |
| `0x00432610` | CBaldurMessage::SendCharacterPartyOrderStatus | GetShare ×2 + SendFullSettingsToClients + DAT_008cf6dc deref |
| `0x00430DC0` | CBaldurMessage::SendObjectDelete | GetShare + SendSpecificMessage + DAT_008cf6dc deref |
| `0x00431140` | CBaldurMessage::SendObjectControlStatus | GetShare/GetDeny/Delete + DAT_008cf6dc deref |
| `0x00555200` | CVisualEffect::SetAllDelete | CList walk + GetDeny/ReleaseDeny + g_pBaldurChitin (CList 16B vs MFC 28B) |
| `0x00515210` | CMessageProjectileImmumityUpdate::Run | GetDeny INFINITE retry vs lock manager |
| `0x00516F10` | CMessageSpellLevelImmumityUpdate::Run | GetDeny INFINITE retry vs lock manager |
| `0x0055AB80` | IcewindCProjectileTargetMap::DeliverStrike | GetShare/ReleaseShare lock manager + vtable-slot calls + chitin globals |
| `0x005765F0` | CProjectileArea8507C8::ApplyToTargets | ApplyToTargets walks target list via GetShare + vtable apply |
| `0x004FD1D0` | CMessageDoorOpen::Run | needs live object array with a real door + source object |
| `0x0056F410` | CProjectile_OnArrival | GetShare deny-retry + area sounds + explosion objects |
| `0x0046C9E0` | CGameArea::GetNearestTravelTrigger | needs a live CGameArea + object array |
| `0x00407280` | CAIGroup::GroupProtectPoint | GetShare of group members via the object array; formation move orders |
| `0x0046FEA0` | CGameArea::CheckRestEncounter | needs area search/visibility maps, party sprites, game clock |
| `0x00475DC0` | CGameArea::OnActionButtonUp | CInfGame GetState/icon byte + party selection |
| `0x0047E970` | CGameContainer::OnActionButton | CInfGame state + selected sprite capability bytes + group actions |
| `0x004876E0` | CGameDoor::DebugDump | DebugDump needs the engine debug/display channel |
| `0x00487D10` | CGameDoor_OnActionButton | needs the party group (GroupAction) + object array |
| `0x00517300` | CMoveList::AIUpdate | g_pBaldurChitin->m_pObjectGame global + object array |
| `0x005367C0` | CProjectile84D838::Fire | Fire needs object array + area + sound stack; no in-tree path reaches it (type-45 decode arm unported) |
| `0x005791D0` | CProjectileSingleTarget_AddToArea | Fire needs object array, source/target in an area, FX-rect denies |
| `0x0057F390` | CProjectile85133C::Fire | Fire needs a live area, GetShare on the source, four object-array additions |
| `0x005819B0` | SpawnCorcatCreature (exe name FUN_005819b0; unnamed helper of CProjectile84DAD4::Fire) | creates a real CGameSprite from the corcat CRE; needs object array + area |
| `0x00587C20` | CButtonArray_GetQuickButtons | needs a selected party sprite and its live button lists |
| `0x00588820` | CButtonArray_Unknown | needs a selected bard + the game song table + modal state |
| `0x00594280` | CButtonArray_OnLClickButtonType5 | needs the customize state with a selected party sprite |
| `0x00618D10` | FUN_00618d10 | needs the game spell lists (m_spellsByClass) and a sprite |

### G3-AREA (31 rows)

Re-check: the CList-order fix (ae989a6df) removed the layout half of these blockers; the other half — a live CGameArea with object lists and search/height maps — is ordinary planting. **CASEABLE under one fixture (M/L).**

| Address | Function | Surveyed blocker (verbatim) |
|---|---|---|
| `0x0046E130` | CGameArea_0046e130 | live sprite-list walk, g_game gate, effect queueing |
| `0x0043B680` | CBaldurMessage::DeleteArea | live arm needs loaded area and world screen; test guards only |
| `0x0043B080` | CBaldurMessage::OnDeleteAreaPoll | yes arm needs loaded area and vote send |
| `0x00576BA0` | CProjectileDBFireball::AIUpdate | OnArrival and GetAllInRange walk live area |
| `0x005779A0` | CProjectileSymbolOfDeath::ApplyToTargets | effect delivery needs live area/projectile state |
| `0x00573FC0` | CProjectilePowerWordKill::ApplyToTargets | effect delivery needs live area/projectile state |
| `0x0046D140` | CGameArea::GetAllInRange | area sprite-list walk needs live area |
| `0x0046D590` | CGameArea::GetAllInRangeBack | area sprite-list walk needs live area |
| `0x0070F800` | FUN_0070f800 | chitin time-stop globals and area search/height state |
| `0x00710090` | FUN_00710090 | same family: time-stop gate and area state |
| `0x0056FAF0` | CProjectile_AIUpdate | time-stop guard and area object lists |
| `0x0056E650` | FUN_0056e650 | area search-map LOS walk plus time-stop game state |
| `0x006EDA20` | CGameAnimationTypeMonsterIcewindNew::ClearColorEffects | CVidCell::DeleteRangeAffects/UnsuppressTint ×56 on live vidcells |
| `0x00711D90` | FUN_00711d90 (CGameObject85BFE8::AIUpdate) | pGame deref + vidcell IsEndOfSequence + GetLOSCost |
| `0x00574DA0` | CProjectileArea85024C::OnArrival | OnArrival news CProjectileSunray and inserts into the live area |
| `0x005140D0` | CMessage97::Run | CMessage97::Run needs live game/area state; WSO arms unexercised |
| `0x00481EB0` | CGameContainer::RemoveItem | deref m_pArea (no null check!) + AddDisposableItem global list |
| `0x0055AD90` | IcewindCProjectileTargetMap::GatherTargets | GatherTargets searches live area sprite list |
| `0x005109E0` | CMessageUnlock::Run | Run needs live lockable door/object in an area |
| `0x00554F00` | CVisualEffect::Move | moves effect in live area render lists |
| `0x00576310` | CProjectileArea8507C8::GetTargets | GetTargets walks live area object lists |
| `0x0056FED0` | CProjectileArea_GetTargets | ICF twin of 576310 - live area lists |
| `0x00467550` | CGameAIBase::DestroyItem | live sprite inventory/container + AddDisposableItem global |
| `0x00477550` | CGameArea::RemoveObject | world-screen critical section + compat CList vert-sort lists (layout blocker) |
| `0x004C83F0` | CGameObject::TransferInventory | action-295 only caller; needs live inventories |
| `0x004CD650` | CGameTrigger::AddEffect | trap activation + area visuals; WSO-unmeasured |
| `0x0052D430` | CProjectileExploding::AreaEffect | burst scan needs a live area with projectiles in flight |
| `0x0052EC80` | CProjectileExplodingFlame::AIUpdate | AI tick needs live area + target share + projectile in flight |
| `0x00533600` | CProjectileSprayCell::SpawnSprayCells | spawn path needs a live area and frame loop |
| `0x00533AE0` | CProjectileSprayCell::AddVisualToArea | registers objects in the live area; WSO-unmeasured |
| `0x00556970` | CWeather::SetWind | needs the world screen's area and its wind sound |

### G4-RES (23 rows)

Re-check: bare "CRes offsets" blockers are **GONE** — src/CRes.h:41-54 is fully annotated (dwFlags+4, m_pData+8, m_pCurrentList+0xC, m_pDimmKeyTableEntry+0x10, nSize+0x14, field_18+0x18, m_nResSizeActual+0x1C, CCriticalSection field_20 +0x20..+0x40, m_pCurrentListPos+0x48, m_nID+0x4C), verified this task against 0x402940 CResBinary::Demand. Remaining work is a planted CRes + GetResObject/Request stubs. **CASEABLE (M).**

| Address | Function | Surveyed blocker (verbatim) |
|---|---|---|
| `0x007B0980` | CVidCell::GetFrame | CRes frame access |
| `0x007BF7D0` | CVidPalette::SetRange | demands master palette bitmap resource |
| `0x0054E980` | CTiledObject::SetNewResWED | needs parsed CResWED resource |
| `0x0054E830` | CTiledObject::Initialize | needs parsed CResWED resource |
| `0x0052F260` | CProjectileSkullTrap::CProjectileSkullTrap | CDimm::GetResObject + CRes::Request (live resource manager) |
| `0x0042A3F0` | CBaldurMessage::sub_42A3F0 (resource demand reply) | CDimm::GetResObject / CRes::Request + DAT_008cf6dc deref |
| `0x00785C10` | CDimm::Dump | direct BaldurChitin deref (live singleton) |
| `0x0040A280` | CAIIdList::CAIIdList | GetResObject + CRes::Request callees = live resource manager (0x52F260 precedent) |
| `0x005544C0` | CVisualEffectFile::CVisualEffectFile(CResRef) | SetResRef inline hits g_pChitin->cDimm.GetResObject + CRes offsets |
| `0x00792FB0` | CVidFont::GetBaseLineHeight | BAM frame via CRes (CRes offsets blocker); assert arm only trivial |
| `0x00793050` | CVidFont::GetFontHeight | BAM frame via CRes (CRes offsets blocker) |
| `0x00429A90` | CBaldurMessage::OnResourceDemanded | loads AREA/GAM/WMP/STO through CDimm |
| `0x00554D20` | CVisualEffect::Load | VEF resource via CResHelper (CRes offsets blocker) |
| `0x005545E0` | CVisualEffectFile::GetVEF | allocates CVisualEffect then Load - VEF demand |
| `0x004102B0` | CAIScriptFile::ParseOneLine | parses via the resource manager's IDS lists; test_dialog covers the parse |
| `0x00578110` | CProjectileSingleTarget_Construct | news CVidCell(resRef) - BAM animation ctor |
| `0x00428AD0` | CProjectorSubtitles::LoadLines | static 2DA loader through the resource manager |
| `0x004781B0` | CGameArea::SetNight | CDimm::GetResObject + CRes Request/Cancel ambient swap; SetResRef inline family |
| `0x0052C050` | CProjectileBAM::Fire | needs object array, source/target in an area, a VEF resource |
| `0x0055DBD0` | FUN_0055dbd0 | SetAnimation needs the BAM via SetResRef; only the incendiary branch calls it |
| `0x00787400` | CDimm::DebugDumpResourceLists | DebugDumpResourceLists walks seven live CDimm lists through virtual TranslateType (84u, no test by design) |
| `0x0057F640` | CProjectileWhirlwind::CProjectileWhirlwind | ctor drives CVidCell::SetResRef/CSound through the resource manager; WSO-import body |
| `0x005EBDD0` | FUN_005ebdd0 | demands the spell resource through the resource manager for the tooltip; UI button state |

### G5-NET (55 rows)

Re-check: the surveyed "kicks real players / needs a real session / receive side needs the wire" blockers all assume the send/receive path actually runs. CNetwork::SendSpecificMessage, Peek, Fetch and the GetPlayer* accessors are address-stubbable (add_stub keys on code address, not IAT), which turns every row into an envelope compare (arg_masks) or a planted-buffer run. **CASEABLE (M) — largest bucket.**

| Address | Function | Surveyed blocker (verbatim) |
|---|---|---|
| `0x00436D40` | CBaldurMessage::OnReformPartyRequest | multiplayer globals, permissions, CScreenWorld reform |
| `0x00435040` | CBaldurMessage::OnChapterAnnounceStatus | multiplayer chapter handler; test_network covers guards |
| `0x00436F50` | CBaldurMessage::WeatherBroadcast | multiplayer globals plus CNetwork::SendSpecificMessage |
| `0x00434D80` | CBaldurMessage::OnChapterRequestToServer | session globals plus chapter/world screen singletons; tests cover guards only |
| `0x005007F0` | CMessageFireProjectile_Run | needs object array plus live network session globals |
| `0x0043B7E0` | CBaldurMessage::CanResolveDeleteAreaPoll | chitin session/host seats plus party share globals |
| `0x0042ABA0` | CBaldurMessage::OnResourceSuggest | GetObjectGame plus LoadArea; tests pin guards only |
| `0x0042ADF0` | CBaldurMessage::OnResourceRequest | GetObjectGame, LoadArea, CInfGame temp-dir writes; guards-only tests |
| `0x004337D0` | CBaldurMessage::KickOutWaitingForSignal | needs real CNetwork session; kicks real players |
| `0x0043BA50` | CBaldurMessage::MultiplayerSynchRequest | chitin session globals; real network send |
| `0x00436860` | CBaldurMessage::OnMovieRequestToServer | session guards plus screen singletons; test drives guards only |
| `0x004369E0` | CBaldurMessage::MovieAnnounceStatus | sends via CNetwork::SendSpecificMessage |
| `0x00431CA0` | CBaldurMessage::SwapItemReply | marshal then network send wrapper |
| `0x004361D0` | CBaldurMessage::OnMapWorldRevealArea | session guard plus world map singleton mutation |
| `0x0043DD20` | CBaldurMessage::SendCharacterUpdate | marshal then CNetwork::SendSpecificMessage wrapper |
| `0x00436050` | CBaldurMessage::SendMapWorldRevealArea | network send through network singleton state |
| `0x00439FB0` | CBaldurMessage::AnnounceJournalEntryChange | network announce through network singleton state |
| `0x00439A80` | CBaldurMessage::AnnounceJournalUserEntry | network announce through network singleton state |
| `0x00436690` | CBaldurMessage::SendMovieRequestToServer | network send; exemption: 13 of 24 assertions fail on stubs |
| `0x0043A5C0` | CBaldurMessage::AnnounceAreaMapNote | network announce through network singleton state |
| `0x0042DCF0` | CBaldurMessage::BroadcastUpdateCharacterSlot | network broadcast through network singleton state |
| `0x004319C0` | CBaldurMessage::OnSwapItemRequest | blocking gate; swap arms need live party/item arrays |
| `0x00437950` | CBaldurMessage::OnLeaveAreaLuaRequestToServer | session guard; sprite feedback; live area transition |
| `0x0042D860` | CBaldurMessage::UpdateDemandCharacters | network wait loop needs live session and object array |
| `0x0042F480` | CBaldurMessage::BroadcastDemandCharacterSlotReply | CNetwork::GetPlayerID/GetPlayerName + DAT_008cf6d8 singleton |
| `0x00438BF0` | CBaldurMessage::OnLeaveAreaNameRequestToServer | CNetwork::GetPlayerName, GetShare, FeedBack |
| `0x00439250` | CBaldurMessage::OnLeaveAreaNameAnnounce | GetObjectGame chain + CNetwork::GetPlayerName (DAT_008cf6d8 deref) |
| `0x0043B4E0` | CBaldurMessage::ResolveDeleteAreaPoll | CNetwork::SendSpecificMessage + DAT_008cf6d8 |
| `0x00437FD0` | CBaldurMessage::OnLeaveAreaLuaAnnounce | GetObjectGame + CNetwork::GetPlayerName |
| `0x004297C0` | CBaldurMessage::DemandResourceFromServer | CNetwork Peek/Fetch/Send + DAT_008d8fe4 |
| `0x00432C50` | CBaldurMessage::SendChatMessage | CNetwork::FindPlayerIDByName + CChatBuffer (DAT_008a6a58) |
| `0x0043A910` | CBaldurMessage::SendBiographyToServer | CNetwork::SendSpecificMessage + DAT_008cf6d8 |
| `0x0043B1A0` | CBaldurMessage::SendDeleteAreaVote | CNetwork::SendSpecificMessage + DAT_008cf6d8 |
| `0x00433580` | CBaldurMessage::NonBlockingWaitForSignal | CNetwork GetPlayerID/Peek/Fetch/FindPlayerLocationByName |
| `0x0043A210` | CBaldurMessage::SendAreaMapNoteToServer | CNetwork::SendSpecificMessage + DAT_008cf6d8 |
| `0x00433950` | CBaldurMessage::WaitForSignal | CNetwork GetPlayerID/Peek/Fetch/FindPlayerLocationByName |
| `0x0043AE40` | CBaldurMessage::StartDeleteAreaPoll | CNetwork::GetPlayerID + SendSpecificMessage |
| `0x00430980` | CBaldurMessage::ObjectControlRequest | GetShare + CGameRemoteObjectArray::ChangeControl + network |
| `0x00556230` | CWeather::SetCurrentWeather | direct pGame deref + WeatherBroadcast into the live game |
| `0x0043D520` | CBaldurMessage::OnSettingsNightmareMode | MP handler; FindPlayerLocationByID(GetHostPlayerID()) |
| `0x004352A0` | CBaldurMessage::OnMapWorldStartRequest | MP dispatch-only handler |
| `0x004370B0` | CBaldurMessage::TimeSynchBroadcast | needs cNetwork session/host globals chitin+0x1032/33 |
| `0x00437240` | CBaldurMessage::TimeChangeToServer | CNetwork offsets + session/host globals (host name path) |
| `0x0043D3D0` | CBaldurMessage::SendSettingsNightmareMode | host guard + STATIC_MESSAGE_BUFFER send - session globals |
| `0x0042CDA0` | CBaldurMessage::OnSettingsArbitrationLockStatus | lobby path: m_pEngineMultiPlayer + virtual StartMultiPlayer/SelectEngine |
| `0x00438560` | CBaldurMessage::OnLeaveAreaLuaPanicToServer | gates on g_pChitin->cNetwork.m_bConnectionEstablished |
| `0x004FD0E0` | CMessageDoorOpen::UnmarshalMessage | network-receive path needs remote object array |
| `0x0043D590` | CBaldurMessage::DemandSettingsNightmareMode | session guards + HandleBlockingMessages/SleepEx pump |
| `0x0042E630` | CBaldurMessage::OnUpdateCharacterSlotReply | session guard + marshalled CGameSprite swap into party |
| `0x0042F750` | CBaldurMessage::DemandCharacterSlotReply | MP CRE reply via MarshalPtr; SP never sends it |
| `0x00432050` | CBaldurMessage::CharacterPartyOrderRequest | live session + real party sprites (test pins only client envelope) |
| `0x0042FFD0` | CBaldurMessage::OnObjectAdd | receive side of OBJECT/65: live session + area + CRE resource |
| `0x004358B0` | CBaldurMessage::OnMapWorldTravelAnnounce | passing path needs live world map + area + CScreenStore; test covers only the closed-session arm |
| `0x00435E00` | CBaldurMessage::OnMapWorldTravelRequest | passing path needs live world map + area |
| `0x00480480` | CGameContainer::sub_480480 | WSO-unmeasured marshal helper; walks container item CList (compat 16B/28B blocker) |

### G6-CAST (8 rows)

Re-check: nothing impossible; the fixture is a composite of G1+G2+G3+G4 (CInfGame casting state + global-variable map + SPL demand + area insertion). **CASEABLE after those fixtures exist (L, 8 rows — worst unlock ratio).**

| Address | Function | Surveyed blocker (verbatim) |
|---|---|---|
| `0x004688A0` | CGameAIBase::BitGlobal | action 247 needs the CInfGame global-variable map |
| `0x00469040` | CGameAIBase::GlobalBitGlobal | action 248 needs the CInfGame global-variable map |
| `0x00461190` | CGameAIBase::ForceSpell | ForceSpell: CInfGame casting state + SPL + projectile + area |
| `0x00461B80` | CGameAIBase::ForceSpellPoint | ForceSpellPoint: same casting state family |
| `0x00467C50` | CGameAIBase::FireSpell | FireSpell: CInfGame casting state + CProjectile::Fire |
| `0x004681E0` | CGameAIBase::FireSpellPoint | FireSpellPoint: same casting state family |
| `0x00768FA0` | CSpawnList::Execute | needs game variables, world timer and spawn sprites |
| `0x0076B160` | CSpawn::ExecuteSpawn | needs CRE sprites, area object lists, object array, game variables |

### G8-TEXT (10 rows)

Re-check: the fetch functions themselves are SKIP (SKIP-TLKSELF below); every caller row only needs a Fetch/FetchString stub returning a fixed string plus one planted global. **CASEABLE (S/M).**

| Address | Function | Surveyed blocker (verbatim) |
|---|---|---|
| `0x004AB370` | FUN_004ab370 | damage-type names fetched from TLK |
| `0x0042FA60` | CBaldurMessage::OnDemandCharacterSlotReply | multiplayer reply + CTlkFileOverride::Fetch (live TLK) |
| `0x0042E1B0` | CBaldurMessage::sub_42E1B0 | CNetwork::SendSpecificMessage + sprite Marshal + TLK |
| `0x005EFCC0` | FUN_005efcc0 | CBaldurEngine::FetchString ×12 = live TLK |
| `0x004A4D80` | FUN_004a4d80 | direct deref of DAT_0085e8d8 (0x4AED10 precedent) + DisplayText |
| `0x005DAF30` | FUN_005daf30 | direct pGame deref + CUIManager::GetPanel live UI + FetchString ×6 |
| `0x005EFB60` | FUN_005efb60 | CBaldurEngine::FetchString = live TLK (DAT_008ab1f8 pool itself benign) |
| `0x0047B330` | CGameAreaNotes::Add | needs live map screen + CBaldurChitin TLK |
| `0x0047CBE0` | CGameContainer::AddEffect | DisplayTextRef TLK + CProjectile::Fire area + SUMMON CCreatureFile stub |
| `0x005DB200` | FUN_005db200 | fills popup 4 from TLK names + live party stats |

### G9-STL (16 rows)

Re-check: the survey-4 premise "static-CRT operator_new not IAT-hookable" is **stale re: current tooling** — add_stub hooks direct/static-CRT calls by address. The real risk is elsewhere: allocator determinism must match byte-for-byte across sides (the exe CRT new must be stubbed, not executed), and rows like CollectDueStrikes need *populated* VC6 _Tree nodes seeded at deterministic addresses on both sides. **Probably caseable (L) — rank last; write one probe case (0x55ACC0) before committing to the group.**

| Address | Function | Surveyed blocker (verbatim) |
|---|---|---|
| `0x007ACA60` | CVidImage ctor | builds static blend table |
| `0x0057BBC0` | IcewindCProjectileScorcher::InitializeOffsets | writes static vector globals; MSVC vector internals |
| `0x0055ACC0` | IcewindCProjectileTargetMap::IcewindCProjectileTargetMap | VC6 std::map/_Tree internals; static-CRT operator_new not IAT-hookable |
| `0x0055AF40` | IcewindCProjectileWallTargetMap::IcewindCProjectileWallTargetMap | same inlined map ctor |
| `0x00580C00` | CProjectile851554::CProjectile851554 | wanderer ctor embeds IcewindCProjectileTargetMap ctor +0x2AE |
| `0x00581060` | CProjectile8515DC::CProjectile8515DC | wanderer ctor embeds target-map ctor |
| `0x00581CA0` | CProjectileWallOfFire::CProjectileWallOfFire | wanderer ctor embeds target-map ctor |
| `0x005802B0` | CProjectileWallOfMoonlight::CProjectileWallOfMoonlight | wanderer ctor embeds target-map ctor |
| `0x007ACCB0` | CVidImage::BuildBlendTable | global m_nBlendTableRefs @0x9068F8 + static-CRT operator_new |
| `0x00575090` | CProjectileArea850384::CProjectileArea850384 | ctor conditionals are inlined VC6 std::set construction (family 55ACC0) |
| `0x0057D390` | CProjectileReboundingBolt::CProjectileReboundingBolt | ReboundingBolt ctor embeds target-map ctor (55ACC0 waiver family) |
| `0x00573CC0` | CProjectileCorrosiveFog::CProjectileCorrosiveFog | area-projectile ctor embeds VC6 map/set ctors (56EDD0 shape) |
| `0x005745E0` | CProjectileSnowballSwarm::CProjectileSnowballSwarm | area-projectile ctor embeds VC6 map/set ctors |
| `0x00576990` | CProjectileDBFireball::CProjectileDBFireball | projectile ctor embeds VC6 map/set ctors |
| `0x0056EDD0` | CProjectileArea_Construct | explicit VC6 map 0x570D50 + set 0x4C4A90 ctors inlined |
| `0x0055A890` | IcewindCProjectileTargetMap::CollectDueStrikes | walks a VC6 std::map/std::list in this; planting populated trees in both layouts exceeds the flat-field contract (0x55ACC0 fixture gap) |

### SKIP-VIDEO (82 rows)

Re-check upheld: the deliverable of each row lives on a host-bound surface, handle, codec or OS channel (DirectDraw/locked surfaces, DirectSound/mixer, GDI-on-DDraw-DC fonts, Bink/projector, OS window/IMM/process exit). Fixture planting cannot fake the *output side*, so these stay out of emu scope.

| Address | Function | Surveyed blocker (verbatim) |
|---|---|---|
| `0x007999B0` | CVidMode::EraseScreen | locked surface memory |
| `0x0079D100` | CVidInf::FXRender | locked surfaces |
| `0x0079D180` | CVidInf::FXRender | locked surfaces |
| `0x0079D220` | CVidInf::FXRender | locked surfaces |
| `0x0079D450` | CVidInf::FXRender | locked surfaces |
| `0x0079DF60` | CVidInf::BKRender | locked surfaces |
| `0x0079E060` | CVidInf::BKRender | locked surfaces |
| `0x0079E0D0` | BKRenderEllipse | locked surfaces |
| `0x0079E1D0` | BKRenderLine | locked surfaces |
| `0x0079E2D0` | BKRenderConvexPoly | locked surfaces |
| `0x00795C50` | CVidMode::DestroySurface | DDraw surfaces |
| `0x0079BE90` | CVidInf::DestroySurfaces | DDraw surfaces |
| `0x007B6B20` | SoftLockSurfaces | locked surfaces |
| `0x007B6CC0` | SoftMirrorRow | locked surfaces |
| `0x007B6F20` | SoftKeyRow | locked surfaces |
| `0x007B6DC0` | SoftMirrorKeyRow | locked surfaces |
| `0x007B7070` | SoftColorFill | locked surfaces |
| `0x007977D0` | CVidMode::DrawPoints | locked surfaces |
| `0x0043EED0` | CBaldurProjector::EngineDeactivated | projector/Bink state |
| `0x004CB820` | CGameText::SetPositionInView | game singleton viewport plus font/frame virtuals |
| `0x00780C00` | CUtil::UtilAssert | ends process; chitin singleton virtual call |
| `0x007B1520` | CVidMosaic::BltMos8To16 | CVidPalette::Realize plus CResMosaic resource access |
| `0x007CC9D0` | CVidMosaic::BltMos8To32 | CVidPalette::Realize plus CResMosaic resource access |
| `0x007CC880` | CVidMosaic::BltMos8To24 | CVidPalette::Realize plus CResMosaic resource access |
| `0x0043EA70` | CBaldurProjector::~CBaldurProjector | Bink close plus DirectDraw critical-section teardown |
| `0x005957C0` | FUN_005957c0 | render path: engine singleton plus vtable draw call |
| `0x007B0490` | CVidCell::BltBackGroundToFx | DirectDraw FX-surface blit; needs vidmode singleton |
| `0x007B06E0` | CVidCell::BltFromFX | DirectDraw FX-surface blit; needs vidmode singleton |
| `0x007AF060` | CVidCell::Render | chitin depth global; surface blits; virtual frame |
| `0x007BF150` | CVidPalette::Realize | palette realize touches DDraw/surfaces |
| `0x007D1EE0` | preloadBuffers | DirectSound buffer lock plus module music globals |
| `0x004FE5B0` | CMessageEnterDialogMode::Run | CUIManager/CUIPanel/CScreenWorld + HWND |
| `0x00551A90` | CVisibilityMap::BltDitherPattern | CVidBlitter::Blt + fog surfaces + CheckResults |
| `0x00488B30` | CGameDoor_Render | OutlinePoly, PackColor, DAT_008a85fx render globals |
| `0x007C3140` | CImm::sub_7C3140 | BaldurChitin deref + BSS statics 0xa09fc0/4 + CChitin::GetWnd HWND (OS handle) |
| `0x00551FF0` | CVisibilityMap::BltFogOWar | direct pGame deref + Blt ×6 / CheckResults ×9 render stack |
| `0x005CE350` | CInfinity::FXRenderClippingPolys | BaldurChitin deref + GetLockedSurface (live render surface) |
| `0x007B7D40` | GLSetupSelectDriver | GL driver selection - OS/DirectDraw |
| `0x007C25B0` | CUnknown2::sub_7C25B0 | DirectSound/mixer COM release via CPtrList |
| `0x007A9020` | CSound::CopyData | DirectSound CopyData |
| `0x005CDD00` | CInfinity::DarkenRect | DarkenRect - renderer |
| `0x007A6895` | EnumSessionsCallback | DirectPlay callback |
| `0x007C2BD0` | CImm::ParseCandidateList | IMM - OS input state |
| `0x00792E60` | CVidFont::GetStringLengthEx | GDI measure on DirectDraw surface DC |
| `0x00793720` | CVidFont::TextOut | BAM frames into surface + render backend |
| `0x00793390` | CVidFont::SetTextFontEx | GDI font into DirectDraw surface DC |
| `0x00793820` | CVidFont::TextOut | BAM frames blitted into a surface |
| `0x00793A70` | CVidFont::TextOutEx | ExtTextOutA on DD DC; GetDC retries; g_pChitin font name |
| `0x0045EB60` | CGameAIBase_PlaySound | plays through the sound mixer |
| `0x0043E300` | CBaldurProjector::sub_43E300 | movie frame loop: Bink frames + composite |
| `0x0043EC20` | CBaldurProjector::EngineActivated | movie engine activation state |
| `0x0043F6D0` | CProjectorSubtitles::CProjectorSubtitles | projector base wiring + VC6 static-init CString family; movie-engine coupling |
| `0x00477740` | CGameArea::Render | per-frame area render (VRamPool, video mode, sprite lists) |
| `0x004AA6D0` | FUN_004aa6d0 | display-only: options, TLK tokens, message screen |
| `0x004AB0A0` | FUN_004ab0a0 | feedback text only; needs the engine |
| `0x0043F9B0` | CProjectorSubtitles::Render | subtitle render over movie frames |
| `0x004D3100` | CUIPanel::Render | CUIPanel::Render needs live UI controls + video |
| `0x005972E0` | CInfCursor::SetCursor | CInfCursor::SetCursor needs cursor surfaces |
| `0x004C8B10` | CGameSound::CGameSound | CGameSound ctor needs DirectSound buffers |
| `0x005CEFD0` | CInfinity::Render | CInfinity render family |
| `0x005D2530` | CInfinity::RenderMessageScreen | CInfinity render family |
| `0x0078D960` | WndProc | WndProc needs an OS window |
| `0x00519920` | CBlood::Render | render into the area FX surface |
| `0x0054E220` | FUN_0054e220 | pure layout but draws through CVidInf::BKTextOut (locked video surface) |
| `0x006C6FE0` | CGameAnimationTypeCharacter::EquipHelmet | CGameAnimationType render family; video mode + BAM frames |
| `0x007AE5D0` | CVidCell::Render | CVidCell-family Render; locked video surfaces |
| `0x007AEAD0` | CVidCell::Render | CVidCell-family Render; locked video surfaces |
| `0x007B0C80` | CVidMosaic::Render | CVid render/blit family; locked video surfaces |
| `0x007B1780` | CVidTile::Render | CVid render/blit family; locked video surfaces |
| `0x007B1B30` | CVidTile::Render | CVid render/blit family; locked video surfaces |
| `0x007B1F70` | CVidTile::Render | CVid render/blit family; locked video surfaces |
| `0x007B25E0` | CVidTile::BltDualTile8To16 | CVid render/blit family; locked video surfaces |
| `0x007B3190` | CVidBitmap::RenderDirect | CVid render/blit family; locked video surfaces |
| `0x007B49D0` | CVidCell::sub_7B49D0 | CVid render/blit family; locked video surfaces |
| `0x007CE3D0` | CVidTile::BltDualTile8To24 | 24bpp blit family; locked surfaces + video mode |
| `0x007CE930` | CVidTile::BltDualTile8To32 | 32bpp blit family; locked surfaces + video mode |
| `0x007D0C60` | CVidCell::sub_7D0C60 | CVidMosaic/CVidTile render family; locked surfaces |
| `0x007B7750` | GLSetupEnumDrivers | GLSetup*; DirectDraw/GL driver state |
| `0x007B7940` | GLSetupValidateDriver | GLSetup*; DirectDraw/GL driver state |
| `0x007BAAC0` | GLSetupResetDriver | GLSetup*; DirectDraw/GL driver state |
| `0x007BB5D0` | GLSetupGetDriverVersion | GLSetup*; DirectDraw/GL driver state |
| `0x0057CFB0` | CProjectile850F9C::Render | needs a visible area, a loaded glow cell, engine FX surfaces |

### SKIP-TLKSELF (3 rows)

Re-check upheld: these three functions ARE the TLK read (Fetch / Open / CloseFiles) — emulating them means emulating file I/O over the real TLK, not engine logic. Their callers are caseable (G8-TEXT stubs them).

| Address | Function | Surveyed blocker (verbatim) |
|---|---|---|
| `0x007B5C30` | CTlkFileOverride::CloseFiles | TLK override close - OS file handles |
| `0x007B5A50` | CTlkFileOverride::Open | TLK open - same |
| `0x007941D0` | CTlkTable::Fetch | CTlkTable::Fetch reads the live TLK |

## 2. Fixture group specs

Effort: S = one session per batch of rows once the helper exists; M = a
fixture helper plus per-row member planting; L = composite or unproven
machinery. Each group is ONE fixture reused by every row in it; per-row cost
after the fixture is writing the case table (name/this/members/extra/SETS).

### NOW-LAYOUT — no fixture at all (6 rows, effort S per row)

- Plants: nothing beyond harness defaults (this/args/heap, RET_MAGIC,
  preseed_heap refcounts). dtor rows that walk a free list get one populated
  list via `members`; 0x77E8A0 additionally plants a RIFF-shaped buffer as
  heap input (harness-default capability, not a fixture) — still no new
  machinery.
- Exe offsets: none beyond this_size; the sizes were pinned by the same fixes.
- Ours side: layout.our_offsets(pdb, Class) / layout.nested_offset only;
  field_map remaps any this-offset reads.
- Evidence: ae989a6df (CList order), src/CRes.h:41-54 (CRes), 532e51c32
  (CChitin 0x1C50), 591c81062 (CCriticalSection 32 B).
- Members: 0x00402940 CResBinary::Demand, 0x00554870/0x005549D0
  CVisualEffect ctor/dtor, 0x005CBC80 CResInfTile::CResInfTile,
  0x0077E8A0 CResWave::ParseNormalWave, 0x00782020 CDimm::~CDimm.

### G1-GLOBALS — planted engine globals (31 rows, effort S)

- Plants, both sides: the globals each row derefs. Exe side = literal .data
  addresses in `extra`; ours side = ('map', mangled) resolved over .map
  publics (c405f60 precedent: '?g_pBaldurChitin@@3PAVCBaldurChitin@@A').
  Pointer *values* point into preseed_heap blobs so both sides walk identical
  bytes; a Ghidra DAT_* with no named ours equivalent gets a same-size blob at
  the mapped address.
- Exe offsets (one evidence address each):
  - DAT_008cf6dc (pGame) — 0x5596A0 CWorldMap::GetAreaIndex reads *(pGame+0x1C54).
  - DAT_008cf6d8 (BaldurChitin/network) — 0x51EAB0 reads bytes +0x1032/+0x1033.
  - DAT_0085e8d8 — 0x4A4D80 (direct deref + DisplayText).
  - runtime-parsed 2DA statics 0x8F8E70/74 + 0x8F9338/3C — 0x587DF0 (GetFeatQuickButtons).
  - blend-table statics DAT_009068F8 / DAT_009060F0 — 0x7ACC40 CVidImage dtor.
- Why caseable despite globals: machine.py drops image-region global writes
  out of the final-state compare; only reads must be planted per-side.

### G2-OBJARRAY — live CGameObjectArray with shares (48 rows, effort M)

- Plants, both sides: a CGameObjectArray with N slots pointing at planted
  objects (vtable page via the vstub/STUB_PAGE pattern + fields via
  members/field_mapped); GetShare/GetDeny/ReleaseDeny/Delete stubbed by
  address (exe literal / ours ('map', ...)) returning planted shares and
  recording calls; GetDeny INFINITE-retry rows get a deny byte that clears on
  first poll so both sides terminate identically.
- Exe offsets: object-array slot math — c405f60 (CAIGroup::AddToSearch);
  deny/retry — 0x5884B0 (g_pBaldurChitin GetDeny on party sprites);
  target-chain virtual dispatch — 0x45C030 CGameAIBase_GetTargetShareAIType.
- Ours side: layout('CGameObjectArray'); public constants like
  ?SUCCESS@CGameObjectArray@@2EB resolve as ('map', ...) (c405f60 plants them
  today). Sprite/door/container fields come from the PDB via field_map — never
  hard-coded (fix 2).
- Head start: c405f60 is ~90% of this fixture (constants, sprite vtable,
  GetDeny/ReleaseDeny stubs, 13 SETS).

### G3-AREA — live CGameArea (31 rows, effort M/L)

- Plants, both sides: a CGameArea whose object/sprite CPtrList heads hold
  planted nodes (MFC order fixed); search/height/LOS maps as small
  deterministic grids planted at derived addresses (game_pad = EXE_GRID_OFF −
  grid_off aligns them); time-stop/chitin gate globals (the G1 subset);
  projectiles pre-inserted into area lists where the row walks them.
- Exe offsets: area sprite-list heads — 0x46D140 CGameArea::GetAllInRange;
  time-stop gate — 0x70F800 (chitin time-stop globals + area search/height);
  LOS/height math — 0x711D90 (GetLOSCost tail); poly walk — 0x46D7E0
  GetAllInPoly.
- Ours side: layout('CGameArea') + nested_offset for list nodes;
  GRID_SQUARE_SIZEx@CPathSearch@@2EB-style public statics via ('map', ...).

### G4-RES — planted CRes + resource-manager stubs (23 rows, effort M)

- Plants, both sides: one CRes(-derived) buffer with header/size fields set
  (CRes layout above); CDimm::GetResObject stubbed by address to return it
  (CChitin+0x542 = CDimm per 84u, CChitin pack(2) 0x1C50 fixed); CRes::Request/
  Cancel/ReleaseDeny-family calls recorded, not executed. Resource DATA is
  synthetic bytes — fine for differential equality since both sides parse the
  same planted blob.
- Exe offsets: CRes layout — src/CRes.h:41-54, verified against 0x402940
  CResBinary::Demand (its surveyed blocker was exactly this annotation);
  GetResObject demand — 0x52F260 CProjectileSkullTrap ctor; VEF demand —
  0x5545E0 CVisualEffectFile::GetVEF; BAM frame lookup — 0x7B0980
  CVidCell::GetFrame.
- Ours side: CRes offsets via our_offsets from src/CRes.h annotations;
  CDimm via nested offset +0x542 of the pack(2) CChitin.

### G5-NET — session globals + send/peek stubs (55 rows, effort M)

- Plants, both sides: session state on the chitin cNetwork (m_bConnectionEstablished,
  host seats, permissions), the network singleton DAT_008cf6d8, DAT_008d8fe4,
  CChatBuffer DAT_008a6a58; CNetwork::SendSpecificMessage / Peek / Fetch /
  GetPlayerID / GetPlayerName / FindPlayer* stubbed by address. Send-side rows
  compare the marshalled envelope via arg_masks; receive-side rows take the
  marshalled buffer as a planted arg — no socket anywhere.
- Exe offsets: cNetwork fields — 0x42F480 (GetPlayerID/GetPlayerName);
  STATIC_MESSAGE_BUFFER send — 0x433950 WaitForSignal family; CChatBuffer —
  0x432C50 SendChatMessage; DAT_008d8fe4 — 0x4297C0 DemandResourceFromServer.
- Ours side: layout('CNetwork'); session fields via field_map.

### G6-CAST — casting composite (8 rows, effort L)

- Plants, both sides: G1 + G2 + G4 plus CInfGame casting state (spell/class
  fields), the CInfGame global-variable map (actions 247/248), SPL resource
  demand, and projectile construction + area insertion (G3-lite).
- Exe offsets: casting state — 0x461190 CInfGame::ForceSpell; global-variable
  map — 0x4688A0/0x469040 bit-global actions (ported in 84j/84k); SPL demand —
  0x467C50 CInfGame::FireSpell.
- Ours side: layout('CInfGame') nested offsets; CVariable map from the PDB.
- L because each row crosses three fixtures; only 8 rows — ranked near-last.

### G8-TEXT — fetch stubs + one global (10 rows, effort S/M)

- Plants, both sides: CTlkTable::Fetch / CBaldurEngine::FetchString stubbed
  by address to return a fixed string on both sides; the planted global each
  row reads; DAT_008ab1f8 (TLK pool) itself stays benign/unplanted per the
  surveys. 0x5DAF30 also walks CUIManager::GetPanel -> panel vstub (the one M).
- Exe offsets: fetch call sites — 0x4AB370 (damage-type names, Fetch x N);
  TLK pool benign — 0x5EFB60; DAT_0085e8d8 + DisplayText — 0x4A4D80.
- Ours side: the ported fetch substitutes are already named — ('map', ...)
  stubs.

### G9-STL — VC6 std::map/_Tree inlined ctors (16 rows, effort L, risky)

- Plants, both sides: stub the static-CRT operator_new by address (add_stub
  hooks direct calls — the survey premise was stale), route both sides through
  the deterministic BLK bump allocator, and hand-seed populated VC6 _Tree
  nodes at identical deterministic addresses where a row needs a non-empty
  tree.
- Exe offsets: _Tree ctor shape — 0x55ACC0
  IcewindCProjectileTargetMap ctor; static vector globals — 0x57BBC0
  (InitializeOffsets); blend-table statics — 0x7ACCB0 BuildBlendTable.
- Gate: ONE probe case (0x55ACC0) decides the group; if node seeding does not
  reproduce byte-identically, the group reverts to SKIP with that evidence.

## 3. Ranked batch plan

Order = rows-unlocked per effort. NOW-LAYOUT first (cheapest: zero fixture).
Among real fixtures, G1 (S) unlocks 31 rows, then G2 (M, head start from
c405f60) unlocks 48, then G5 (M, mechanical envelope compares) unlocks 55,
then G3, G4, G8; G6 (composite L, 8 rows) and G9 (unproven, probe first) last.

| Rank | Group | Fixture effort | Rows | Batches |
|---|---|---|---|---|
| 1 | NOW-LAYOUT | none | 6 | 1 |
| 2 | G1-GLOBALS | S | 31 | 4 |
| 3 | G2-OBJARRAY | M (c405f60 head start) | 48 | 6 |
| 4 | G5-NET | M | 55 | 7 |
| 5 | G3-AREA | M/L | 31 | 4 |
| 6 | G4-RES | M | 23 | 3 |
| 7 | G8-TEXT | S/M | 10 | 2 |
| 8 | G6-CAST | L (composite) | 8 | 1 |
| 9 | G9-STL | L (probe first) | 16 | 2 |

Batches are 5-8 rows each, split in table order within the group. Addresses
only; names are in the section-1 tables.

| # | Group | Rows (exe addresses) |
|---|---|---|
| 1 | NOW-LAYOUT | 0x00402940 0x005CBC80 0x00554870 0x005549D0 0x0077E8A0 0x00782020 |
| 2 | G1-GLOBALS | 0x0051EAB0 0x0054D460 0x007ACC40 0x0052E9F0 0x00432BA0 0x004282C0 0x00580B30 0x005300E0 |
| 3 | G1-GLOBALS | 0x0052E230 0x00532CA0 0x0043A470 0x0043A7C0 0x00502EB0 0x00432A10 0x00534C10 0x0057EB30 |
| 4 | G1-GLOBALS | 0x00578AB0 0x0052E4D0 0x0056D0A0 0x00515CC0 0x005E1B20 0x005ECE70 0x0059AEF0 0x00587DF0 |
| 5 | G1-GLOBALS | 0x00587F80 0x005596A0 0x004668B0 0x005760B0 0x0047BBD0 0x00503E60 0x0062D1F0 |
| 6 | G2-OBJARRAY | 0x0042E0C0 0x005749A0 0x00574AA0 0x00529950 0x0057D230 0x005306F0 0x00509B80 0x004CEBE0 |
| 7 | G2-OBJARRAY | 0x005114D0 0x0055B1B0 0x005884B0 0x00588760 0x00405A10 0x00588300 0x00595C80 0x00595D60 |
| 8 | G2-OBJARRAY | 0x004313E0 0x0052F9E0 0x005170F0 0x0045C030 0x0045BDD0 0x0046D7E0 0x00432610 0x00430DC0 |
| 9 | G2-OBJARRAY | 0x00431140 0x00555200 0x00515210 0x00516F10 0x0055AB80 0x005765F0 0x004FD1D0 0x0056F410 |
| 10 | G2-OBJARRAY | 0x0046C9E0 0x00407280 0x0046FEA0 0x00475DC0 0x0047E970 0x004876E0 0x00487D10 0x00517300 |
| 11 | G2-OBJARRAY | 0x005367C0 0x005791D0 0x0057F390 0x005819B0 0x00587C20 0x00588820 0x00594280 0x00618D10 |
| 12 | G3-AREA | 0x0046E130 0x0043B680 0x0043B080 0x00576BA0 0x005779A0 0x00573FC0 0x0046D140 0x0046D590 |
| 13 | G3-AREA | 0x0070F800 0x00710090 0x0056FAF0 0x0056E650 0x006EDA20 0x00711D90 0x00574DA0 0x005140D0 |
| 14 | G3-AREA | 0x00481EB0 0x0055AD90 0x005109E0 0x00554F00 0x00576310 0x0056FED0 0x00467550 0x00477550 |
| 15 | G3-AREA | 0x004C83F0 0x004CD650 0x0052D430 0x0052EC80 0x00533600 0x00533AE0 0x00556970 |
| 16 | G4-RES | 0x007B0980 0x007BF7D0 0x0054E980 0x0054E830 0x0052F260 0x0042A3F0 0x00785C10 0x0040A280 |
| 17 | G4-RES | 0x005544C0 0x00792FB0 0x00793050 0x00429A90 0x00554D20 0x005545E0 0x004102B0 0x00578110 |
| 18 | G4-RES | 0x00428AD0 0x004781B0 0x0052C050 0x0055DBD0 0x00787400 0x0057F640 0x005EBDD0 |
| 19 | G5-NET | 0x00436D40 0x00435040 0x00436F50 0x00434D80 0x005007F0 0x0043B7E0 0x0042ABA0 0x0042ADF0 |
| 20 | G5-NET | 0x004337D0 0x0043BA50 0x00436860 0x004369E0 0x00431CA0 0x004361D0 0x0043DD20 0x00436050 |
| 21 | G5-NET | 0x00439FB0 0x00439A80 0x00436690 0x0043A5C0 0x0042DCF0 0x004319C0 0x00437950 0x0042D860 |
| 22 | G5-NET | 0x0042F480 0x00438BF0 0x00439250 0x0043B4E0 0x00437FD0 0x004297C0 0x00432C50 0x0043A910 |
| 23 | G5-NET | 0x0043B1A0 0x00433580 0x0043A210 0x00433950 0x0043AE40 0x00430980 0x00556230 0x0043D520 |
| 24 | G5-NET | 0x004352A0 0x004370B0 0x00437240 0x0043D3D0 0x0042CDA0 0x00438560 0x004FD0E0 0x0043D590 |
| 25 | G5-NET | 0x0042E630 0x0042F750 0x00432050 0x0042FFD0 0x004358B0 0x00435E00 0x00480480 |
| 26 | G6-CAST | 0x004688A0 0x00469040 0x00461190 0x00461B80 0x00467C50 0x004681E0 0x00768FA0 0x0076B160 |
| 27 | G8-TEXT | 0x004AB370 0x0042FA60 0x0042E1B0 0x005EFCC0 0x004A4D80 |
| 28 | G8-TEXT | 0x005DAF30 0x005EFB60 0x0047B330 0x0047CBE0 0x005DB200 |
| 29 | G9-STL | 0x007ACA60 0x0057BBC0 0x0055ACC0 0x0055AF40 0x00580C00 0x00581060 0x00581CA0 0x005802B0 |
| 30 | G9-STL | 0x007ACCB0 0x00575090 0x0057D390 0x00573CC0 0x005745E0 0x00576990 0x0056EDD0 0x0055A890 |

Total: 30 batches covering all 228 caseable rows.

## 4. SKIP list — not emulatable even with fixtures

Per-row reasons are in the two SKIP tables of section 1; here grouped by the
host-bound reason family.


- **GDI on DirectDraw-surface DC (font pipeline)** (5): 0x004CB820 0x00792E60 0x00793390 0x00793A70 0x0054E220

- **Locked video surfaces / render-blit family (DirectDraw, FX surfaces, VRamPool, GLSetup driver selection)** (59): 0x007999B0 0x0079D100 0x0079D180 0x0079D220 0x0079D450 0x0079DF60 0x0079E060 0x0079E0D0 0x0079E1D0 0x0079E2D0 0x00795C50 0x0079BE90 0x007B6B20 0x007B6CC0 0x007B6F20 0x007B6DC0 0x007B7070 0x007977D0 0x007B1520 0x007CC9D0 0x007CC880 0x005957C0 0x007B0490 0x007B06E0 0x007AF060 0x007BF150 0x00551A90 0x00488B30 0x00551FF0 0x005CE350 0x007B7D40 0x005CDD00 0x00793720 0x00793820 0x00477740 0x0043F9B0 0x004D3100 0x005972E0 0x005CEFD0 0x005D2530 0x00519920 0x006C6FE0 0x007AE5D0 0x007AEAD0 0x007B0C80 0x007B1780 0x007B1B30 0x007B1F70 0x007B25E0 0x007B3190 0x007B49D0 0x007CE3D0 0x007CE930 0x007D0C60 0x007B7750 0x007B7940 0x007BAAC0 0x007BB5D0 0x0057CFB0

- **Audio / DirectSound / mixer** (5): 0x007D1EE0 0x007C25B0 0x007A9020 0x0045EB60 0x004C8B10

- **OS window / input / process-exit handles** (6): 0x00780C00 0x004FE5B0 0x007C3140 0x007A6895 0x007C2BD0 0x0078D960

- **Bink / movie projector** (5): 0x0043EED0 0x0043EA70 0x0043E300 0x0043EC20 0x0043F6D0

- **Display-only / feedback channels** (2): 0x004AA6D0 0x004AB0A0

- **TLK-self** (3): the function IS the TLK read — `0x007941D0` CTlkTable::Fetch,
  `0x007B5A50` CTlkFileOverride::Open, `0x007B5C30` CTlkFileOverride::CloseFiles.

Rows deliberately *not* in SKIP despite survey wording: the CDimm dump pair
(0x785C10, 0x787400) and CGameDoor::DebugDump (0x4876E0) — their surveyed
"debug/display channel" blockers describe only the observation channel, which
the harness never reads; the functions build and discard strings in memory, so
writes+calls compare suffices. Likewise the five palette-from-master-bitmap
and master-bitmap-deref rows moved to G1, and CProjectileSkullTrap::AIUpdate
(audio is one stubbed call) to G2.

