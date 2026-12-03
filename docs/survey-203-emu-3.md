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
| EMU | 71 |
| TRIVIAL | 1 |
| NEEDS-STATE | 51 |
| SKIP | 2 |
| pending (part 2, final commit) | 52 |
| **total** | **177** |

Case batches land at the end (final commit). No overlap with existing cases:
no TSV address matches an existing `tools/emu/cases/c*.py`.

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

Remaining 52 rows land in the final commit (UI controls, ParseData/ParseRawData
pairs, FillPoly family, DirectInput, misc FUN_ rows), together with the TRIVIAL
roll-up and the case batches.
