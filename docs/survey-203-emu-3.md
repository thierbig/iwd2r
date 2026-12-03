# Survey: issue #203 emu-lane tier-3 candidates (batch 3)

2026-12-03 · GLM lane (differential emulation, `tools/oracle.py emu`) · sibling of
`docs/survey-203-emu-2.md` (batch 2, 279 rows) and the read-only batch-1 survey.

Input: `~/.local/share/iwd2r/driver-scripts/emu-candidates-3.tsv` — 177 rows
(callees ≤ 10, bytes ≤ 2000), tier-3 `kind: read-only` evidence rows outside
bartschneider's rules-math classes (CRuleTables, CDerivedStats, CGameSprite,
CInfGame, CAIObjectType, CItem, CStore, CTimerWorld). This file gives each row a
 drivability verdict for a future `--build --write-evidence` case.

## Rubric

- **EMU** — drivable under the existing contract: args / `this` fields in,
  return / written fields out, callees hookable by map name or pure. `this` is
  the only state, or the extra state is a stubbed-by-map-name callee whose args
  still compare (GetShare/GetDeny of a preseeded sentinel sprite is the
  established pattern: 0x52A640, 0x4F7AE0, 0x4AE7C0 precedents).
- **TRIVIAL** — an EMU whose body is a constant return or single field
  load/store (≤ ~12 bytes); collected at the end for bulk casing.
- **NEEDS-STATE** — the body directly dereferences a global the emulator does
  not model: `DAT_008cf6dc` (pGame, CInfGame layout = bartschneider's lane),
  `DAT_008cf6d8` (network/BaldurChitin singleton), `DAT_008d8fe4` /
  `DAT_008c5cf8` message-singleton reads, runtime-parsed 2DA statics
  (`DAT_008f8xxx`/`008f9xxx`), render globals (`DAT_008a85fx`), live resource
  manager (`CDimm::GetResObject` / `CRes::Request`), live TLK fetch, live UI
  panels/screens, or OS handles. Known layout blockers count too: compat CList
  is 16 B vs MFC CObList 28 B (m_nBlockSize at +0x18 dropped),
  CAIObjectType packs to 2 in the exe (60 B vs our 64), CRes/CChitin member
  offsets differ. Strings are NOT a blocker any more (CASE["strings"]).
- **SKIP** — dead code, MSVC/STL compiler helper, already covered by an engine
  test or existing evidence case, or bartschneider-lane (Ghidra-scoped
  `CGameSprite::X` etc.); the reason says which. Flat `CGameSprite_B3AUTO_*`
  auto-names are engine-internal and judged on drivability like any other row.

Benign globals that do NOT force NEEDS-STATE: `DAT_008c1758` (nil-pool string
constant), `DAT_008abe0c` (assert/source-string pool), `DAT_008d13fx` (MSVC
`_Tree` nil sentinels), exe-static string constants and exe-static
refcount/palette caches in the mapped image (they run real on both sides), and
vtable-range addresses passed as static objects.

## Summary

| verdict | rows |
|---|---|
| EMU | 96 |
| TRIVIAL | 1 |
| NEEDS-STATE | 78 |
| SKIP | 2 |
| **total** | **177** |

(The part-1 commit's table said 71/51/52 — EMU/NEEDS-STATE/pending; those
counts were taken from the working ledger before four rows were re-derived
from the TSV; the per-row verdicts were always the authority, only the tally
was wrong. Fixed here rather than amending.)

All 96 EMU rows are grouped into 12 case batches (B1–B12, sizes 9/10/10/8/6/
10/6/10/9/6/6/6) at the end of this file. No overlap with existing cases: no
TSV address matches an existing `tools/emu/cases/c*.py`.

## Rows

| address | name | verdict | reason |
|---|---|---|---|
| 0x55D220 | CGameAnimationType::GetCurrentSequenceAndFrame | TRIVIAL | 5 B, `return 0` constant |
| 0x6C5AD0 | CGameAnimationTypeCharacter::GetCurrentSequenceAndFrame | EMU | two field loads via +0x414 into out-args; no calls |
| 0x6D3DB0 | CGameAnimationTypeCharacterOld::GetCurrentSequenceAndFrame | EMU | same shape as 0x6C5AD0 (+0x410) |
| 0x42F480 | CBaldurMessage::BroadcastDemandCharacterSlotReply | NEEDS-STATE | CNetwork::GetPlayerID/GetPlayerName + DAT_008cf6d8 singleton |
| 0x4F80B0 | CMessageAddAction::UnmarshalMessage | EMU | wire decode into this fields; Find/CAIObjectType stubbable |
| 0x438BF0 | CBaldurMessage::OnLeaveAreaNameRequestToServer | NEEDS-STATE | CNetwork::GetPlayerName, GetShare, FeedBack |
| 0x42FA60 | CBaldurMessage::OnDemandCharacterSlotReply | NEEDS-STATE | multiplayer reply + CTlkFileOverride::Fetch (live TLK) |
| 0x42E1B0 | CBaldurMessage::sub_42E1B0 | NEEDS-STATE | CNetwork::SendSpecificMessage + sprite Marshal + TLK |
| 0x4F7AE0 | CMessageAddAction::MarshalMessage | EMU | stubbed GetShare/ReleaseShare pair; GetName/GetString; benign pools |
| 0x4FE5B0 | CMessageEnterDialogMode::Run | NEEDS-STATE | CUIManager/CUIPanel/CScreenWorld + HWND |
| 0x52BD20 | CProjectileBAM::UpdateBasedOnTargetPoint | EMU | stubbed GetDeny of preseeded sprite; GetDirection runs real; field math |
| 0x73EA80 | CGameSprite_B3AUTO_0073ea80 | SKIP | evidence exemption: pinned by tests/test_sprite_actions.cpp [ai][data] (action 215) |
| 0x548B80 | CSearchBitmap::GetNearestOpenSquare | EMU | pure grid scan, no calls |
| 0x4AE7C0 | CGameEffect_opcode_18_2 (HitPoints ApplyEffect) | EMU | target sprite passed as arg → preseed block; only UtilRandInt/UtilAssert |
| 0x6595A0 | CUIControlButtonOptionsHotArea::OnHotAreaClick | NEEDS-STATE | CScreenOptions::UpdateHelp + DAT_008cf6dc deref |
| 0x470F10 | CGameArea::GetTintColor | EMU | stub CVidMode::GetGlobalTintColor constant on both sides; tint math on preseeded area |
| 0x6EDA20 | CGameAnimationTypeMonsterIcewindNew::ClearColorEffects | NEEDS-STATE | CVidCell::DeleteRangeAffects/UnsuppressTint ×56 on live vidcells |
| 0x48ADC0 | CGameDoor::Marshal | EMU | door-field wire encode; GetResRef ×4; buffer writes; no singletons |
| 0x551A90 | CVisibilityMap::BltDitherPattern | NEEDS-STATE | CVidBlitter::Blt + fog surfaces + CheckResults |
| 0x6575A0 | CUIControlButtonOptionsSelection::OnLButtonClick | NEEDS-STATE | derefs pGame+0x1c54 + CScreenOptions panels |
| 0x488B30 | CGameDoor_Render | NEEDS-STATE | OutlinePoly, PackColor, DAT_008a85fx render globals |
| 0x711D90 | FUN_00711d90 (CGameObject85BFE8::AIUpdate) | NEEDS-STATE | pGame deref + vidcell IsEndOfSequence + GetLOSCost |
| 0x52A640 | FUN_0052a640 (CProjectile::GetSourcePosition) | EMU | stubbed GetShare/ReleaseShare pair; position math; UtilAssert ×22 |
| 0x71E240 | CGameSprite_Update_Feats | SKIP | bart's lane: Ghidra-scoped CGameSprite::sub_71E240 (also 2DA statics DAT_008f9xxx) |
| 0x534B30 | FUN_00534b30 (CProjectileShaft dtor) | EMU | dtor chain; callees hookable by map name |
| 0x5362A0 | FUN_005362a0 | EMU | dtor family; RemoveFromArea stubbable; no globals |
| 0x5356C0 | FUN_005356c0 | EMU | dtor family; RemoveFromArea stubbable; no globals |
| 0x532260 | CProjectileAcidBlob::CProjectileAcidBlob | EMU | projectile ctor family (0x530790 precedent) |
| 0x5319A0 | CProjectileSlingStone::CProjectileSlingStone | EMU | projectile ctor family |
| 0x54D360 | CSwitchCDStatus::~CSwitchCDStatus | EMU | dtor chain; CResMosaic/CResCell::Release stubbable; no globals |
| 0x532000 | CProjectileDagger::CProjectileDagger | EMU | BAM ctor family; palette/SequenceSet stubbable; no globals |
| 0x532CA0 | CProjectileSPBRNHND::CProjectileSPBRNHND | NEEDS-STATE | derefs pGame+0x1c54 for the palette source (CInfGame layout) |
| 0x52FC20 | CProjectile84DE0C::CProjectile84DE0C | EMU | BAM ctor family; no globals |
| 0x533CB0 | CProjectileFollowUp::CProjectileFollowUp | EMU | ctor family; DAT_008c5cf8 is a static string constant (benign) |
| 0x532720 | CProjectileSPFLMARR::CProjectileSPFLMARR | EMU | BAM ctor family; no globals |
| 0x43A470 | CBaldurMessage::OnSendAreaMapNote | NEEDS-STATE | direct DAT_008cf6d8 deref + GetArea/GetAreaNotes chain |
| 0x439250 | CBaldurMessage::OnLeaveAreaNameAnnounce | NEEDS-STATE | GetObjectGame chain + CNetwork::GetPlayerName (DAT_008cf6d8 deref) |
| 0x5324A0 | CProjectileArrow::CProjectileArrow | EMU | BAM ctor family (3 palettes); no globals |
| 0x43A7C0 | CBaldurMessage::OnAnnounceAreaMapNote | NEEDS-STATE | GetObjectGame + DAT_008cf6d8 singleton chain |
| 0x6821A0 | CUIControlButtonStoreGroupItem::OnRButtonClick | NEEDS-STATE | CScreenStore::SummonPopup + pGame deref |
| 0x57E710 | CProjectileSpellHit_Fire | EMU | CGameObjectArray Add/GetShare/ReleaseDeny + AddToArea hookable by map |
| 0x40A790 | CAIIdList::Find | EMU | string parse via CAIUtil::ReadToChar on preseeded list; DAT_008c1758 benign |
| 0x4A5C50 | CGameEffect_opcode_440_9 (BarbarianRage OnRemove) | EMU | target passed as arg; GetClassLevel/PlaySound stubbable by map |
| 0x502EB0 | CMessageLoadDialog::Run | NEEDS-STATE | GetScreenWorld → live dialog chain (0x4FE5B0 precedent) |
| 0x432A10 | CBaldurMessage::OnCharacterPartyOrderStatus | NEEDS-STATE | DAT_008cf6d8/dc derefs + CBaldurEngine::CheckEnableLeftPanel |
| 0x43B4E0 | CBaldurMessage::ResolveDeleteAreaPoll | NEEDS-STATE | CNetwork::SendSpecificMessage + DAT_008cf6d8 |
| 0x571B30 | CProjectileCircleOfDeath::ApplyToTargets | EMU | GetShare/ReleaseShare of preseeded sprites; base ApplyToTargets stubbable |
| 0x57F050 | CProjectileSunrayX_Fire | EMU | array Add/GetShare/ReleaseDeny + AddToArea stubs by map (0x57E710 precedent) |
| 0x437FD0 | CBaldurMessage::OnLeaveAreaLuaAnnounce | NEEDS-STATE | GetObjectGame + CNetwork::GetPlayerName |
| 0x503AA0 | CMessage112::MarshalMessage | EMU | Marshal precedent: GetShare pair + CopyToString; benign pools |
| 0x4B8BE0 | CGameEffect_opcode_122_2 | NEEDS-STATE | pGame deref + CItem ctor + CDimmKeyTable::FindKey |
| 0x4297C0 | CBaldurMessage::DemandResourceFromServer | NEEDS-STATE | CNetwork Peek/Fetch/Send + DAT_008d8fe4 |
| 0x52F260 | CProjectileSkullTrap::CProjectileSkullTrap | NEEDS-STATE | CDimm::GetResObject + CRes::Request (live resource manager) |
| 0x432C50 | CBaldurMessage::SendChatMessage | NEEDS-STATE | CNetwork::FindPlayerIDByName + CChatBuffer (DAT_008a6a58) |
| 0x509C40 | CMessageSetTrigger::MarshalMessage | EMU | Marshal: GetShare ×2 + CAIObjectType::GetName ×3; benign pools |
| 0x509730 | CMessage51::UnmarshalMessage | EMU | Unmarshal precedent: Find ×3 stubbable; GetObjectGame/GetArea stub to int; no global deref |
| 0x57E370 | CProjectile8511AC::CProjectile8511AC | EMU | SingleTarget ctor family; DAT_008c5cf8 static string benign |
| 0x5667C0 | CGameEffect_opcode_286_2 | NEEDS-STATE | CTlkTable::Fetch (live TLK) + CScreenWorld::DisplayText |
| 0x534600 | CProjectileMAGMISS::CProjectileMAGMISS | EMU | ctor family; CAIObjectType Set/ctor; no globals |
| 0x569090 | CGameEffect_opcode_407_2 | NEEDS-STATE | portraits: GetCharacterPortraitNum/UpdatePortrait on live pGame |
| 0x52CA10 | CProjectileSparkle::CProjectileSparkle | EMU | BAM ctor family; UtilAssert only; no globals |
| 0x534DD0 | FUN_00534dd0 (CProjectileShaft Render) | EMU | vidcell-internal + FXPrep stubbable; no globals |
| 0x569A30 | CGameEffect_opcode_416_2 | NEEDS-STATE | portraits + pGame deref |
| 0x4BE000 | CGameEffect_opcode_171_2 | NEEDS-STATE | CGameSprite::AddSpecialAbility + runtime-parsed 2DA statics DAT_008f9408/c |
| 0x4B8580 | CGameEffect_opcode_112_2 | NEEDS-STATE | CGameSprite::EquipMostDamagingMelee + DAT_008cf6d8 deref |
| 0x534C10 | FUN_00534c10 | NEEDS-STATE | direct pGame deref in AIUpdate tail |
| 0x43A910 | CBaldurMessage::SendBiographyToServer | NEEDS-STATE | CNetwork::SendSpecificMessage + DAT_008cf6d8 |
| 0x572960 | CProjectileHoldAnimal::ApplyToTargets | EMU | GetShare preseed; IcewindMisc::IsAnimal pure |
| 0x573290 | CProjectileHaltUndead::ApplyToTargets | EMU | GetShare preseed; IsUndead pure |
| 0x57AEB0 | IcewindCProjectileScorcher::IcewindCProjectileScorcher | EMU | ctor family; exe-static palette cache runs real both sides |
| 0x56A730 | CGameEffect_opcode_430_2 | EMU | GetShare preseed; DecodeProjectile/GetSpellResrefEffects stubbable |
| 0x43B1A0 | CBaldurMessage::SendDeleteAreaVote | NEEDS-STATE | CNetwork::SendSpecificMessage + DAT_008cf6d8 |
| 0x57EB30 | FUN_0057eb30 | NEEDS-STATE | direct DAT_008cf6dc deref in the Sunray AIUpdate tail |
| 0x631E10 | CUIControlButtonInventoryColor::CUIControlButtonInventoryColor | EMU | ctor family: base button ctor + CVidCell/CVidPalette/CResRef ctors run real; SetToolTipStrRef stubbable; no globals |
| 0x5701E0 | CProjectileArea_CreateSecondary | EMU | GetShare preseed; DecodeProjectile/AddEffect stubbable; static string benign |
| 0x572C60 | CProjectileHoldMonster::ApplyToTargets | EMU | GetShare preseed; IsUndead pure |
| 0x433580 | CBaldurMessage::NonBlockingWaitForSignal | NEEDS-STATE | CNetwork GetPlayerID/Peek/Fetch/FindPlayerLocationByName |
| 0x43A210 | CBaldurMessage::SendAreaMapNoteToServer | NEEDS-STATE | CNetwork::SendSpecificMessage + DAT_008cf6d8 |
| 0x4C21E0 | CPersistantEffect84C4C4::ApplyEffect | EMU | GetShare preseed; DAT_008485bc is a static constant object (vtable-range) |
| 0x55D950 | FUN_0055d950 | EMU | CInfinity FX* callees stubbable by map; no globals |
| 0x55DEB0 | CGameEffect_opcode_247_2 | EMU | GetShare preseed; CreateEffect* helpers; no globals |
| 0x50A090 | CMessageSetTrigger::UnmarshalMessage | EMU | Unmarshal: Find stubbable + CAIObjectType Set; benign pool |
| 0x4B4D00 | CGameEffect_opcode_71_2 (SexChange) | EMU | target as arg; SetSequence/EquipAll/UnequipAll stubbable by map |
| 0x4B92E0 | CGameEffect_opcode_124_2 (Teleport) | NEEDS-STATE | DAT_008cf6d8 deref + GetDeny/ReleaseDeny chain |
| 0x578AB0 | CProjectileSingleTarget_AIUpdate | NEEDS-STATE | direct pGame deref |
| 0x509100 | CMessage51::MarshalMessage | EMU | Marshal: GetShare + CopyToString; benign pools |
| 0x4B1960 | CGameEffect_opcode_42_2 | NEEDS-STATE | pGame deref + CDerivedStats callee (bart's lane) |
| 0x56F1F0 | CProjectileArea::~CProjectileArea | EMU | dtor; exe-static refcount pair (DAT_008e3e34/8) runs real both sides |
| 0x4AED10 | CGameEffect_opcode_20_2 (Invisible) | NEEDS-STATE | portraits + pGame deref + DAT_0085e8d8 |
| 0x566960 | CGameEffect_opcode_291_2 (RodOfSmiting) | EMU | AddMessage stubbable; IsGolem pure; no globals |
| 0x566580 | CGameEffect_opcode_284_2 (MaceOfDisruption) | EMU | GetShare preseed; CreateEffectVisualSpellHit stubbable |
| 0x4B9010 | CGameEffect_opcode_123_2 | NEEDS-STATE | CItem::Unequip + CInfGame::AddDisposableItem + pGame deref |
| 0x4FAE00 | CMessageContainerAddItem::MarshalMessage | EMU | Marshal: CItem::GetUsageCount stubbable + GetShare pair |
| 0x433950 | CBaldurMessage::WaitForSignal | NEEDS-STATE | CNetwork GetPlayerID/Peek/Fetch/FindPlayerLocationByName |
| 0x563F70 | CGameEffect_opcode_256_2 (UmberHulkGaze) | EMU | no globals; CreateEffect* + TargetEnemy stubbable by map |
| 0x55F260 | CGameEffect_opcode_241_2 (VampiricTouch) | EMU | GetDeny of preseeded object; no globals |
| 0x4B2070 | CGameEffect_opcode_43_2 (StoneToFlesh) | NEEDS-STATE | DAT_008cf6d8 deref + portraits |
| 0x4A9B50 | CGameEffect_opcode_12_4 | EMU | CAITravior-free: CAITrigger ctors + GetShare preseed + sprite-internal helper stubbable |
| 0x4FB500 | CMessageContainerItems::MarshalMessage | EMU | Marshal: GetUsageCount stubbable + GetShare |
| 0x4FF170 | CMessageEnterStoreMode::UnmarshalMessage | EMU | Unmarshal: Find + CAIObjectType Set; no globals |
| 0x50B680 | CMessageSpriteEquipment::MarshalMessage | EMU | Marshal: GetUsageCount stubbable + GetShare |
| 0x432610 | CBaldurMessage::SendCharacterPartyOrderStatus | NEEDS-STATE | GetShare ×2 + SendFullSettingsToClients + DAT_008cf6dc deref |
| 0x52E4D0 | CProjectileExplodingWeapon::AIUpdate | NEEDS-STATE | direct pGame deref |
| 0x4FECF0 | CMessageEnterStoreMode::MarshalMessage | EMU | Marshal: GetShare ×2 + CAIObjectType::GetName ×4 |
| 0x530C90 | CProjectile84E030::Fire | EMU | GetShare ×2 of preseeded sprites; no globals |
| 0x56D0A0 | FUN_0056d0a0 | NEEDS-STATE | direct pGame deref in AIUpdate |
| 0x55E130 | CGameEffect_opcode_235_2 (CastingGlow) | NEEDS-STATE | direct pGame deref |
| 0x56AF80 | CGameEffect_opcode_443_2 | EMU | CDamageReduction methods ours; DAT_008d13f4/f8 STL nil-sentinels benign |
| 0x43AE40 | CBaldurMessage::StartDeleteAreaPoll | NEEDS-STATE | CNetwork::GetPlayerID + SendSpecificMessage |
| 0x56ADC0 | CGameEffect_opcode_436_2 (DamageReduction) | EMU | CDamageReduction methods ours; benign sentinels |
| 0x564F80 | CGameEffect_opcode_449_2 (CallLightning) | EMU | GetShare preseed; projectile-area ctor/TargetEnemy stubbable |
| 0x5651A0 | CGameEffect_opcode_265_2 (CloakOfFear) | EMU | GetShare preseed; same shape as 0x564F80 |
| 0x563D30 | CGameEffect_opcode_255_2 (SalamanderAura) | EMU | no globals; AddEffect + CreateEffectImmunitySpell stubbable |
| 0x430DC0 | CBaldurMessage::SendObjectDelete | NEEDS-STATE | GetShare + SendSpecificMessage + DAT_008cf6dc deref |
| 0x430980 | CBaldurMessage::ObjectControlRequest | NEEDS-STATE | GetShare + CGameRemoteObjectArray::ChangeControl + network |
| 0x515CC0 | CMessageStoreMarkup::Run | NEEDS-STATE | DAT_008cf6d8/dc derefs + CScreenStore::Update* panels |
| 0x431140 | CBaldurMessage::SendObjectControlStatus | NEEDS-STATE | GetShare/GetDeny/Delete + DAT_008cf6dc deref |
| 0x501420 | CMessageInsertAction::UnmarshalMessage | EMU | Unmarshal: Find ×2 + CAIAction SetString; no globals |
| 0x4C36C0 | CGameEffect_opcode_437_2 (Disguise) | EMU | UnequipAll/EquipAll stubbable; CSearchBitmap Add/Remove ours; no globals |
| 0x42A3F0 | CBaldurMessage::sub_42A3F0 (resource demand reply) | NEEDS-STATE | CDimm::GetResObject / CRes::Request + DAT_008cf6dc deref |
| 0x56CF00 | FUN_0056cf00 | EMU | dtor family; RemoveFromArea stubbable; no globals |
| 0x658760 | CUIControlButtonOptionsSummonPopup_Construct | NEEDS-STATE | CTlkTable::Fetch callee = live TLK (0x5667C0 precedent) |
| 0x5ED6F0 | CUIControlButtonCharacterSpecializationSelection::OnLButtonClick | NEEDS-STATE | direct pGame deref (DAT_008cf6dc) |
| 0x62DBF0 | CUIControlButtonInventorySlot::OnRButtonClick | NEEDS-STATE | direct pGame + BaldurChitin derefs |
| 0x5F6FD0 | CUIControlButtonCharacterFeatsPlusMinus::AdjustValue | NEEDS-STATE | direct pGame deref |
| 0x633960 | CUIControlButtonInventoryRequesterPlusMinus::AdjustValue | NEEDS-STATE | direct pGame deref |
| 0x681500 | CUIControlButtonStoreStoreItem::OnLButtonDoubleClick | NEEDS-STATE | direct pGame deref |
| 0x681EE0 | CUIControlButtonStoreGroupItem::OnLButtonClick | NEEDS-STATE | direct pGame deref |
| 0x685090 | CUIControlButtonStoreGroupItem::OnLButtonDoubleClick | NEEDS-STATE | direct pGame deref |
| 0x5E1B20 | FUN_005e1b20 | NEEDS-STATE | direct BaldurChitin + pGame derefs |
| 0x5ECE70 | FUN_005ece70 | NEEDS-STATE | direct pGame deref |
| 0x785C10 | CDimm::Dump | NEEDS-STATE | direct BaldurChitin deref (live singleton) |
| 0x7C3140 | CImm::sub_7C3140 | NEEDS-STATE | BaldurChitin deref + BSS statics 0xa09fc0/4 + CChitin::GetWnd HWND (OS handle) |
| 0x754980 | CGameSprite_B3AUTO_00754980 | NEEDS-STATE | BaldurChitin deref + CScreenWorld::StartDialog chain (live screen) |
| 0x40A280 | CAIIdList::CAIIdList | NEEDS-STATE | GetResObject + CRes::Request callees = live resource manager (0x52F260 precedent) |
| 0x556230 | CWeather::SetCurrentWeather | NEEDS-STATE | direct pGame deref + WeatherBroadcast into the live game |
| 0x551FF0 | CVisibilityMap::BltFogOWar | NEEDS-STATE | direct pGame deref + Blt ×6 / CheckResults ×9 render stack |
| 0x59AEF0 | CGameRemoteObjectArray::Add | NEEDS-STATE | direct BaldurChitin deref |
| 0x5EFCC0 | FUN_005efcc0 | NEEDS-STATE | CBaldurEngine::FetchString ×12 = live TLK |
| 0x4A4D80 | FUN_004a4d80 | NEEDS-STATE | direct deref of DAT_0085e8d8 (0x4AED10 precedent) + DisplayText |
| 0x587DF0 | CButtonArray_GetFeatQuickButtons | NEEDS-STATE | direct pGame deref + runtime-parsed 2DA statics (0x8f8e70/74, 0x8f9338/3c) |
| 0x587F80 | FUN_00587f80 | NEEDS-STATE | direct pGame deref |
| 0x5DAF30 | FUN_005daf30 | NEEDS-STATE | direct pGame deref + CUIManager::GetPanel live UI + FetchString ×6 |
| 0x5EFB60 | FUN_005efb60 | NEEDS-STATE | CBaldurEngine::FetchString = live TLK (DAT_008ab1f8 pool itself benign) |
| 0x5CE350 | CInfinity::FXRenderClippingPolys | NEEDS-STATE | BaldurChitin deref + GetLockedSurface (live render surface) |
| 0x5596A0 | CWorldMap::GetAreaIndex | NEEDS-STATE | direct deref `*(pGame + 0x1c54)` (DAT_008cf6dc) |
| 0x77BD00 | CUIControlEditLua::CUIControlEditLua | NEEDS-STATE | direct vtable call through `*pGame` (DAT_008cf6dc + 0xa0) |
| 0x4E20F0 | CUIControlTextDisplay::DisplayString | EMU | no globals; CUIPanel/scrollbar callees stubbable by map |
| 0x62D890 | CUIControlButtonInventorySlot::OnLButtonUp | EMU | no globals; BeginSwap/Swap callees stubbable by map |
| 0x644390 | CUIControlButtonAreaMapMap_RenderUndiscoveredFog | EMU | branchy 1680 B; FX*/ApplyBrightnessContrast stubbable, VisibilityMap getters pure |
| 0x589FF0 | FUN_00589ff0 | EMU | F0059xx ILT thunks hookable by address; no globals |
| 0x48B600 | CGameDoor::FillOpenPoly | EMU | CVidPoly ctor + FXPrep/Lock/Render/Unlock callees stubbable |
| 0x48B3C0 | CGameDoor::FillClosedPoly | EMU | twin of 0x48B600, same fixture |
| 0x4D02C0 | CGameTrigger::FillPoly | EMU | third of the FillPoly trio, same fixture |
| 0x7ADBC0 | CVidCell::GetFrameCenterPoint | EMU | vidcell sentinel input; CResCell callees stubbable; DAT_008c5cf8 static string benign |
| 0x70A810 | CGameSprite_Shatter | EMU | benign pool globals; UtilAssert ×5 + one self-call, all stubbable |
| 0x75E150 | CGameSprite_B3AUTO_0075e150 | EMU | no globals; CItem callees stubbable (GetUsageCount precedent), F726810 ×2 by address |
| 0x4637B0 | CGameSprite_ClearAllActions | EMU | benign nil-pool static; CAIObjectType ctors stubbed both sides (0x530790 pattern), GetShare preseed |
| 0x46DDC0 | CGameArea_0046ddc0 | EMU | no globals; OfType pure, IsVisibleToCaller stubbable |
| 0x47A1C0 | FUN_0047a1c0 | EMU | no globals; GetShare ×3 + CAIObjectType ctor stub (0x530790 pattern) |
| 0x51CE50 | FUN_0051ce50 | EMU | no globals; GenerateExplosion + ApplyFadeAmount stubbable |
| 0x579EF0 | FUN_00579ef0 | EMU | branchy 1587 B; GetShare preseed + GetSourcePosition/Fire stubbable |
| 0x57E030 | FUN_0057e030 | EMU | projectile ctor family (0x530790 pattern) + SequenceSet/SetPalette callees |
| 0x5CB260 | CInfTileSet::RenderToPrimary | EMU | no globals; CVidTile callees + BltFogOWar stubbed (84w default-arm shape) |
| 0x52B030 | FUN_0052b030 | EMU | no globals; F0084d9/F0084d7 + RemoveFromArea stubbable |
| 0x530B60 | FUN_00530b60 | EMU | twin shape of 0x52B030, same fixture |
| 0x54CFE0 | sub_54CFE0 | EMU | benign globals; CResRef ops + CItem::SetResRef + CRuleTables callee stubbable |
| 0x56F820 | CProjectile_Fire | EMU | branchy 716 B; Add/ReleaseShare/DetermineHeight/AddToArea/Fire stubbable, no globals |
| 0x51C3D0 | FUN_0051c3d0 | EMU | no globals; AddToArea + CGameObjectArray::Add + ApplyFadeAmount stubbable |
| 0x768840 | CSpawnFile::ParseData | EMU | DAT_008b9518 = CString_FindOneOf static string constant; F007fbb/F007fcb stubbable by address |
| 0x768D50 | CSpawnList::ParseData | EMU | same static-string shape as 0x768840 |
| 0x781800 | CAlias::ParseRawData | EMU | CString_IndexOf / operator_plus_equ static constants; only a self-call left, ifs=6 |
| 0x4E9250 | CItem_PrepareSomeString | EMU | CString_Construct(&DAT_008a6de0) + strcmp vs static strings; self-call stubbable by map |
| 0x57BE80 | IcewindCProjectileScorcher::GatherTargets | EMU | branchy ifs=31; DAT_008c7748 address-taken static constant object, DAT_008e52d4 exe-static offset |
| 0x57A670 | FUN_0057a670 | EMU | DAT_008c7748 address-taken as in 0x57BE80; DeliverEffects/CheckLOS/AddMessage stubbable |
| 0x571E80 | FUN_00571e80 | EMU | DAT_008aca7c address-taken static StringContainer (callee stubbable); ctor family per 0x530790 |
| 0x577E40 | FUN_00577e40 | EMU | exe-static constants value-copied (DAT_008a8154-60 static palette); straight-line ctor chain, ifs=0 |

## TRIVIAL roll-up

One row, kept out of the batches: 0x55D220 CGameAnimationType::
GetCurrentSequenceAndFrame — 5 B, `return 0` constant (45 B twins
0x6C5AD0/0x6D3DB0 in B11 cover the real pattern). Bulk-casing candidate.

## Case batches (B1–B12)

All 96 EMU rows, grouped by class/shared fixture, branchy first, plain
getters last. No address below matches an existing tools/emu/cases/c*.py.

- **B1 — projectile Fire/ApplyToTargets (branchy combat core, 9):**
  0x579EF0, 0x56F820, 0x57BE80, 0x530C90, 0x571B30, 0x57F050, 0x572960,
  0x573290, 0x572C60 — GetShare preseed; Fire/AddToArea/DeliverEffects
  stubbed by map.
- **B2 — projectile ctors + lifecycle (10):**
  0x57E710, 0x57E030, 0x577E40, 0x571E80, 0x57A670, 0x57AEB0, 0x5701E0,
  0x52BD20, 0x56F1F0, 0x52A640 — ctor family per the 0x530790 pattern,
  CGameObject base stubbed both sides.
- **B3 — projectile small ctors (10):**
  0x532260, 0x5319A0, 0x532000, 0x52FC20, 0x532720, 0x5324A0, 0x533CB0,
  0x534600, 0x52CA10, 0x57E370 — same fixture as B2, tiny bodies.
- **B4 — projectile/area FUN helpers (8):**
  0x52B030, 0x530B60, 0x534B30, 0x5362A0, 0x5356C0, 0x534DD0, 0x51CE50,
  0x51C3D0 — dtor/Render/helper shapes; RemoveFromArea + fade callees
  stubbed.
- **B5 — sprite/area AI + item string helpers (6):**
  0x70A810, 0x75E150, 0x4637B0, 0x46DDC0, 0x47A1C0, 0x40A790 — GetShare
  preseed + CAIObjectType ctors stubbed both sides (0x530790 pattern).
- **B6 — CMessage marshal/unmarshal pairs (10):**
  0x4F80B0, 0x4F7AE0, 0x509C40, 0x509730, 0x50A090, 0x509100, 0x4FAE00,
  0x4FB500, 0x4FF170, 0x4FECF0 — buffer-in/blob-out fixture, one pair per
  message type.
- **B7 — messages + door/item/store marshal (6):**
  0x50B680, 0x501420, 0x503AA0, 0x48ADC0, 0x54CFE0, 0x4E9250 — same
  fixture as B6 plus CResRef/CItem callees.
- **B8 — CGameEffect opcode Apply family A (10):**
  0x4AE7C0, 0x4A5C50, 0x4C21E0, 0x4B4D00, 0x4A9B50, 0x4C36C0, 0x56AF80,
  0x56ADC0, 0x564F80, 0x5651A0 — effect-blob in, sprite/area callees
  stubbed.
- **B9 — CGameEffect opcode Apply family B (9):**
  0x55D950, 0x55DEB0, 0x55F260, 0x563F70, 0x566960, 0x566580, 0x563D30,
  0x56A730, 0x56CF00 — same fixture as B8.
- **B10 — render/vidcell FillPoly + fog (6):**
  0x48B600, 0x48B3C0, 0x4D02C0, 0x5CB260, 0x7ADBC0, 0x644390 —
  FXPrep/Lock/Render/Unlock stubbed; VisibilityMap getters pure.
- **B11 — animation + area getters (plain, 6):**
  0x6C5AD0, 0x6D3DB0, 0x470F10, 0x548B80, 0x54D360, 0x62D890 — plain
  field/return shapes, no stubs or trivial stubs.
- **B12 — UI display + thunks + parse-data (plain, 6):**
  0x4E20F0, 0x589FF0, 0x768840, 0x768D50, 0x781800, 0x631E10 —
  static-string constants benign; F00xxx/F007xxx callees hooked by
  address.
