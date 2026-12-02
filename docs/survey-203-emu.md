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

<!-- T87A-PART2 -->
