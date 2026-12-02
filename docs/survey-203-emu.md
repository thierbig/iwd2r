# Survey: differential-emulation candidates from emu-candidates.tsv (issue #203, GLM lane)

The emu-candidates driver list (`~/.local/share/iwd2r/driver-scripts/emu-candidates.tsv`)
holds 265 `kind: read-only` rows outside bartschneider's oracle classes (CRuleTables,
CDerivedStats, CGameSprite, CInfGame, CAIObjectType, CItem, CStore, CTimerWorld) with
<= 2 callees and <= 600 bytes.  This survey gives each row ONE verdict, decided from its
`docs/evidence/<ADDR>.md` decompile (Ghidra export or `tools/parity/annotate.py` objdump
where the evidence had no `## Decompiled` section):

- **EMU** — a case can drive it under the existing tools/emu contract: args / `this`
  fields in, return value / written fields out; callees hooked by map name or pure.
  Contract facts that drove the decisions: `CASE["returns"]` is void|u8|u16|u32|ptr
  (no sret — CResRef/CString-by-value *returns* are out, by-value call sites that
  re-push stack dwords are in); stub arguments compare but heap/stack pointers
  normalize across images, own-image `.data`/`.rdata` pointers do not;
  `vptr_norm` zeroes own-image pointer stores into `this`, so ctors are drivable;
  `field_mapped: True` reconciles layout divergence.
- **TRIVIAL** — an EMU row whose body is a constant return or a single field
  load/store (<= ~12 bytes).  Listed together at the end; they will be cased in bulk.
- **NEEDS-STATE** — needs globals, resources, rendering or OS state the emulator
  does not provide.
- **SKIP** — dead code, compiler/STL helper, or already covered by a test or case
  (named per row).

The 71 EMU rows group into **9 batches** of 6-10 by class or shared fixture, ordered
branchy-logic first, plain getters last.

## Summary

| verdict    | rows | notes                                          |
|------------|-----:|------------------------------------------------|
| EMU        |   71 | 9 batches below                                |
| TRIVIAL    |   30 | bulk-cased; list at the end                    |
| NEEDS-STATE|   34 | engine globals / DDraw surfaces / resources    |
| SKIP       |  130 | other-lane classes, test-covered, compiler trivia, dead |

## Batch 1 — switch / threshold math (9)

- `0x536FC0` CProjectile::IsTargetImmune — byte spell level >= 9 FALSE arm, ten-dword
  table walk at sprite+0xAFC, OnList hook 0x4E7120 on a preseeded sprite; full objdump
  is in the exemption.  SETS across every arm.
- `0x45B300` sub_45B300 — pure square-and-add arithmetic; EAX out only.
- `0x45B2D0` sub_45B2D0 — two grid divides; EAX out only.
- `0x4E5000` CUIControlScrollBar::OverThumb — rect math on deterministic zero-init
  locals (GetFrameSize stub leaves them equal both sides) + user32!PtInRect import
  hook; writes this+0x148.
- `0x5DBC80` CScreenCharacter::GetRangerHatedRaceStrref — pure race->strref switch
  with a UtilAssert default; SETS every valid race plus the assert edge.
- `0x630EB0` CScreenInventory::MapInventoryIdToButtonId — pure id switch + UtilAssert
  default; SETS all valid ids + invalid.
- `0x630BD0` CScreenInventory::MapButtonIdToInventoryId — twin switch, same fixture.
- `0x5558B0` CWeather::AdvanceWeatherLevel — threshold bands over (this+0x10 -
  this+8) + const\*6 + arg; DAT_008e1c50 is a *value* constant equal on both sides;
  writes this+6/+0x159.
- `0x7AD280` CVidCell::AddRangeAffect — range > 6 UtilAssert gate, operator new(4)
  via ??_U map name, pointer slots this+0x38/+0x5C; SETS per affect id + edges 6/7.

## Batch 2 — GAM shuffles, AI counters, geometry (8)

- `0x5A79E0` FUN_005a79e0 — GAM byte shuffle, fields in/out of `this`.
- `0x5A7BF0` FUN_005a7bf0 — twin shuffle, same fixture.
- `0x504C80` CMessageSaveGame::UnmarshalMessage — buffer->this+0xc copy, returns 1;
  edge set: short buffer.
- `0x4600F0` CGameAIBase::SmallWait — dec this+0x52c with a sign branch.
- `0x4600B0` CGameAIBase::Wait — same counter family, simpler arm.
- `0x68BFD0` CUIPanel_OffsetPosFromOriginal — position arithmetic on `this` fields.
- `0x6C2D70` CGameAnimationTypeMonsterAnkheg::GetCurrentSequenceAndFrame —
  sequence/frame select off `this` state.
- `0x6BB190` CGameAnimationTypeMonsterQuadrant::CalculateFxRectMax — rect clamp math
  off `this`.

## Batch 3 — CGameAIBase AI message builders (6)

Shared fixture: fake vtable for param_1, heap message pointer argument to
CMessageHandler::AddMessage normalizes (c448d50 precedent), return 0xfffe/0xffff.

- `0x467880` CGameAIBase::FadeToColor — operator new(0x10), fill from
  this+0x5C/0x52C/0x544/0x540, AddMessage(msg,0), 0xffff.
- `0x467900` CGameAIBase::FadeFromColor — twin of FadeToColor (flag byte differs).
- `0x4679E0` CGameAIBase::SpawnPtActivate — NULL->0xfffe, vtable slot +4 char==' '
  gate, new(0xE) from param_1+0x17 + this+0x5C(+6).
- `0x467A80` CGameAIBase::SpawnPtDeactivate — same shape, param_1+0x3D short gate,
  +10 spawn variant.
- `0x467B10` CGameAIBase::SpawnPtSpawn — new(0x14) variant of the same builder.
- `0x467BB0` CGameAIBase::StaticStart — third builder: char!='0' vtable gate,
  param_2 == \*(param_1+0xa2)&8 gate, new(0xE) with PTR_FUN_00848d1c vtable,
  param_1[0x17] + this+0x5c.

## Batch 4 — Explode family + animation/visual switches (7)

Shared fixture: projectile `this` + fake vtables + DecodeProjectile 0x51EAF0 /
CVidCell::SequenceSet hooks by map name.

- `0x52E160` CProjectileSparkleExplosion::Explode — 12-entry color->child jump table
  (1/9/10->0xC4, 2->0xC5, 3/11->0xC8, 4->0xC6, 5->0xC7, 6->0xC9, 7/8->0xCA, 12->0xCB,
  else return); vtable slot 0x6C Fire on a fake vtable.
- `0x52F1C0` CProjectileExplodingFlame::Explode — new(0x210), 7-byte color local
  (constant 0x43), CGameObject85BFE8 ctor 0x7105B0 hook with 7 args
  (\*0x85BD70=0 / \*0x85BD6D=1 are *values*, equal both sides).
- `0x52E940` CProjectileExplodingWeapon::Explode — twin with the color from
  this+0x4BA.
- `0x52C8C0` FUN_0052c8c0 — animation direction switch over this+0x1D8 in
  {1,2,8,0x10} with a +0x1DA==+0x1DC arm.
- `0x579860` CProjectileSingleTarget_UpdateVidCellDirection — twin switch;
  CVidCell::SequenceSet hook by map name.
- `0x56F3F0` Projectile_Render — pure thunk to CProjectileSingleTarget_Render; hook
  the map-named body.
- `0x4AD280` CPersistantEffectBurningDeath ctor — constant stores into `this`
  (vptr_norm).

## Batch 5 — projectile / spell ctors (10)

Shared fixture: vptr_norm + hookable base ctors; CResRef-by-value call sites re-push
2 stack dwords (0x529A90 precedent).

- `0x5297B0` CProjectileSparkleExplosion ctor — resref by value (ret 0x8), forwards
  0x52CCE0, vtable 0x84D938.
- `0x56FDC0` CProjectileAreaExplosion2 ctor — hooks 0x586A40; constant 0x7FFFFFFF.
- `0x56FE30` CProjectileAreaExplosion3 ctor — twin; constants 0xFA, 6, 0x1E.
- `0x575B90` CProjectileTremor ctor — CProjectileArea(0x100) via 0x56EDD0, vtable
  0x850558, "ARE_P27" at +0x4F2 via 0x7F9AC2/0x448D50/0x44BE10, radius 0x15E.
- `0x529A90` CProjectile84DA4C ctor — CResRef by value re-pushed, base 0x52AD60,
  vtable 0x84DA4C, ret 0x8.
- `0x52FE90` CProjectile84DE94 ctor — CResRef temp "SPLightB" via hookable CResRef
  ctor 0x78A9D0, base 0x52AD60, vtable 0x84DE94, -1 @+0x2A0, no stack args.
- `0x5756C0` CProjectilePortalAnimFlip ctor — CProjectileArea(0x7D0) via 0x56EDD0,
  vtable 0x850420, CAIObjectType::Set(NOT_SPRITE) static 0x8C76C8 hooked by map name
  (the case measures the projectile ctor, not the Set body).
- `0x575B00` FUN_00575b00 — CProjectileArea_Construct + vtable 0x8504BC.
- `0x574970` FUN_00574970 — base 0x100 + vtable 0x850078 + WORD 0x113 @+0x2AE.
- `0x574A70` FUN_00574a70 — same shape, vtable 0x850114.

## Batch 6 — message / UI control ctors (8)

Shared fixture: vptr_norm + CString operator= / CVidCell / CItem ctor hooks by map
name.

- `0x5868C0` FUN_005868c0 — 3-field ctor.
- `0x4F67E0` CMessageVisualEffect ctor — field stores + vptr.
- `0x4F5400` CMessageContinueDialog ctor — 11 args, two CString operator= hooks,
  PTR_DAT_008c1758 stores into `this` zeroed by norm_vptr.
- `0x633D50` CUIControlButtonInventoryHistoryIcon ctor — base CUIControlButton ctor
  + CItem::CItem() map-name stub + vtable 0x85571C + zero stores @+0x662/+0x666.
- `0x587960` CInfButtonSettings ctor — two CVidCell ctor hooks + ~10 scalar stores.
- `0x5505A0` CVariable ctor — strncpy x2 + straight copies; `field_mapped: True`
  candidate; strncpy stubbed via import/map name (flag: CRT-intrinsic specialization
  risk).
- `0x7C18D0` CVidPoly::SetPoly — two constant stores.
- `0x7C0DB0` CVidPoly ctor — 6 stores incl the DrawHLine16 fn ptr (vptr_norm).

## Batch 7 — Icewind CGameEffect ctor family (8)

One shared fixture: CGameEffect 5-args+1 base hook + vtable store (vptr_norm);
sibling-pinned shape, all exe-port ctors whose exemptions read "unchanged; only
moved in git's diff" (~1KB bodies).

- `0x49FB50` IcewindCGameEffectVitriolicSphere ctor
- `0x49FC50` IcewindCGameEffectSuppressHPDisplay ctor
- `0x4A02E0` IcewindCGameEffectMagicalRest ctor
- `0x4A0880` IcewindCGameEffectProtectionFromEvil ctor
- `0x4A0970` IcewindCGameEffectApplyEffectsList ctor
- `0x4A0A60` IcewindCGameEffectArmorOfFaith ctor
- `0x4A0B50` IcewindCGameEffectNausea ctor
- `0x57E1B0` CProjectile85112C ctor — 18-byte: base + vtable, same sibling-pinned
  shape (evidence carries the objdump, no `## Decompiled` section).

## Batch 8 — dtor family (9)

Shared fixture: vptr_norm object + virtual-dtor dispatch + operator delete[] stub
('free', NOT inline_ok, heap pointer normalizes).

- `0x4051F0` CMessage::~CMessage — base dtor.
- `0x4632B0` CMessageInsertResponse dtor — CString member release.
- `0x4F5B40` CMessageLoadDialog dtor — same shape.
- `0x4844F0` CMessagePickedDialogResponse dtor — same shape.
- `0x464180` CMessageAddItem dtor — same shape.
- `0x514FF0` CMessageProjectileImmumityUpdate dtor — same shape.
- `0x5768A0` CProjectileArea84F3AC dtor — folded deleting thunk -> 0x575B20 jmp +
  delete; hook the map-named body.
- `0x57D4C0` CProjectileReboundingBolt dtor — scalar 0x57D5D0 walks a std::map
  _Myhead at +0x2C2, CString at +0x17E, base 0x5783E0.
- `0x579DE0` CProjectile850DDC dtor — same family.

## Batch 9 — list walks & resource demands (6)

Shared fixture: preseeded list nodes / heap buffer with known magic; fake vtables
for virtual-slot calls.

- `0x5701B0` FUN_005701b0 — list walk + virtual slot +0x98 (fake vtables +
  ('map', name) stubs).
- `0x575B30` FUN_00575b30 — list unlink + operator delete + count dec at +8; calls
  0x5701B0 (shared fixture).
- `0x4C0830` CGameEffectList_RemoveMatchingEffect — CPtrList walk +
  CGameEffect_CompareTo hook hit/miss + RemoveAt + virtual dtor slot delete.
- `0x51E8B0` CPersistantEffectListRegenerated::AIUpdate — removes nodes with [2]!=0,
  virtual slot +4 call with (param_1, param_2), param_1+0x5BC & 0x800 gate, count
  inc at this+0x1C; preseeded list + fake vtables.
- `0x4028A0` CResEffect::Demand — stub CRes::Demand -> preseeded buffer with/without
  the 0x20464645/0x302E3256 VEF2 magic; stub GetDemands returning 1/2/3; sets
  this+0x50.
- `0x77F190` CResBitmap_DecrementDemands — CDimm::Release hook + this+0x40 < 1 gate
  zeroing +0x58/+0x60/+0x64; SETS this+0x40 = 0/1/2.

## NEEDS-STATE (34)

- **Engine-global pointer derefs (5):** `0x69CB40` CScreenWorldMap sub (global
  DAT_008cf6dc + 0x190e), `0x5ED5A0` CUIControlButtonCharacterSpecializationSelection::GetSpecialization
  (global +0x1c60), `0x632A70` CUIControlButtonInventoryColorChoice::GetColorRange
  (DAT_008cf6dc -> pInventory + 0x1C68), `0x51EAB0` CProjectile_AddEffect2
  (DAT_008cf6d8 bytes +0x1032/+0x1033), `0x42E0C0` CBaldurMessage::OnUpdateDemandCharacterSlot
  (character slots / object array / party sprite).  A fixture may not fake these
  (R10b shape) and fix 2 forbids our-side build-specific constants.
- **Own-image literal escapes a stub arg / sret buffer (2):** `0x5D7B80` CScreenCharacter::GetCurrentPortrait
  (CString_Construct puts a raw literal pointer into the sret buffer; the harness
  normalizes only writes into `this`; no sret in the returns contract anyway),
  `0x55ECF0` CGameEffectNon_CumulativeAid::OnRemove (the "EFF_E03" resref literal's
  own-image address is an argument of the hooked CResRef ctor stub).
- **Object-array targets (4):** `0x5749A0` / `0x574AA0` CProjectileArea850078/850114::ApplyToTargets,
  `0x529950` / `0x57D230` CProjectile84D8B8/850F9C::Fire — all walk the game object
  array.
- **Own .data statics / static tables (3):** `0x54D460` CSwitchCDStatus::Init
  (statics + screen size), `0x7ACC40` CVidImage dtor (DAT_009068f8 refcount +
  DAT_009060f0 statics), `0x7ACA60` CVidImage ctor (builds a static blend table).
- **Rendering / DDraw surfaces (18):** `0x7999B0` CVidMode::EraseScreen,
  `0x79D100` / `0x79D180` / `0x79D220` / `0x79D450` CVidInf::FXRender,
  `0x79DF60` / `0x79E060` CVidInf::BKRender, `0x79E0D0` BKRenderEllipse,
  `0x79E1D0` BKRenderLine, `0x79E2D0` BKRenderConvexPoly, `0x795C50` CVidMode::DestroySurface,
  `0x79BE90` CVidInf::DestroySurfaces, `0x7B6B20` SoftLockSurfaces,
  `0x7B6CC0` SoftMirrorRow, `0x7B6F20` SoftKeyRow, `0x7B6DC0` SoftMirrorKeyRow,
  `0x7B7070` SoftColorFill, `0x7977D0` CVidMode::DrawPoints — locked surface
  memory and blitter state the emulator does not provide.
- **Resources (1):** `0x7B0980` CVidCell::GetFrame.
- **Projector / Bink (1):** `0x43EED0` CBaldurProjector::EngineDeactivated.

## SKIP (130)

- **Other-lane classes (14)** — bartschneider owns these through Windows oracle
  cases; this survey never touches them: `0x725E70` CGameSpriteSpellList::Find,
  `0x723830` / `0x756770` CGameSprite subs, `0x723B20` CGameSpriteLastUpdate::Initialize,
  `0x45B370` CAIObjectType::SetAndReturn, `0x5456C0` CInfGame_GetIntModMaxAllowedSpellLevel,
  `0x5BE840` CInfGame_FindEmptyItemPersonalInventory, `0x452F50` CInfGameAreaLevel
  ctor, `0x547040` GetSaveAdjustmentForSourceSprite, `0x4E7000` ComputeSpriteUpdateChecksum,
  `0x4E7050` / `0x4E7070` / `0x4E7720` Value8 array/list helpers, `0x727B40` CGameSprite_IsSecondaryWeaponSlotAvailable.
- **std::set / RedBlackTree (7):** `0x447C20` / `0x447E30` / `0x447E50` / `0x447F10`
  / `0x448130` / `0x4481A0` / `0x448250` — R10a (needs the original's std::set
  trees incl the shared nil node 0x8D13F4); the [derived] Catch2 tests already
  cover the observable behavior.
- **GameSpy (7):** `0x4D0520` GameSpyRc4KeySchedule, `0x4D05A0` GameSpyRc4Crypt,
  `0x4D0680` GameSpyDecode6Bits, `0x4D06D0` GameSpyEncode6Bits, `0x4D0930` /
  `0x4D0960` CGameSpy ctor/dtor, `0x4D2310` — tests/test_gamespy.cpp covers them.
- **Multiplayer announce/handlers (19)** — ADR 0002 is single-player-only; the
  branches are intentionally diverged or omitted, and the guards are pinned by the
  test_network / test_sp_host / test_message_object suites: `0x434EB0` ChapterAnnounceStatus,
  `0x435470` OnMapWorldCancelRequest, `0x4354E0` SendMapWorldAnnounceStatus,
  `0x4355F0` OnMapWorldAnnounceStatus, `0x436440` OnRestRequestToServer,
  `0x436610` OnRestAnnounce, `0x436B60` OnMovieAnnounce, `0x436EF0` OnReformPartyAnnounce,
  `0x437050` OnWeatherBroadcast, `0x4371B0` OnTimeSynchBroadcast, `0x437390` OnTimeChangeToServer,
  `0x437D20` OnLeaveAreaLuaCancel, `0x438F40` OnLeaveAreaNameCancel, `0x430910`
  OnObjectControlSuggest, `0x430BE0` OnObjectControlRequest, `0x430D40` OnObjectControl,
  `0x43B4C0` GetDeleteAreaString, `0x43B780` CancelDeleteAreaPoll, `0x43B980` DeleteAreaBallotResult.
- **Message round-trip / ADR 0002 omitted branches (9):** `0x4F6170` CMessage51
  ctor, `0x4F5BF0` CMessage112 ctor, `0x514F00` CMessage120::Run, `0x4FE500` CMessageEnterDialogMode::UnmarshalMessage,
  `0x5061D0` CMessageSetDialogWait::UnmarshalMessage, `0x511950` CMessage83/84::Run,
  `0x4F68A0` / `0x4F6920` CMessage83/84 ctors, `0x4F6E50` CMessageStoreMarkup ctor —
  the message round-trip tests already pin the marshal/unmarshal pairs.
- **Intentional divergence / engine loop (3):** `0x466750` CGameAIBase_MultiPlayerSync
  (intentional divergence: ACTION_DONE tail), `0x425FB0` CBaldurChitin::SynchronousUpdate
  (replay hooks everywhere; no EQUAL possible), `0x7928E0` MainAIThread (pure jmp
  thunk into the engine main loop).
- **Save/load (1):** `0x433310` CBaldurMessage::RemoveSignalsFromQueue —
  test_save_load covers it.
- **Compiler/STL trivia (3):** `0x696930` CUIControlScrollBarWorldContainer ctor
  (emitted ctor boilerplate; real body is base 0x4E47C0), `0x7122E0` (assert-only),
  `0x40FAD0` CResHelper_Construct (inlined COMDAT).
- **Already ported (1):** `0x40F940` CResRef::operator== — the operator== in
  src/CResRef.cpp IS this function (0x40F940 marker added 2026-10-30; evidence
  Notes).
- **Effect rows already pinned by effect tests (27):** `0x4A6220` CGameEffect_opcode_425_4,
  `0x4B2900` DispelInvisible, `0x4A5E50` Calm, `0x4AEF50` opcode 21, `0x4AF0B0`
  opcode 61, `0x4B0200` opcode 30, `0x4B2D20` opcode 54, `0x4A69E0` opcode 6,
  `0x4AF210` opcode 22, `0x4A52F0` opcode 1, `0x5692D0` opcode 413, `0x566520`
  opcode 283, `0x5644D0` opcode 261 (all test_effects\*), `0x56B340` / `0x575CD0`
  / `0x575DD0` / `0x575CF0` / `0x575DF0` (R10a / world-timer), `0x4C2990` CPersistantEffect84C494::Copy,
  `0x4C08E0` CGameEffectList::RemoveAllOfType, `0x48C670` CGameEffect::CopyFromBase,
  `0x547620`, `0x586D60` / `0x586F20` Icewind586B70 subs, `0x4A3030` CGameEffect::ResolveEffect,
  `0x4BAFC0` CGameEffectNon_CumulativeLuck::ApplyEffect (one-instruction stat add;
  tests/test_effects.cpp pins the sign, non-cumulative luck (133)), `0x4B65B0`
  CGameEffect_opcode_98_4 (R10b world timer through g_pBaldurChitin; [checksave]
  test).
- **Projectile rows already pinned by projectile tests (12):** `0x579B30` CProjectile850D54::DeliverEffects,
  `0x579DC0`, `0x579E50`, `0x57A530` OnArrival, `0x57A970` sub_88, `0x536380`,
  `0x52B150`, `0x5868E0`, `0x55D260`, `0x55D2A0` IsMirroring, `0x70F740`, `0x55D800`
  — test_projectile / test_visual_projectiles.
- **Misc test-covered / dead (27):** `0x402760` CResDLG::Demand + `0x4026B0` CResStore::Demand
  (test_dialog / test_rest_store), `0x54CF80`, `0x4CECB0` CGameTrigger::IsOverActivate,
  `0x5525C0` CVisibilityMap::GetSubTileCode (test_vid), `0x595FB0` / `0x596040`
  CButtonArray scroll, `0x588FF0` CInfButtonArray::ResetState, `0x4E2790` CUIControlTextDisplay::OnScroll
  (test_action_bar), `0x66A8C0` CScreenSpell_Unknown14, `0x5EF760`, `0x409090` CAIAction
  ctor, `0x4E1F00` CUIControlTextDisplay::CopyDisplay, `0x5A7940` / `0x5A7740`
  UpgradeCreatureFileToV22/V21 (test_creature_upgrade), `0x7B5550` CWarp::TimerUpdate
  (test_warp), `0x43F900` (test_projector), `0x7C0E40` CVidPoly::IsPtInPoly (pure;
  unit test exists), `0x6934F0` CScreenWorld::SetPendingRest (test_sp_host),
  `0x7B6780` CVidBlitter ctor (test_ddraw), `0x45FED0` CGameAIBase::StartTimer
  (test_ai scripts), `0x481D30` CGameContainer::DropInventoryEXExclude (test_ai
  container), `0x40FA30` CAIResponseSet ctor (test_ai_script), `0x45B290`
  (test-pinned strcmp wrapper), `0x453490` CMessageSaveGame ctor (test_save_screens),
  `0x482040` CGameContainer::SpellHitEffect (exemption records the no-case
  decision: only caller is the case-290 container arm, pinned by tests/test_ai.cpp),
  `0x42AA10` CBaldurMessage::ResourceSuggestLoad (tests/test_network.cpp pins the
  provider/session guards and the RESOURCE/83 packet; the static-buffer oracle
  capture is recorded there as a follow-up).

## TRIVIAL (30) — to be cased in bulk

Verified bodies first three; the rest are single field load/store or constant
returns per their exemptions.

- `0x4B9670` CGameEffectKnock::ApplyEffect — store this+0x110 = 1.
- `0x566070` IcewindCGameEffectTurnUndead::OnRemove — AND-store this+0xa14 &= ~8.
- `0x452C50` CInfButtonArray::SetSelectedButton — store this+0x197e.
- `0x78E730` CBaldurEngine::OnRestButtonClick
- `0x4A51D0` CGameEffect::OnRemove
- `0x78E6E0` CBaldurEngine::StopMusic
- `0x56FEC0` FUN_0056fec0
- `0x422C50` CBaldurChitin_B3AUTO_00422c50
- `0x4F4F60` CBaldurMessage::GetDialogReplyReturned
- `0x5FA8E0` CScreenConnection_005fa8e0
- `0x691130` CScreenWorld_GetActivePanelID
- `0x799F80` CVidMode_GetNumSurfaces
- `0x799C90` CUIControlButtonInventoryHistoryImage::Render
- `0x4D25A0` CUIControlBase_SetInactiveRender
- `0x55DBC0` CGameAnimationTypeEffect::SetSequence
- `0x4016D0` CResItem::GetAbilityNo
- `0x401B60` CResSpell::GetCastingEffect
- `0x780370` CVidMosaic_GetTilePixelDimension
- `0x780770` CResTile_GetTileData
- `0x463280` CMessageInsertResponse::GetMsgSubType
- `0x464170` CMessageAddItem::GetMsgSubType
- `0x4844C0` CMessagePickedDialogResponse::GetMsgSubType
- `0x4AD380` CMessage89::GetMsgSubType
- `0x4AD390` CMessage96::GetMsgSubType
- `0x4F5510` CMessageEnterDialogMode::GetMsgSubType
- `0x4F5B10` CMessageLoadDialog::GetMsgSubType
- `0x515400` CMessageGroup::GetMsgSubType
- `0x5297D0` CProjectileSingleTarget::GetField_E6
- `0x5703E0` CProjectileArea::GetDuration
- `0x499B10` CGameEffect dtor (empty body)

