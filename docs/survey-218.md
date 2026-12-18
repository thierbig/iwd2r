# Survey: issue #218 area eighteen — the gameplay core (CGameSprite and the effect classes)

2026-12-04 · `bartschneider` lane (Windows oracle runner on the rig) · issue #218

Area seventeen closed the rules-math rows; area eighteen measures the remaining gameplay core:
`CGameSprite::*` and its helpers, and `CGameEffect*` / `IcewindCGameEffect*` / `CPersistantEffect*`. The
GLM emulator lane is off both families (its one overlapping case is handled below), so these rows are
this lane's only.

## What was surveyed

**242 rows** on `main` (`460642f0`) matching the named families — 117 `CGameSprite`, 118
`CGameEffect`/`IcewindCGameEffect`, 6 `CPersistantEffect`, plus `0x4E7000 ComputeSpriteUpdateChecksum`
(marked `(CGameSprite.cpp)`), which is a sprite helper by content. The maintainer's 245 is this plus the
three `*::AddEffect` rows (`CGameContainer`/`CGameDoor`/`CGameTrigger`); those are listed in the boundary
section at the end so the sweep is complete either way.

Each row was decided from its evidence (the porter's Notes record exactly what it reads/writes, then the
decompile/listing), our body in `src/`, and the runner/replay contract. The decisive question for
**CASEABLE** is whether a fixture can build the input by hand: zeroed original object storage from its
`operator new` with only the read fields filled, our object with the named members set, engine singletons
pointed at hand-built blocks (the `g_pBaldurChitin` → `m_pObjectGame` recipe from #203), 2DA text laid
into both sides' `C2DArray`, and callees hooked where the case must control them. For a sprite that means
not calling its constructor (a CRE is needed): set the fields instead.

**REPLAY** is the verdict when the row only makes sense in a running game. The replay dump
(`oracle/replay/schema.json`) carries only `screen`, `rng_state`, `globals`, `world.party[]` (position,
hp, skills, action, modal, facing, morale, inventory), `enemy_creatures[]` (hp, timed/equipped effects),
doors, dialog and area state — so a row is REPLAY only if its effect (or a `rand()` draw order) can land
in one of those fields, and the scenario that drives it is named. Existing scenarios: `first_fight`,
`world_entry`, `walk_and_talk`, `spell_showcase`, `action_bar`, `inventory`, `save_load_screens`,
`equip_shots` and the rest under `scenarios/`.

Known layout blockers, per the issue (they decide how a case compares): compat `CList` is 16 bytes where
MFC's `CObList` is 28 (`m_nBlockSize` at +0x18), and our `CAIObjectType` is 64 bytes against the exe's
packed 60. Cases compare **through members on our side and raw offsets on the original's**, never
offset-to-offset past such a member. Also: `combat.cpp`'s original sprite block (0x7800) is too short for
rows touching `field_9D15` — use ~0xA000.

## Summary

The four name families give the 241 rows below; the boundary section adds `0x4E7000` (242) and the three
`*::AddEffect` rows (the maintainer's 245).

| family | rows | CASEABLE | REPLAY | NEEDS-STATE | SKIP |
|---|---:|---:|---:|---:|---:|
| `CGameEffect*` / `IcewindCGameEffect*` | 118 | 52 | 15 | 45 | 6 |
| `CGameSprite*` | 117 | 10 | 46 | 37 | 24 |
| `CPersistantEffect*` | 6 | 1 | 5 | 0 | 0 |
| **Total** | **241** | **63** | **66** | **82** | **30** |



## Batches

Oracle cases first (they need no scenario), then replay scenarios. One PR per batch.

### Oracle batches

| # | case file | rows |
|---|---|---|
| 1 | `oracle/cases/effects_iwd.cpp` (new) | 23 rows: 0x5644D0, 0x564580, 0x564D40, 0x564F80, 0x5651A0, 0x565CB0, 0x5663F0, 0x567450, 0x5675E0, 0x568930, 0x568A00, 0x568D00, 0x569090, 0x5692D0, 0x569470, 0x569A30, 0x56A230, 0x56A5A0, 0x56AC20, 0x56ADC0, 0x56AF80, 0x56B240, 0x56B520 |
| 2 | `oracle/cases/effects_stats.cpp` (new) | 8: 0x4A52F0, 0x4A69E0, 0x4AE7C0, 0x4AEF50, 0x4AF0B0, 0x4AF210, 0x4B0200, 0x4B2D20 |
| 3 | `oracle/cases/effects_core.cpp` (new) | 5: 0x4A3030, 0x4AE200, 0x4B2900, 0x4B2F10, 0x4B65B0 |
| 4 | `oracle/cases/effects_color.cpp` (new) | 2: 0x4A7000, 0x4A71B0 |
| 5 | `oracle/cases/effect_immunities.cpp` (new) | 4: 0x4BE9A0, 0x4BEB60, 0x4BFE20, 0x564200 |
| 6 | `oracle/cases/effect_lists.cpp` (new) | 2: 0x4C08E0, 0x563A20 |
| 7 | `oracle/cases/effects_queued.cpp` (new) | 4: 0x566520, 0x566580, 0x566960, 0x567230 |
| 8 | `oracle/cases/effects.cpp` (extend) | 3: 0x4BAFC0, 0x4B7770, 0x4C2990 |
| 9 | `oracle/cases/combat.cpp` (extend) | 3: 0x71E240, 0x723830, 0x75F800 |
| 10 | `oracle/cases/move.cpp` (extend) | 3: 0x706C80, 0x734720, 0x756770 |
| 11 | `oracle/cases/ai.cpp` (extend) | 0x7010A0 |
| 12 | `oracle/cases/rules.cpp` (extend) | 0x722090 |
| 13 | `oracle/cases/spell_list.cpp` (extend) | 0x71BC60 |
| 14 | `oracle/cases/items.cpp` (extend) | 0x71D310 |
| 15 | `oracle/cases/effects_memorization.cpp` (new) | 2: 0x4B1960, 0x4B41A0 |

Batches 11-14 are the four single-row files; they exist because each row's class owns its case file. The
sum of the fourteen batches is the 61 caseable rows.

### Replay batches

| scenario | existing? | rows |
|---|---|---|
| `first_fight` | existing (green) | 0x4A7900, 0x4AB510, 0x4AD3C0, 0x737EF0, 0x739B60, 0x7446F0, 0x740270, 0x7349A0, 0x728F80, 0x756930, 0x757540, 0x75D450, 0x7624F0 |
| `world_entry` | existing (green) | 0x74F830, 0x566BA0 (flip only — already replays); **not** 0x6F3B80 (live slot reply, see the verdict table) |
| `walk_and_talk` | existing (green) | 0x489680, 0x6FBAD0 |
| `first_fight` (pixel rule-2 probe) | existing | 0x704D40 (reported render divergence, see findings) |
| `action_bar` extension | existing + extension | 0x71FC00, 0x71F480 (landed, #218 R4 — see the status note under this table); 0x746480, 0x7473E0 are **not** driven by it: no usable item is reachable in the prologue (their rows below, corrected 2026-12-13) |
| `save_load` crossload | **landed** (`scenarios/save_load.txt` + `scenarios/pending/load_game.txt`; scoped CRE/sprite savediff green, see rows) | 0x70B2F0, 0x70C600 |
| `spell_showcase` | existing, **landed** (recorded 2026-12-15, seed 1, last frame 11749; `scenarios/spell_showcase.expect.json` committed; compare green: 391 of 391 periodic dumps and 81 of 81 checkpoints match, 0 failures, `globals.ai_rng_state` equal — the harness wait fixed 2026-12-14 plus three engine fixes of 2026-12-15: `OfType` NOT_SPRITE instance, `GetTargets` reversed order, `SpellPoint` spell-level store) | 0x733050, 0x734550, 0x728F80, 0x755A70, 0x75E330; 0x51E8B0 landed via `shroud_flame`/`mold_touch`; 0x4C1C00 was ledgered here but the recording shows 0 calls, so it stays read-only with its row below |
| `summon` (new) | **landed** (`scenarios/summon.txt`, 31 checkpoints, compare green) | 0x55F710, 0x55FAD0, 0x55F930, 0x55FA10, 0x560140; 0x4B9EB0 is not recordable (no issuer in shipped data, see its row) |
| `spell_effects` (new, save-based) | **landed** (`scenarios/spell_effects.txt`, 45 checkpoints, compare green; 0x55DEB0/0x55F260 already `trace` from #258) | 0x4B6620, 0x4C0250 |
| `cleave` (new) | **landed** (`scenarios/cleave.txt`, 28 checkpoints, compare green) | 0x4B9AA0 |
| `ranged_fight` (new) | **landed** (`scenarios/ranged_fight.txt`, 26 checkpoints, compare green) | 0x71F860 |
| `companion_scripts` (new) | **landed** (`scenarios/companion_scripts.txt`, 58 checkpoints, compare green; 0x749FC0 stays read-only — no engine path or shipped script issues action 87) | 0x7496E0, 0x74A7C0, 0x407280 (A9) |
| `idle_walk` (new) | **landed** (`scenarios/idle_walk.txt`, 16 checkpoints, compare green) | 0x747F80, 0x748CA0 |
| `flee` (new) | **landed** (`scenarios/flee.txt`, 25 checkpoints, compare green) | 0x744C00 |
| `formation_slots` (new) | **blocked** — action 215 has no issuer: no engine path constructs it and no shipped BCS/DLG/ARE record issues it; evidence note records the scan | 0x73EA80 |
| `animal_rage` (new) | **not recordable** — the state has no issuer in this game's data (see the 0x738E70 finding) | 0x738E70 |
| `paladin_fall` (new) | **blocked** — no shipped script issues action 162/163 and no innocent-class or `Kill_Innocent` creature exists; chargen's starting reputation floor is 80 (>=70) | 0x737990 |
| `scripted_travel` (new) | **landed via `world_map_travel` (2026-12-17)** — the ported host arm of 0x4373E0 lets the console `MOVETOAREA("AR1200")` action 110 run CGameSprite::LeaveAreaLUA successfully; 33 checkpoints/160 frames match. 0x74F6D0 stays read-only (no issuer) | 0x74B340 (replay), 0x74F6D0 |
| `edge_travel` (new) | **landed via `world_map_travel` (2026-12-17)** — AR1200SR has a terrain-14 edge square (click at screen 16,30); the travel click runs OnActionButtonClickTravel -> CGameSprite::LeaveArea and opens the state-1 world map, then AR2000 map click -> MoveToArea; 33 checkpoints/160 frames match | 0x74C0D0 |
| `walk_and_talk` extension (containers/doors) | extension | 0x7555F0, 0x75BC70, 0x75CBD0 |
| `inventory` extension | extension | 0x7586E0 |
| `blood_rage` (new) | **landed** (`scenarios/blood_rage.txt`, 24 checkpoints, compare green) | 0x75A4B0 |
| `druid_flame_blade` (new) | **landed** (`scenarios/druid_flame_blade.txt`, 40 checkpoints, compare green) | 0x75DFD0 |
| `store` (new, save-based) | **landed** (`scenarios/store.txt` + `scenarios/store_tail.txt`, compare green; evidence flip 0x75E630) | 0x75E630 |
| new spell scenarios (imported caster) | new | 0x4C21E0, 0x4C2CB0, 0x4C3280 |

An evidence flip only (no new case/scenario needed) applies to 0x48C670 (cited replay `effects-452E70`)
and 0x566BA0 (`world_entry`).

**2026-12-13 (#218 R4) status.** The `action_bar` extension landed: the bar's
Skills button (141,463) pages it to the modal row, and the new checkpoints
`modal_row`, `search_on`, `search_off`, `modal_row_again`, `stealth` and
`stealth_settled` pin `world.party[0].modal` 0 -> 2 -> 0 -> 0 -> 3 -> 3: the
search toggle is `SetModalState(2)`/`SetModalState(0)`, and the stealth click
is `SetModalState(3)` plus `CAIACTION_HIDE` (action 18), whose `Hide()` run
reads `GetLightLevel` and (seed 1) leaves the party hidden. **0x746480 and
0x7473E0 are not covered by it**: the click has nothing to hold. AR1000's 25
containers are weapons, ammunition and armour (no `quickSlotType 3` ability),
a new character owns only `00STAF01`, and every potion in the reachable data
is behind hostile content (AR1001's three crates stand beside three EA-255
`10GOBH`; AR1104's `00GENIR`+`00MISC31` crate and AR1100's Floorboard are past
the Targos gate and the dock's `10GOBAR` archers — a walk-on run of this route,
`replay-runs/dev-w3`, lost hp 9 -> 6 at (330,450) inside AR1000) or behind
`Dock_Goblin_Quest` (the AR1003 stores). Both rows stay read-only until a save
that already holds a potion can start the recording.

Every row's own reason and proposed scenario is in the tables below.


## Rows — `CGameEffect*` / `IcewindCGameEffect*` (118)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x48C670 | CGameEffect::CopyFromBase | SKIP | Member-for-member copy with no state; already compared by `oracle/cases/effects.cpp` (`effects-452E70` calls it and dword-compares exactly the base range [0x04,0xD0) it writes), so only an evidence flip citing that case remains. |
| 0x499370 | CGameEffectFamiliarBlock::OnLoad | SKIP | A 13-byte forwarder whose whole body is `ApplyEffect(pSprite);`, and the familiar block's OnLoad (196) is already pinned by `tests/test_effects.cpp` `[effects][data]`; nothing of its own to compare. |
| 0x49FC40 | IcewindCGameEffectSummon::UsesDice | SKIP | ICF-folded six-byte `mov eax, 1; ret` (Ghidra names it `CBaldurChitin::GetIDSChoosePixelFormat`); slot +0x1C returning TRUE is already pinned by `tests/test_effects_iwd.cpp`'s vtable test and by the effect-67 case. |
| 0x4A3030 | CGameEffect::ResolveEffect | CASEABLE | The duration-type conversion (`m_durationType` 0/3/4/5, `m_duration = gameTime + m_duration*15`), the 0x1000 expiry and the `m_secondaryType` first-call clear are pure effect-field writes; the only engine touches are the virtual `GetAIType`/`ApplyEffect`/`OnRemove` (fake vtable) and the wrapper game's world timer. |
| 0x4A52F0 | CGameEffectAttackNo::ApplyEffect (opcode 1) | CASEABLE | No callees at all: mode 0/1/2 × permanent/temporary on `m_numberOfAttacksBase`/`m_nNumberOfAttacks` plus the two `<=5` clamps, and the mode-2 quirk (derived compared with 6, base scaled) is exactly what a case pins. |
| 0x4A55E0 | CGameEffectBerserk::ApplyEffect (opcode 3) | NEEDS-STATE | Needs a real sprite: `AddPortraitIcon` (portrait-icon list + the game's `UpdatePortrait`), `EquipMostDamagingMelee`/`DropPath`, the `m_naturalImmunities` container insert, `GetAnimation()`'s move scale and `sub_761650`. |
| 0x4A5AB0 | CGameEffectBerserk::OnRemove (opcode 3, slot +0x24) | NEEDS-STATE | Loads the "EffBR" spell's effects through `IcewindMisc::GetSpellResrefEffects` (resource manager/SPL) and hands each to the sprite's virtual `AddEffect` on the timed list, then `PlaySound("EFF_E05")`. |
| 0x4A5C50 | CGameEffectBarbarianRage::OnRemove (opcode 440) | NEEDS-STATE | The same "EffBBR" resource load through `GetSpellResrefEffects` plus `AddEffect`/`PlaySound`; the class-level and natural-immunities tests alone are cheap but are only the gate. |
| 0x4A5E50 | CGameEffectCalm::ApplyEffect | NEEDS-STATE | The body is four `CGameEffectList::RemoveAllOfType` sweeps over the sprite's equipped and timed lists, and the fix this row records is which list each sweep targets — an original-constructed sprite's effect lists (R10a). |
| 0x4A5EF0 | CGameEffectSlipperyMind::OnRemove (opcode 445) | NEEDS-STATE | Needs the base `CheckSave` (game, feats, class levels), `CAIObjectType::Set`/`SetAIType`, `DisplayStringRef`, the sprite's portrait-icon list and a `CreateEffectRemoveAllOfType` + `CMessageAddEffect` through the handler. |
| 0x4A6220 | CGameEffectCharm/IcewindCGameEffectDominate OnAddSpecific (slot +0x10) | SKIP | Two constant stores (`m_numDice = m_diceSize = -1`, +0x34/+0x38); already pinned by `tests/test_effects_save.cpp` `[checksave]` and by the ICF-shared vtable slot, so an oracle call adds no evidence. |
| 0x4A6230 | CGameEffectCharm::ApplyEffect (opcode 5) | NEEDS-STATE | Needs the object array's `GetShare` for the source, `GetCharacterPortraitNum`, `sub_761650`/`sub_763150`, `CAIObjectType` copies, a `DecodeEffect` + `CMessageAddEffect` for Slippery Mind and the sprite's `SetAIType` virtual. |
| 0x4A69E0 | CGameEffectCHR::ApplyEffect (opcode 6) | CASEABLE | Pure base/derived/bonus stat math: three modes × permanent/temporary, the non-cumulative `field_13C` excess rule and the 1..40 clamps, no callees. |
| 0x4A7000 | CGameEffectColorTintSolid::ApplyEffect (opcode 51) | CASEABLE | The 17-entry range walk (the loop whose missing `range++` added CColorEffects forever), the tint extraction `m_effectAmount >> 8` and `m_hasColorEffects` are fields; `SetColorEffect` is a virtual a fake animation vtable records and the color effects land in `m_appliedColorEffects`. |
| 0x4A71B0 | CGameEffectColorLightSolid::ApplyEffect (opcode 52) | CASEABLE | Identical to 0x4A7000 with effect type 2 and the 0x8A8F28 table; the same missing pointer advance was fixed, and the same fixture pins "one color effect per range". |
| 0x4A7900 | CGameEffectDamage::ApplyEffect (opcode 12) | REPLAY | The 37-callee damage pipeline (difficulty bonus, tortoise shell, resistances, attacker feats, sounds, blood, death effect, feedback) is only meaningful in a running fight; `first_fight` pins the goblin's hit points 4 → 0 by `fight_done`, the party's hp at `engaged` and its morale at the fight checkpoints. |
| 0x4A9B50 | CGameEffectDamage::OnAddSpecific (slot +0x10) | NEEDS-STATE | Object-array source share, the target's +0x58C bit 0x200000 + `sub_6F50A0`, and two HitBy/AttackedBy `CMessageSetTrigger`s through the handler; `first_fight` reaches it (Probe's melee damage), but the dump carries none of those writes — the melee "Attacked" auto-pause comes from `CGameSprite::Swing`'s own trigger, not from here. |
| 0x4A9E30 | CGameEffectDamage::CheckSave (slot +0x18) | NEEDS-STATE | Mirror images/iron skins walk the sprite's timed and equipped lists, then evasion/improved evasion need the base `CheckSave` (game, feats, armour items) and the FEEDBACK_EFFECTSEVADED item/spell names; no scenario makes a saving-throw damage. |
| 0x4AB510 | CGameEffectDeath::ApplyEffect (opcode 13) | REPLAY | Hundreds of engine calls (area and allies, messages, inventory drop, animations, morale, summon table, shatter); `first_fight` kills a goblin and its checkpoints pin that creature's hp 0, max_hp and the effect counts. |
| 0x4AD3C0 | CGameEffectDeath::OnAddSpecific (slot +0x10) | REPLAY | Needs the live area/object array and the handler for the Killed/Die/Died triggers and the `_DEAD` global; `first_fight` reaches it on the goblin's death and its Killed trigger is what awards the party's xp, pinned 0 → 37 between `engaged` and `fight_done`. |
| 0x4AE200 | CGameEffectHeal::ApplyEffect (opcode 17) | CASEABLE | Dice with the temp-stat luck plus the mode writes and their clamps are stat math; with a non-party sprite (portrait num -1) the healed-amount display and `UpdatePortrait` are no-ops, leaving the raise-dead and rule-table arms as the only excluded paths. |
| 0x4AE7C0 | CGameEffectHitPoints::ApplyEffect (opcode 18) | CASEABLE | Dice (rand with `m_tempStats.m_nLuck`) into `m_effectAmount`, then the mode 0/1/2/3/5 writes and the "dead sprite" early-out on two `m_tempStats.m_generalState` masks; no callees beyond `UtilRandInt`. |
| 0x4AED10 | CGameEffectInvisible::ApplyEffect (opcode 20) | NEEDS-STATE | The temporary arms (the game's normal case) call `AddPortraitIcon` (sprite portrait-icon list + the game's `UpdatePortrait`) and mode 1 asks `IcewindMisc::IsEnemyNearby` over the live area; only the permanent state-bit stores are fields. |
| 0x4AEF50 | CGameEffectLore::ApplyEffect (opcode 21) | CASEABLE | Skill 8 (Knowledge (Arcana)) math on `m_baseStats.m_skills`/`m_bonusStats.m_nSkills`/`m_derivedStats.m_nSkills` with the 0..100 clamp, plus `InControl` (a `g_pChitin` network read) setting `m_bSendSpriteUpdate`. |
| 0x4AF0B0 | CGameEffectSkillAlchemy::ApplyEffect (opcode 61) | CASEABLE | The same body as 0x4AEF50 on skill 0 (Alchemy); same fixture and comparison. |
| 0x4AF210 | CGameEffectLuck::ApplyEffect (opcode 22) | CASEABLE | Three modes on `m_luckBase`/`m_nLuck`/`m_bonusStats.m_nLuck` with the -20..20 clamps and the mode-1 unsigned-byte quirk (a negative amount becomes +20). |
| 0x4AF610 | CGameEffectPoison::ApplyEffect (opcode 25) | NEEDS-STATE | Builds a `CPersistantEffect84C420` into the sprite's `m_cRegeneratedPersistantEffectList`, adds a portrait icon and feedback, and mode 8 posts a CON-change `CMessageAddEffect`. |
| 0x4B0200 | CGameEffectResistFire::ApplyEffect (opcode 30) | CASEABLE | Three modes on the base/derived/bonus fire resistance with 0..100 clamps; the SHORT casts this row records (temporary add, permanent percentage) are exactly the values a case pins. |
| 0x4B0490 | CGameEffectResurrect::ApplyEffect (opcode 32) | NEEDS-STATE | Commoner-animation jump tables, dead-state and effect-416 removal, area transfer (`GetNearestOpenSquare`/`AddToArea`), `UnequipAll`/`EquipAll` and the portrait panel. |
| 0x4B1700 | CGameEffectSparkle::ApplyEffect (opcode 41) | NEEDS-STATE | Allocates `CGameObject84D624` explosions/showers and `AddToArea`s them in the sprite's area, with the fx rect from the animation; also needs the `sub_756770` source offset that is still a TODO. |
| 0x4B1960 | CGameEffectSpellMemorizationMage::ApplyEffect (opcode 42) | CASEABLE | Ported; walks the BARD grouped list `CDerivedStats::sub_447B00` returns for BARD/SORCERER/WIZARD, and `AddKnownSpell`s every memorised entry the `m_dwFlags` bit selects into the sprite's grouped list via the game's `m_spells` (+0x4BF8). The fixture is #203's game-block recipe plus a hand-filled grouped list on both sides; the SORCERER/WIZARD blocks first assign the sprite's own class list over the walked list (0x444D10's destination), which the case pins. |
| 0x4B2070 | CGameEffectStoneToFlesh::ApplyEffect (opcode 43) | NEEDS-STATE | Needs the stone-death state, a permanent Raise Dead by message when in control, portrait-icon 71 removal, `CMessageSetDialogResRef` and `CMessageVisibilityMapMove`. |
| 0x4B2900 | CGameEffectDispelInvisible::ApplyEffect / CGameEffectVisible::ApplyEffect (opcode 47) | CASEABLE | Both bodies only clear STATE_INVISIBLE/STATE_IMPROVEDINVISIBILITY in the base and derived states and `RemoveAllOfType` the invisibility effects from both lists; with empty hand-built lists that sweep is an honest no-op and the NONDETECTION gate + `m_done` pin. |
| 0x4B2D20 | CGameEffectBaseAttackBonus::ApplyEffect (opcode 54) | CASEABLE | Three modes with the 1..40 clamps on `m_attackBase` (signed char) and `m_nTHAC0`, no callees. |
| 0x4B2F10 | CGameEffectSlay::ApplyEffect (opcode 55) | CASEABLE | Reads the cut-scene flag (game block), the sprite's 0x20000 base flag and the AI type, then builds a Death effect and hands it to the virtual `AddEffect`; the mode 2–8 amount matching incl. the alignment axes is all fixture-able (the stub records the effect for a field compare). |
| 0x4B31D0 | CGameEffectAnimationChange::ApplyEffect (opcode 53) | NEEDS-STATE | After the animation-type store it rebuilds the animation, removes/adds the sprite in the area's path search on both sides, unequips/equips all, `JumpToPoint`/`SetIdleSequence` and posts `CMessageDropPath`. |
| 0x4B41A0 | CGameEffectSpellMemoizationCleric::ApplyEffect (opcode 62) | CASEABLE | Ported; the same shape with CLERIC/DRUID/PALADIN/RANGER off the CLERIC grouped list, and the same per-block assignment of the sprite's own class list over the walked list. Same fixture as opcode 42. |
| 0x4B4BD0 | CGameEffectSkillUnsummon::ApplyEffect (opcode 68) | NEEDS-STATE | The `Icewind586B70` singleton's summon table (`sub_586DC0`) plus a `CMessage89` through the handler and `m_removeFromArea`; only the portrait-num check is cheap. |
| 0x4B4D00 | CGameEffectSexChange::ApplyEffect (opcode 71) | NEEDS-STATE | After the three object-type gender swaps it rebuilds the animation, re-equips everything and sends `CMessageAnimationChange`; the swaps alone are not the body. |
| 0x4B65B0 | CGameEffectRegeneration::OnAddSpecific (slot +0x10) | CASEABLE | World-timer read (game +0x1B78) + the sprite's base hit points + two effect fields; the mode-0 (`amount*15`) and mode-1 (`hp*amount/100`) caps and the signed `>=` compares are pure arithmetic. |
| 0x4B6620 | CGameEffectRegeneration::ApplyEffect | REPLAY | Reads only its own effect fields, but updates the live game's portrait list (`CInfGame::UpdatePortrait`, the portrait-icon `CPtrList` at 0x2A) and the sprite's persistant-effect list on the game clock. **Landed in `scenarios/spell_effects.txt`:** a chargen wizard with INT 18/CON 16 casts SPWI620 via `ADDSPELL("WIZARD",10)` (178-entry list, thirteen F12 page-downs and F8 on entry 136); `regen_hurt` (7722) has the goblin's hit at 6/7 hp and `healed` (8309) has the tick back at 7/7. Compare: 45/45 checkpoints, 276/276 periodic dumps, 0 failures (`replay-runs/r8b-spell`; three boundary `explored_count` frames waived). Measurements in `docs/evidence/4B6620.md`; the item route stays closed (both DropItem overloads test itemFlags 0x4). |
| 0x4B7770 | CGameEffectLevel::ApplyEffect | CASEABLE | Pure field math over the sprite's base/bonus/derived class levels — its four callees are field helpers (`GetClassLevel`/`SetClassLevel` are plain load/store) — so hand-built effect and zeroed sprite blocks pin every mode and clamp arm. |
| 0x4B81B0 | CGameEffectCreateWeapon::ApplyEffect | NEEDS-STATE | CItem(m_res)` through the ITM key table, the DECASTA feedback through TLK/`DisplayText`, `DecodeEffect` and `CInfButtonArray`/`SelectWeaponAbility` on a live sprite; a case cannot load ITM data and the replay dump has no weapon-slot state. |
| 0x4B8580 | CGameEffectDestroyWeapon::ApplyEffect | NEEDS-STATE | Walks the live sprite's 51 equipment slots and calls `CItem::Unequip`, `CInfGame::AddDisposableItem`, `CMessageSpriteEquipment`, `EquipMostDamagingMelee` and `EFF_M02` sound; no dumped field exposes equipment. |
| 0x4B8BE0 | CGameEffectCreateItem::ApplyEffect | NEEDS-STATE | FindKey` ITM + `CItem` ctor + slot scan + delayed Destroy Item effect; resources are outside the fixture and inventory is not in the replay dump. |
| 0x4B8E70 | CGameEffectReplaceItem::ApplyEffect | NEEDS-STATE | Same ITM/`CItem`/equip path (slot `m_effectAmount`, unequip+delete+equip, delayed Destroy Item); not observable. |
| 0x4B9010 | CGameEffectDestroyItem::ApplyEffect | NEEDS-STATE | CItem::Unequip` + `AddDisposableItem` + the inlined quick-item button update; same resource/inventory blockers. |
| 0x4B92E0 | CGameEffectTeleport::ApplyEffect | NEEDS-STATE | Modes 1/3 jump two live sprites and re-place them on the area's search map (`JumpToPoint`/`RemoveObject`, `GetDeny` shares); a case cannot build an area and no recorded scenario reaches opcode 124. |
| 0x4B9AA0 | CGameEffectFeatCleave::ApplyEffect | REPLAY | Live area vis-probe over the terrain table plus `CAIObjectType::GetEnemyOf`, `FeedBack`, `CMessageSetSequence` and the AI action queue; `cleave` drives it on the imported sorcerer fixture with Cleave + Power Attack + STR 18: the first kill at frame 4640, the cleave's extra Attack action kills the next goblin by frame 4700 (the no-Cleave control only reaches it at 4830), two more goblins fall by 4860; compare green. |
| 0x4B9EB0 | CGameEffectFindFamiliar::ApplyEffect | NEEDS-STATE | No issuer in shipped data: effectID 192 appears in no SPL (all 785 decoded) and no ITM (all 2,744), every CRE V2.2 (1,618) carries an effect-list count of 0, and ACTION.IDS' effect-naming actions (289-291) name a projectile, not an opcode. The class cannot be dispatched by this game's content, so the row stays read-only on that measured proof (`docs/evidence/4B9EB0.md`); the survey's earlier "a replay would settle it" premise is corrected here. |
| 0x4BAFC0 | CGameEffectNon_CumulativeLuck::ApplyEffect | CASEABLE | One signed add to the sprite's derived luck; zeroed effect+sprite blocks pin the exe's `movsx` on the amount's low byte for negative amounts (the port's unit test only pins our side). |
| 0x4BB110 | CGameEffectPolymorph::ApplyEffect | NEEDS-STATE | Loads a CRE (`CCreatureFile`/key table), constructs a `CGameSprite`, swaps animation objects, re-places on the search map and copies stats; the dump records neither the animation nor the copied STR/DEX/CON/AC/resistances. |
| 0x4BB920 | CGameEffectRemoveCurse::ApplyEffect | NEEDS-STATE | Item flag-0x10 scan, `Unequip`/pack slot/`PutItemGround`, the quick-list checks and `CMessageSpriteEquipment`; inventory is outside the fixture and the dump. |
| 0x4BBCB0 | CGameEffectVisualSpellHit::ApplyEffect | NEEDS-STATE | Builds `CProjectile84DFA4`/`CProjectileShaft`/door projectiles and fires them through the engine projector with `CMessageFireProjectile`; a case has no projector and the frame dump has no projectile state (the dangling WSO `dump-4BBCB0` fixture is not buildable in the oracle runner). |
| 0x4BC8C0 | CGameEffectLearnSpell::ApplyEffect | NEEDS-STATE | INTMOD.2DA can be hand-built, but the spell's level comes from the loaded game's `CInfGame::m_spellsByClass` (`CResSpell` objects from the key table) and the learned-spell lists are not in the replay dump. |
| 0x4BD050 | CGameEffectReplaceSelf::ApplyEffect | NEEDS-STATE | Needs a CRE load, a new `CGameSprite` and `AddToArea`; the vanilla spells using it name CREs CHITIN.KEY does not list, so in shipped content it only ends. |
| 0x4BE000 | CGameEffectAddInnateAbility::ApplyEffect | NEEDS-STATE | FindKey` SPL + `AddSpecialAbility` + the game's shapeshift list; SPLs cannot be loaded and the special-ability lists are not in the replay dump. |
| 0x4BE2A0 | CGameEffectApplyEffect::ApplyEffect | NEEDS-STATE | Loads the EFF named by `m_res` through the key table and hands it to the sprite's virtual `AddEffect`; the vanilla data has no EFF files, so the branch is mod-only and a scenario cannot reach it. |
| 0x4BE9A0 | CGameEffectApplyEffectEquipItem::ApplyEffect | CASEABLE | A new `CImmunitiesItemEquip` appended to the derived stats' `field_290` list; with an empty `m_res2` no key lookup happens, so the append, its -1 error and the NULL effect pin on both sides. |
| 0x4BEB60 | CGameEffectApplyEffectEquipItemType::ApplyEffect | CASEABLE | Same append to `field_2AC` with `m_type = m_dwFlags` and `m_error = m_effectAmount`; an empty `m_res` makes the EFF decode a no-op. |
| 0x4BFE20 | CGameEffectImmunitySpell::ApplyEffect | CASEABLE | Mode 0's `Evaluate` returns FALSE and `m_secondaryType == 0` skips the TLK feedback, leaving the resource-immunities insert and the `m_done` decisions — the fields the WSO delta disputes — hand-buildable on both sides. |
| 0x4C0250 | CGameEffectStoneSkins::ApplyEffect | REPLAY | Virtual `FeedBack`/`AddPortraitIcon`/`SetColorRange` plus the damage-reduction list and natural-immunity set on a live sprite. **Landed in `scenarios/spell_effects.txt`:** the same wizard arms SPWI408 from `ADDSPELL("WIZARD",10)` (entry 86, eight F12 page-downs and F8) and clicks the goblin at 447,210; `stoneskin` (8189) has `world.enemy_creatures[id=1179666].timed_effects` 0 -> 1 with the caster at 6 hp, and `healed` (8309) keeps the goblin at 4 hp / 1 timed effect with the caster 7/7. Compare: 45/45 checkpoints, 276/276 periodic dumps, 0 failures (`replay-runs/r8b-spell`). Measurements in `docs/evidence/4C0250.md`. |
| 0x4C08E0 | CGameEffectList::RemoveAllOfType | CASEABLE | An effect-list walk whose only state is the list and `CGameEffect` fields; the exe's MFC `AddTail` vs our list, fake `OnRemove`/dtor vtables, and a probe whose `m_dwFlags != m_effectAmount` settles the +0x1C filter question the WSO delta leaves open. |
| 0x4C36C0 | CGameEffectDisguise::ApplyEffect | NEEDS-STATE | Animation-object swap, search-map remove/add, `EquipAll` and the area re-place on a live sprite; the dump records none of it. |
| 0x4C3AA0 | CGameEffectDisguise::~CGameEffectDisguise | NEEDS-STATE | The restore's only site: it needs the sprite share from `m_sourceID`, its animation object, the search map and `EquipAll` — the same live-sprite blocker as 0x4C36C0. |
| 0x55DEB0 | IcewindCGameEffectBeltynsBurningBlood::ApplyEffect | REPLAY | Copies + an object-array share + virtual `AddEffect` of the damage/berserk/icon/string effects; a save-based cast observes hp and `general_state` (berserk) round by round. |
| 0x55E130 | IcewindCGameEffectCastingGlow::ApplyEffect | NEEDS-STATE | Direct pGame world-timer deref, per-school `CProjectile850F9C` construction, `CMessageFireProjectile` and `Fire` through the projector; a case cannot build the message handler/projector and the dump has no projectile type. |
| 0x55ECF0 | CGameEffectNon_CumulativeAid::OnRemove | NEEDS-STATE | Only `CResRef("EFF_E03")` + `CGameEffect::PlaySound`, i.e. a `CMessagePlaySoundRef` through the message handler and a `CSound` on the area's channel; no audio or message handler in a case. |
| 0x55F260 | IcewindCGameEffectVampiricTouch::ApplyEffect | REPLAY | Dice rolls, a `GetDeny` share, damage/feedback and a `CMessageAddEffect` to the source; a cast scenario observes both sprites' hp. |
| 0x55F6D0 | IcewindCGameEffectSummon::~IcewindCGameEffectSummon | SKIP | Compiler-generated scalar deleting dtor (vtable slot +0x00); its out-of-line body only resets the vtable and destroys the `CSound`, done by our member/base chain — pinned by the vtable slot test and audit. |
| 0x55F710 | IcewindCGameEffectSummon::ApplyEffect | REPLAY | `scenarios/summon.txt`: the chargen sorcerer casts Summon Monster I (SPWI124, opcode 410 -> this class with `field_190` 1) on AR1000's deck; `world.creatures` 36 -> 37 with the spawned sprite id 7274614 (hp 12, `timed_effects` 1), and `rng_state`/`ai_rng_state` agree at every checkpoint, so the probability roll and the dice agree too. 31/31 checkpoints, 302/302 frame dumps. |
| 0x55F930 | IcewindCGameEffectSummon::PlayGroupVFX | REPLAY | Ran by the same cast: `m_dwFlags` 1 selects jump-table case 1 (vfx 0x120), so the closing call decodes projectile 0x121 and fires it at the summoned sprite. The dump has no projectile/visual field, so the replay's witness is the completed ApplyEffect inside the green compare (31/31 checkpoints, 302/302 frame dumps). |
| 0x55FA10 | IcewindCGameEffectSummon::AddSummonVisualHit | REPLAY | The spawned sprite's `timed_effects` count is 1 at both `summon` (frame 2909) and `summon_settled` (frame 3029) - the visual spell-hit effect this body adds to its timed list. 31/31 checkpoints, 302/302 frame dumps. |
| 0x55FAD0 | IcewindCGameEffectSummon::SpawnFromResRef | REPLAY | The cast adds exactly one sprite to AR1000 (`world.creatures` 36 -> 37): the CRE the resref names (00sDog / 00sBeetl / 00sGobln) with its hit points, placed by `AddToArea`, ally arm taken (`AddCharacterToAllies`, EA_ALLY) for the good caster, and the CMessageAddSummonLink drained by the AI thread. 31/31 checkpoints, 302/302 frame dumps. |
| 0x560140 | IcewindCGameEffectSummon::ResolveSourceSprite | REPLAY | Runs first on every summon ApplyEffect (`call [vtable+0x28]`): the recorded cast completes and spawns, so the share/release path executes. The dump cannot distinguish a failed resolve (the fallback is the affected sprite, the caster here) and the SHARED/DENIED retry is unreachable on THREAD_ASYNCH; the replay witnesses the call path. 31/31 checkpoints, 302/302 frame dumps. |
| 0x5601E0 | IcewindCGameEffectVisualSpellHit::ApplyEffect | NEEDS-STATE | Area-gated: decodes the spell-hit projectile, queues `CMessageFireProjectile` and fires it at the sprite; no projector in a case and no projectile state in the dump. |
| 0x563A20 | IcewindCGameEffectRemoveEffectOfResource::ApplyEffect | CASEABLE | Walks the sprite's two effect lists comparing lowercased source resrefs; only list nodes and effect fields are involved, so both sides' lists can be built and the survivors compared. |
| 0x563D30 | IcewindCGameEffectSalamanderAura::ApplyEffect | NEEDS-STATE | Builds a 0x65E `CProjectileArea` (type 100), adds the immunity/damage effects and fires it into the sprite's area; needs the projector/area and salamander content the scenarios do not reach. |
| 0x563F70 | IcewindCGameEffectUmberHulkGaze::ApplyEffect | NEEDS-STATE | CProjectileArea` (275) `TargetEnemy` over the area's enemies + `Fire`; same projector/area blocker and no umber hulk in the recorded content. |
| 0x564200 | IcewindCGameEffectImmunityToResource::ApplyEffect | CASEABLE | Mode 0 (and the empty-res `m_done`) only inserts `m_res` into the derived stats' resource immunities; a hand-built std::set and effect pin the WSO-disputed tail without any engine call. |
| 0x564460 | CGameEffect_opcode_260_2 | NEEDS-STATE | The whole body is `CGameSprite::sub_75F3D0(1)`, which needs a live area object marker, the area search grid and the sprite's animation (`GetPersonalSpace`); no hand-built sprite answers that and no AR1000 script applies opcode 260. |
| 0x5644D0 | CGameEffect_opcode_261_2 | CASEABLE | One inlined `std::set::insert` into `m_naturalImmunities` (`m_dwFlags`); both derived-stat blocks are constructible, so the insert grows the set by one. |
| 0x564580 | IcewindCGameEffectDominate::OnRemove | CASEABLE | Only reads the sprite id and clears the matching entry of the 6-entry `Icewind586B70` registry; the singleton pointer (0x8E6400) and its ctor (0x586B70) are trivial to hand-build on both sides. |
| 0x5645A0 | IcewindCGameEffectDominate::ApplyEffect | NEEDS-STATE | Object-array shares of the source, portrait lookups, the summon registry, `CAIObjectType`/`CAIAction`, `ClearActions`/`DropPath`, the timed list and a `CMessage95` post; charm is also not reachable in the start area. |
| 0x56485D | IcewindCGameEffectDominate inline CMessage95 construction | SKIP | An inlined call site, not a function; its store order is pinned by the out-of-line `CMessage95` ctor (0x4F6B80) and the linked message test. |
| 0x564D40 | CGameEffect_opcode_264_2 | CASEABLE | The copy loop (one copy per further round, 70*round delay, amount 0, duration type 4, same caster level) and the no-source `m_done` path are effect fields plus a stubbed `AddEffect`; only the `CProjectileArea850078` arm needs the spell resource and the area. |
| 0x564F80 | CGameEffect_opcode_449_2 | CASEABLE | Same shape as 264 (70*round copies, no-source done path); the `CProjectileArea850114` arm needs a live area and the SPL. |
| 0x5651A0 | CGameEffect_opcode_265_2 | CASEABLE | Copy loop (3*round delay, no caster-level stamp) and the no-source done path; the `CProjectileArea8504BC` arm (radius 75, level 1) needs the area. |
| 0x565CB0 | CGameEffect_opcode_278_2 | CASEABLE | Spell-state and visual-effect bits, a portrait icon and a `CPersistantEffect84C4D4` add-tail with `m_special`; the one colour glow needs a fake animation vtable (single slot). |
| 0x565E50 | CGameEffect_opcode_279_2 | NEEDS-STATE | Type 1 only sets a spell state; the real arm walks the area's vertical lists, resolves sprite shares, equips a melee weapon and rolls `rand()` for a berserk, and its writes (field_562C, equipment) are not in the replay dump. |
| 0x566080 | CGameEffect_opcode_280_2 | NEEDS-STATE | Needs a turner share (`m_numDice`), the object array, rule tables and `rand()` for the turn roll, plus an undead target; AR1000 has no undead and the turner's share cannot be fabricated honestly. |
| 0x5663F0 | CGameEffect_opcode_281_2 | CASEABLE | The 7-tick copy (two dice fewer, save 8) and the queued damage effect are effect fields plus a stubbed `AddEffect`; the source share is one fabricated object-array entry. |
| 0x566520 | CGameEffect_opcode_283_2 | CASEABLE | Reads only the sprite id and posts a `CMessageFloatText`; that message is BROADCAST, so it lands in the hand-built handler's list and its class/ids/strRef/bSpell and `m_done` can be compared. |
| 0x566580 | CGameEffect_opcode_284_2 | CASEABLE | The race/level chance ladder and its `rand()%100` draw are plain field math; the destroy branch needs the source entry in a fabricated object array and the two queued `CMessageAddEffect` payloads read from the handler. |
| 0x5667C0 | CGameEffect_opcode_286_2 | NEEDS-STATE | Fetches a TLK string and draws it on the world screen with `DisplayText`; the dump carries no screen text and only the lookup's rand draw would be visible, so the row's own output cannot be reached/observed. |
| 0x566960 | CGameEffect_opcode_291_2 | CASEABLE | The golem/tanar'ri chance plus two `rand()` draws and the queued damage/death effects; needs the target registered in a fabricated object array and the handler's queued messages. |
| 0x566BA0 | CGameEffect_opcode_292_2 | REPLAY | Already exercised by the chargen Accept in a live game and replay-verified through `world_entry` (the party_formation ai_rng_state matches); flip the kind to replay with the scenario cited. |
| 0x566C20 | CGameEffect_opcode_293_2 | NEEDS-STATE | Builds a 0x334-byte `CProjectile850DDC` cone with SpIn164's decoded effects and fires it into the area; the beholder content is unreachable and the SPL decode needs the real resource manager. |
| 0x566E10 | CGameEffect_opcode_294_2 | NEEDS-STATE | Harpy Wail's `CProjectileArea`, "EFF_P111" sound and SpIn166 effects need a live area and the resource manager; no harpy is reachable. |
| 0x567040 | CGameEffect_opcode_295_2 | NEEDS-STATE | Jackalwere Gaze's re-queued copy, display-string effect and SpIn179 projectile; no jackalwere is reachable and the SPL decode needs the game data. |
| 0x567230 | CGameEffect_opcode_296_2 | CASEABLE | The body only touches the game's `CVariableHash` (ctor 0x54FB40, constructible on both sides) and posts a `CMessageSetVariable`, which is BROADCAST_FORCED and therefore queues. |
| 0x567450 | IcewindCGameEffectHopelessness::ApplyEffect | CASEABLE | Spell-state bit, `STATE_HELPLESS`, `field_9D15` and one portrait icon; the `DisplayStringRef` arm is skipped with `m_secondaryType` 0. |
| 0x5675E0 | CGameEffect_opcode_402_2 | CASEABLE | The 0x568768 jump-table gate (races/general type/spell states/hit points/summoned bit/source compares) is all sprite field math and `m_done`; only the trailing effect-add arm needs the spell res and the source. |
| 0x568930 | IcewindCGameEffectArmorOfFaith::ApplyEffect | CASEABLE | Spell-state bit, eight resistance increments and one portrait icon: pure derived stats. |
| 0x568A00 | IcewindCGameEffectNausea::ApplyEffect | CASEABLE | Both flag arms are general-state/spell-state/stat writes and one portrait icon; seed `m_nSequence` = SEQ_SLEEP so `SetSequence` is skipped and `m_secondaryType` 0 to skip the add-effect arm. |
| 0x568D00 | CGameEffect_opcode_406_2 | CASEABLE | Spell states, two visual-effect bits, a portrait icon and a when-struck entry pushed onto the ctor-built list; the colour arms nothing else touches when `m_secondaryType` is 0. |
| 0x569090 | CGameEffect_opcode_407_2 | CASEABLE | Spell-state bit, portrait icon and one natural-immunity insert; the immunity set is constructed on both sides. |
| 0x5692D0 | CGameEffect_opcode_413_2 | CASEABLE | Two bitset writes plus three alias bits, nothing else read; cheapest row in the part (the body was ported earlier under the 0x569320 comment). |
| 0x569470 | CGameEffect_opcode_417_2 | CASEABLE | Types 1/3 build a `CPersistantEffect84C4B4` (with the type-3 set insert) and add it to the regenerated list, and the default arm does nothing; types 0/2 need the object array, the SPL and the area. |
| 0x569A30 | CGameEffect_opcode_416_2 | CASEABLE | Portrait icon plus one `CPersistantEffect84C420` with the per-type period/amount add-tailed to the regenerated list; the game-time stamp is skipped with `m_secondaryType` 0 and the assert arm is a documented deviation. |
| 0x56A230 | CGameEffect_opcode_426_2 | CASEABLE | About thirty scalar writes (resists, magic resist, saves, stone skins, immunity-level BOOLs, visual bit), six natural-immunity inserts and two colour effects; the animation needs one stubbed vtable slot. |
| 0x56A5A0 | CGameEffect_opcode_429_2 | CASEABLE | One `CWhenStruckEntry` (source res, res, caster level, target) pushed onto the derived-stats list; nothing else is read. |
| 0x56A730 | CGameEffect_opcode_430_2 | NEEDS-STATE | DecodeProjectile` (0x51EAF0), the spell res' effects and `Fire(area)` are the whole body; needs a live area and the resource manager and no start-area spell/item carries opcode 430. |
| 0x56AC20 | CGameEffect_opcode_434_2 | CASEABLE | Builds a `CPersistantEffect84C4C4` (15*amount period, duration 0 for duration type 1, source id/resref) and add-tails it; every input is an effect field. |
| 0x56ADC0 | CGameEffect_opcode_436_2 | CASEABLE | Builds a `CDamageReduction` (5*flags when amount 0, six damage types) and pushes it; the `m_effectAmount != 0` arm is the documented M3-8 deviation (0x7FFFFFFF vs the original's sprite-pointer amount), so the case covers the deterministic arm. |
| 0x56AF80 | CGameEffect_opcode_443_2 | CASEABLE | Builds a `CDamageReduction(10, m_dwFlags)` with two damage types and pushes it; one effect field read. |
| 0x56B240 | CGameEffect_opcode_447_2 | CASEABLE | With the diseased bit it removes nine effect classes, then walks the timed list through `sub_56B340` (pure effect/sprite fields); the portrait refresh is a no-op with a zeroed game block. |
| 0x56B520 | IcewindCGameEffectGlobeOfInvulnerability::ApplyEffect | CASEABLE | Spell-state bit, visual-effect bit, three/four immunity-level BOOLs and one portrait icon per flag arm; the assertion arm is unreachable by construction. |

## Rows — `CGameSprite*` (117)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x45EDE0 | CGameSprite_SetGlobal | SKIP | Decided in the WSO import wave by its frida dump case `dump-45EDE0` (b022, measured frida, side ours) — our full body (variable message broadcast + SetGlobalRandom re-derivation + the LOCALS type gate) beat the fork's; also exercised by `tests/test_ai.cpp` `[ai][data]` SetGlobal. |
| 0x460300 | CGameSprite_B3AUTO_00460300 | SKIP | CGameAIBase::IncrementGlobal` — decided by WSO frida `dump-460300` (b022, side ours); also covered by `tests/test_ai.cpp` IncrementGlobal/IncrementGlobalOnce. |
| 0x462910 | CGameSprite_B3AUTO_00462910 | NEEDS-STATE | SetGlobalTimer`: the stored value is `specifics*15 + m_worldTime` (game+0x1B78) written into the game's GLOBAL `CVariableHash` (game+0x47FC) and broadcast as a `CMessageSetVariable`; the timer value only ever lives in that hash/script engine, so neither a zeroed game block (the hash is constructed inside `CInfGame`) nor any replay checkpoint can observe it. |
| 0x4637B0 | CGameSprite_ClearAllActions | SKIP | Really `CGameAIBase::ClearAllActions`; GLM emu case `tools/emu/cases/c4637b0.py` exists and measured it (9 EQUAL + 4 documented DIFFs that are only the message heap payload/pointer representation), and 0x4637B0 is in emu batch B5 (`docs/survey-203-emu-3.md`). |
| 0x466220 | CGameSprite_OpenDoor | NEEDS-STATE | CGameAIBase::OpenDoor` needs a real `CGameDoor` shared through the live `CGameObjectArray` (`GetDeny`) and the message handler; action 143 arrives from the AI/script action queue — a party door click goes `CGameSprite::HandleClick` (0x75ACB0) → `CGameDoor::ToggleDoor`, so no existing scenario executes this arm. |
| 0x4664E0 | CGameSprite_CloseDoor | NEEDS-STATE | CloseDoor` is the action-144 twin of 0x466220 and has the same blockers (door share, message handler); no scenario issues action 144. |
| 0x489680 | CGameSprite_ToggleDoor | REPLAY | Scenario `walk_and_talk` (existing, green): its final door click opens AR1000_Door5 through this function and the `door_open` checkpoint compares `world.doors[].open/locked`; only the AR5004 close-on-creature arm (0x4899A0) is not reached. (Also decided by WSO `dump-489680`, b003, side ours.) |
| 0x4CFF70 | CGameSprite_B3AUTO_004cff70 | SKIP | Really `CGameTrigger::Marshal`; GLM emu case `tools/emu/cases/c4cff70.py` exists (EQUAL apart from the deliberate MarshalPtr pointer-vs-handle DIFF, ruling M1-6), and WSO `dump-4CFF70` (b009, side ours) decided it. |
| 0x588570 | CGameSprite_sub_588570 | SKIP | Decided in the WSO wave by frida `dump-588570` (b019, measured frida, side ours — the quick-button dispatch: leader `GetDeny` loop, switch 1 weapon / 2,4,6 ReadySpell / 3 ReadyItem); needs the live object array, so no case, and it is already measured. |
| 0x5886A0 | CGameSprite_B3AUTO_005886a0 | SKIP | Decided by WSO frida `dump-5886A0` (b019, side ours — the `sub_71A0E0` button-data use under the leader's `GetDeny`); no new case needed. |
| 0x5960E0 | CGameSprite_UpdateTempSelectedWeaponSet | NEEDS-STATE | Copies the group's first member's `m_nWeaponSet` into the button array's `m_nSelectedWeaponSet`; needs `CAIGroup::GetGroupList` and a sprite shared through the live object array, and the written button-array field is not in the replay dump, so even a scenario that reaches it (any action-bar `SetState`) cannot observe it. |
| 0x6F3B80 | CGameSprite::sub_6F3B80 | NEEDS-STATE | The old-area placement helper's only caller is `CBaldurMessage::OnUpdateCharacterSlotReply` (a live multiplayer slot reply: connection established, peer player id, a fetched `MSG_SUBTYPE_PLAYERCHAR_UPDATE_REPLY`), so `world_entry` does not reach it: a probe build at `3c71396e` counted zero entries over the whole scenario (the `[uimisc]` native case logs three), while a probe on `CGameSprite::AddToArea` in the same run logged the party placement the checkpoints compare (72 calls, party id 7143533 at 2414,897). The checkpoints are not evidence for this body; needs a two-client scenario. |
| 0x6F50A0 | CGameSprite_sub_6F50A0 | NEEDS-STATE | On the party's first hit it writes `TEAM_<n>_ENEMY` for every team bit through the game's `CVariableHash` plus one `CMessageSetVariable` per variable; the handler and the hash are live `CInfGame` members and the variables are not in the replay dump. |
| 0x6F5330 | CGameSprite_sub_6F5330 | NEEDS-STATE | Death bookkeeping: reads the area's visible-monster count (area+0x434) and infravision byte (+0x1EE), the host flag of `cNetwork`, and writes `<script>_DEAD`, `KILL_<race>_CNT`, the death/kill variables through the game hash with a message each, plus the 32-byte trimmed `CString` script names; none of that state is constructible from a zeroed block and none is dumped. |
| 0x6FB630 | CGameSprite::AIUpdateFly | NEEDS-STATE | Needs a live sprite's `CGameAnimation` (`GetMoveScale` virtual, slot 0x40) and a running fly action; no scenario flies a party member (only non-party creature hp/effect counts are dumped), and the Catch2 `[ai][data]` test drives ours only. |
| 0x6FBAD0 | CGameSprite::ChangeDirection | REPLAY | Scenario `walk_and_talk` (existing, green): the party's turn on leg 6 exercises the move-scale/world-tick gate (the evidence names frames 2940–2954) and every world checkpoint compares `world.party[].facing` and the action/modal fields. |
| 0x6FC260 | CGameSprite_CompressTime | NEEDS-STATE | The hour-scale arms (intoxication decay, morale walk to 10, the 10000-point heal of wounded Ennelia/Reig/Gerbash) need a single call with a >1-in-game-minute delta — only a rest or a long stall produces that, no scenario rests in the start area, and the search-bitmap/formation effects are not dumped; `tests/test_compress_time.cpp` pins ours. |
| 0x7010A0 | CGameSprite::CanSpeak | CASEABLE | A pure boolean gate over hand-seedable sprite fields (active trio, general state, three spell states, allow-dialog-interrupt, id) plus five game-block fields (`cutScene`, time-stop caster); no live area/resources, nothing written, only the BOOL returned. |
| 0x703700 | CGameSprite::Render | SKIP | Renderer (visibility/fade/dither/tint/animation blit); decided in the WSO wave by `dump-703700` (b004, side ours) and the world_entry/walk_and_talk shots already match after the height-offset fix. |
| 0x704D40 | CGameSprite::RenderPortrait | REPLAY | The rule-2 oracle probe already recorded in the evidence used the existing m3-end `first_fight` capture (39/39 checkpoints, 190/190 periodic dumps) and compared the portrait-panel pixels at five world shots — only the evidence flip remains; the one divergence it found is outside this body (see findings). |
| 0x706C80 | CGameSprite::SetDirection | CASEABLE | No callees at all: reads `m_nDirection`/`m_nSequence`/`m_walkBackwards` and writes `m_nNewDirection`/`m_deltaDirection`/`m_skipDeltaDirection` (and clears `m_walkBackwards`) — a zeroed block per side plus a direction sweep pins the short-way negation and the half-turn arms. |
| 0x707FB0 | CGameSprite::SetTargetFly | NEEDS-STATE | Needs a live sprite's animation (`GetMoveScale` virtual) plus `DropSearchRequest`/`SetSequence` on the real search state; the Catch2 `[ai][data]` test drives ours only and only non-party creature hp/effect counts are dumped, so no scenario observes the fly side. |
| 0x708280 | CGameSprite::StartSpriteEffect | SKIP | Decided in the WSO wave by `dump-708280` (b007, side fork — the case-3 one-line hunk `+0x5102=0/+0x5103=1` was adopted); no other observable. Its unpinned-hunk risk is noted below. |
| 0x708FC0 | CGameSprite::RenderDamageArrow | SKIP | Renderer (locator arrow from `m_nLocatorFeedbackLevel`, viewport/bounds intersection, `LOCATER.BAM`); decided by WSO `dump-708FC0` (b010, side ours). |
| 0x7093E0 | CGameSprite::RenderSpriteEffect | SKIP | Renderer (FX splash/particle cells, clipping and blit flags); decided by WSO `dump-7093E0` (b007, side ours). |
| 0x709B60 | CGameSprite::UpdateSpriteEffect | SKIP | Animation/render (VEF sequence step, particle buffers); decided by WSO `dump-709B60` (b004, side ours) and covered in-tree by `tests/test_combat.cpp` `[combat][data]`. |
| 0x70A810 | CGameSprite_Shatter | SKIP | GLM emu lane owns it: `docs/survey-203-emu-3.md` batch B5 lists 0x70A810 as EMU ("benign pool globals; UtilAssert ×5 + one self-call, all stubbable"); no oracle case should duplicate the emu lane's work. |
| 0x70AFD0 | CGameSprite::Marshal | SKIP | One line, and a sanctioned representation difference: the CRE heap pointer in `m_creatureOffset` is stored as an `iwd2r::MarshalPtr` handle (compat/marshal_ptr.h; ruling M1-6, the 32-bit build overwrites the field the same way); the rest of the body is unchanged — nothing to pin. |
| 0x70B2F0 | CGameSprite::Marshal | REPLAY | Landed in the `save_load` crossload (2026-12-17, seed 1, original on marvin / ours on FW13Cachy): `scenarios/save_load.txt` 12/12 checkpoints and 137/137 periodic dumps match; `tools/savediff.py --scope cre` is green on the two `000000004-Probe Save` folders (1 sprite record, 1 CRE V2.2 block, the 2306-byte `Probe` block this row writes, equal), and the full savediff is also green (ICEWIND2.GAM, AR1000.ARE with 81 unset bytes masked, WORLDMAP.WMP). Details in `docs/evidence/70B2F0.md`. |
| 0x70BEE0 | CGameSprite::Marshal | SKIP | Party-creature Marshal; decided by WSO `dump-70BEE0` (b007, side ours) and pinned in-tree by `tests/test_gam.cpp` (GAM carries the "CRE V2.2" block). |
| 0x70C600 | CGameSprite::Unmarshal | REPLAY | Landed in the `save_load` crossload (2026-12-17, seed 1): `scenarios/pending/load_game.txt` matches 4/4 checkpoints and 22/22 periodic dumps on every pair (each engine loading the other's save and its own), with xp, level, class levels, inventory, skills and facing equal; the 0x340 CSavedGamePartyCreature record Unmarshal reads is equal in `tools/savediff.py` too. The QSLOTS reset arm at the tail is covered by the `loaded`/`loaded_settled` action-bar state. Details in `docs/evidence/70C600.md`. |
| 0x70CF90 | CGameSprite::Unmarshal | SKIP | Decided by WSO `dump-70CF90` (b004, side ours); the version-upgrade arms are also driven by `tests/test_creature_upgrade.cpp` and `tests/test_cre.cpp`. The `CRuleTables::sub_546B60` dependency noted below is gone. |
| 0x714F70 | CGameSprite_GetSpellQuickButtons | SKIP | Decided by WSO `dump-714F70` (b010, side ours — the per-class spell list with the "ability pointer set once" quirk). |
| 0x7155C0 | CGameSprite_GetDomainQuickButtons | SKIP | Decided by WSO `dump-7155C0` (b010, side ours — the cleric domain list over `m_domainSpells`). |
| 0x715BD0 | CGameSprite_GetInnateQuickButtons | SKIP | Decided by WSO `dump-715BD0` (b007, side ours — innate then shapeshift lists with the shared ability pointer). |
| 0x716770 | CGameSprite_B3AUTO_00716770 | NEEDS-STATE | Cleric spontaneous casting from an action-bar click: needs the cleric's spell lists, the spontaneous-casting 2DA table, a memorised spell to consume and the button data; its output (the readied converted spell and the decremented use) is not in the replay dump, and no scenario has a cleric at all (they are fighter/sorcerer). |
| 0x716E80 | CGameSprite_B3AUTO_00716e80 | SKIP | Decided by WSO `dump-716E80` (b011, side ours — the quick item list over slots 0–50 with launcher/type rules). |
| 0x717250 | CGameSprite_B3AUTO_00717250 | SKIP | Byte-identical twin of 0x716E80 in the exe (compared byte for byte in the disassembly); ours calls `sub_716E80`, so its evidence is decided with that row. |
| 0x717FC0 | CGameSprite_B3AUTO_00717fc0 | SKIP | Decided by WSO `dump-717FC0` (b022, side ours — the one-spell feat list, `sub_587DF0`, demand + one `CButtonData` per ability). |
| 0x718390 | CGameSprite_B3AUTO_00718390 | NEEDS-STATE | Fills one `CButtonData` for SPIN108 on an action-bar click: it demands the spell through `CResSpell`/the resource manager (a resource the fixture cannot fake) and the button data it writes is not in the dump. |
| 0x719180 | CGameSprite::ReadySpell(CString) | NEEDS-STATE | Reached only from the keymap block of `CScreenWorld::OnKeyDown` (0x6894A5) with a keymap binding a spell resref (no default binding), the path demands a `CSpell` (resource manager), and the readying's effect — `m_currentUseButton.m_abilityId`/`m_targetType`, icon, cursor mode — is not in the replay dump. |
| 0x71B9C0 | CGameSprite::AddSpecialAbility | NEEDS-STATE | Gated on `g_pChitin->cDimm.m_cKeyTable.FindKey(res, 1006, TRUE)` (CHITIN.KEY-loaded key table); the song/shapeshift/innate lists it mutates are not in the replay dump, so even a replay could not assert the add. |
| 0x71BC60 | CGameSprite::RemoveSpecialAbility | CASEABLE | No key-table gate: the three game lists and the sprite's three spell lists are the hand-built fixtures `oracle/cases/spell_list.cpp`/`inf_game.cpp` already build; `CheckQuickLists(-1,FALSE,FALSE)` early-outs on an empty ally list; compare which list lost the id. |
| 0x71C0C0 | CGameSprite::CheckStatsChange | REPLAY | Landed: the caller range 0x72E759-0x72FB24 is ported (#173 B2, `84a1912f`) and ours calls it at `src/CGameSprite.cpp:17440`, on the same arm the exe takes. `scenarios/record_tour.txt` replays it on both sides and the dump fields cover its writes (`world.party[].hp`/`max_hp` = m_baseStats.m_hitPoints / m_derivedStats.m_nMaxHitPoints; CheckReputation's fallen-class arm writes `game.members[].xp` = m_baseStats.m_xp, and the same member block pins level/class_levels); compare green (`replay-runs/q10-71c0c0`, copy of `jrnl-w9`: 116/116 checkpoints, 406/406 periodic dumps, 0 failures), pinned at `world`/`world_end` (party[0] hp 9/max_hp 9, party[1] 3/3) and the record/inventory/world member blocks. The spell-list maxima, innate uses, saves and m_bLevelUp stay with `tests/test_check_stats_change.cpp`. |
| 0x71D310 | CGameSprite::FindItemPersonal | CASEABLE | The loop reads only `m_equipment.m_items[slot]` and the item's `cResRef` (+0xC) — no ITM load; zeroed original sprite + zeroed CItem blocks and zeroed CGameSprite storage with the same item pointers on ours. |
| 0x71E240 | CGameSprite_Update_Feats | CASEABLE | Eleven resistance/save feat branches plus the Toughness delta are pure `m_baseStats` field math over two hand-seeded feat-word sets; the fourteen `AddSpecialAbility` arms are kept out of the case's inputs (they need the key table). |
| 0x71F480 | CGameSprite::GetLightLevel | REPLAY | Needs a live area (height map via `CGameArea::GetHeightOffset`, area tint) and the video mode's global tint; a scenario that toggles the stealth modal (action → `CGameSprite::Hide` 0x757B40) runs it in-game, the hide outcome shows in later combat (hp) — the level itself is never dumped. |
| 0x71F860 | CGameSprite::ApplyProjectileEffects | REPLAY | Real ammunition/launcher ITMs are demanded and the effects are posted to the message queue/projectile/area sprite lists — not fixture-able; `ranged_fight` drives the ammunition half (a thrown dart: action 3 at range, the dart consumed, the hit goblin's hp 4 -> 1) and the compare is green; the launcher pair (bow + arrows) needs a two-item fixture. |
| 0x71FC00 | CGameSprite::SetModalState | REPLAY | Its state effect is `m_nModalState` (dumped as `world.party[i].modal`); the battle-song arm additionally targets the area's sprite lists and posts one effect message per target (enemy `timed_effects`/`equiped_effects`), and the toolbar update is the click path's `SetCurrAction`; extend `scenarios/action_bar.txt` to press a modal-mode button (search/stealth), the song arm needs a bard CHR. |
| 0x722090 | CGameSprite_GetRaceString | CASEABLE | A static `CString GetRaceString(BYTE)` — a 56-case jump table of literals, no `this`, no globals: sweep all 256 bytes (56 hits, the documented gaps 0x72/0xA9-0xAD/0xAF-0xB0/0xB2/0xB9-0xBE, 0xFF, default→empty) and compare the returned string. |
| 0x722740 | CGameSprite::DropItemFromBag | NEEDS-STATE | Needs a real item-type-58 bag whose contents are read through `CItem::RemoveItemFromBag` (ITM/bag resource via the resource manager), and the replay dump records only the 51 top-level slots — never a bag's contents. |
| 0x722820 | CGameSprite_sub_722820 | NEEDS-STATE | The race/subrace state-bit head is fixture-able (and already driven by tests/test_class_abilities.cpp), but the body always continues into `C2DArray::Load` of the RACESPAB special-abilities file and `AddSpecialAbility` (key table) — a file access no fixture can fake. |
| 0x722D50 | CGameSprite::ApplyClassAbilities | NEEDS-STATE | Class-ability 2DAs, the FA/GA/RA ability lists and the AP arm's `IcewindMisc::GetSpellResrefEffects` (SPELL resource loads) sit behind it; its writes (resist bases, innate lists, monk fields, attacks base) are not in the replay dump, so a replay cannot assert it either. |
| 0x723830 | CGameSprite_B3AUTO_00723830 | CASEABLE | Reads back `CRuleTables::sub_546B60`'s second out-param, clamps its low byte at 5 and stores `m_baseStats.m_numberOfAttacksBase`: a zeroed sprite with the combat.cpp fake-vtable stub for the virtual `GetAIType` (the callee's `GetDerivedStats`/`GetEquipment` are plain CGameSprite calls) + a synthesized BAAT 2DA in the rule tables makes the callee run for real. |
| 0x727B40 | CGameSprite_IsSecondaryWeaponSlotAvailable | NEEDS-STATE | The only non-trivial arm tests the main-hand item's two-handed file flag, and `CItem::GetFlagsFile` (0x4E9BE0) demands the ITM resource — no fixture can fake `pRes->Demand()`; the rest is three trivial slot/boolean cases (and the row runs inside every chargen's `CDerivedStats::Reload`). |
| 0x728F80 | CGameSprite_ExecuteAction | REPLAY | The action dispatcher: `spell_showcase` alone hits it 20,052 times; the checkpoint dumps its own input/output (`world.party[i].action`) and walk_and_talk's dialog/click actions (8, 22/180, 23, 36, 111, 127, 139, 142, 229, 237, 256) are documented in the row. |
| 0x733050 | CGameSprite_AddEffect | REPLAY | Effect opcode filter, the five roll bytes, `CheckAdd`, immediate resolution and the list choice — driven by any added effect; `spell_showcase` hits it 148 times and the dump's enemy `timed_effects`/`equiped_effects` counts are exactly its outcome. Landed in `spell_showcase` 2026-12-15: 391/391 dumps and 81/81 checkpoints match, `ai_rng_state` equal. |
| 0x7337D0 | CGameSprite::ClearAI | SKIP | The row carries no body change: its evidence is a git-diff realignment of an unchanged function (note in the doc); the body is three calls and already runs on every sprite death (`CGameEffectDeath::ApplyEffect` → `ClearAI(FALSE)`), with no dump field of its own. |
| 0x734550 | CGameSprite::HandleEffects | REPLAY | Recomputes the derived stats from the equipped/timed effect lists and retries while a list asks (`m_retry`); `spell_showcase` hits it 251 times and the effect-list counts it consumes/rewrites are dumped per enemy. Landed in `spell_showcase` 2026-12-15: same green compare. |
| 0x734720 | CGameSprite::ComputeWaypoint | CASEABLE | Pure path math: the body never reads `this` — it takes the path array, the index, the delay and the two out-parameters, walks back over the grid squares and writes the interpolated cell; the `move.cpp` pure-point-function pattern (IsVisibleToCaller/GetDirection) is the fixture. |
| 0x7349A0 | CGameSprite::FeedBack | REPLAY | Its only delta is the unsigned compare in the FEEDBACK_ATTACKS path (before it, ours asserted in `GetCharacterSlot` on the first attack): `first_fight` runs it on every melee blow — the assertion/exit is the observable, the feedback text itself is not dumped. |
| 0x737990 | CGameSprite::CheckReputation | NEEDS-STATE | The paladin/ranger fall branch requires `m_derivedStats.m_nReputation < 70`, but no input-driven path lowers reputation in shipped single-player content: a scan of 2,491 BCS + 80 Override scripts and all DLG/ARE resources finds zero action 162/163 records, no CRE has class 155/156 or the `Kill_Innocent` marker (all 1,622 CREs scanned; no placed area creature has those classes), and chargen's `REPSTART.2DA` floor is 8 -> 80, still above 70. Measured in `docs/evidence/737990.md`; the `[gam][data]` test remains the evidence. |
| 0x737EF0 | CGameSprite_Attack | REPLAY | The doc's Rule-2 probe: `first_fight` seed 1 matched 39/39 checkpoints with this body running on both sides through both ExecuteAction call sites (action 3 goblin, action 105 AttackOneRound); hp/action/rand state are dumped. |
| 0x738E70 | CGameSprite_AttackReevaluate | NEEDS-STATE | Action 134 is issued by no shipped script (zero records in the 2,491 BCS scan), and the engine's two issuers cannot fire: the animal-rage state needs opcode 279 with `m_dwFlags` 1 and the only resource carrying opcode 279 (SPPR517) has `m_dwFlags` 0 and is referenced by nothing, while opcode 263 (Dominate) is in no SPL and no ITM. Stays read-only on that proof; the width question is closed by the fix below. |
| 0x739B60 | CGameSprite_Swing | REPLAY | The melee round's frame-by-frame handler, run in `first_fight`'s exchange (same 39/39 match); the blow's damage is dumped as enemy hp and its one framing `rand` shifts `rng_state`. |
| 0x73EA80 | CGameSprite_B3AUTO_0073ea80 | NEEDS-STATE | Action 215 has no issuer: its only caller is ExecuteAction case 215, no engine path constructs `CAIAction(215, ...)`, ACTION.IDS has no 205-228 entry, and all 2,491 shipped BCS plus 80 Override scripts and DLG/ARE scans contain zero action-215 records. Measured in `docs/evidence/73EA80.md`; the Catch2 test remains the evidence. |
| 0x740270 | CGameSprite_Spell | REPLAY | The cast handler behind action 31/191: `first_fight`'s Magic Missile checkpoint and `spell_showcase` (47 hits) drive it; enemy hp and effect counts are dumped. |
| 0x742840 | CGameSprite_SpellPoint | REPLAY | Ground-target cast: the pending `scenarios/pending/chr_druid_cast.txt` already ran it on ours (checkpoints cast2_after/cast_done/fight_done, run 20261103-045832); the batch only has to record the original's expect and compare — the area target-types 4-8 arm stays a TODO (CGameArea 0x46E130). |
| 0x7446F0 | CGameSprite::OneSwing | REPLAY | One melee frame; its idle-sequence compare and its single `rand()%6` draw run in every round of `first_fight` — the draw order is dumped as `rng_state`/`ai_rng_state`, which is what the 39/39 match pins. |
| 0x744C00 | CGameSprite::RunAwayFrom | REPLAY | Actions 29/184 (flee), landed: in `flee`, the fixture override script 00FLEEN issues action 29 when the goblin is in sight; action 29 is the party action at `flee_start`/`flee_step`/`flee_run` (facing turns, position walks 604,926 -> 590,936, hp 35 -> 34). The scenario stops at frame 4671 before the goblin death at 4710 whose main-thread `rng_state` diverges; the far arm, cornered Swing/Sanctuary tail and action 184 stay with the Catch2 test. |
| 0x746480 | CGameSprite::UseItem | NEEDS-STATE | Action 34 needs a quick-item click, i.e. a usable item in the slots; **no usable item is reachable in the prologue** (corrected 2026-12-13, #218 R4 — see the status note under the replay batch table): AR1000's containers hold no `quickSlotType 3` item and a new character owns only `00STAF01`; the nearest potions are behind the hostile dock patrol or the `Dock_Goblin_Quest`-gated stores. A save that already holds a potion would drive it (hp, inventory `uses[]` and the action id are dumped). |
| 0x7473E0 | CGameSprite::UseItemPoint | NEEDS-STATE | Action 97 needs the same quick-item click followed by a ground click, so the same prologue gap applies (see 0x746480); with a save that holds a potion the item's effect lands in the enemy effect counts/hp and the action state is dumped. |
| 0x747F80 | CGameSprite::RandomWalk | REPLAY | Actions 85/130, landed: in `idle_walk`, the second member's fixture override script 00AMVW runs action 85 at `idle_walk` (frame 2889) with the Face/Wait/MoveToPoint it queues moving it afterwards; compare green. Action 130 shares the body and stays with the Catch2 test. |
| 0x748CA0 | CGameSprite::RandomWalkContinuous | REPLAY | Action 200, landed: in `idle_walk`, the first member's fixture override script 00ARNDWF walks the deck with action 200 the current action at `idle_turn` (frame 2646) and `idle_drift` (frame 2989); compare green. The armed hunt and give-up tails stay with the Catch2 test. |
| 0x7496E0 | CGameSprite::ProtectPoint | REPLAY | Action 27, landed: in `companion_scripts`, the two-member Guard/Protect order puts both members on action 27 at the point (`protect_order`), the follower queues its return path and walks back (`protect_move`), and its Swing drops the goblin that closed on the point 4 -> 1 (`protect_hit`) while the action stays 27. |
| 0x749FC0 | CGameSprite::ProtectObject | NEEDS-STATE | Action 87 has no issuer: the decompiled body's only caller is ExecuteAction's case 87, no engine path queues 87 (the protect cursor and both group-protect paths queue 27), and none of the 2,491 shipped BCS scripts issues it (scanned 2026-12-14, the scan PR #269 used for animal rage). The Catch2 test and the assembly remain the evidence (`docs/evidence/749FC0.md`). |
| 0x74A7C0 | CGameSprite::Follow | REPLAY | Action 89, landed: in `companion_scripts` the group is switched to the Follow formation (m_curFormation 0) and every leg is a FollowLeader order. When the leader's path is ready, HandleFollowPath queues 89 with the leader's path and the follower walks it (action 90 + position, `follow_order`/`follow_walking`). The LOS gate stays un-reproduced (documented in the evidence waiver). |
| 0x74B340 | CGameSprite_LeaveAreaLUA | REPLAY | **landed 2026-12-17** via `scenarios/world_map_travel.txt`: the ported host arm of `CBaldurMessage::RequestLeaveAreaLua` (0x4373E0) answers 1 and runs `CInfGame::LeaveAreaLUA` for the console `MOVETOAREA("AR1200")` action 110, so AR1200 loads; the marvin original and Linux compare match 33 checkpoints and 160 frame dumps with 0 failures (`docs/evidence/74B340.md`; also tests/test_ui_misc.cpp [uimisc][travel][data]). |
| 0x74C0D0 | CGameSprite::LeaveArea | REPLAY | **landed 2026-12-17** via `scenarios/world_map_travel.txt`: AR1200 has a terrain-14 edge square; the click at screen (16,30) sets `m_bTravelSquare` (after the CGameArea::AIUpdate view-guard brace fix) and OnActionButtonClickTravel builds action 91, opening the state-1 world map (`hover_edge`/`world_map` checkpoints), then the AR2000 map click runs MoveToArea. The marvin original and Linux compare match 33 checkpoints and 160 frame dumps with 0 failures (`docs/evidence/74C0D0.md`; also tests/test_ui_misc.cpp [uimisc][travel]). |
| 0x74F6D0 | CGameSprite::MoveGlobal | NEEDS-STATE | The `CMessageMoveGlobal::Run` handler (posted by `JumpToArea` for global party sprites): no shipped BCS, DLG, SPL or ITM issues action 197/225 or effect 186 (scanned 2,491 BCS, DLGs, 785 SPL, 2,744 ITM); a CHR timed-effect probe with opcode 186 was consumed at world load without a usable travel state. Measured in `docs/evidence/74F6D0.md`; stays read-only. |
| 0x74F830 | CGameSprite::SelectWeaponAbility | REPLAY | Existing scenario **world_entry** drives it (its own evidence note records the replay: `feats_done`/`named` match `ai_rng_state` 437182178/184436294 with this port); the Frida coverage map also hits it in `spell_showcase`. No case: it demands real CItems, the message handler and a session. |
| 0x74FF10 | CGameSprite::Help | NEEDS-STATE | Action 17 (`Help()`) is script-issued only; no reachable/save content on the AR1000-AR1100 path issues it, and a replay feeds input, not script actions; its effect (`GetAllInRange` + `CMessageSetTrigger`) also needs the live area and message handler. |
| 0x750F10 | CGameSprite_JoinParty | NEEDS-STATE | Action 19 is only queued by a script/dialog join and every reachable party is formed by `CInfGame::AddCharacterToParty`, not by this handler; it needs a save at a recruitment dialog (none in the repo) plus the party/overflow state. |
| 0x751BD0 | CGameSprite_B3AUTO_00751bd0 | NEEDS-STATE | Its only caller is `LeaveParty`'s overflow refill (a 7-member party), so it needs the same party-removal state as 0x751CD0; the join bookkeeping also touches `CMessageChangeDirection`, the area's `m_nCharacters` and the host photo slots. |
| 0x751CD0 | CGameSprite::LeaveParty | NEEDS-STATE | Action 20/`CMessageLeaveParty` are script/dialog-issued and no scenario reaches a party removal; it needs a live party, the portrait array, the search/area state and the object shares. |
| 0x7526D0 | CGameSprite::RandomFly | NEEDS-STATE | Action 100 is script-only and no reachable flying creature issues it; the handler also needs area bounds and draws three `rand()` values per try (thousand tries), so a capture could not pick which arm ran. |
| 0x7543B0 | CGameSprite::StartDialog | NEEDS-STATE | Actions 137/198 carry a dialog resref and are script-issued; no BCS in the shipped content names a dialog resref for the walked AR1000 path (the Hedron/Reig dialogs open the target's own DLG through the world screen), so a scenario never runs this handler. |
| 0x754980 | CGameSprite_B3AUTO_00754980 | NEEDS-STATE | Action 168 (`Interact()`) is script-only and the deciding field (`field_56E4`, the interaction resref) is empty in shipped content — both constructors are its only writers — so the handler always errors before StartDialog; the recorded fields are not in the replay dump. |
| 0x754D70 | CGameSprite::DropItem(SHORT) | NEEDS-STATE | Action 9 (`DropItem(S:Object*,P:Location*)`) is script-issued; the inventory scenario's ground drop goes through `CInfGame::SwapItemGround`, not this action, so no scenario drives it, and it needs a ground pile, the object shares and real CItems. |
| 0x754EE0 | CGameSprite_DropInventory | NEEDS-STATE | Reached only from `LeaveParty`, opcode 13 and the engine's party-exit code (case 119 is the script action `DropInventory()`); it needs a live party with real items and a ground pile, and no scenario reaches those callers. |
| 0x7555F0 | CGameSprite::UseContainer | REPLAY | Player-reachable: a world click on a container queues action 112 (`CGameContainer::OnActionButton`, 0x47E970). `scenarios/containers.txt` clicks the dock's "Goblin Axe" ground pile (490,956): `world.container` goes -1 → the pile's id. The five barrels are not reachable (the party stops at 904,1230 into the half-built ship's pocket) and the pop-up leaves `screen` on world, so the checkpoint pins `world.container`, not the screen. |
| 0x755A70 | CGameSprite_B3AUTO_00755a70 | REPLAY | The cast-start handler; the Frida coverage map hits it in existing **spell_showcase** (the casts' voice/sound/glow setup, `rand()` for the voice kind). Landed in `spell_showcase` 2026-12-15: same green compare. |
| 0x756770 | CGameSprite_sub_756770 | CASEABLE | Pure offset arithmetic on `m_pos` (+0x06/+0x0A) and two `CPoint*` arguments, no virtuals/containers/game; a zeroed sprite block with `m_pos` set pins all four quadrants, the truncating sqrt and the zero-length #DE. |
| 0x756930 | CGameSprite::sub_756930 | REPLAY | Called by `CGameSprite::AIUpdate` at the first frame of an attack sequence (0x6F76C9), so a blow in existing **first_fight** runs it; the sound choice draws `rand()` and the checkpoint's `rng_state` pins the draw sequence. |
| 0x757540 | CGameSprite::GiveItem | REPLAY | Existing **first_fight** already observed it: Reig's dialog gives the sorcerer `00Leat01` and the original's unequip ran Reig's effect list (five saving-throw draws) at frame 3893; the checkpoint's `members[].inventory` and `rng_state` pin the transfer and the draws. |
| 0x757720 | CGameSprite::GiveEquipmentToParty | NEEDS-STATE | Engine-internal action 224 (no ACTION.IDS entry, no queue site in the tree) so neither a script nor the UI can issue it; it needs a party, real equipped CItems and the object-array shares. |
| 0x7586E0 | CGameSprite::PickPockets | REPLAY | Action 25 is player-issued from the thieving button (a thief with the Pick Pockets skill > 0, as the door/door-cursor gates do). New scenario: the `inventory`/`walk_and_talk` walk to an AR1000 townsperson, arm Pick Pockets and click it; the checkpoint asserts `game.party_gold`/`members[].gold`, the transferred item's slot resref and `rng_state`. |
| 0x759240 | CGameSprite::RemoveTraps | NEEDS-STATE | Action 28 is player-issued, but the replay dump has no trap/trigger state (only doors, creatures and the party), so the disarm cannot be asserted; the AR1000 trap triggers (`Door_Hint_Trap_00/01`) are the only reachable ones and the handler has no `rand()` of its own to pin the branch. |
| 0x75A4B0 | CGameSprite::Berserk | REPLAY | Actions 124/63: landed in `scenarios/blood_rage.txt`. A chargen Moon Elf sorcerer with CHA 16 (the CanCast threshold for a level-4 spell) and CON 16, `CTRLALTDELETE:ADDSPELL("SORCERER",1)` (178-entry list, 1/1 castable), six F12 page-downs and F7 to arm SPPR415 Blood Rage (entry 65; the only data-level opcode-3 spell, LISTSPLL row 24 SOR=4/WIZ=4, op 290 x2 then op 3 flags 0x2 duration 140), cast at self after walking to leg 1 so no NPC or enemy is in visual range. At `raged` (frame 4168) the effect has set STATE_BERSERK and SPLSTATE_BERSERK_ALWAYS_ACTIVE, hp went 7 -> 8 (CON +2) and the first `Berserk()` call queued Wait 6 (action 63); `berserk_forced` (4198) and `held` (4318) show ProcessEffectList's forced action 124, with `globals.ai_rng_state` equal on both sides at every dump. Compare green (`replay-runs/r10b-blood_rage`: 24/24 checkpoints, 143/143 periodic dumps, 0 failures). The 25% attack arm and the duration-spent exit stay with `tests/test_sprite_actions.cpp`. |
| 0x75B280 | CGameSprite::EscapeArea | NEEDS-STATE | Actions 108/176 are script-issued; no reachable content is known to issue them (a fleeing AR1000 civilian is speculative and would still need the area's view/search state and the object/message arrays). |
| 0x75BC70 | CGameSprite::PickLock | REPLAY | Player-reachable: a locked door's radial/menu click queues action 145 (`CGameDoor::OnActionButton`), gated by the selected character's Open Lock skill > 0. AR1000_Door1 carries the locked bit (`m_dwFlags 0x42`, lock difficulty 0) and is reachable on foot: `scenarios/containers.txt` walks to its walk-to point (981,583) with a rogue and picks it, flipping `doors[0].locked`; the check is a deterministic skill value times 7 (no `rand()`). Door2 is untested. |
| 0x75C980 | CGameSprite::RemoveSpell | NEEDS-STATE | Action 147 is script-issued (no UI path); it needs a live caster with a memorized/known/innate/song/shapeshift list and the spell's `CInfGame::GetSpellType`, none of which a start-area scenario produces. |
| 0x75CBD0 | CGameSprite_TryBash | REPLAY | Action 148 (BashDoor) is player-issued from a door's bash cursor (locked bit set, open bit clear; the tree's icon-12 arm). AR1000_Door1/Door2 (`m_dwFlags 0x42`, locked, lock difficulty 0) are the reachable targets: a new scenario bashes them; the checkpoint asserts `doors[].locked`/`doors[].open` and `rng_state` (the d20 + STR modifier roll). |
| 0x75D450 | CGameSprite_CheckIfUsedUp | REPLAY | Called by `Swing` (0x739B60) after every blow, so each attack in existing **first_fight** runs it; the checkpoint's `rng_state` and `members[].inventory[].uses` pin the common charge paths (the used-up arms need a charged item — see the risk note). |
| 0x75DFD0 | CGameSprite::EquipMostDamagingMelee | REPLAY | Landed in `scenarios/druid_flame_blade.txt`. The scenario premise is corrected: `RYSDRD7C.CHR` has WIS 12, which fails `CanCast` (score >= spellLevel + 11) for SPPR206 level 2, so the scenario charges a druid with WIS 14/CON 16, then `CTRLALTDELETE:ADDSPELL("DRUID",1)` (76 entries, 1/1 castable), F12 page 10 and F6 to cast Flame Blade on self. Opcode 111 `CreateWeapon` puts `fblade` in slot 42 (`flame_blade` frame 3825, `holding` 5825; the early-out path); the delayed opcode 112 `DestroyWeapon` clears it at `expired` (6125) and calls `EquipMostDamagingMelee`, which selects the staff in slot 43 over the fist (the sword Reig gives is pack slot 18). `attack_clicked` (8790, action 3) and `struck` (8944) show the click attack killing the 4 hp goblin; the dump does not expose the selected set, so selection is asserted indirectly through actions and melee rolls. Compare green (`replay-runs/r10b-druid_flame_blade`: 40/40 checkpoints, 298/298 periodic dumps, 0 failures). |
| 0x75E150 | CGameSprite_B3AUTO_0075e150 | SKIP | Already driven by `tools/emu/cases/c75e150.py` (`CGameSprite::EquipRanged`, 12 sets: 10 EQUAL, 2 documented DIFFs); it needs real CItems with abilities, so an oracle case would re-stub what the emu case already owns. The two DIFFs are the finding below. |
| 0x75E330 | CGameSprite::sub_75E330 | REPLAY | The quiver/launcher pick; the Frida coverage map hits it in existing **spell_showcase**, and its writes (quick-weapon button of the launcher's set) are exercised during the cast setup. Landed in `spell_showcase` 2026-12-15: same green compare. |
| 0x75E630 | CGameSprite::StartStore | REPLAY | **landed 2026-12-18**: action 150 `StartStore(S:Store*,O:Target*)` is clicked in the merchant DLGs by `scenarios/store.txt` (28 checkpoints, 160 frames) and `scenarios/store_tail.txt` (20 checkpoints, 136 frames), 0 failures with all store shots pixel-identical. The world->store transitions after the reply pin it: `rooms` (11CAHLHY), `drinks_store` (10GOHAR), `guthe_store` (10GUTHE, both scenarios) and `temple_store` (11RAGNIB) read `screen` "store" with the matching panel shot, and the following gold/inventory states and world checkpoints pin the right store and its close. Not reached: the NULL-target ACTION_ERROR, the familiar-portrait refusal and the multiplayer branch; `container_store` is the inventory bag path (CScreenWorld::StartStore), not this row. Details in `docs/evidence/75E630.md`. |
| 0x75E930 | CGameSprite::sub_75E930 | SKIP | Constant stub: the shipped body is `xor eax, eax; ret 4` (documented in the committed tree), nothing to compare; the Frida map's `spell_showcase` hit is just the stub being called from 0x71CC90. |
| 0x75EC50 | CGameSprite::ChangeAnimation | NEEDS-STATE | Actions 194/219 are script-issued; it builds a whole sprite from a CRE (`CDimmKeyTable::FindKey`, `CRes::Request`), joins it to the area, repoints the named-creature variable and moves timed effects/messages — not reachable from the input-driven scenarios. |
| 0x75F800 | CGameSprite::SetAtOffset | CASEABLE | Almost pure field math: every stat arm reads/writes only `m_baseStats`/`m_derivedStats` (plus `GetClassLevel`/`SetClassLevel` on the derived stats); only the DEX arm calls `ProcessEffectList`, so the case pins the field writes of all other arms and treats the DEX arm separately. |
| 0x760C50 | CGameSprite_B3AUTO_00760c50 | NEEDS-STATE | Action 250 (`RunAwayFromNoLeaveArea`) is script-only; it needs two live sprites, the search map, the item/animation state and draws `rand()` for the walk, and `SetTarget` hands the point to the search thread, which a replay cannot observe. |
| 0x761650 | CGameSprite::sub_761650 | NEEDS-STATE | Reached from `DestroySelf`/Kill/Panic/Charm/Berserk/ChunkCreature and actions 111, so it needs a live polymorph state; the swept polymorph items (`00CIMHP1`, `00Troll1`, `11Veira3`, `40lycant`, `41CIMIRR`, `41Oria`) are not in this install's personal inventories either. |
| 0x7624F0 | CGameSprite::SpellHitEffect | REPLAY | The 290/291 arms of `CGameAIBase::ExecuteAction` (queued when a projectile hits a sprite) are driven by the Magic Missile that kills the goblin in existing **first_fight** (and by the casts in `spell_showcase`); the checkpoint asserts the target's hp/timed effects and `rng_state`. |
| 0x765830 | CGameSprite_DisplaySaveString | NEEDS-STATE | Display only: it builds the save line from TLK strrefs (14009/14006/14005, 33752/33753) through `g_pBaldurChitin`'s options and `CBaldurMessage::DisplayText`; the display text is not in the replay dump and R10b forbids faking the display, so nothing observable can be asserted. |
| 0x766140 | CGameSprite::JumpToArea | NEEDS-STATE | Reached from action 225 (engine-internal, no ACTION.IDS entry) and `CGameEffectJumpToArea::ApplyEffect`; no reachable content teleports the party, and the delayed path needs the limbo list and the area/object game. |
| 0x766380 | CGameSprite::MoveOntoArea | NEEDS-STATE | Only reached from `JumpToArea`'s immediate path and `CMoveList::CheckLoad/AIUpdate` (the delayed limbo entry); it needs the destination area, the search map, `AddToArea` and the update message, and no scenario travels through this path. |

## Rows — `CPersistantEffect*` (6)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x4C1C00 | CPersistantEffect84C4B4::ApplyEffect | REPLAY | The opcode-417 area tick, created only by 417 with `dwFlags` 1/3; in shipped data that is **Ghoul Touch** (SPWI218, level 2; the `GTOUCH` item and its EFF carry flags 1) plus the late-game item `00CIPFND` (flags 3) — note Ice Dagger/Vitriolic Sphere use 417 flags 2, which only fires a projectile. **`spell_showcase` measured 0 calls** (2026-12-15 probe/log instrumentation: its only 417 effect is `dwFlags` 2, at frame ~10290); it stays read-only until the `chr_*` imported-caster route casts Ghoul Touch at the AR1000 goblin, when the tick creates/fires the `CProjectileArea` each AI update and the checkpoint can assert the target's `timed_effects`/hp and `rng_state`. |
| 0x4C21E0 | CPersistantEffect84C4C4::ApplyEffect | REPLAY | The opcode-434 tick; the only spell carrying 434 is **Vipergout** (SPWI719, level 7). New scenario: the `chr_*` fixture route needs a level-14+ caster CHR (the only caster fixtures today are `scenarios/chr/RYSDRD7C.CHR` and `RYSSC12C.CHR` — sorcerer 12 is one level short), Vipergout memorized; cast it at the AR1000 goblin and assert the enemy's `timed_effects`/hp and `rng_state`. |
| 0x4C2990 | CPersistantEffect84C494::Copy | CASEABLE | A pure 0x38-byte copy (`operator new` + inlined copy ctors) with no sprite, area, game or virtuals on `this`; the class has no `CString`/`std::string`/`CList`, so our field layout matches the exe's 0x04..0x38 byte for byte (only the vptr differs). |
| 0x4C2CB0 | CPersistantEffect84C4D4::ApplyEffect | REPLAY | The Shroud of Flame tick (opcode 278, SPWI511 level 5). Landed in `scenarios/shroud_flame.txt`: a chargen sorcerer with CHA 16/CON 16, `ADDSPELL("SORCERER",1)` (178-entry list, 1 memorized / 1 castable, no rest), ten F12 page-downs and F10 to arm entry 108, and the goblin click at 447,210. `cast` (6714) has the goblin at 4 hp with 1 timed effect and the caster at 6 hp; `tick0`/`tick1` (6864/6924) have the goblin at -10 hp and the caster at 1 hp from the 1d6 area. Compare: 31/31 checkpoints, 230/230 periodic dumps, 0 failures (`replay-runs/r9b-shroud`). Also fixes `CColorEffects::Apply`'s 0xFF range compare. Measurements in `docs/evidence/4C2CB0.md`. |
| 0x4C3280 | CPersistantEffect84C484::ApplyEffect | REPLAY | The Mold Touch tick (opcode-484 disease effect on SPPR322, a level-3 druid spell; LISTSPLL has it DRD-only despite itemType 2). Landed in `scenarios/mold_touch.txt`: a chargen druid with WIS 14/CON 16, `ADDSPELL("DRUID",1)` (76-entry list, 1/1, no rest), two F12 page-downs and F4 to arm entry 22, click at 445,210. `landed`/`settled`/`aftermath` show the goblin 4 -> 0 hp with the caster 11/11 (first tick 4d6; area arm waits for elapsed > 1). Compare: 37/37 checkpoints, 232/232 periodic dumps, 0 failures (`replay-runs/r9b-mold`). Also fixes the missing `m_special` stamp in `CGameEffectDisease::sub_4B5E50`. Measurements in `docs/evidence/4C3280.md`. |
| 0x51E8B0 | CPersistantEffectListRegenerated::AIUpdate | REPLAY | Ours runs the walk (`UpdateRegeneratedPersistantEffects`, `src/CGameSprite.cpp:18672`, called from `HandlePersistantEffects` at `:18716`). `scenarios/shroud_flame.txt` (Shroud of Flame SPWI511, `CPersistantEffect84C4D4` on the goblin; 31/31 checkpoints, 230/230 periodic dumps, 0 failures) and `scenarios/mold_touch.txt` (Mold Touch SPPR322, `CPersistantEffect84C484`; 37/37 checkpoints, 232/232 periodic dumps, 0 failures) put regenerated persistent effects on the list and walk it on every AI update; the party/enemy `timed_effects` and `rng_state` match. `spell_showcase` alone adds 49,890 empty-list calls (its Grease opcode-417 is `dwFlags` 2, the one-shot arm), which exercises only the no-node branch. The emu case `tools/emu/cases/c51e8b0.py` still cannot replace the replay: our port lacks the exe's per-walk counter at list+0x1C (unobservable in the dump). |

## Boundary rows (name-filter edge of the 245)

One row is in the 242 by content but not by name, and three more are the maintainer's 245 minus that
242; they are preliminary:

| Address | Name | Verdict | Reason |
|---|---|---|---|
| 0x4E7000 | ComputeSpriteUpdateChecksum (CGameSprite.cpp) | ORACLE | Cased as `sprite_update/checksum` (`oracle/cases/sprite_update.cpp`): a hand-built 11-DWORD block on both sides, zeroed plus a per-field sweep of the skipped head, the nine hashed values (+0xB00..+0xB20, weights 1..256) and the trailing DWORD, fixed patterns and seeded random blocks; rig run seed 1, 100 iterations, 258 inputs, 0 failures. |
| 0x47CBE0 | `CGameContainer::AddEffect` | REPLAY | Landed in `scenarios/door_effect.txt`: after Knock opens AR1000_Door1, the To1001 travel region loads AR1001; a chargen wizard with `ADDSPELL("WIZARD",10)` casts SPWI207 Knock at locked Crate 3 (container 4, lock difficulty 0, `m_dwFlags` bit 0) and CMessageAddEffect reaches the container arm, clearing the lock bit and posting CMessageContainerStatus; a plain click then opens it (`world.container` -1 -> 9371817 at `container_open`, party 264,630). Compare: 58 of 58 checkpoints, 375 of 375 periodic dumps, 0 failures. Measurements in `docs/evidence/47CBE0.md`. |
| 0x486860 | `CGameDoor::AddEffect` | REPLAY | Landed in `scenarios/door_effect.txt`: the chargen wizard casts SPWI207 Knock at AR1000_Door1 (lock difficulty 0); the projectile's CMessageAddEffect reaches CGameDoor::AddEffect, which clears lock bit 1 and posts CMessageDoorOpen(TRUE), flipping `world.doors[0]` locked 1 -> 0 and open 0 -> 1 at `door_knocked` (frame 8683). Compare: 58 of 58 checkpoints, 375 of 375 periodic dumps, 0 failures. Also fixes `CGameAIBase::CheckAppropriateTarget`'s inverted non-sprite arm and CGameDoor/CGameTrigger::SetCursor's missing case 20. Measurements in `docs/evidence/486860.md`. |
| 0x4CD650 | `CGameTrigger::AddEffect` | REPLAY | same shape for a trigger; no current scenario puts an effect on one. |

## Findings and notes

- **0x75E150 `CGameSprite::EquipRanged`** (the maintainer's overlap): the emulator case's two DIFF sets are
  the documented call-shape differences — the exe calls `CItem::GetAbility` twice on the selected non-NULL
  path (0x75E1BC, reload at 0x75E1D7) where we call it once, and the exe calls `CItem::Demand()` before any
  NULL test (0x75E19A) where ours null-guards first (`src/CGameSprite.cpp:31924-31931`). Neither is an
  observable gameplay difference; the row needs an oracle case (hand-built selected/melee/empty slots and
  items) rather than the emulator's stub-count comparison.
- **0x4C08E0 `CGameEffectList::RemoveAllOfType`** — **settled, no fix owed**: the exe's second filter
  compares effect runtime **+0x1C** (`m_dwFlags` in our layout; the opcode at +0xC is the `m_effectID` that
  fixes the one-pointer shift since `CGameEffectBase` has no vtable) and `src/CGameEffectList.cpp` compared
  `m_effectAmount`. The fix landed as #236 (`037d7de6`) with the batch-6 case
  `effect_lists/remove_all_of_type` as its regression test (9 of 226 inputs disagreed before, 0 after), so
  the node-dangling question is decided by the same case and the row needs nothing further.
- **0x738E70 (and 0x737EF0)** — the BYTE-vs-WORD width divergence: the exe byte-compares
  `ITEM_ABILITY::type` (`cmp BYTE PTR [ebp+0x0],2` at 0x7396B3 and 0x7393ED; 0x7388DE in Attack) where ours
  compared the full WORD (`src/CGameSprite.cpp:17547` then). **Closed as fixed**: the adopt-fork-deltas
  commit (`adce39d1`) changed both bodies to `(curAttack->type & 0xFF) == 2` / `static_cast<BYTE>(curAttack->type) == 2`
  (`src/CGameSprite.cpp:21165` and `:20855`), and the `== 4` unusable arms were already masked; no WORD compare
  of the field is left in either body. The `ranged_fight` recording drives the ranged arm on the Attack side
  (0x737EF0's `Swing` missile frame); AttackReevaluate's own body stays unreachable (next bullet).
- **0x738E70 reachability, measured 2026-12-13**: no capture can reach the body. Zero action-134 records in
  every shipped script, and neither engine-side issuer can fire from this game's data — the animal-rage state
  needs opcode 279 with `m_dwFlags == 1`, the only resource carrying opcode 279 (SPPR517, level 5) has
  `m_dwFlags == 0`, and nothing references SPPR517 (no CRE, ITM, ARE or BCS); opcode 263 (Dominate) is in no
  SPL and no ITM. Detail and scans are in the evidence file.
- **Clicking a creature while the auto-pause is centring**: the first `ranged_fight` recordings diverged at the
  attack click — the original read it as a ground move (the party walked to 552,918) and ours as an attack on
  the goblin (action 3, the dart consumed) — with the checkpoint's screenshot pixel-identical on both sides.
  What fits: the auto-pause's centre scroll was still animating when the click was processed, so the two sides
  mapped the same screen point to different world points even though the frame they dumped was the same. A
  `wait 150` after the centre clicks settles the scroll and the click then agrees (compare green, frames
  4881-5826). Worth knowing for every scenario that clicks a creature at an auto-pause.
- **0x71C0C0** — the one-sided live divergence is closed and replayed: the original runs it in all twelve
  scenarios and ours calls it from `ProcessEffectList` (`src/CGameSprite.cpp:17440`) since the 0x72E759-0x72FB24
  tail was ported (#173 B2); `scenarios/record_tour.txt`'s compare (`replay-runs/q10-71c0c0`, 116/116
  checkpoints, 406/406 periodic dumps) pins its dumped writes (party hp/max_hp at `world`/`world_end`, the
  member xp/level/class_levels blocks), so the row is `kind: replay`.
- **0x56ADC0 `DamageReduction`** — **decided, kept**: documented M3-8 deviation. The original takes the
  reduction from its stack argument (0x56ADF8, the sprite pointer, an uninitialised slot nothing writes), so
  any case with `m_effectAmount != 0` would DIFF by construction with a heap address that changes per run;
  ours keeps the deterministic 0x7FFFFFFF, which absorbs the same damage types in full and can be measured.
  The case covers the `amount == 0` ladder (13 inputs) and the divergent arm stays out, as recorded in
  `docs/evidence/56ADC0.md`. Nothing further is owed.
- **0x4B1960 / 0x4B41A0** were ported but wrong: the port read the NOTE's "dead copy idiom" at face value,
  while 0x444D10's destination is the grouped list the body walks, so the SORCERER/WIZARD (and
  DRUID/PALADIN/RANGER) blocks assign the sprite's own class list over it before walking. The batch-15
  case caught it (13 of 14 mage inputs failed on the read group); the port now does the assignment.
- **0x704D40 `RenderPortrait`** — **decided, left documented**: the rule-2 probe's divergence (ours paints
  the picked PC's border and the attacked goblin's ground ring green `RGB(0,250,0)` where vanilla paints
  white) is the marker's `TALKING_COLOR`, which this body already reads through `m_marker.m_rgbColor` on the
  exe's branch (`src/CGameSprite.cpp:6129-6137`); the deciding state (`m_talkingCounter`, `m_iPicked`, the
  marker colour) is in no checkpoint, so a patch against the listing would guess. The three fields go on the
  state-dump widening list and the capture gets re-run; see the Disposition section in
  `docs/evidence/704D40.md`.
- **0x70CF90 `Unmarshal`** — the dependency this survey flagged is met: `CRuleTables::sub_546B60` is ported
  (`src/CRuleTables.cpp:3745`, `// 0x546B60`) and fills its four outputs, so a CRE with no base attack bonus
  no longer gets indeterminate attack values after Unmarshal.
- **Stale evidence**: `docs/evidence/70B2F0.md` still says our `CCreatureFileHeader` is 0x2AC with a zeroed
  tail; `src/FileFormat.h:590` now asserts 0x37C.
- **0x51E8B0 `CPersistantEffectListRegenerated::AIUpdate`** — the walk does run in ours
  (`UpdateRegeneratedPersistantEffects`, `src/CGameSprite.cpp:18672`), and `spell_showcase` gives it 49,890
  calls, all with an empty list (the `spell_showcase` Grease opcode-417 effect is `dwFlags` 2, the one-shot
  arm, not 1/3, so it never puts a `CPersistantEffect84C4B4` on `m_cRegeneratedPersistantEffectList`). The
  loop/removal branches stay unobservable in the dump until a scenario puts a regenerated effect on the
  list, and the emu case cannot close it instead because our port has no member for the exe's per-walk
  counter at list+0x1C.
- **0x75F800 `SetAtOffset`** is the one row here where our tree deliberately deviates (the DEX arm calls
  `ProcessEffectList` and the whole effect-list path is TODO) — the case should treat that arm as a replay
  item, not an oracle one.
- **`spell_showcase` is green (2026-12-15).** The frame-8760 route was ours in the harness (the search wait,
  fixed 2026-12-14); after it, three engine divergences kept `globals.ai_rng_state` from frame 10320 on:
  `CAIObjectType::OfType` compared the NOT_SPRITE instance (0x40AFE0), letting containers pass the ANYONE
  filter and adding a secondary projectile to Aria's ground pile from frame 10289;
  `CProjectileArea::GetTargets` (0x56FED0) returned the found order where the original prepends each emitted
  id, swapping the secondary projectiles' Cade/Bram target order and shifting the 5-draw
  `ProcessEffectList`/`AIUpdate` blocks from frame 10352; and `CGameSprite::SpellPoint` (0x742840) stored
  `bFailed` instead of the action's spell level in the projectile/effect `m_spellLevel`, lowering Grease's
  save DC from 14 to 13 at frame 11641 so Cade saved on the tie and dropped the effects (which changed the
  later sprite-text/AI-update rand draws from frame 11684). All three are fixed with tests/notes in their
  evidence files. Against `replay-runs/s8-spell-probe1` (fresh 2026-12-15 recording, seed 1, last frame
  11749), **391 of 391 periodic dumps and 81 of 81 checkpoints match, 0 failures**, `globals.ai_rng_state`
  included; `scenarios/spell_showcase.expect.json` is committed from that capture. The #263 ledger also
  attached 0x4C1C00 and 0x51E8B0 to this scenario: 0x4C1C00
  `CPersistantEffect84C4B4::ApplyEffect` gets 0 calls here (the scenario's only 417 effect has `dwFlags` 2),
  so it stays read-only; 0x51E8B0 gets 49,890 empty-list calls here but is replayed through its non-empty
  walk by `shroud_flame` and `mold_touch` and is flipped with those. The state probe over 10230-10480 shows six frames whose message-queue length is
  one larger in ours (10293, 10294, 10299, 10319, 10416, 10417; every object/area/visibility line matches),
  a probe-only lead in `docs/followups.md`. `docs/wso/coverage.json` is stale for all twelve scenarios and
  only measures candidate chunks.
- WSO "case dump-…" fixtures: `dump-4BFE20`, `dump-4C08E0`, `dump-75E150` are buildable as oracle cases;
  `dump-4BBCB0`/`dump-5601E0`/`dump-55E130` are not (engine projector + message handler, and the dump
  records no projectile state) and stay undecided; `dump-55F930` moves to the `summon` replay.

## Not in this survey

- Area nineteen (#219, screens/UI, 265 rows) is queued behind this one; GLM is off `CScreen*`/`CUIControl*`.
- Rows already `kind: oracle/replay/trace` are not re-examined; this survey is only about `read-only`.
- No `src/` change is included here; findings will come as their own PRs with the case or scenario as the
  regression test, as in #211-#217.

