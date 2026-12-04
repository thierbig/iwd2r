# Survey: tier-4 read-only rows for differential emulation (issue #203, lane 4)

Task 87m. Input: `~/.local/share/iwd2r/driver-scripts/emu-candidates-4.tsv` (279 tier-4
`kind: read-only` rows). One verdict per row: **EMU** (a differential-emulation case can
drive it under the existing contract: args / `this` fields in, return / written fields
out, callees hookable by map name or pure), **TRIVIAL** (≤ ~12-byte constant/field
bodies, cased in bulk at the end), **NEEDS-STATE** (needs globals, resources, network,
rendering or OS state the emulator does not provide), **SKIP** (dead in single player,
compiler/STL helper, or already covered by a named test/case).

This is the GLM lane (tools/emu, Unicorn) feeding `python3 tools/oracle.py emu ADDR
--build --write-evidence`; it is deliberately disjoint from the Windows-oracle lane
(bartschneider, rules-math classes). None of those classes appear here. Survey only —
no case modules, no evidence edits.

## Status at part-1 commit

| verdict | rows |
|---|---|
| EMU | 17 |
| NEEDS-STATE | 84 |
| SKIP | 40 |
| TRIVIAL | 7 |
| classified | 148 / 279 |

131 rows still to classify (final commit extends this file with the remainder and
re-groups NEEDS-STATE by fixture family).

## EMU batches (17 rows, 4 batches, by gameplay value)

1. **Group-AI movement lists + message layer** — 0x405E00, 0x405F60, 0x4670C0,
   0x4F6B80, 0x4F59D0, 0x504C40. Both CAIGroup search-list surgeries are the two rows
   whose own evidence files name a dump-case as the deciding oracle — the emu case is
   the natural closer (plant the list, drive the unlink/append, compare list shape and
   write-seq). The message ctor pair pins field-store-only construction; the
   CMessageMoveGlobal dtor pins the CString release path; 0x504C40 marshal is a pure
   record builder over a planted `this`.
2. **Combat copy-ctors + small projectile ctors** — 0x514F60, 0x516CD0, 0x574D50,
   0x576080, 0x576770, 0x576870. Immunity-copy ctors exercise CResRef/CString copy
   semantics (strings lane); the three 33-byte ctors are field-init shapes with no
   callees. Real finding expected: none yet — these are cheap layout-parity wins.
3. **CDimm key/file layer** — 0x78A280, 0x78AEF0, 0x78B410. GetFileSize plus the
   key-table insert/find pair, driven on a synthetic key-table blob planted in `this`;
   the layout is already pinned by the Task 86e/86g tests. StartEngine owns the real
   table, so nothing else can ever drive these.
4. **Pure math** — 0x5A69B0, 0x781630. The prize of the lane: 0x5A69B0
   (ComputeCreatureFileV21ToV22Delta) is pure CRE-buffer math that no shipped
   creature file can reach (no V2.1 creature ships in any BIF — a full-BIF scan in an
   earlier task found none), so differential emulation is the only way it will ever be
   exercised. 0x781630 is the bit-field rotate helper inlined into the CGameSound ctor.

## Notable survey findings

- 0x481EB0 (action handler, NEEDS-STATE): the exe dereferences the sprite's `m_pArea`
  with **no null check** before walking AddDisposableItem — a sprite outside an area
  crashes both sides; ours mirrors it. Any future emu case must keep `m_pArea` valid.
- The area-projectile ctor family (0x56EDD0 base; 0x573CC0, 0x5745E0, 0x576990
  derived) embeds VC6 `std::map`/`std::set` constructor internals (the 0x55ACC0
  waiver family) — emu is blocked for the whole family, not just the base.
- The lock-manager `GetDeny`/`ReleaseDeny`/`GetShare` infinite retry loops (0x515210,
  0x516F10, 0x55AB80) poison every message-`Run` that takes a deny — each such Run is
  NEEDS-STATE unless the deny callee can be stubbed to return immediately (candidate
  for a contract extension, not this survey).
- 0x4381C0 / 0x4F7110 are dead under ADR-0002 (multiplayer-only bodies) → SKIP, not
  NEEDS-STATE; their ports are still correct to keep.

## EMU rows

| address | name | fixture note |
|---|---|---|
| 0x576080 | CProjectileArea8507C8::CProjectileArea8507C8 | 33B ctor: vtable+field stores (ported src/CProjectileArea.cpp) |
| 0x576870 | CProjectileArea850900::CProjectileArea850900 | 33B ctor: vtable+field stores |
| 0x576770 | CProjectileArea850864::CProjectileArea850864 | 33B ctor: vtable+field stores |
| 0x4F6B80 | CMessage95::CMessage95 | pure field-store ctor, base inlined; layout pinned by test_message_link_95 |
| 0x504C40 | CMessageSaveGame::MarshalMessage | 4-instr marshal: dwSize=4 + UTIL_ASSERT + byte store; assert hookable by map name |
| 0x4670C0 | CMessageMoveGlobal::~CMessageMoveGlobal | dtor: vtable + conditional CString release + empty base; free via hook |
| 0x574D50 | CProjectileArea85024C::CProjectileArea85024C | 70B ctor pure field stores, ported in tree |
| 0x516CD0 | CMessageSpellLevelImmumityUpdate::CMessageSpellLevelImmumityUpdate | ctor: ids + guarded memcpy of spell-level immunity block from sprite blob |
| 0x514F60 | CMessageProjectileImmumityUpdate::CMessageProjectileImmumityUpdate | ctor: ids + guarded copy of projectile-immunity list |
| 0x78A280 | CResFile::GetFileSize | GetFileSize: synthetic KEY-header blob in; size or 0; field_20 @0x20 both sides |
| 0x4F59D0 | CMessageInsertResponse_CMessageInsertResponse | ctor: pure field assigns (caller/target/instant + CAIResponse::Set +0xC) |
| 0x405E00 | CAIGroup::RemoveFromSearch | list unlink on pool fields 0x54A8/0x7430; evidence names dump-405E00 as the deciding case |
| 0x405F60 | CAIGroup::AddToSearch | list append, same pool fields; WSO parity clean renames only |
| 0x781630 | CUtil::RotateFieldRight | pure bit-field rotate on args; lone caller irrelevant |
| 0x5A69B0 | ComputeCreatureFileV21ToV22Delta | pure CRE V2.1 buffer scan + one write-back; synthetic blob in, delta out |
| 0x78AEF0 | CDimmKeyTable::AddKey | key-table insert on a synthetic table blob; layout pinned by 86-series |
| 0x78B410 | CDimmKeyTable::FindKey | key-table walk on a synthetic table blob; layout pinned by 86-series |

## NEEDS-STATE rows

| address | name | blocker |
|---|---|---|
| 0x4668B0 | CGameAIBase::StartMusic | music start; ours NOTE stub |
| 0x402940 | CResBinary::Demand | CResBinary::Demand - CRes offsets blocker |
| 0x7B7D40 | GLSetupSelectDriver | GL driver selection - OS/DirectDraw |
| 0x7B5C30 | CTlkFileOverride::CloseFiles | TLK override close - OS file handles |
| 0x7B5A50 | CTlkFileOverride::Open | TLK open - same |
| 0x43D520 | CBaldurMessage::OnSettingsNightmareMode | MP handler; FindPlayerLocationByID(GetHostPlayerID()) |
| 0x7C25B0 | CUnknown2::sub_7C25B0 | DirectSound/mixer COM release via CPtrList |
| 0x555200 | CVisualEffect::SetAllDelete | CList walk + GetDeny/ReleaseDeny + g_pBaldurChitin (CList 16B vs MFC 28B) |
| 0x5760B0 | CProjectileArea8507C8::AIUpdate | AIUpdate = 3 virtual calls via vtable slots |
| 0x515210 | CMessageProjectileImmumityUpdate::Run | GetDeny INFINITE retry vs lock manager |
| 0x516F10 | CMessageSpellLevelImmumityUpdate::Run | GetDeny INFINITE retry vs lock manager |
| 0x7A9020 | CSound::CopyData | DirectSound CopyData |
| 0x5CBC80 | CResInfTile::CResInfTile | CResInfTile ctor - CRes offsets differ |
| 0x5CDD00 | CInfinity::DarkenRect | DarkenRect - renderer |
| 0x4352A0 | CBaldurMessage::OnMapWorldStartRequest | MP dispatch-only handler |
| 0x7A6895 | EnumSessionsCallback | DirectPlay callback |
| 0x55ACC0 | IcewindCProjectileTargetMap::IcewindCProjectileTargetMap | VC6 std::map/_Tree internals; static-CRT operator_new not IAT-hookable |
| 0x55AF40 | IcewindCProjectileWallTargetMap::IcewindCProjectileWallTargetMap | same inlined map ctor |
| 0x580C00 | CProjectile851554::CProjectile851554 | wanderer ctor embeds IcewindCProjectileTargetMap ctor +0x2AE |
| 0x581060 | CProjectile8515DC::CProjectile8515DC | wanderer ctor embeds target-map ctor |
| 0x581CA0 | CProjectileWallOfFire::CProjectileWallOfFire | wanderer ctor embeds target-map ctor |
| 0x5802B0 | CProjectileWallOfMoonlight::CProjectileWallOfMoonlight | wanderer ctor embeds target-map ctor |
| 0x4370B0 | CBaldurMessage::TimeSynchBroadcast | needs cNetwork session/host globals chitin+0x1032/33 |
| 0x437240 | CBaldurMessage::TimeChangeToServer | CNetwork offsets + session/host globals (host name path) |
| 0x7C2BD0 | CImm::ParseCandidateList | IMM - OS input state |
| 0x7ACCB0 | CVidImage::BuildBlendTable | global m_nBlendTableRefs @0x9068F8 + static-CRT operator_new |
| 0x575090 | CProjectileArea850384::CProjectileArea850384 | ctor conditionals are inlined VC6 std::set construction (family 55ACC0) |
| 0x43D3D0 | CBaldurMessage::SendSettingsNightmareMode | host guard + STATIC_MESSAGE_BUFFER send - session globals |
| 0x57D390 | CProjectileReboundingBolt::CProjectileReboundingBolt | ReboundingBolt ctor embeds target-map ctor (55ACC0 waiver family) |
| 0x5544C0 | CVisualEffectFile::CVisualEffectFile(CResRef) | SetResRef inline hits g_pChitin->cDimm.GetResObject + CRes offsets |
| 0x554870 | CVisualEffect::CVisualEffect | 3 MFC CPtrList members via 0x7FB239; container layout blocker |
| 0x55AB80 | IcewindCProjectileTargetMap::DeliverStrike | GetShare/ReleaseShare lock manager + vtable-slot calls + chitin globals |
| 0x574DA0 | CProjectileArea85024C::OnArrival | OnArrival news CProjectileSunray and inserts into the live area |
| 0x5140D0 | CMessage97::Run | CMessage97::Run needs live game/area state; WSO arms unexercised |
| 0x42CDA0 | CBaldurMessage::OnSettingsArbitrationLockStatus | lobby path: m_pEngineMultiPlayer + virtual StartMultiPlayer/SelectEngine |
| 0x5765F0 | CProjectileArea8507C8::ApplyToTargets | ApplyToTargets walks target list via GetShare + vtable apply |
| 0x5549D0 | CVisualEffect::~CVisualEffect | dtor tears down 3 MFC CPtrList members - container layout blocker |
| 0x481EB0 | CGameContainer::RemoveItem | deref m_pArea (no null check!) + AddDisposableItem global list |
| 0x4FD1D0 | CMessageDoorOpen::Run | needs live object array with a real door + source object |
| 0x55AD90 | IcewindCProjectileTargetMap::GatherTargets | GatherTargets searches live area sprite list |
| 0x438560 | CBaldurMessage::OnLeaveAreaLuaPanicToServer | gates on g_pChitin->cNetwork.m_bConnectionEstablished |
| 0x5109E0 | CMessageUnlock::Run | Run needs live lockable door/object in an area |
| 0x792FB0 | CVidFont::GetBaseLineHeight | BAM frame via CRes (CRes offsets blocker); assert arm only trivial |
| 0x793050 | CVidFont::GetFontHeight | BAM frame via CRes (CRes offsets blocker) |
| 0x792E60 | CVidFont::GetStringLengthEx | GDI measure on DirectDraw surface DC |
| 0x793720 | CVidFont::TextOut | BAM frames into surface + render backend |
| 0x793390 | CVidFont::SetTextFontEx | GDI font into DirectDraw surface DC |
| 0x793820 | CVidFont::TextOut | BAM frames blitted into a surface |
| 0x793A70 | CVidFont::TextOutEx | ExtTextOutA on DD DC; GetDC retries; g_pChitin font name |
| 0x4FD0E0 | CMessageDoorOpen::UnmarshalMessage | network-receive path needs remote object array |
| 0x43D590 | CBaldurMessage::DemandSettingsNightmareMode | session guards + HandleBlockingMessages/SleepEx pump |
| 0x429A90 | CBaldurMessage::OnResourceDemanded | loads AREA/GAM/WMP/STO through CDimm |
| 0x42E630 | CBaldurMessage::OnUpdateCharacterSlotReply | session guard + marshalled CGameSprite swap into party |
| 0x42F750 | CBaldurMessage::DemandCharacterSlotReply | MP CRE reply via MarshalPtr; SP never sends it |
| 0x432050 | CBaldurMessage::CharacterPartyOrderRequest | live session + real party sprites (test pins only client envelope) |
| 0x554D20 | CVisualEffect::Load | VEF resource via CResHelper (CRes offsets blocker) |
| 0x5545E0 | CVisualEffectFile::GetVEF | allocates CVisualEffect then Load - VEF demand |
| 0x554F00 | CVisualEffect::Move | moves effect in live area render lists |
| 0x4102B0 | CAIScriptFile::ParseOneLine | parses via the resource manager's IDS lists; test_dialog covers the parse |
| 0x573CC0 | CProjectileCorrosiveFog::CProjectileCorrosiveFog | area-projectile ctor embeds VC6 map/set ctors (56EDD0 shape) |
| 0x5745E0 | CProjectileSnowballSwarm::CProjectileSnowballSwarm | area-projectile ctor embeds VC6 map/set ctors |
| 0x576990 | CProjectileDBFireball::CProjectileDBFireball | projectile ctor embeds VC6 map/set ctors |
| 0x578110 | CProjectileSingleTarget_Construct | news CVidCell(resRef) - BAM animation ctor |
| 0x56EDD0 | CProjectileArea_Construct | explicit VC6 map 0x570D50 + set 0x4C4A90 ctors inlined |
| 0x56F410 | CProjectile_OnArrival | GetShare deny-retry + area sounds + explosion objects |
| 0x576310 | CProjectileArea8507C8::GetTargets | GetTargets walks live area object lists |
| 0x56FED0 | CProjectileArea_GetTargets | ICF twin of 576310 - live area lists |
| 0x4688A0 | CGameAIBase::BitGlobal | action 247 needs the CInfGame global-variable map |
| 0x469040 | CGameAIBase::GlobalBitGlobal | action 248 needs the CInfGame global-variable map |
| 0x467550 | CGameAIBase::DestroyItem | live sprite inventory/container + AddDisposableItem global |
| 0x45EB60 | CGameAIBase_PlaySound | plays through the sound mixer |
| 0x42FFD0 | CBaldurMessage::OnObjectAdd | receive side of OBJECT/65: live session + area + CRE resource |
| 0x4358B0 | CBaldurMessage::OnMapWorldTravelAnnounce | passing path needs live world map + area + CScreenStore; test covers only the closed-session arm |
| 0x435E00 | CBaldurMessage::OnMapWorldTravelRequest | passing path needs live world map + area |
| 0x43E300 | CBaldurProjector::sub_43E300 | movie frame loop: Bink frames + composite |
| 0x43EC20 | CBaldurProjector::EngineActivated | movie engine activation state |
| 0x428AD0 | CProjectorSubtitles::LoadLines | static 2DA loader through the resource manager |
| 0x477550 | CGameArea::RemoveObject | world-screen critical section + compat CList vert-sort lists (layout blocker) |
| 0x46C9E0 | CGameArea::GetNearestTravelTrigger | needs a live CGameArea + object array |
| 0x47B330 | CGameAreaNotes::Add | needs live map screen + CBaldurChitin TLK |
| 0x47BBD0 | CGameAreaNotes::DeleteANote | needs live map screen controls |
| 0x43F6D0 | CProjectorSubtitles::CProjectorSubtitles | projector base wiring + VC6 static-init CString family; movie-engine coupling |
| 0x480480 | CGameContainer::sub_480480 | WSO-unmeasured marshal helper; walks container item CList (compat 16B/28B blocker) |
| 0x4781B0 | CGameArea::SetNight | CDimm::GetResObject + CRes Request/Cancel ambient swap; SetResRef inline family |

## SKIP rows

| address | name | reason |
|---|---|---|
| 0x43E060 | CMessageDisplayText::GetMsgSubType | oracle case messages-43E060 |
| 0x453510 | CMessage95::GetCommType | tests/test_message_link_95.cpp |
| 0x518560 | CMultiplayerSettings::sub_518560 | 6-slot byte count via 0x437950 unit test |
| 0x4F6C90 | CMessageChapterDone::CMessageChapterDone | tests/test_message_chapter_done.cpp |
| 0x5143D0 | CMessageChapterDone::Run | tests/test_message_chapter_done.cpp |
| 0x5705D0 | SendScreenShakeMessage | tests/test_projectile.cpp send-factory |
| 0x500960 | CMessageSpellHitEffectSecondaryProjectile::CMessageSpellHitEffectSecondaryProjectile | test_projectile.cpp round-trip pins ctor wire fields |
| 0x5844E0 | EncodeCommandWord | encoder cases in tests/test_cluaconsole.cpp |
| 0x537010 | "std::set<LONG>::std::set<LONG> (VC6 _Tree ctor) — the type-210 carrier wiring" | VC6 _Tree/std::set<LONG> ctor - STL helper |
| 0x515BA0 | CMessageStoreMarkup::MarshalMessage | tests/test_ai.cpp session test |
| 0x515C50 | CMessageStoreMarkup::UnmarshalMessage | tests/test_ai.cpp session test |
| 0x514360 | CMessageChapterDone::UnmarshalMessage | tests/test_message_chapter_done.cpp |
| 0x4F69B0 | CMessageProjectileTrailingVFX::CMessageProjectileTrailingVFX | tests/test_projectile.cpp |
| 0x435150 | CBaldurMessage::SendMapWorldStartRequest | tests/test_network.cpp all guards+wire bytes |
| 0x512C80 | CMessage95::UnmarshalMessage | test_message_link_95.cpp both unknown-id arms |
| 0x5C9300 | CGameObjectArray::AnySpriteIsDiseased | tests/test_rest_store.cpp |
| 0x56DA10 | TString::Delete | tests/test_tstring.cpp range/erase arms |
| 0x481C50 | CGameContainer::CountItemExcept | driven directly by tests/test_ai.cpp ExecuteAction 233/235/278 case |
| 0x500BB0 | CMessageSpellHitEffectSecondaryProjectile::UnmarshalMessage | tests/test_projectile.cpp round-trip covers both find arms+asserts |
| 0x504070 | CMessageRemoveItem::MarshalMessage | action 223 test [ai][data] exercises it with a party member |
| 0x480760 | CGameContainer::PlaceItemInBlankSlot | tests/test_gam.cpp compress-flag case covers slot fill + inlined ctor |
| 0x500CE0 | CMessageSpellHitEffectSecondaryProjectile::Run | tests/test_projectile.cpp 'secondary spell-hit message Run fires its decoded projectile' |
| 0x78A0F0 | CResFile::GetFileName | in-tree Catch2 test c4bda73a4 drives the real success path (Task 86g) |
| 0x792D40 | CVidFont::GetStringLength | evidence: the text tests cover the BAM measure path |
| 0x7A1BB0 | CVidFont::TextOutEx3d | unreachable: 3D refused in iwd2r (Init3d), DBCS-only arm |
| 0x512AC0 | CMessage95::MarshalMessage | tests/test_message_link_95.cpp covers marshal+unmarshal |
| 0x512D50 | CMessage95::Run | tests/test_message_link_95.cpp covers Run both ids |
| 0x789A20 | CResFile::GetCachingRequirement | Task 86e Catch2 test pins ar1000->9732494 |
| 0x789CE0 | CResFile::LoadCache | Task 86f tests pin the no-copy early returns |
| 0x75AAC0 | CAIAction::CAIAction(SHORT, LONG) | tests/test_ai.cpp pins the ctor fields |
| 0x57E860 | CProjectileSunrayX_Construct | tests/test_visual_projectiles.cpp; body needs CVidCell BAM + area |
| 0x586220 | GetSpellResrefEffects | Catch2 [spell][data] test; needs a loaded SPL anyway |
| 0x464EB0 | CGameAIBase::GiveItemCreate | tests/test_combat.cpp drives it end-to-end |
| 0x4381C0 | CBaldurMessage::SendLeaveAreaLuaPanic | dead in SP: first guard m_bConnectionEstablished (MP hand-off) |
| 0x438710 | CBaldurMessage::sub_438710 | tests/test_ui_misc.cpp 'travel: a party required region' drives it |
| 0x43C4A0 | CBaldurMessage::HandleBlockingMessages | tests/test_message_character_update.cpp drives the poll loop |
| 0x47BFA0 | CGameContainer::CGameContainer | tests/test_creature_render.cpp pins the pile ctor |
| 0x480C00 | CGameContainer::MarshalMessage | tests/test_ui_misc.cpp [uimisc][container] drives it |
| 0x4F7110 | CMessageHandler::PostAsynchronousUpdate | unreachable in SP (ADR-0002), MP-hosting only |
| 0x4F9150 | CMessageAddItem::Run | tests/test_combat.cpp posts the message |

## TRIVIAL rows (bulk-case candidates)

| address | name | shape |
|---|---|---|
| 0x799CA0 | CMessageProjectileTrailingVFX::Run | bare-ret empty virtual (1B) |
| 0x4534B0 | CMessageSaveGame::GetMsgSubType | const BYTE 0x6F @0x84CF46 |
| 0x40A0E0 | CMessageDoorOpen::GetMsgType | 6B const getter; knock test posts the msg |
| 0x4536E0 | CMessageStoreMarkup::GetCommType | folded const getter, 14 src copies carry marker |
| 0x40A0D0 | CMessageDoorOpen::GetCommType | 7B const getter |
| 0x4088A0 | CMessageSpellLevelImmumityUpdate::GetCommType / CMessageProjectileImmumityUpdate::GetCommType / CMessageProjectileTrailingVFX::GetCommType (copies of the /OPT:ICF-folded body; CMessageWeaponImmumityUpdate::GetCommType already defined in src) | mov ax,0x84820C;ret = BROADCAST_OTHERS 3 |
| 0x43E170 | CMessageSpellHitEffectSecondaryProjectile::GetCommType (shared constant body) | shared const body BROADCAST_FORCED |
