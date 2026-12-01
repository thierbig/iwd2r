# Survey 173 — area fifteen: finish the incomplete bodies (every `TODO: Incomplete` in `src/`)

Survey for thierbig/iwd2r#173: 26 markers (25 distinct functions/sites) at `77788499`. Read-only
analysis; no source, evidence, MAP or recovery-status change was made for this survey.

## Headline

| disposition | rows | exe bytes |
|---|---:|---:|
| **PORT** | **19** | **11,901** |
| **NOTE** (deliberate stub — TODO rewritten to explain why) | 7 | ~8,683 |
| DROP | 0 | 0 |
| **total** | **26** | **~20,584** |

**This area is the opposite of the last two sweeps: almost everything is real missing code.** The
26 markers split as:

- **`CGameSprite::ProcessEffectList` 0x72DE60** — both tails are genuine PORTs: 0x72E3A8-0x72E70E
  (870 B: colour-range/colour-effect application and the animation/equipment-change block that posts
  `CMessageAnimationChange`/`CMessageColorReset`) and **0x72E759-0x72FB24 (5,067 B: the whole
  post-`HandleEffects` state-change tail**, ending in the sprite-update block that runs the
  `0x4E7000` checksum and queues the 0x516CD0 message). Both run per sprite per tick in single
  player.
- **`CGameSprite::EvaluateStatusTrigger` 0x731B30** — **all nine gaps are PORT** (3,552 B): the
  HAVESPELL, SETMARKEDSPELL, HAVEANYSPELLS, HAVEUSABLEWEAPONEQUIPPED, INWEAPONRANGE,
  ISFACINGOBJECT, the six-arm INTERNAL/SCHOOL/ISWEAPONRANGED/MODALSTATE block, ISSPELLTARGETVALID
  and OUTOFAMMO arms. No MP-only or dead arm; every dependency is already in the tree. The
  evidence file's "not in src/ yet" Notes are stale.
- **Projectile VEF block** — 0x5794F1-0x5796A8 (439 B) in `CProjectileSingleTarget::Fire` and its
  duplicate in `CProjectileBAM::Fire` at **0x52C3D4-0x52C58B** (the BAM TODO cites the SingleTarget
  range — a copied marker; the range must be corrected in the tree). Both PORT, dependencies
  (`CVisualEffect::Load`, `CMessageProjectileTrailingVFX`) already in tree.
- **`CProjectile850F9C::Render` 0x57CFB0** (640 B) — the per-school casting glow, PORT onto the
  already-ported CInfinity FX helpers.
- **Five engine PORTs**: `HandleEffects` 0x7345C2-0x734639 (119 B: the `field_72E2` visual-effect
  deny/release block), `sub_761650` (646 B: the polymorph/shapeshift item re-equip list),
  `sub_763200`'s Mercantile Background arm (57 B: race/subrace test), `GiveItem`'s bag arm (72 B:
  the `m_items[-1]` write lands on `m_shapeshifts`+0x4AD4 — an original OOB write, to be preserved
  with a NOTE), and the `UI_CONTROL_SLIDER` layout close-out (struct already correct; offsets only).
- **Seven NOTE rows across six sites**: `CChitin`'s `WndProc` (five message classes the platform
  never posts + four MP-only `WM_USER+3..+6`), `CDimm::CDSwitch` (deliberate: no CD medium, original
  cancel semantics preserved), the 16- and 24-bpp brightness blits (`CVidCell` 0x7B49D0/0x7D0C60,
  unreachable on the 32-bpp-only presenter), `CVidPalette::RealizeRange`'s two 16-bpp arms, and
  `CUnknown2::sub_7C25B0` (DirectSound/mixer object teardown the platform layer does not model).
  Draft replacement NOTE text for each is in the part sections, ready to apply verbatim.

## One real structural finding: the `+0xAFC` block is a `CDerivedStats` layout bug

The issue's "CGameSprite members at +0xAFC..+0xB24" are **not new `CGameSprite` members**: +0xAFC is
inside `m_derivedStats` (0x920), i.e. `CDerivedStats+0x1DC`, the start of
`CImmunitiesSpellLevel m_cImmunitiesSpellLevel` (10 × BOOL = 0x28 B, spanning to +0xB24 where
`m_cImmunitiesWeapon` begins). The checksum hashes `m_levels[1..9]` at +0xB00..+0xB20 and skips
`m_levels[0]` at +0x1DC.

The tree's `CDerivedStats.h` declares four bogus pseudo-members `field_1E0/1E4/1E8/1EC` that shadow
the real array and push every later member 0x18 high; three effect-code sites
(`IcewindCGameEffectAegis`, `GlobeOfInvulnerability`) write the shadow fields where the exe writes
`m_levels[1..3]`. **This layout fix (part A's "B0") is a prerequisite for the checksum tail and a
correctness fix in its own right**, with `offsetof`/`sizeof` asserts to pin it.

Two message constructors are missing and unblock the tail's update messages:
`CMessageProjectileImmumityUpdate` 0x514F60 (class exists, ctor declared but not defined, and the
address is **absent from `functions.tsv`** — the export-gap follow-up applies) and
`CMessageSpellLevelImmumityUpdate` 0x516CD0 (no ctor declared at all).

## Method

Tree TODO sites read in context; every exe range annotated through `tools/parity/annotate.py` and
cross-checked with the stored Ghidra decompiles; callers from `callgraph.tsv` plus raw `E8`/`E9`
scans; the platform layer (`platform/window.cpp`, `platform/fs.cpp`, `platform/ddraw_shim.cpp`,
`platform/win32_stubs.cpp`) read to decide which stubs are deliberate; `docs/followups.md` and the
existing evidence files used as the earlier witness. Will's tree is not available in this checkout.

# #173 survey — PART A: the two `CGameSprite::ProcessEffectList` (0x72DE60) tails

Read-only survey of area fifteen (every `TODO: Incomplete` in `src/`), part A.
Box: origin/main `77788499`. Both markers are **PORT**; neither is a deliberate stub. The big tail's
"new members" turned out to be a **layout bug in `CDerivedStats`**, not new `CGameSprite` fields.

## Per-marker table

| marker | exe range | bytes | what is missing | SP reachability | disposition |
|---|---|---|---|---|---|
| `src/CGameSprite.cpp:17004` (0x72DE60) | **0x72E3A8–0x72E70E** | 870 | (1) `m_hasColorRangeEffects` block: 7× `animation->SetColorRange(i, baseStats+0x24+i)` (vtable slot 0xA4); (2) `m_hasColorEffects` block: animation slot 0x98 call; (3) `field_7430 && field_5640` animation/equipment-change block: `UnequipAll(1)`, `CSearchBitmap::RemoveObject`, `CGameAnimationType::SetAnimationType`, `CSearchBitmap::AddObject`, `SetSequence(7)`, `SetSequence(saved)`, `EquipAll(1)`, then two messages built inline — **`CMessageAnimationChange` (vtable 0x84C468, 0xE B)** and **`CMessageColorReset` (vtable 0x84D0DC, 0xC B)** + `AddMessage` | yes — `ProcessEffectList` runs per sprite per AI tick (`CGameAIBase::ExecuteAction` 0x4523B0, `CGameSprite_ProcessAI` 0x72B9A0, CScreenCharacter/CScreenCreateChar call sites, per `docs/evidence/72DE60.md`); the only early-out is the MP-client guard already ported | **PORT** |
| `src/CGameSprite.cpp:17024` (0x72DE60) | **0x72E759–0x72FB24** | 5,067 | the whole post-`HandleEffects` state-change tail: action/state blocks, allies maintenance, animation-stop, intoxication/party-effect lists, portrait/encumbrance updates, movement-delta recompute, colour range/effect application, and the sprite-update message block with the 0x4E7000 checksum | yes — same per-tick path; the update-message block adds `*(int+0x12)!=0 && (SERV_PROV_NULL || m_idLocalPlayer==m_remotePlayerID)` = **single-player/host gate**, so it runs in SP | **PORT** |

No NOTE or DROP rows in part A. Both tails are real missing behavior; the existing tree TODOs already
describe them, so no TODO→NOTE rewrite is needed for these two markers.

## Missing-code inventory

Range 1 (870 B): animation/effects application — callees: `CGameSprite::UnequipAll` 0x71B460,
`EquipAll` 0x71B5E0, `CSearchBitmap::RemoveObject` 0x548020 / `AddObject` 0x547E60,
`CGameAnimationType::SetAnimationType` 0x6A1800, `CGameSprite::SetSequence` 0x707230 (×2; **can draw
`rand`** through 0x7077AE when the animation changes), `CMessageHandler::AddMessage` 0x4F7500 (×2),
animation vtable slots +0x40/+0x44/+0x98/+0xA4, `CUtil::UtilAssert` (animation null asserts).
Message classes are already in tree with ported ctors (`CMessageAnimationChange`, `CMessageColorReset`).

Range 2 (5,067 B): the state-change dispatcher — `CAIAction` ctor/dtor + `CAIObjectType`
factories/`Set` + `CString` ops (action building and the static `0x8C61xx` templates),
`CGameAIBase::GetNextAction` 0x45B970, sprite vtable slots +0x6C/+0x74/+0x90 (clear/queue action),
`CGameSprite::DropPath` 0x6FF2F0, `CPtrList_Find/AddTail` (party effect lists, values 5/0x27),
`CInfGame::GetCharacterPortraitNum`/`UpdatePortrait`/`AddCharacterToAllies`/`RemoveCharacterFromAllies`,
`CGameSprite::sub_7245D0`, `CInfButtonArray::UpdateButtons` 0x58A340, `GetCarriedWeight` 0x71D480,
`CRuleTables::GetEncumbranceMod` 0x546AA0 / `GetIntoxicationInfo` 0x545310, `ToNumber` 0x7E7B03,
`CUtil_Hypotenuse`/`__ftol`, animation slots +0x40/+0x44/+0x48/+0x74/+0xA4/+0xA8,
`CGameSprite::CheckStatsChange` 0x71C0C0, messages `CMessageColorUpdate` 0x4FA960,
`CMessageWeaponImmumityUpdate` 0x514770, `CMessageProjectileImmumityUpdate` ctor **0x514F60
(unported, and absent from functions.tsv — export gap)**, `CMessageSpellLevelImmumityUpdate` ctor
**0x516CD0 (unported; class has no ctor at all in `src/CMessage.h`)**, and
`CGameSprite::ComputeSpriteUpdateChecksum` 0x4E7000 (ported 0x72FBF0 area) over the immunity block.

## PR split proposal (the 5 KB tail, by action/effect group)

Dependency order matters. Suggested PRs:

| PR | ranges | ~bytes | content | notes |
|---|---|---|---|---|
| **A1** | 0x72E3A8–0x72E3FC (84) + 0x72E3FC–0x72E437 (59) | 143 | range‑1 colour ranges + colour effects application | no rand; members declared; evidence + a fixture test on `GetAnimation()` colour setters |
| **A2** | 0x72E437–0x72E70E | 727 | range‑1 animation/equipment change + `CMessageAnimationChange`/`CMessageColorReset` | rand-sensitive via `SetSequence`; needs an equipment/animation-change fixture; do not land right before a replay gate without a checkpoint |
| **B0** | (no exe range) | — | **`CDerivedStats` layout fix** (see member list): remove the shadow `field_1E0/1E4/1E8/1EC` declarations, fix the 3 effect-code sites to `m_levels[]`, add `offsetof`/`sizeof` asserts + extend the existing checksum unit test | prerequisite for B5b and a correctness fix in its own right |
| **B1a** | 0x72E759–0x72EF48 (~2.1 KB) | ~2100 | state-change action blocks (the four branches: sequence 3/0x18/0x7C gates, `CAIAction` templates, `CMessageDropPath` 0x84C44C, DropPath/ClearActions) | biggest single PR; test: action queue + `m_curAction` after a state change |
| **B1b** | 0x72EF48–0x72F071 (~0x12A) | ~300 | allies list maintenance + `sub_7245D0`/`m_animationRunning` (animation stop) | small; test with a party-member fixture |
| **B2** | 0x72F071–0x72F36A (~0x2F9) | ~760 | intoxication (`ToNumber`/`GetIntoxicationInfo`, party effect lists 5/0x27), `CheckStatsChange`, portrait buttons, encumbrance move-scale update | needs rule-table fixtures; most callees already ported |
| **B3** | 0x72F36F–0x72F6E8 (~0x379) | ~890 | movement-delta recompute (`m_posDelta` +0x5352/+0x5356 from move scale and `m_posDest`, `CUtil_Hypotenuse`) | test with a moving sprite fixture; no rand |
| **B4** | 0x72F6E8–0x72F8E6 (~0x1FE) | ~510 | colour-range/colour-effect application on general-state flags (builds 2-byte `CPtrList` nodes, animation slots 0xA4/0xA8 with effect ids 0x47/0x48, sets `m_hasColorRangeEffects`/`field_5640`) | overlaps A1 semantics; test via animation colour getters |
| **B5a** | (message ctors) | ~100 | port `CMessageProjectileImmumityUpdate` ctor **0x514F60** (export gap: absent from functions.tsv) and `CMessageSpellLevelImmumityUpdate` ctor **0x516CD0** (needs the class ctor declaration) | independent, small, unblocks B5b |
| **B5b** | 0x72F8E6–0x72FB24 (~0x23E) | ~570 | sprite-update messages (ColorUpdate, WeaponImmunityUpdate, ProjectileImmunityUpdate, SpellLevelImmunityUpdate) + 0x4E7000 checksum comparison and `field_9D10` store, `field_72EC`/`field_752E` bookkeeping, CString teardown | depends on **B0** (block) and **B5a** (message ctors) |

Rationale: B0/B5a are prerequisites with no behavior fan-out; B1a is the only large body; B2–B4 are
separable effect groups; range‑1 splits into a rand-free and a rand-sensitive PR.

## Member list, in offset order (the correction: they are *not* new `CGameSprite` members)

`CGameSprite+0xAFC` is inside `m_derivedStats` (0x920): it is `CDerivedStats+0x1DC`.

| CGameSprite offset | CDerivedStats offset | member | state in tree |
|---|---|---|---|
| +0xAFC | +0x1DC | `CImmunitiesSpellLevel m_cImmunitiesSpellLevel` starts; first dword = `m_levels[0]` — **the one dword the checksum skips** | **declared** (`CDerivedStats.h:601`), but its type is `BOOL m_levels[10]` = **0x28 B**, so it spans 0x1DC–0x203 and ends exactly at +0xB24 |
| +0xB00…+0xB08 | +0x1E0…+0x1E8 | `m_levels[1..3]` — hashed values 1–3 | reachable via `m_cImmunitiesSpellLevel.m_levels[]`; **shadowed by bogus `field_1E0/1E4/1E8`** (`CDerivedStats.h:602-604`) |
| +0xB0C | +0x1EC | `m_levels[4]` — hashed value 4 | **shadowed by bogus `field_1EC`** (`:605`) |
| +0xB10…+0xB20 | +0x1F0…+0x200 | `m_levels[5..9]` — hashed values 5–9 | same array, no separate declarations needed |
| +0xB24 | +0x204 | `CImmunitiesWeapon m_cImmunitiesWeapon` — next member, the block's end boundary | **declared** (`:606`) |

So **no new members have to be declared**. The real defect is that the four `field_1E0/1E4/1E8/1EC`
pseudo-members overlap the 0x28-byte `CImmunitiesSpellLevel` and push every later member 0x18 high
(comments after 0x204 are wrong by 0x18). The tree's `IcewindCGameEffectAegis`/`GlobeOfInvulnerability`
write `field_1E0/1E4/1E8` (`IcewindCGameEffects.cpp:4958-4960`, `:5655-5657`) where the exe writes
`m_levels[1..3]`; `CMessageSpellLevelImmumityUpdate`'s missing ctor 0x516CD0 in the exe copies the whole
`m_cImmunitiesSpellLevel` into message +0xC (`src/CMessage.h:2208`) — the tree class exists but cannot be
constructed yet.

Supporting evidence: exe 0x72FA49 reads `[sprite+0xAB4]` (inside `m_cImmunitiesProjectile`) into
`field_9D0C`; 0x72FA55 `lea edi,[sprite+0xAFC]`; `ComputeSpriteUpdateChecksum` hashes 9 dwords =
`m_levels[1..9]`; compares against `field_9D10` (+0x9D10), queues `CMessageSpellLevelImmumityUpdate`
(0x516CD0) on change, stores the new checksum. Message ctor 0x516CD0: `add eax,0xAFC; push; lea
ecx,[msg+0xC]; call CImmunitiesSpellLevel::operator=`.

## Message-ctor gaps

- **0x514F60** is absent from `functions.tsv` (callgraph calls it, annotate has no size) — it is the
  `CMessageProjectileImmumityUpdate` ctor (class at `src/CMessage.h:2432`, ctor declared but never
  defined). Needs raw-byte mapping like the 0x5818F0 export-gap precedent (followups #9).
- **0x516CD0** is the `CMessageSpellLevelImmumityUpdate` ctor; the class at `src/CMessage.h:2200` has
  **no constructor declared** at all, so it needs both the header declaration and the body.

## Unclassified / follow-ups

- Range‑1's 7-byte colour values at `[sprite+0x5C8]` are inside `m_baseStats`
  (`CCreatureFileHeader+0x24`) — verify the member name at port time (likely the base-stat colour
  array).
- Exact block boundaries inside 0x72E759–0x72EF48 (the four action branches) are read from the
  decompile (`LAB_0072ec25`/`LAB_0072ec32`) and should be fixed during B1a; the ranges above are from
  the call-cluster scan and are a few bytes approximate.
- No direct `rand` calls in either tail; the only rand draw reachable from them is `SetSequence`'s
  0x7077AE on the range‑1 animation-change path (already noted in the evidence doc; chargen replay
  matches because no animation change occurs there).
- `field_9D08`/`field_9D0C`/`field_9D10`, `field_752E/7532/7536`, `m_bSendSpriteUpdate` are already
  declared; the tail's message bookkeeping needs no new fields.
- Nothing MP-only or dead in either range: the update-message block is SP/host-gated, not MP-only; the
  rest runs for every sprite in single player.

# Survey #173 — PART B: the nine `CGameSprite::EvaluateStatusTrigger` (0x731B30) gaps

Read-only analysis in the main checkout at `77788499`; no commits, no branches, no git mutation. Method: decoded the function's two-level switch (byte table `0x732F58` indexing dword table `0x732EDC`, index = `triggerID - 0x400A`), so each gap is tied to an exact case-arm and not just to the tree's comment; then per-range `annotate.py --end`, the Ghidra decompile already stored in `docs/evidence/731B30.md`, exact `// 0xADDR` marker search for every callee, and field/state attribution from `src/`.

## Counts

| disposition | ranges | bytes |
|---|---|---|
| **PORT** | **9** | **3,552** |
| NOTE (deliberate stub → rewrite TODO as NOTE) | 0 | 0 |
| DROP | 0 | 0 |
| UNSURE | 0 | 0 |

**All nine are SP-visible; none is MP-only; none is dead in the original.** The function has no session/network guard anywhere, it is the sprite override of the vtable trigger-evaluation slot and is reached from `CAICondition::Evaluate` (`src/CAICondition.cpp:87`) during ordinary AI script processing in single player. For each arm the engine-side producer of the state it reads exists on the SP paths: marked spell (`SetMarkedSpell`/`ForceMarkedSpell`), the five internal counters via actions 239 `SetInternal`/240 `IncrementInternal` (`src/CGameSprite.cpp:15690`), modal state (`SetModalState` 0x71FC00), specialization via character creation/level-up, weapon/ammo from `m_equipment`, spell lists from `m_spells`. Whether a given trigger actually appears in shipped SP scripts is data-dependent (would need a BCS scan, out of scope); there is no engine-side reason for any arm to be unreachable.

**All dependencies are already in the tree** (the evidence file's Notes — "they need … not in src/ yet" — are stale): `CGameAIBase::DecodeSpell` `src/CGameAIBase.cpp:2834`; `sub_725330` `src/CGameSprite.cpp:35594`; `GetSpells` :35294, `GetSpellsAtLevel` :35309; `CGameSpriteGroupedSpellList::GetSpellsAtLevel` `src/CGameSpriteSpells.cpp:278`; `CItem::Demand/GetAbility/GetUsageCount/Release` `src/CItem.cpp:215/753/308/231`; `CAIObjectType::Decode` `src/CAIObjectType.cpp:877`; `GetTargetShareAIType` `src/CGameAIBase.cpp:6168`; `GetLauncher` `src/CGameSprite.cpp:10274`; `CAIUtil::CountSquares` `src/CAIUtil.cpp:107`; `Orderable` `src/CGameSprite.cpp:14552`; `CheckLOS` `src/CGameArea.cpp:331`; `ReleaseShare` `src/CGameObjectArray.cpp:212`; `GetDirection` `src/CGameSprite.cpp:34811`; `CheckSpellTarget`/`CheckSpellUseful` `src/CGameSprite.cpp:34287/34304`. No new members/declarations are needed either: the marked spell is `field_588`, specialization is `m_baseStats.m_specialization` (`src/FileFormat.h:560`), the internal counters are `m_baseStats.field_295 + 3` (the same spelling already used by `ExecuteAction`), modal state is `m_nModalState` (0x4C53), weapon slot/ability are `m_equipment.m_selectedWeapon`/`m_selectedWeaponAbility` (0xCC/0xCE).

## Per-range table

| # | range (bytes) | marker | trigger(s) | what the original tests | disposition |
|---|---|---|---|---|---|
| 1 | `0x731C09-0x731C8E` (133) | `17397` | **0x4031 HAVESPELL** | Short-circuit FALSE when `specificID == 0 && field_588 == 0`; otherwise `DecodeSpell(specificID)` to a CString, empty → FALSE; builds a `CResRef`, `sub_725330(resRef, classMask 0xFFF, level 9, TRUE)` → TRUE if the sprite has that spell. | PORT |
| 2 | `0x731CC5-0x731D26` (97) | `17410` | **0x40E2 SETMARKEDSPELL** (decode block only; rest of the arm is ported) | When `specificID != 0` and `field_588 == 0`: decode the spell; empty → leave marked spell unset; else `CResRef` + `sub_725330(…, 0xFFF, 9, TRUE)` and on success `field_588 = specificID`. Arm always returns TRUE. | PORT |
| 3 | `0x731D53-0x731FCF` (636) | `17402` | **0x4032 HAVEANYSPELLS** | Any memorized spell: iterate the class-2 and class-10 lists all levels (`GetSpells`/`GetSpellsAtLevel`), then the grouped lists `m_spells.m_spellsByClass[0..6]` all levels (`GroupedSpellList::GetSpellsAtLevel`), then the `+0x4A80` list and the `+0x4A9C` (innate/special) count; TRUE if any list has an entry (with the original's class/level asserts). | PORT |
| 4 | `0x732016-0x732193` (381) | `17427` | **0x4058 HAVEUSABLEWEAPONEQUIPPED** | Selected weapon item: null item → FALSE; `Demand`; `GetAbility(m_selectedWeaponAbility)` null → FALSE; melee ability (type 4) → FALSE; FALSE only when `ability[+0x24] == 3 && GetUsageCount == 0 && ability[+0x22] != 0` (charges spent), otherwise TRUE; `Release` on every path. | PORT |
| 5 | `0x732237-0x732661` (1,066) | `17432` | **0x4063 INWEAPONRANGE** | Same selected-weapon/ability prelude (incl. spent-charge FALSE); target via `GetTargetShareAIType(TYPE_SPRITE)`; grid distance: for ranged ability (type 2) the launcher's range via `GetLauncher` + `GetAbility(0)`, for melee `CountSquares²`; reach = `max(ability[+0xE], launcherAbility[+0xE]) + 1` plus half the two personal spaces; FALSE when reach² < distance², else `Orderable(target)` + `CheckLOS(own pos, target pos)`; always `ReleaseShare(target)` and `Release` item. | PORT |
| 6 | `0x732662-0x7326B1` (79) | `17437` | **0x40F3 ISFACINGOBJECT** | Target via `GetTargetShareAIType(TYPE_SPRITE)`; TRUE iff the sprite's `m_nDirection` (0x5380) equals `GetDirection(target->GetPos())`. | PORT |
| 7 | `0x7329D8-0x732C3F` (615) | `17447` | **0x40A0 INTERNAL, 0x40A1 INTERNALGT, 0x40A2 INTERNALLT, 0x40A3 SCHOOL, 0x40A4 ISWEAPONRANGED, 0x40B1 MODALSTATE** (six contiguous arms) | Target via `TYPE_SPRITE` + `GetObjectType == TYPE_SPRITE` where checked: Internal compares the five signed WORD counters at `m_baseStats.field_295+3[specificID]` (index 0..4) against `specific2` (equality / greater / less); School: `(target->m_baseStats.m_specialization & 0x7FC0) == specificID`; IsWeaponRanged: target's item in equipment slot `m_selectedWeapon`, `Demand` + `GetAbility(m_selectedWeaponAbility)` + `Release`, TRUE when the ability type is 2 or 4; ModalState: `target->m_nModalState == specificID`. | PORT |
| 8 | `0x732C40-0x732CA1` (97) | `17452` | **0x40F2 ISSPELLTARGETVALID** | Target via `TYPE_SPRITE`; `CheckSpellTarget(target, m_flags)` then `CheckSpellUseful(target, m_specificID, m_flags)`; TRUE only if both. | PORT |
| 9 | `0x732CA2-0x732E62` (448) | `17457` | **0x40F8 OUTOFAMMO** | Selected weapon item: null → FALSE; `Demand`; `GetAbility(m_selectedWeaponAbility)` null → FALSE; only for a ranged ability (type 2): TRUE iff `ability[+0x24] ∈ {1,3} && GetUsageCount == 0 && ability[+0x22] != 0`, otherwise FALSE; `Release` on every path. | PORT |

Sizes sum to **3,552 B** (issue's "about 3,600"); there are no other TODOs inside 0x731B30 outside these nine.

## Proposed PR grouping

The nine ranges are nine switch gaps of **one function**, and they partition cleanly by the plumbing they share — 3 stacked PRs, each one touching `EvaluateStatusTrigger` and one TODO family:

1. **Spell-resource triggers** — #1 HaveSpell + #2 SetMarkedSpell decode block + #3 HaveAnySpells = **866 B**. Independent; only the ported spell-list helpers (`DecodeSpell`, `sub_725330`, `GetSpells`/`GetSpellsAtLevel`, grouped lists). Natural first PR: #2 is tiny and sits between two already-ported arms.
2. **Weapon/ammo triggers** — #4 HaveUsableWeaponEquipped + #9 OutOfAmmo = **829 B**. Independent of #1; both arms share the identical "selected weapon item → Demand → GetAbility → type/usage tests → Release" prelude, so they belong together.
3. **Target-dependent triggers** — #5 InWeaponRange + #6 IsFacingObject + #8 IsSpellTargetValid + #7 the six-arm Internal/School/IsWeaponRanged/ModalState block = **1,857 B**. All start with `CAIObjectType::Decode` + `GetTargetShareAIType(TYPE_SPRITE)`; #7's six arms are one contiguous code block and must stay in the same PR; #5 reuses the selected-weapon prelude from #2, so stack this PR after #2 (or move that ~20-line prelude into a small local helper inside this PR). Stacking order #1 → #2 → #3.

Why not one PR per range: #2 is only the middle of an arm whose ends are already ported, and the six group arms share one target-decode block — splitting either means editing the same switch region twice. A single combined PR is also defensible (one function, one evidence file `docs/evidence/731B30.md`, 3.5 KB), but 3 family PRs give smaller reviews and let the spell/weapon tests land without the 1 KB range arm. Each PR: replace the TODO with the code, update `docs/evidence/731B30.md` (and its stale Notes), add family-focused AI-condition tests; the function's replay evidence already covers the dialog path, there is no runnable oracle case for these arms.

## Field-access spellings for the port PRs

All of these are already in the tree — no new declarations:

- marked spell: `field_588`;
- internal counters: `m_baseStats.field_295 + 3` (five signed WORDs; the same spelling already used by `ExecuteAction`, actions 239/240 at `src/CGameSprite.cpp:15690`);
- specialization: `m_baseStats.m_specialization` (`src/FileFormat.h:560`);
- modal state: `m_nModalState` (0x4C53);
- weapon slot/ability: `m_equipment.m_selectedWeapon` / `m_equipment.m_selectedWeaponAbility` (0xCC/0xCE);
- target direction: `m_nDirection` (0x5380) + `GetDirection(const CPoint&)`.

## Unclassified / notes for the port PRs

- **HaveSpell short-circuit is not in the tree's TODO comment**: `specificID == 0 && field_588 == 0 → FALSE` — it reads the marked-spell field and will look odd without a NOTE, but it is in the binary (0x731C0C-0x731C1A).
- **InWeaponRange is the only arm owning a target share**: `ReleaseShare` + `Release` must happen on every path; the Ghidra decompile reuses one variable for the launcher ability pointer and the boolean result, so port with separate item/ability pointers.
- **The evidence file's Notes are stale** ("they need the spell lists' searches, item abilities and `CGameAIBase_GetTargetShareAIType`, not in src/ yet") — all are now marked in `src/`; update `docs/evidence/731B30.md` in the port PRs.
- **Naming drift only**: `functions.tsv` calls 0x764810/0x764880 `CGameSprite_CanTarget`/`CGameSprite_IsSpellTargetValid`, while the tree markers spell them `CGameSprite::CheckSpellTarget`/`CheckSpellUseful` — same addresses, same calls, no behavior gap.
- No NOTE/DROP candidates surfaced: every arm has a real body, no platform stub, no MP mirror, and no engine guard on the path.
- Read-only constraint honoured: no commits, no branch, no git mutation in the main checkout at `77788499`.

# #173 survey — part C: projectile-side `TODO: Incomplete` markers (4 markers)

Read-only survey of area fifteen, part C, against main `77788499` (the main checkout is
clean at exactly that commit; files read from it, no commits, no git mutation). Method:
`functions.tsv`/`callgraph.tsv` ownership queries, annotated listings of both `Fire`
functions and of the two unranged functions, the tree's TODO bodies, and the existing
tree classes/evidence for the dependencies.

**Counts:** **3 PORT** (C1, C2, C3 — one marker fix + two blocks) · **1 NOTE** (C4) ·
**0 DROP**. All PORT sites execute in single player.

## 1. Ownership verdict for 0x5794F1–0x5796A8 (439 B)

The range belongs to **`CProjectileSingleTarget::Fire` (0x5791D0)**; the
`CProjectileBAM.cpp` marker is a copied range.

- `0x5794F1` and its end `0x5796A7` are **inside `CProjectileSingleTarget::Fire`**
  (0x5791D0, size 0x686, end 0x579856) — offsets `+0x321` … `+0x4D7`. The range's end
  `0x5796A8` is the first instruction after the block (the `CString_Destruct` of the
  message temporary, still before the `je` target `0x5796BC`), so
  439 B = `0x5796A8 − 0x5794F1` exactly.
- `CProjectileBAM::Fire` is **0x52C050–0x52C8B1**; it cannot own `0x5794F1` (different,
  much higher function region). The identical TODO text in
  `src/CProjectileBAM.cpp:590` is a copy of `src/CProjectileSingleTarget.cpp:642` — same
  wording, same cited range.
- The same block **does exist** in `CProjectileBAM::Fire`, just at its own address range:
  after the `strcmp(m_sVisualEffect, "")` at `0x52C3C4` (`je 0x52C59F`), the block runs
  **0x52C3D4–0x52C58A**, i.e. **439 B (0x1B7)** ending at the `CString_Destruct` at
  0x52C58B, exactly mirroring the SingleTarget block. Instruction-for-instruction both
  blocks are the same code (`CVisualEffect::Load` at 0x579519/0x52C3FC, vtable-0x84D328
  message at 0x5795C5/0x52C4A8, same `GetDeny` … set speed `+0x82`, flag `+0x9A` bit 0,
  `ReleaseDeny` tail) — the original source had two copies of `Fire` and the compiler
  kept both.
- **Verdict:** `src/CProjectileSingleTarget.cpp:642` keeps the range as-is (correct
  owner). `src/CProjectileBAM.cpp:590` must **correct its range to
  0x52C3D4–0x52C58B** (and, if the survey wants the same wording, re-word it as "the
  same block in this function's own copy of Fire"). Both markers describe the same
  missing feature; the second is not a duplicate marker for the same code, it is the
  same source block duplicated in the exe.

## 2. Per-marker dispositions

| # | Where | Function (owner) | Exe range | What is missing | SP reachable | Disposition |
|---|---|---|---|---|---|---|
| C1 | `src/CProjectileSingleTarget.cpp:642` | `CProjectileSingleTarget::Fire` 0x5791D0 (size 0x686) | **0x5794F1–0x5796A8** (439 B, offsets +0x321…+0x4D7) — owner confirmed | the `if (m_sVisualEffect != "")` block: `CVisualEffect::Load(m_sVisualEffect, pArea, launch?, targetId?, targetPos?, height)` → store its id in `field_182`; then a `GetDeny(field_182)` loop that sets the effect object's speed (+0x82) to `m_speed` and ORs bit 0 into flag +0x9A, `ReleaseDeny`; plus the inline `CResRef`/`CString` temp work and the `CMessageProjectileTrailingVFX` (vtable 0x84D328, 42-byte class) construction + `AddMessage(msg, FALSE)` with the effect resref, area name (from the target area's `m_resRef`), launch/target points and launch height | **Yes** — `Fire` runs in single player and the spawned VEF is the projectile's visible effect | **PORT** |
| C2 | `src/CProjectileBAM.cpp:590` | `CProjectileBAM::Fire` 0x52C050 (size 0x861) | cited **0x5794F1–0x5796A8 is wrong (copy of C1's)**; the function's own block is **0x52C3D4–0x52C58B** (439 B, offsets +0x384…+0x53A), same code | exactly the same feature, in this function's own duplicate of `Fire` | **Yes** (same reason) | **PORT** (fix the cited range; port the block in this function too — the exe keeps two copies, and the tree has two separate `Fire` bodies) |
| C3 | `src/CProjectile850F9C.cpp:90` | `CProjectile850F9C::Render` 0x57CFB0 (size 0x280) | **0x57CFB0–0x57D230** (640 B) — the whole function body is the stub | drawing the caster's `m_glow` through the engine FX path: `CUtil::UtilAssert`, `CVisibilityMap::IsTileVisible` 0x553C00, `CGameArea::GetHeightOffset` 0x470D80, `CVidCell::GetCurrentCenterPoint` 0x7AD520 / `GetCurrentFrameSize` 0x7AD800, three engine function pointers loaded from `.data` at 0x8474C0/0x8474CC/0x8474D0 (CVidMode/CInfinity helper table; the targets are 0x4A3DB8/0x4A3DC8/0x4A3DD8/0x4A3E00 inside `CGameEffect::sub_4A3310`'s region — data-table callbacks, not game calls), `CInfinity::FXPrep` 0x5CE130, `FXLock` 0x5CE1F0, `FXRender` 0x5CE280, `FXRenderClippingPolys` 0x5CE350, `FXUnlock` 0x5CE930, `FXBltFrom` 0x5CE0A0 | **Yes** — `CProjectile850F9C` is the per-school casting glow (`new CProjectile850F9C("NecroCG"/…)` from `CProjectile::DecodeProjectile` 0x51EAF0 cases and `IcewindCGameEffects.cpp`; the existing test "the casting glow waits, loops and arrives at the caster" builds it in SP) and `Render` runs for every visible object | **PORT** — all six CInfinity FX entry points and the CVidCell/CVisibilityMap/GetHeightOffset helpers are already ported (CInfinity.cpp markers 0x5CE0A0/130/1F0/280/350/930); no new dependency |
| C4 | `src/CUnknown2.cpp:30` | `CUnknown2::sub_7C25B0` 0x7C25B0 (size 0x7E) | **0x7C25B0–0x7C262E** (126 B) — whole body is the stub | per the listing: if `field_10` (the `CPtrList field_C` node) is non-null, walk the nodes, for each data object `node[8]` call virtual slot **+0x38** (release) then slot **+8** (deleting dtor), `CPtrList::RemoveAt`, `operator_delete` the node; then for `field_0`, `field_4`, `field_8` call virtual slot **+8** and null the field. These are the DirectSound/mixer interface objects (the class sits at `CSoundMixer`+0x144 next to `IDirectSound3DListener*`; the three pointers and the list are only ever touched by this function and its caller) | Runs in SP (`CSoundMixer::Initialize` 0x7AABD0/0x7AB340 and `~CSoundMixer` 0x7AAF50), **but the objects are never created in the port**: `field_144`'s fields are only read in `CSoundMixer::Initialize` (`src/CSoundMixer.cpp:316-317`), never assigned anywhere in `src/`; the DirectSound layer is the platform shim | **NOTE** (deliberate platform stub → rewrite the TODO) |

## 3. Recommendations

1. **C1 + C2 are PORT-ready immediately.** Every dependency already exists in the tree:
   `CVisualEffect::Load` 0x554D20 is ported (`src/CVisualEffect.cpp:246`, evidence
   `554D20.md`), and `CMessageProjectileTrailingVFX` (0x84D328) is already modelled in
   `CMessage.h` with its ctor and empty `Run` (part B noted it as
   BROADCAST_OTHERS/single-player-only). The block only needs `field_182` (already
   declared in `CProjectile`) and the effect object's speed/flag fields (both on the
   ported `CVisualEffect`/`CVisualEffectBase`). One PR can fix both TODOs (the code is
   the exe's duplicated block in the two separate `Fire` functions; do **not** invent a
   shared helper — mirror each copy) and correct the BAM marker range to
   `0x52C3D4-0x52C58B`.
2. **C3 is a PORT** with no blockers: the 640-byte `Render` body maps onto already-ported
   CInfinity FX and CVidCell helpers; it is a pure renderer function, so read-only
   evidence (needs a visible area/glow) is the right shape, plus the existing
   casting-glow test can be extended for the AI/ctor side.
3. **C4 → NOTE.** Suggested wording for `src/CUnknown2.cpp:30`: "NOTE: Deliberate
   platform stub. The original releases the DirectSound/mixer interface objects held by
   `field_C`/`field_0`/`field_4`/`field_8` (virtual release + deleting dtor, CPtrList
   remove). This port's platform layer does not model those DirectSound objects: nothing
   in `src/` ever populates the fields (only `CSoundMixer::Initialize` calls
   `sub_799C90`/`sub_7C25B0`), so the cleanup is intentionally vacuous. If a future audio
   backend populates them, implement the original's release loop here." (Same NOTE should
   mention the callers: `CSoundMixer::Initialize` re-init path and `~CUnknown2`.)
4. The **single-marker table entry** for the survey: `CProjectileBAM.cpp:590`'s quoted
   range must be changed in the tree (not in the survey alone) from
   `0x5794F1-0x5796A8` to `0x52C3D4-0x52C58B`; the survey should record the verdict that
   the SingleTarget range is the true owner and the BAM marker was copied.

## 4. Notes for the merged `docs/survey-173.md`

- Part C counts: **4 markers** → **3 PORT** (C1, C2, C3; one marker fix + two blocks),
  **1 NOTE** (C4), **0 DROP**.
- No multiplayer-only or dead markers in this part; all three PORT sites execute in
  single player (C1/C2: projectile `Fire`; C3: area render).
- No new classes needed: C1/C2 only consume the already-ported `CVisualEffect::Load` and
  `CMessageProjectileTrailingVFX`; C3 only consumes ported CInfinity FX helpers.
- The dual-marker question is resolved: **owner = CProjectileSingleTarget::Fire 0x5791D0;
  the CProjectileBAM.cpp marker's range is a copy**, and the BAM function's own
  equivalent block is 0x52C3D4–0x52C58B (same 439 B, same code).

# #173 survey — part D: the ten remaining unranged markers

Read-only analysis against `origin/main` `77788499`; no source, evidence, MAP or recovery-status change. Method: tree TODO sites read in context, every function annotated from the exe (`tools/parity/annotate.py`) and decompiled (`ghidra-exports/decompile/`), callers from `callgraph.tsv` plus raw `E8/E9` scans, and the platform layer read to decide what the SDL/Win32 shim actually delivers or replaces.

## Counts

| disposition | markers | TODO sites | exe bytes not in tree |
|---|---:|---:|---:|
| **PORT** | **5** | 5 | **894** (code; + one struct layout, no code) |
| **NOTE** (deliberate stub) | **5** | 6 | **~8,557** |
| **DROP** (MP-only) | **0** | 0 | 0 — the MP-only branches are inside the WndProc NOTE (below) |
| **total** | **10** | **11** | ~9,451 |

The lead's "ten markers" is right if `CVidPalette.cpp:890` + `:1091` count as one marker (same function, two TODO sites); otherwise there are 11 sites.

## Per-marker table

| # | marker | nearest function | missing exe range | bytes | SP reachability | disposition |
|---|---|---|---:|---|---|---|
| 1 | `src/BalDataTypes.h:84` | `UI_CONTROL_SLIDER` (data struct) | no code — verified against `CUIControlSlider::CUIControlSlider` **0x4D5B90** | struct 0x34 | options/character UI sliders (SP) | **PORT** (layout close-out) |
| 2 | `src/CChitin.cpp:222` | `WndProc` **0x78D960** | nine branches, see below | ~304 | messages the platform never posts / MP-only | **NOTE** |
| 3 | `src/CDimm.cpp:319` | `CDimm::CDSwitch` **0x7828D0** | whole **0x7828D0–0x7838F6** | 4,134 | only when a key-table resource's drive isn't found (platform re-roots HD0) | **NOTE** |
| 4 | `src/CGameSprite.cpp:18288` | `CGameSprite::HandleEffects` **0x734550** | **0x7345C2–0x734639** | 119 | `ProcessEffectList` -> every effect tick; exercised by `tests/test_cre.cpp` | **PORT** |
| 5 | `src/CGameSprite.cpp:32637` | `CGameSprite::sub_761650` **0x761650** | whole **0x761650–0x7618D6** | 646 | Kill/DestroySelf, Panic/Charm/Berserk and other effects | **PORT** |
| 6 | `src/CGameSprite.cpp:33472` | `CGameSprite::sub_763200` feat check **0x763200** | case `CGAMESPRITE_FEAT_MERCANTILE_BACKGROUND` (46) arm **0x76369E–0x7636D7** | 57 | character creation feat availability; store pricing (via `sub_763150`) | **PORT** |
| 7 | `src/CGameSprite.cpp:37596` | `CGameSprite::GiveItem` **0x757540** | "name not carried" arm **0x7575AE–0x7575F6** | 72 | GiveItem action (SP) | **PORT** (with defect NOTE) |
| 8 | `src/CVidCell.cpp:3696` | `CVidCell::sub_7B49D0` **0x7B49D0** | whole **0x7B49D0–0x7B5364** | 2,452 | 16-bpp brightness blit — unreachable (32-bpp presenter) | **NOTE** |
| 9 | `src/CVidCell.cpp:3704` | `CVidCell::sub_7D0C60` **0x7D0C60** | whole **0x7D0C60–0x7D1184** | 1,316 | 24-bpp brightness blit — unreachable | **NOTE** |
| 10 | `CVidPalette.cpp:890` + `:1091` | `CVidPalette::RealizeRange` **0x7BF870** | **0x7BFABA–0x7BFB8F** and **0x7C03D9–0x7C0463** | 351 | 16-bpp palette realization — unreachable | **NOTE** |

## PORT rows

### 4. `HandleEffects` 0x734550 — 119 B at 0x7345C2–0x734639

The tree stops after `m_activeImprisonment = TRUE` and resumes at `CDerivedStats::BonusInit` (0x734639). The missing block is exactly the exe's:

- `GetDeny` on `field_72E2` (`CGameSprite+0x72E2`, declared at `src/CGameSprite.h:1171`), retried while the object array returns busy (the `0x851870`/`0x851871` codes; `cmp al, [0x851870]` / `[0x851871]`), then
- `CVisualEffect::SetAllDelete()` **0x555200** (already ported at `src/CVisualEffect.cpp:326`, marker 0x555200), then
- `ReleaseDeny`.

All callees exist; the 32-bpp/24-bpp style object-array retry code is elsewhere in the tree. SP-reachable through `ProcessEffectList` (call at 0x72E754) and the CRE test. **PORT, 119 B.**

### 5. `sub_761650` 0x761650 — whole 646 B (0x761650–0x7618D6)

The tree body is empty. Semantics (decompile): walks a fixed item-resref list — `"00CIMHP1"`, `"00Troll1"`, `"11Veira3"`, `"40lycant"` — into `m_curAction.SetString1`, `FindItemPersonal` each, and `Unequip(item, TRUE)` / `Equip(item)` depending on `*(this+0x52C)` (`m_modalCounter`); then sets `"41CIMIRR"` and `"41Oria"` and calls `EquipItem()` for each, and finally clears string1. Called from `CGameAIBase::ExecuteAction` (DestroySelf/Kill), `CGameEffect::AddPanicEffect`, Charm/Berserk ApplyEffects and several `IcewindCGameEffects` — SP-reachable. **PORT, whole function.**

### 6. `sub_763200` Mercantile Background arm — 57 B at 0x76369E–0x7636D7

The tree returns `FALSE` unconditionally for feat 46. The exe arm (verified byte-for-byte against the decompile) is a race/subrace test at `CAIObjectType::m_nRace/m_nSubRace` (`CGameSprite+0x26/+0x27`, `src/CAIObjectType.h:447-448`):

```
return m_typeAI.m_nRace == 1
    || (m_typeAI.m_nRace == 4 && m_typeAI.m_nSubRace == 2)
    || (m_typeAI.m_nRace == 6 && m_typeAI.m_nSubRace == 1);
```

(race 1, dwarf/subreac 2, subrace 6/1; other races fall to the shared `return FALSE` at 0x7638FD). SP-reachable in character creation and the store price path. **PORT, 57 B.**

### 7. `GiveItem` bag arm — 72 B at 0x7575AE–0x7575F6

Missing arm for `FindItemPersonal(...) == -1`: `GetString1` -> `CGameSprite::DropItemFromBag` **0x722740** (now ported; `CGameSprite.cpp:13389`), NULL -> `ACTION_ERROR` (0x8485CA), else continue with `nSlot = -1`: `Unequip(-1)` and `m_equipment.m_items[-1] = NULL` at **0x757601**, which writes `CGameSprite+0x4AD4` — the last DWORD of `m_shapeshifts` (`field_18`), an original out-of-bounds write. Then the existing item/target tail runs unchanged. The TODO's "until that is understood" is now resolved: it is an OOB write into the final shapeshift entry, preserve it faithfully with a NOTE (project keeps original defects). **PORT, 72 B.**

### 1. `UI_CONTROL_SLIDER` — layout close-out, no code

The struct is already layout-correct; only the offset annotations and the TODO are missing. Verified against the exe ctor 0x4D5B90:
`base` +0x0, `refBackground` +0x0E, `refKnob` +0x16, `nSequence` +0x1E, `nKnobFrame` +0x20, `nActiveKnobFrame` +0x22, `nKnobOffsetX` +0x24, `nKnobOffsetY` +0x26, `nKnobJumpWidth` +0x28, `nKnobJumpCount` +0x2A, `nTrackMinY` +0x2C, `nTrackMaxY` +0x2E, `nTrackMinX` +0x30, `nTrackMaxX` +0x32, size 0x34 — exactly the tree's field order. **PORT (data-mapping close-out): add the /* offsets */, drop the TODO; no behaviour change.**

## NOTE rows — replacement NOTE text (verbatim, to be applied)

### 2. `CChitin.cpp:222` (`WndProc` 0x78D960) — NOTE, no PORT

The tree already handles every message the platform can deliver (`WM_CLOSE`, `SIZE`, `MOVE`, `ACTIVATEAPP`, `KILLFOCUS`, `MOUSEWHEEL`, `SYSKEYDOWN`, `DESTROY`, `DISPLAYCHANGE`, plus the IME and host-lookup messages it synthesises). The exe's remaining branches are **never posted** or **MP-only**:

- never posted: `0x78DCCC–0x78DD2F` `WM_KEYDOWN` 0x100, `0x78DD5C–0x78DD7E` `WM_SYSKEYUP` 0x105, `0x78D9CB–0x78D9D7` `WM_SYSCHAR` 0x106, `0x78DE39–0x78DE5E` `WM_SYSCOMMAND` 0x112 (screen-saver/monitor-power ids), `0x78DEBF–0x78DEC8` `WM_IME_KEYDOWN` 0x290 — keyboard is polled with `GetAsyncKeyState`; only left-Alt combos become `WM_SYSKEYDOWN`; the IME goes through `platform/compose`/`imm_stub`.
- MP-only: `0x78DED6–0x78DEE6` `WM_USER+3` (sets `CNetwork::field_9D`/`_9E`), `0x78DF57–0x78DF75` `WM_USER+4` -> `CNetwork::CreatePlayer` 0x7A6960, `0x78DF9C–0x78DFC0` `WM_USER+6` -> `FillDirectPlayCOMObject` 0x7A4D90, `0x78DFC0–0x78DFDF` `WM_USER+5` -> `FillDirectPlayCOMLobbyObject` 0x7A4E80 — DROP-class under ADR 0002, folded into this NOTE.
- (Not missing: the 0x107/0x113/0x15 constants in the decompile are threshold comparisons and dead-char/timer paths, not cases the exe handles.)

```cpp
// NOTE: The original's remaining message cases are deliberately not ported
// because the SDL platform never posts them. platform/window.cpp's Translate
// synthesises only WM_CLOSE, WM_SIZE, WM_MOVE, WM_ACTIVATEAPP, WM_KILLFOCUS,
// WM_MOUSEWHEEL, WM_SYSKEYDOWN (left-Alt combinations only), WM_DESTROY and
// WM_DISPLAYCHANGE; keys and mouse buttons are polled with GetAsyncKeyState,
// so WM_KEYDOWN (0x100), WM_SYSKEYUP (0x105), WM_SYSCHAR (0x106) and
// WM_IME_KEYDOWN (0x290) are dead. WM_SYSCOMMAND (0x112, the screen-saver and
// monitor-power ids) is never sent. WM_USER+3..+6 (0x403-0x406) are the
// DirectPlay/network messages removed with multiplayer under ADR 0002
// (0x404 CNetwork::CreatePlayer, 0x405/0x406 the DirectPlay COM fillers).
// Exe branches not ported: 0x78DCCC-0x78DD2F, 0x78DD5C-0x78DD7E,
// 0x78D9CB-0x78D9D7, 0x78DE39-0x78DE5E, 0x78DEBF-0x78DEC8,
// 0x78DED6-0x78DEE6, 0x78DF57-0x78DF75, 0x78DF9C-0x78DFC0,
// 0x78DFC0-0x78DFDF.
```

### 3. `CDimm.cpp:319` (`CDimm::CDSwitch` 0x7828D0) — NOTE, no PORT

The exe body (4,134 B) opens the drive's CD volume and, if the disc is absent, asks the player to insert it and retries; return 0 is the player-cancel code, and the ported caller `CDimm::GetResFileName` 0x786520 already maps `case 0:` to `exit(EXIT_SUCCESS)` — so the tree preserves the original *cancel* semantics while substituting the medium. The platform has no CD: `platform/fs.cpp` re-roots the install's `HD0:` aliases onto the data folder, so a failed drive lookup means an incomplete install, and a CD prompt would be meaningless. This is deliberate, with one residual (already in `docs/followups.md`: an alias rooted outside HD0 is not re-rooted and reaches the exit).

```cpp
// NOTE: The CD request is deliberately not ported. The original opens the
// drive's CD volume and, when the disc is absent, asks the player to insert
// it and retries (the CFileFind loop, 0x7828D0-0x7838F6); our platform has no
// CD medium - platform/fs.cpp re-roots the install's HD0: aliases onto the
// data folder - so every resource is local and a failed drive lookup means
// the install is incomplete. Returning 0 keeps the original player-cancel
// semantics: the ported caller (CDimm::GetResFileName) still exits with
// EXIT_SUCCESS on it. Residual (docs/followups.md): aliases outside HD0 are
// not re-rooted.
```

### 8. `CVidCell::sub_7B49D0` 0x7B49D0 — NOTE

`Render`'s `dwFlags & 0x200` branch (the brightness path; the 32-bpp twin is `sub_7D1190` 0x7D1190, oracle case `vid/cell_brightness32`, evidence 7D1190.md). The 16-bpp branch cannot be reached: `platform/ddraw_shim.cpp` `SetDisplayMode` returns `DDERR_INVALIDMODE` for anything but 32 bpp, `GetDeviceCaps(BITSPIXEL)` reports 32 (`platform/win32_stubs.cpp`), and `CVidInf`'s support test therefore always selects 32 (or quits). Same ruling as the 16-bpp `CVidBlitter` stubs (P4-9).

```cpp
// NOTE: The 16-bpp brightness blit (flag 0x200; the 32-bpp twin is
// sub_7D1190, oracle case vid/cell_brightness32) is deliberately not ported:
// iwd2r's presenter is 32 bpp only (platform/ddraw_shim.cpp SetDisplayMode
// rejects every other depth, GetDeviceCaps(BITSPIXEL) reports 32, and
// CVidInf's support test can never select 16), so no frame reaches this
// function. Same ruling as the 16-bpp CVidBlitter stubs (docs/followups.md,
// P4-9). The 16-bpp plain/translucent/brightest twins (0x7AF1C0, 0x7AFED0,
// 0x7AFB50) are ported only for their oracle cases.
```

### 9. `CVidCell::sub_7D0C60` 0x7D0C60 — NOTE

Same branch, 24-bpp twin of `sub_7D1190`. 24 bpp is equally unreachable (mode rejection and 32-bit desktop report).

```cpp
// NOTE: The 24-bpp brightness blit (flag 0x200; the 32-bpp twin is
// sub_7D1190, oracle case vid/cell_brightness32) is deliberately not ported:
// iwd2r's presenter is 32 bpp only (platform/ddraw_shim.cpp SetDisplayMode
// rejects every other depth, GetDeviceCaps(BITSPIXEL) reports 32, and
// CVidInf's support test can never select 24), so no frame reaches this
// function. Same ruling as the 16-bpp CVidBlitter stubs (docs/followups.md,
// P4-9). The 24-bpp plain/translucent/brightest twins (0x7CECD0, 0x7CF8D0,
// 0x7CF650) are ported only for their oracle cases.
```

### 10. `CVidPalette::RealizeRange` 0x7BF870 — NOTE (two sites)

The two missing arms are the `if (nBpp != 16) ... else` 16-bpp palette-realization blocks: entries 0–3 at **0x7BFABA–0x7BFB8F** and entries 4..`m_nEntries` at **0x7C03D9–0x7C0463** (the 32-bpp code is ported; `cmp ..., 0x10`/`je` at 0x7BF9D6 and 0x7C0322). Since `m_nBpp` can only be 32, `RealizeRange` never takes `nBpp == 16`; the 16-bpp blitters that would consume the result are themselves stubs.

```cpp
// NOTE: 16-bpp palette realization (this loop and the 4..m_nEntries loop
// below) is deliberately not ported: iwd2r's presenter is 32 bpp only (see
// CVidCell::sub_7B49D0), so RealizeRange is never called with nBpp == 16 and
// the 16-bpp blitters that would consume this table are stubs for the same
// reason. See ruling P4-9.
```

## Differences from the lead's starting assumptions / corrections

1. **CChitin.cpp:222 is not one missing block and not a PORT.** It is nine exe branches: five message classes the platform never posts and four MP-only `WM_USER+3..+6` DirectPlay/network branches. All are NOTE/DROP material; no reachable behaviour is missing.
2. **`CDSwitch` is the classic deliberate-stub case**, but the exit path is *original behaviour*: the ported caller keeps the exe's `case 0: exit(EXIT_SUCCESS)`; the stub only replaces the "insert the CD" medium/retry loop. NOTE, with the HD0-alias residual already in followups.
3. **The CVidCell/CVidPalette stubs are the 16/24-bpp *brightness* renderer paths**, not plain/translucent blitters: plain 16/24 (0x7AF1C0/0x7CECD0), translucent (0x7AFED0/0x7CF8D0), brightest (0x7AFB50/0x7CF650) and clear-shadow (0x7AF8A0/0x7CF3F0) twins are all already ported (several with oracle cases). Only the flag-0x200 brightness twins remain, unreachable on the 32-bpp-only presenter (P4-9 precedent) — NOTE, not PORT.
4. **`GiveItem`'s blocker is resolved**: the `m_items[-1]` write lands on `CGameSprite+0x4AD4` = the last DWORD of `m_shapeshifts` (its `field_18`); reproduce the original OOB write with a NOTE rather than leaving the arm unwired.
5. **`UI_CONTROL_SLIDER` needs no code** — the struct is already layout-correct; only `/* offsets */` are missing (exe ctor 0x4D5B90 confirms every field through +0x32, size 0x34).
6. **`sub_763200`'s arm is a race/subrace test**, not a feat-value loop: race 1, or race 4/subreac 2, or race 6/subreac 1.
7. **`0x6A0A80` unrelated** — not part D.

## Unclassified rows / identity gaps

None by disposition. Identity-only notes: `sub_761650` has no exe name (its role is described from the body: the fixed polymorph/shapeshift item re-equip list); the WndProc branch byte counts are ±shared-epilogue approximations (branch boundaries are exact, but several branches jump to the shared return tail); the exact original wording/UI of the CD prompt in `CDSwitch` is not decoded beyond "insert the CD and retry", which is enough for the NOTE.


## Work sequencing (the `src/CGameSprite.cpp` hotspot)

Most of this area is one file, so the ports cannot all run in parallel. The survey proposes:

| stream | rows | files | order |
|---|---|---|---|
| **P1 projectile VEF** (C1+C2) | 878 B | `CProjectileSingleTarget.cpp`, `CProjectileBAM.cpp` (+ marker range fix) | independent |
| **P2 casting glow** (C3) | 640 B | `CProjectile850F9C.cpp` | independent |
| **P3 engine small ports** (D) | 894 B + slider layout | `CGameSprite.cpp` (HandleEffects, sub_761650, sub_763200, GiveItem), `BalDataTypes.h` | after P4 or interleaved by line region |
| **P4 CGameSprite tails** (A) | 5,937 B | `CGameSprite.cpp`, `CDerivedStats.*`, `CMessage.*` | B0 → A1 → A2 → B1a → B1b → B2 → B3 → B4 → B5a → B5b |
| **P5 triggers** (B) | 3,552 B | `CGameSprite.cpp` (EvaluateStatusTrigger) | stacked after P4's first PRs |
| **P6 NOTE rewrites** | — | `CChitin.cpp`, `CDimm.cpp`, `CVidCell.cpp`, `CVidPalette.cpp`, `CUnknown2.cpp` | independent (comment-only, one PR) |

Part A's full 10-PR split (A1/A2/B0/B1a/B1b/B2/B3/B4/B5a/B5b), part B's 3-family grouping (spell →
weapon/ammo → target-dependent, stacked) and part D's single NOTE-rewrite PR are in their sections.

## Judgement calls for the maintainer

1. **The `CDerivedStats` layout fix (B0).** The survey treats removing the four shadow
   `field_1E0/1E4/1E8/1EC` declarations and pointing the three effect sites at `m_levels[]` as part
   of the area, because the checksum tail depends on it and it is a genuine layout error. It is a
   behaviour-neutral (internal) layout correction pinned by `offsetof` asserts — say if you'd rather
   it be a separate standalone PR before the tail starts.
2. **`GiveItem`'s bag arm writes `CGameSprite+0x4AD4`, the last DWORD of `m_shapeshifts`** — an
   original out-of-bounds write. The project keeps original defects with a NOTE; confirm that is the
   treatment you want here too.
3. **The 7 NOTE rows** are all deliberate stubs with drafted replacement text. The two judgment-heavy
   ones: `CDimm::CDSwitch` (the exit-on-cancel path is original behaviour; the stub replaces the CD
   medium) and `CUnknown2::sub_7C25B0` (DirectSound teardown the platform does not model — if a
   future audio backend populates those fields, the loop must be implemented).
4. **`0x514F60` is absent from `functions.tsv`** (it is the `CMessageProjectileImmumityUpdate` ctor,
   which the callgraph reaches but the export cannot size). Same export-gap follow-up as 0x5818F0:
   the port needs a raw-byte mapping and the followups entry should mention it.

## Verification

- All 26 marker sites read in the tree; every exe range annotated with `annotate.py --end` and
  cross-checked against the stored decompile; ranges that the tree quotes were re-derived, not
  trusted (the 0x5794F1 copy and the BAM duplicate block are the two corrections).
- Every callee named in the PORT rows was checked for an in-tree marker or an inlined equivalent;
  the part-B evidence note "not in src/ yet" is stale and is corrected in the doc.
- The platform-stub verdicts read the actual shim sources (window message synthesis, 32-bpp-only
  display mode, HD0 re-rooting, the DirectSound layer) rather than assuming.
- Read-only: no commits and no git mutation during the survey.
