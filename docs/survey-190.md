# Survey 190 — area sixteen: triage every remaining `TODO` in `src/` (70 lines)

Survey for thierbig/iwd2r#190: the last layer of open markers, 70 `TODO` lines at `56e6dddb`.
Read-only analysis; no source, evidence, MAP or recovery-status change was made for this survey.

## Headline

| disposition | lines | notes |
|---|---:|---|
| **RESOLVED** (the exe answers it → TODO becomes a NOTE or corrected comment) | **47** | 4 of them also carry a small code correction |
| **PORT** (real missing behaviour) | **20** | collapsing to **14 port tasks** (19 functions/blocks + 1 one-line bug fix) |
| **KEEP** (genuinely open; needs a runtime trace or oracle) | **3** | third-party yf code and two future assembly-parity notes |
| **total** | **70** | |

This is the first area where the majority is *answers rather than code*: 47 TODO lines were questions the
binary settles. The survey turned them into replacement text (most are one-line NOTEs) and, in four
cases, into **code corrections** — including two real bugs hiding behind "questions":

- **`CResWave::ParseNormalWave` 0x77E8A0 — a real 8-byte bug**: the tree advances the RIFF chunk cursor by
  the padded data length from the chunk **header**, but the exe advances from the header **plus 8**
  (`piVar4 = chunk-header + 8; next = piVar4 + ((len+1)&~1)`). Multi-chunk RIFF waves misparse in the
  current tree; the WAVC compressed path is unaffected.
- **`src/CResFile.cpp:313` — a real dereference bug**: the exe does `return *(DWORD*)(field_20 + 2);`, the tree
  returns `field_20 + 2` (the pointer). The pointed-to record's producer is still not located, and the
  fallback never fires in the Frida captures (evidence 78A280) — the dereference is the faithful fix.

Two more RESOLVED rows want code corrections rather than notes: **`CInfinity` 0x5CBC80**'s `m_nVRamFlags`
update (the tree's `= 0` is wrong for `a2=TRUE`; the exe sets bit 0 and clears bit 1 while preserving the
others, and the field is uninitialised in the original — kept faithfully) and **`CSoundProperties::Init`**
(the original tests only `KSPROPERTY_SUPPORT_SET`, the tree's stricter SET+GET test is a divergence, though
unreachable here because `CChitin::GetEAXActive()` is hard FALSE).

## The 20 PORT lines → 14 port tasks

- **`CGameSprite` (part A)**: the AIUpdate tint-merge block (0x6F6CD6-0x6F6DEB); **five ExecuteAction
  dispatches** whose helpers are already ported (`RemoveTraps` 0x759240, `Formation` 0x745450, `Follow`
  0x74A7C0, `GroupAttack` 0x74FC50, `UseContainer` 0x7555F0) — one small dispatch PR; action 309
  `SetMarkedSpell` (0x7296FA-0x7297AC); action 311 `SpellWait` (0x72AEE4-0x72B229); action 321
  `MarkSpellAndObject` (0x7297D3-0x729A3C, one rand); the **turn-undead modal** 0x730EC4-0x731B04; and the
  two `m_wanderSeed` stores in `Swing`/`Spell` (0x73A8C5-0x73A8CD / 0x74272C-0x742732 — the class
  `CProjectileWallOfMoonlight` already exists and the precedent is already in `CGameAIBase.cpp`).
- **`CGameDoor` (part C)**: `TakePartyItem()` at 0x48A48B (the helper is already ported — a one-line
  call); the `m_nState == 2` cursor-mode block 0x487E10-0x488493.
- **`CProjectile` (part C)**: the missing `DecodeProjectile` **type 45** arm 0x5201C0-0x520265
  (`CProjectile84D838` via the `CProjectile84E9C0` ctor, then vtable/field rewrites — the class is
  declared and its `Fire` is ported); the rest of the jump-table text is RESOLVED (assert-only types are
  reproduced by the default path).
- **`CAIGroup` (part C)**: the 2+-member formation tail of `GroupSetTarget` 0x406774-0x4071CD
  (`GetOffsets`/`GetFormationFaces`/`AdjustTarget`/`Face`, the `rand()%7` SmallWait).
- **`CMessage`/`CGameEffect` (part C)**: `CMessageFireProjectile`'s `m_wanderSeed` store (0x500906-09,
  whirlwind) and `CGameEffectFindFamiliar::ApplyEffect`'s `PlayAt` slot-0x88 call (0x4BA3C6).
- **`CResWave` (part D)**: the RIFF chunk-advance fix above.

## The 47 RESOLVED lines, in families

- **`CInfGame` (11)**: the memset-vs-rep-stosd clear; the negative-id picker with its area scan; the
  "different from the function above" pair (same path, an extra CString temp); the null-area share leak
  (the exe leaks too); the four `Move to CRuleTables` rows (**the exe keeps them on CInfGame** — literal
  class/index switches, no CRuleTables data exists); the dropped error string; and the two
  "Is it `operator[]`?" rows (one real by-reference `Get` at 0x5F6790, one inlined direct read).
- **`CGameArea` (4)**: the `Find` calls are the duplicate guard, not redundancy; and the three cast rows
  are **provably right** (16-bit word load/store for the ambient volumes; byte-wide reads for `GetSong`'s
  table with the 0/256/default split).
- **`CGameSprite` (9)**: the RGB flash math is exact (the "probably wrong" was unfounded); the halfling
  fav-favoured-class and `nLevel-1` quirks are faithful; `GetSkillCost`'s early-jump logic matches; the
  three MP client/host asks are DROP-with-NOTE under ADR 0002; and the two stale area-fifteen leftovers
  get their text updated.
- **`CMessage` (5)**: the two portrait-control rows and the door-open marshal are MP-only NOTEs; the
  door-flag expression at 0x510A54 is a clean lock-bit set; `CMessage.h`'s `PLAYER_ID` copy duplicates
  `CNetwork.h`/`CGameRemoteObjectArray.h` (recommendation: hoist to a neutral header, not an include of
  `CNetwork.h`).
- **`CGameDoor`/effect/cursor/AI (5)**: the two `Check cast` rows in `CInfCursor` are exact (halved
  widths, SHORT field), `CGameAIBase::StartMusic`'s cast is exact, `CGameEffect`'s call is the PORT above.
- **Small files (13)**: `CImm`'s 52-byte buffer (original overflow kept), `CAIObjectType`'s alignment-mask
  constants, `CSound`'s literal 0x4A6, `CDimm`'s key-table dtor, the unreachable `CDimmKeyTable` log
  path, `CTimerWorld`'s `2^24 − TIME_*` constants, `CResText`'s never-set `m_bParsed`, `CVidPalette`'s
  green-key substitution, and `CResFile`'s dereference.

## The 3 KEEP lines

`src/music/sectionsize.cpp:172` (third-party yf-derived — settled only by upstream source or a targeted
trace of `yfSectionSizeManager`'s null-list branch) and `src/CChitin.cpp:240` / `:322` (generated-assembly
parity for the ctor/dtor — settle once every `CChitin`/`CNetwork`/`CGameSpy` member offset is pinned, then
diff the compiler output against 0x78E2A0 / 0x78E930).

## Method

Every TODO read in context; the containing function's listing/decompile from `annotate.py` and the stored
Ghidra exports; callers from `callgraph.tsv` plus raw `E8`/`E9` scans where the call graph is incomplete;
raw disassembly where the decompile hid stores or branch widths; the tree's context and
`docs/evidence/` as the second witness. Will's tree is not available in this checkout.

# #190 survey part A — the 21 CGameSprite.cpp TODOs

Main checkout: `/home/bartosz/iwd2r-cos/iwd2r` at `56e6dddb` (no commits, no git mutation).
Counts: **12 PORT, 9 RESOLVED, 0 KEEP, 0 unclassified.**

Legend: `file:line` | enclosing function | disposition | answer / exe range | one-line reason. All addresses are the
exe's; "SP" = reachable in single player.

## Per-line table

| file:line | function | disposition | answer / range | reason |
|---|---|---|---|---|
| src/CGameSprite.cpp:2126 | AIUpdate | **PORT** | 0x6F6CD6-0x6F6DEB | Port writes `v4 = 0` in the else branch; the exe merges the global and area tints per channel as `(global_ch * area_ch) / 128 & 0xFF` (0x6F6CF1-0x6F6D92), then takes the same weighted luminance (`114r+587g+299b`/2550, 0x6F6D97-0x6F6DE7). Condition itself (0x6F6CB4-0x6F6CE3) is ported correctly. SP reachable (area type bit 0x2 without the day/night override); it toggles `m_bInfravisionOn` (0x6F6E3F-0x6F6E83). |
| src/CGameSprite.cpp:2236 | AIUpdate | **RESOLVED** | NOTE replaces TODO | Four-phase `RGB(255,30,30)` flash arithmetic matches the exe branch-for-branch: period 20 / quarter 5 (0x6F7301-0x6F7325), phase 1 `(n*255)/5, (n*30)/5` (0x6F7329-0x6F7359), phase 2 red stays 255, green/blue `30 + (n*225)/5` (0x6F736C-0x6F73A4), phase 3 `255 - (n*225)/5` (0x6F73B6-0x6F73F9), phase 4 `(n*255)/5, (n*30)/5` down (0x6F73FB-0x6F7439). "probably wrong" is unfounded; replace with `NOTE: matches the exe's four-phase flash (0x6F7301-0x6F7447)`. |
| src/CGameSprite.cpp:15153 | ExecuteAction case 28 (RemoveTraps) | **PORT** | 0x7296AB-0x7296D2 | Dispatch missing: `GetTargetShareType(TYPE_SPRITE, byte 0x84C501)` then the **already ported** `CGameSprite::RemoveTraps` (exe 0x759240, tree src/CGameSprite.cpp:30465). SP reachable (ACTION.IDS 28 issued by scripts/UI). |
| src/CGameSprite.cpp:15196 | ExecuteAction case 47 (Formation) | **PORT** | 0x729B2D-0x729B4C | Dispatch missing: `GetTargetShare()` then the **already ported** `Formation` (exe 0x745450, tree :24993). SP reachable. |
| src/CGameSprite.cpp:15246 | ExecuteAction case 89 (Follow) | **PORT** | 0x729CE3-0x729CF3 | Dispatch missing: the **already ported** `Follow()` (exe 0x74A7C0, tree :25969). SP reachable. |
| src/CGameSprite.cpp:15267 | ExecuteAction case 94 (GroupAttack) | **PORT** | 0x729E07-0x729E8F | Dispatch missing: builds a `CAIObjectType` from `m_typeAI.GetEnemyOf(...)` (0x40D730) and `GetTargetShareAIType(byte 0x84C507)` (0x45C030), then `GroupAttack` (0x74FC50, tree :27717). SP reachable. |
| src/CGameSprite.cpp:15388 | ExecuteAction case 112 (UseContainer) | **PORT** | 0x72A197-0x72A1A7 | Dispatch missing: the **already ported** `UseContainer()` (exe 0x7555F0, tree :28404). SP reachable. |
| src/CGameSprite.cpp:15852 | ExecuteAction case 309 (SetMarkedSpell) | **PORT** | 0x7296FA-0x7297AC | Clears/sets `field_588` (marked spell) from `m_curAction.m_specificID` (sprite+0x52C = CAIAction+0xB6) through `DecodeSpell` + `sub_725330(classMask 0xFFF, level 9, usable)`; returns `ACTION_DONE` on all paths (0x72979B loads 0x8485C4 = ACTION_DONE). `field_588` consumers already exist (`EvaluateStatusTrigger` HaveSpell, `ExecuteAction` 319/321). SP reachable. |
| src/CGameSprite.cpp:15866 | ExecuteAction case 311 (SpellWait) | **PORT** | 0x72AEE4-0x72B229 | Decodes the spell, finds it in the spellbook, `CSpell::Demand/GetAbility/GetCasterLevel`, then `CGameAIBase::Wait` (0x4600B0) and releases the resource; no tree caller exists today. SP reachable. |
| src/CGameSprite.cpp:15887 | ExecuteAction case 321 (MarkSpellAndObject) | **PORT** | 0x7297D3-0x729A3C | Marks a spell + object: `GetTargetShareType`, `SeeTarget`, `DecodeSpell`, `sub_725330`, `CheckSpellTarget` (0x764810), `CheckSpellUseful` (0x764880), `ToNumber`, one `rand` draw (0x729... in range). SP reachable; the rand draw means replay coverage. |
| src/CGameSprite.cpp:16897 | sub_72FBF0 (ComputeSpriteUpdateChecksum comment) | **RESOLVED** | replace paragraph with NOTE | Stale area-fifteen text: the tail is fully ported and no longer TODO; `CGameSprite` now declares the cache slots (`field_72EA`, `field_9D08`, `field_9D0C`, `field_9D10`) and the checksum is called from `ProcessEffectList` at 0x72FA55/0x72FAB2. Replacement NOTE: "hashes m_cImmunitiesSpellLevel.m_levels[1..9] (the exe's +0xB00..+0xB20; +0xAFC is the skipped head DWORD); the caller is ProcessEffectList (0x72FA55-0x72FAB7), compared with field_9D10." |
| src/CGameSprite.cpp:17786 | CheckModal case 3 (turn undead) | **PORT** | 0x730EC4-0x731B04 | Whole turn-undead modal inside `CheckModal` (0x72FD20, size 0x1DED): builds a trigger (`CAITrigger` 0x420DC0), `CGameArea::GetAllInRange` (0x46D140), several `_rand` draws (0x731058/0x73106C/0x73110A), shares/`GetObject` (0x599A50), builds and `DecodeEffect`s a `CGameEffect` (0x4C26A0/0x48C800), constructs `CSound` (0x7A8BB0), queues messages (0x4F7500) and `ClearItemEffect`s (0x4A2E00). SP reachable (turn-undead modal). |
| src/CGameSprite.cpp:17825 | EvaluateStatusTrigger HaveSpell NOTE | **RESOLVED** | reword NOTE | It is already a NOTE, not a TODO; only the meta clause "the deleted TODO comment did not mention this branch" is stale. Reword to keep the exe facts (0x731C0C-0x731C1A short-circuit; 0x731C1F-0x731C40 DecodeSpell; 0x731C78 sub_725330 with class mask 0xFFF, level 9). |
| src/CGameSprite.cpp:21099 | Swing | **PORT** | 0x73A8A6-0x73A8D0 (store 0x73A8C5-0x73A8CD) | The exe stores the **same** `rand()%1000000` into `m_curProjectile`'s `+0x356` and into the message's +0x20: `mov [eax+0x356], edx; mov [ebx+0x20], edx`. Type 304 = `CProjectileWallOfMoonlight` (tree, `CProjectileSingleTarget.h:339`), field `m_wanderSeed` at 0x356; the same store is already ported in `src/CGameAIBase.cpp:5354/5497` for `CProjectileWhirlwind`. Fix: `static_cast<CProjectileWallOfMoonlight*>(m_curProjectile)->m_wanderSeed = nRandom;` before `AddMessage`. The TODO's "class not ported" is stale. SP reachable (Wall of Moonlight). |
| src/CGameSprite.cpp:24232 | Spell | **PORT** | 0x742710-0x74273F (store 0x74272C-0x742732) | Same as :21099 for the spell copy: `mov [eax+0x356], edx; mov [ebx+0x20], edx` after `rand()%1000000` (`idiv 0xF4240` at 0x742725). Same one-line fix. SP reachable. |
| src/CGameSprite.cpp:26582 | LeaveAreaLUA | **RESOLVED (DROP under ADR 0002)** | NOTE replaces TODO | `bClientLoad` requires `m_bConnectionEstablished == TRUE`, so a single-player game can never enter the branch (bClientLoad is FALSE); returning ACTION_ERROR is the whole SP path. Note the MP ask (CBaldurMessage 0x4373E0) is omitted per ADR 0002 and keep the branch. |
| src/CGameSprite.cpp:30804 | UseDoor | **RESOLVED (DROP under ADR 0002)** | NOTE replaces TODO | The else branch is only reached when `pDoor->InControl()` is false, i.e. the door is owned by another player; with no provider/own door the SP branch `ToggleDoor` is taken. MP ask 0x75AFD1-0x75B029 omitted per ADR 0002. |
| src/CGameSprite.cpp:31173 | TryBash | **RESOLVED (DROP under ADR 0002)** | NOTE replaces TODO | Same shape: the else is only for a remote owner (`m_idLocalPlayer != pTarget->m_remotePlayerID`); SP always toggles locally. MP ask 0x75CF8A-0x75CFD7 omitted per ADR 0002. |
| src/CGameSprite.cpp:34680 | GetSkillCost | **RESOLVED** | NOTE replaces TODO | The `check` bool is exactly the exe's control flow, no math ambiguity: cost-1/class match jumps to the level-sum path (0x7643D0/0x7643D2), cost-1 with `ebx>0` also jumps there (0x7643D2), cost-2/class match sets `ebx=2` and keeps looping (0x7643F8), and `ebx<=0` returns 0 (0x76442F/0x764506). Level-sum path = 0x764437-0x7644FF, matching the port (`(nLevels+3)/v3` vs base skill, return v2/0). Replace with NOTE naming the exe's `ebx` flag; no code change. |
| src/CGameSprite.cpp:34965 | GetRacialFavoredClass | **RESOLVED** | NOTE replaces TODO | Exe 0x764659-0x76466D: halfling subrace `<=1` → class id 9 (ROGUE); subrace `==2` (Ghostwise) → class id 1 = `C_BARBARIAN`. The port's odd-looking mapping is right; NOTE it. |
| src/CGameSprite.cpp:36434 | sub_7256B0 | **RESOLVED** | NOTE replaces TODO | Exe 0x7256CE-0x7256D1: `esi = nLevel` (start), `dec eax; [esp+0x10] = eax` = `nLevel - 1` (end). The `+1` in the "function above" (0x725330) is real only there. Consequence (original quirk, not a port bug): for levels 1..8 the unsigned `start >= end` check at 0x72571B makes the loop body unreachable; for level 0 the end is 0xFFFFFFFF. Replace with NOTE; no arithmetic change. |

## PORT list (ranges for the per-function PRs)

| # | TODO | exe range | what it is | SP | evidence plan |
|---|---|---|---|---|---|
| 1 | src/CGameSprite.cpp:2126 AIUpdate tint | 0x6F6CD6-0x6F6DEB | global×area tint merge + luminance (else branch currently `v4=0`) | yes | directed AIUpdate test with area type bit 0x2 + global tint set (or replay compare of `m_bInfravisionOn`) |
| 2 | src/CGameSprite.cpp:15153 RemoveTraps dispatch | 0x7296AB-0x7296D2 | `GetTargetShareType` + ported `RemoveTraps` | yes | action-28 dispatch test in tests/test_sprite_actions.cpp |
| 3 | src/CGameSprite.cpp:15196 Formation dispatch | 0x729B2D-0x729B4C | `GetTargetShare` + ported `Formation` | yes | action-47 test |
| 4 | src/CGameSprite.cpp:15246 Follow dispatch | 0x729CE3-0x729CF3 | ported `Follow()` | yes | action-89 test |
| 5 | src/CGameSprite.cpp:15267 GroupAttack dispatch | 0x729E07-0x729E8F | build `CAIObjectType` (GetEnemyOf/GetTargetShareAIType) + ported `GroupAttack` | yes | action-94 test with two allied sprites |
| 6 | src/CGameSprite.cpp:15388 UseContainer dispatch | 0x72A197-0x72A1A7 | ported `UseContainer()` | yes | action-112 test |
| 7 | src/CGameSprite.cpp:15852 SetMarkedSpell | 0x7296FA-0x7297AC | marked-spell field_588 maintenance | yes | action-309 test + `EvaluateStatusTrigger` HaveSpell |
| 8 | src/CGameSprite.cpp:15866 SpellWait | 0x72AEE4-0x72B229 | spellbook lookup + `Wait` + resource release | yes | action-311 test; replay (CRes requests) |
| 9 | src/CGameSprite.cpp:15887 MarkSpellAndObject | 0x7297D3-0x729A3C | mark spell+object (CheckSpellTarget/Useful, one rand) | yes | action-321 test; replay for rand ordering |
| 10 | src/CGameSprite.cpp:17786 CheckModal turn undead | 0x730EC4-0x731B04 | turn-undead modal (area scan, rand, effect decode, sound, messages) | yes | `CheckModal` test with undead in AR1000 + replay (rand) |
| 11 | src/CGameSprite.cpp:21099 Swing projectile seed | 0x73A8C5-0x73A8CD | `m_curProjectile->m_wanderSeed = nRandom` (type 304) | yes | directed Swing with type-304 projectile, or replay |
| 12 | src/CGameSprite.cpp:24232 Spell projectile seed | 0x74272C-0x742732 | same store in `Spell` | yes | same |

## KEEP list

None. Every line is answered by the exe (RESOLVED) or is real missing behaviour (PORT).

## Unclassified

None. (Two of the 21 "TODO" lines — :16897 and :17825 — are not actually TODOs: one is a stale area-fifteen
paragraph in a comment, the other is a NOTE that mentions a deleted TODO; both are RESOLVED as comment rewrites.)

## Method / commands

- `tools/parity/annotate.py` on: 0x6F5FF0-0x6F9000 (AIUpdate), 0x7296AB/0x729B2D/0x729CE3/0x729E07/0x72A197/0x7296FA/0x7297D3/0x72AEE4/0x730EC4 (ExecuteAction + CheckModal), 0x739B60-0x73B2D0 (Swing), 0x740270-0x7428A0 (Spell), 0x764310-0x764520 (GetSkillCost), 0x764590-0x7646E0 (GetRacialFavoredClass), 0x7256B0 (sub_7256B0).
- `functions.tsv` for the enclosing function addresses/sizes; `hit` cross-checks: `CProjectile::DecodeProjectile` case 304 → `CProjectileWallOfMoonlight` (tree src/CProjectile.cpp:628), `m_wanderSeed` at 0x356 (src/CProjectileSingleTarget.h:324), precedent stores in src/CGameAIBase.cpp:5354/5497.
- ADR 0002 for the three MP asks; `0x8485C4`/`0x84C501`/`0x84C507` decoded from src/CGameAIBase.cpp's constants/branch comments.

# Survey #190 — PART B: `CInfGame.cpp` (11), `CGameArea.cpp` (4), `CGameRemoteObjectArray.h` (1)

Read-only in `/home/bartosz/iwd2r-cos/iwd2r` at `56e6dddb` (tree clean; no commits, no branch, no git mutation). Method: `annotate.py` listings for every enclosing exe function, `functions.tsv`/callgraph, the jump tables where relevant, and the tree source types for the cast rows. The exe decides all 16.

## Counts

| disposition | lines |
|---|---|
| **RESOLVED** (exe answers it; replacement text given) | **16** |
| PORT | 0 |
| KEEP (needs runtime trace/oracle) | 0 |

No PORT and no KEEP: every one of my 16 lines is a question that the binary answers. The four `Move to CRuleTables` rows and the two `operator[]` rows are refactor/naming questions with the exe's answer, not missing behaviour.

## Per-line table

| # | file:line | TODO text | disposition | answer / replacement text |
|---|---|---|---|---|
| 1 | `src/CInfGame.cpp:1103` | `TODO: Use loop.` | RESOLVED | The two `memset`s are the compiler's form of the original clear: exe 0x59F957-0x59F96C zeroes `m_aServerStore` (CInfGame+0x4B48, `rep stosd` ×12 = 12 pointers) and then writes 12 zero bytes to `m_nServerStoreDemands` (+0x4B78, three dword stores). Replace with: `// NOTE: The original clears both arrays with the same rep-stosd/dword stores this memset produces.` |
| 2 | `src/CInfGame.cpp:3585` | `TODO: Unclear.` | RESOLVED | It picks the first unused negative id for the area: starting at `-1` and decrementing while the id is found by `CNetwork::FindPlayerLocationByID` **or** equals any loaded area's `m_nInitialAreaID`, then stores it in `m_gameAreas[cnt]->m_nInitialAreaID` (+0x422) and `m_nUniqueAreaID` (+0x1B8A). Exe: 0x5A2BFA-0x5A2C4C (loop body 0x5A2C09 `FindPlayerLocationByID`, area scan 0x5A2C1D-0x5A2C37, `dec esi; jmp` 0x5A2C39-0x5A2C3A, stores 0x5A2C46/0x5A2C4C). The port matches; replace with that one-sentence NOTE. |
| 3 | `src/CInfGame.cpp:8770` | `TODO: Somehow its different from function above. Figure out.` | RESOLVED | Both exe functions return the same string; the only difference is an extra `CString` temporary. `GetDirSave` (0x5C0A80) copies `m_sMultiplayerSaveDir` into a temp (0x5C0AB2-0x5C0ABF) then concatenates `temp + m_sSaveGame + "\\"`; `sub_5C0B30` (0x5C0B30) concatenates `m_sMultiplayerSaveDir + m_sSaveGame + "\\"` directly (0x5C0B49-0x5C0B64). Same operands/order, no observable difference. Replace TODO with: `// NOTE: The only difference is that GetDirSave (0x5C0A80) builds the same path through an extra CString copy of m_sMultiplayerSaveDir; sub_5C0B30 concatenates the fields directly.` |
| 4 | `src/CInfGame.cpp:11029` | `TODO: Probably wrong, object released only when area is…` | RESOLVED | Not a port bug — the exe does exactly this. In `MultiplayerSetCharacterCreationLocation` (0x5C76B0) the `GetShare` success path skips the release when the sprite's area is null (`pObject+0x12 == 0` → 0x5C7766-0x5C7768 jumps past it), and `ReleaseShare` is called only in the non-null branch (0x5C77E6). So a sprite without an area leaks its share in the original too. Replace with: `// NOTE: The original also releases only when the sprite's area is non-NULL (0x5C7766); the null-area share is leaked in the exe as well.` |
| 5 | `src/CInfGame.cpp:11829` | `TODO: Move to CRuleTables.` (GetSpellcasterIndex 0x5CA5D0) | RESOLVED | No CRuleTables move in the exe: `functions.tsv` names it **`CInfGame::GetSpellcasterIndex`**, and the body is a pure class-value switch compiled to a jump table over class values 2..11 (0x5CA5F6-0x5CA6A1), with the invalid classes (5, 6, 9) routed to the formatted-assert path. There is no CRuleTables function or data table for it. Replace with: `// NOTE: The exe keeps this on CInfGame (0x5CA5D0); it is a literal class->index switch, no CRuleTables data exists. Moving it would be behaviour-free but would diverge from the binary.` |
| 6 | `src/CInfGame.cpp:11860` | `TODO: Move to CRuleTables.` (GetSpellcasterClass 0x5CA730) | RESOLVED | Same: `CInfGame::GetSpellcasterClass`, literal switch over indices 0..6 (exe 0x5CA730), invalid index → assert. Recommendation: leave on CInfGame, rewrite as NOTE (same text with 0x5CA730). |
| 7 | `src/CInfGame.cpp:11891` | `TODO: Move to CRuleTables.` (GetSpellcasterClassMask 0x5CA870) | RESOLVED | Same: `CInfGame::GetSpellcasterClassMask`, literal switch index→`CLASSMASK_*` (0x5CA870). Leave on CInfGame, rewrite as NOTE. |
| 8 | `src/CInfGame.cpp:11919` | `TODO: Move to CRuleTables.` (GetSpellcasterDomainIndex 0x5CA910) | RESOLVED | Same: `CInfGame::GetSpellcasterDomainIndex`, a bit-test chain over the specialization mask (0x5CA916-0x5CA9B9) returning 0..8 and asserting otherwise; no table. Leave on CInfGame, rewrite as NOTE. (Bonus answer for the adjacent "Unclear why passed by pointer" NOTEs: the reference parameter is authentic — all four exe functions `ret 4`/take the argument by pointer, so keep `const …&`.) |
| 9 | `src/CInfGame.cpp:12008` | `TODO: Report error.` | RESOLVED | The original does not report it: after `CString::Format("*** Invalid spell: %s\n", …)` (0x5CABEE) it only destructs the temporary and returns 0 (0x5CABFF/0x5CAC10, `xor al,al`). Replace with: `// NOTE: The original formats the message and drops it (no assert, no log), 0x5CABEE-0x5CAC15.` |
| 10 | `src/CInfGame.cpp:12460` | `TODO: Is it operator[]?` (CSpellResRefList::Get 0x5F6790) | RESOLVED | No. The exe has a real out-of-line function at 0x5F6790 taking the index **by reference** (`mov edi,[esp+0xc]`, then `[edi]`), asserting `nIndex < m_nCount` and `m_pList != NULL`, and returning `&m_pList[nIndex]` (`lea eax,[edx+ecx*8]`, `ret 4`). That is the ported `Get(UINT&)`, not an `operator[]` (which would take the index by value). Keep the name/reference; replace TODO with: `// NOTE: Not operator[]: the exe function takes the index by reference and returns const CResRef& after the two asserts (0x5F6790).` |
| 11 | `src/CInfGame.cpp:12533` | `TODO: Is it operator[]?` (CSpellList::Get, inlined) | RESOLVED | There is no exe function for it: callers inline the access directly, e.g. `GetSpellLevel` reads `m_pList[nIndex].m_nID` as `[ecx]`/`[ecx+4]`/`[ebx+edx*8]` (0x5CA25D-0x5CA27D) with no call. The tree body (asserts then `return m_pList[nIndex].m_nID`) is behaviourally identical to what is inlined. Replace with: `// NOTE: Inlined in the exe as a direct m_pList[nIndex].m_nID read (e.g. 0x5CA26C-0x5CA271); whether the original spelled it as operator[] is unrecoverable and has no behavioural effect.` |
| 12 | `src/CGameArea.cpp:5843` | `TODO: Find calls look redunant.` | RESOLVED | They are not redundant — they are the duplicate guard. In `CGameArea::RemoveObject` (0x477550) each arm calls `CPtrList_Find` (0x4776D3 / 0x4776ED / 0x477707), tests the result and only calls `CPtrList_AddTail` (0x477713) when not found (`je` at 0x4776DA, `jne` skip at 0x477710). Replace with: `// NOTE: The Find calls are the original's duplicate guard; AddTail runs only when the POSITION is not already in the list.` |
| 13 | `src/CGameArea.cpp:6124` | `TODO: Check cast.` (SetDay) | RESOLVED — provably right | `m_sndAmbientDayVolume` is a `WORD` (CGameArea+0x986); the exe loads the header value as a **word** (`mov ax, word [esi+0x94]`, 0x477EF3) and stores it as a word (`mov word [esi+0x986], ax`, 0x477F02). `CAreaSoundsAndMusic::m_dayAmbientVolume` is a `DWORD` at header offset 0x38 (CGameArea+0x94 ✓), so `static_cast<WORD>` reproduces the exe's 16-bit truncation. Replace TODO with that NOTE. |
| 14 | `src/CGameArea.cpp:6153` | `TODO: Check cast.` (SetNight) | RESOLVED — provably right | Same shape: word load `[esi+0xA8]` (0x4781C3, `m_nightAmbientVolume` at header 0x4C) → word store `[esi+0x988]` (0x4781D2). `static_cast<WORD>` is exact. Replace TODO with the NOTE. |
| 15 | `src/CGameArea.cpp:6719` | `TODO: Check casts.` (GetSong) | RESOLVED — provably right | The exe reads each music field as a **byte** from its DWORD slot and returns it in `al`: jump table at 0x479E58 maps slot 0→[+0x5C] (`m_dayMusic`), 1→[+0x60], 2→[+0x64] … 9→[+0x80] (all `mov al, byte ptr [ecx+…]`, 0x479DD5-0x479DFD); slot 256 uses the world-timer day/night selection (0x479E05); >256 and the `default` return `-1` (`or al,0xFF`); a zero song becomes `-1` (0x479E4C-0x479E50). So every `static_cast<BYTE>` is exact (low-byte truncation of the DWORD fields) and the `slot > 256`/256 split matches `movsx`+`cmp 0x100`/`je`. Replace TODO with that NOTE. |
| 16 | `src/CGameRemoteObjectArray.h:10` | `// TODO: Reuse from CNetwork.` | RESOLVED (recommendation) | The type is already identical: `CNetwork.h:14` and `src/CGameRemoteObjectArray.h:11` both say `typedef DWORD PLAYER_ID` (4 bytes, same layout), and `src/CMessage.h:22` has a third identical copy with the same TODO. No behavioural issue. Recommendation: do **not** include `CNetwork.h` from this header (it drags the whole network class into the object-array include graph); instead hoist the typedef into a small neutral header (e.g. `PLAYER_ID.h`) and include it from all three. Rewrite as `// NOTE: PLAYER_ID is DWORD; the shared typedef lives in <neutral header> (CNetwork.h's copy is the same type).` This is refactor-only and can be done in the TODO-to-NOTE batch. |

## PORT list

**Empty.** No line in part B hides missing behaviour; the only "suspicious" code (rows 4 and 3) is exactly what the exe does, and the cast rows are provably correct, not latent UB.

## KEEP list

**Empty.** Nothing in part B needs a runtime trace or oracle: the four `Move to CRuleTables` rows are answered by the symbol names + literal switches, the `operator[]` rows by the call shape (one real by-reference function; one inlined direct read), and the three cast rows by load/store widths in the listing.

## Notes for the merge / next PR

- **Shared answer for rows 5-8:** one NOTE text can cover all four (same rationale, per-function exe address: 0x5CA5D0 / 0x5CA730 / 0x5CA870 / 0x5CA910). The adjacent "Unclear why `nClass`/`nList`/`nIndex`/`a1` is passed as pointer" NOTEs are also answered: the exe signatures take the argument by reference (`ret 4`), so keep `const T&`.
- **Cross-part duplicate:** `src/CMessage.h:22` carries the same `TODO: Reuse from CNetwork.h` text (not in my 16; it is presumably in part C). If part C books it, use the same recommendation (neutral header, not `CNetwork.h`) so the merge is consistent.
- **Rows 10-11 together:** both "Is it operator[]?" answers are "no behavioural difference"; row 10 is a real by-reference `Get` (keep name), row 11 is inlined and naming-unprovable (keep `Get`).
- Rows 1/9/4/3 (the "comment explains the exe" rows) are pure TODO→NOTE rewrites; rows 13-15 likewise. Only row 16 carries an optional refactor recommendation.
- No files were written and no git mutation was performed; the main checkout at `56e6dddb` was only read.

# #190 survey — part C: message/effect/group/cursor/door/projectile TODOs (16 lines)

Read-only against main `56e6dddb` (`git archive` into /tmp; no source, evidence, MAP or
git change). Every row was checked against the disassembly (annotate),
`functions.tsv`/`callgraph.tsv`, and the tree.

**Counts: RESOLVED 9 · PORT 7 · KEEP 0.** The 7 PORTs collapse to **6 real
functions** once the two CProjectile lines are merged and the two door rows are
kept separate: three one-line stores/calls (`CMessageFireProjectile::Run`,
`CGameEffectFindFamiliar::ApplyEffect`, `CGameDoor::ToggleDoor`) and three
blocks (`CAIGroup::GroupSetTarget` tail, `CGameDoor::OnActionButton` cursor
block, `CProjectile::DecodeProjectile` type 45 arm).

## Per-line dispositions

| # | Where | TODO | Verdict | Answer / range |
|---|---|---|---|---|
| 1 | `src/CMessage.cpp:3132` | world-screen portrait control check (0x42E9C5-0x42EA1D) | **RESOLVED** (MP-only NOTE) | The character-slot reply is a host/client message (MP, ADR 0002). The exe: `if (g_pBaldurChitin->pActiveEngine != g_pBaldurChitin->m_pEngineWorld) enable = TRUE; else enable = worldEngine->vtbl[0xCC](1, nSlot) → CUIManager::GetPanel(1) → CUIPanel::GetControl(...) byte+0x1E != 0;` then enables the portrait only when `enable`. Replace the TODO with that NOTE; the port's unconditional `EnablePortrait` is a deliberate SP-only simplification (SP never receives this reply). |
| 2 | `src/CMessage.cpp:3298` | active-engine portrait refresh (0x42F060-0x42F07D) | **RESOLVED** (MP-only NOTE) | When the flag from #1 is set, the exe calls `pActiveEngine->vtbl[0x108](oldCharacterId)` — the active engine's portrait refresh for the previous slot/id. NOTE it as MP-only, matching #1. |
| 3 | `src/CMessage.cpp:13693` | `CMessageDoorOpen::MarshalMessage` 0x4FCF00 not ported | **RESOLVED** (MP-only NOTE) | Codec is MP marshalling only: `SPEC_MSG_HEADER` + the player id + the door's id/flags; single player never opens a session, so the empty body is deliberate. Replace with a NOTE naming ADR 0002 (the `UnmarshalMessage` half stays for the host path). |
| 4 | `src/CMessage.cpp:21745` | “Unclear” door-flag expression (in `CMessageUnlock::Run` 0x5109E0) | **RESOLVED** | Verified at 0x510A54–0x510A66: it sets the door's locked bit from the message: `door.m_dwFlags = (door.m_dwFlags & ~0x2) \| (m_dwFlags & 0x2);` (exe computes `(door ^ msg) & 2 ^ door`). Replace the TODO/NOTE with the clear form. |
| 5 | `src/CMessage.cpp:24990` | stores `field_20` in projectile +0x356 (type 305) | **PORT** (1 line) | 0x500906–0x500909 in `CMessageFireProjectile::Run` (0x5007F0): `static_cast<CProjectileWhirlwind*>(pProjectile)->m_wanderSeed = field_20;` (type 305 builds `CProjectileWhirlwind`; `m_wanderSeed` is `CProjectileSingleTarget+0x356`; message `field_20` is `/*0020*/ int field_20`). SP-reachable: whirlwind FireProjectile messages. |
| 6 | `src/CMessage.h:21/22` | reuse `PLAYER_ID` from `CNetwork.h` | **RESOLVED** | See the cross-part note below: use the neutral-header route, not a `CNetwork.h` include. |
| 7 | `src/CGameEffect.cpp:16659` | projectile vtbl+0x88 call (familiar effect) | **PORT** (1 call) | Slot 0x88 on the class `DecodeProjectile(0x90)` builds is `CProjectile84DFA4::PlayAt(CGameArea*, CPoint)` (case 144 exists in tree; method implemented at `src/CProjectile84DFA4.cpp:51`). Exe 0x4BA3C6 passes `(pFamiliar->m_pArea, ptPlaced.x, ptPlaced.y + 1)`; the port's `static_cast<CProjectileBAM*>` has no slot 0x88. SP-reachable (Find Familiar effect). |
| 8 | `src/CAIGroup.cpp:1157` | 0x406774-0x4071CD not ported | **PORT** (block) | Inside `CAIGroup::GroupSetTarget` (0x4063E0–0x407274): the 2+-member formation branch — `CAIGroup::GetOffsets` 0x405370 / `GetFormationFaces` 0x405A10 around the target, `CGameArea::AdjustTarget` 0x46A3D0 per member, `Face`, plus a `SmallWait` of `rand() % 7` when the walk-sound option is on (also `RemoveFromSearch`/`PlaySound`/deny-loop plumbing). SP-reachable: group move orders. |
| 9 | `src/CGameAIBase.cpp:4670` | “Check cast” in `StartMusic` | **RESOLVED** | Cast is exact: `CGameArea::PlaySong(SHORT slot, DWORD flags)` (0x479E80) gets `m_curAction.m_specificID` (+0x52C) in the SHORT slot and `m_specificID2` (+0x530) as flags; the exe pushes a dword but the callee declares SHORT. Delete the TODO. |
| 10 | `src/CInfCursor.cpp:178` | “Check cast” (tooltip width) | **RESOLVED** | Cast is exact: the exe halves both frame widths (`sar ecx,1`/`sar edx,1`) and stores the 16-bit sum; `field_5DE` is SHORT. Delete the TODO. |
| 11 | `src/CInfCursor.cpp:409` | “Check cast” (`CInfToolTip` width) | **RESOLVED** | Same, verified at 0x597F7B/0x597F7D (`sar` both, `mov word ptr [esi+0x5DE], ax` at 0x597F88); field_5DE/5E0 are SHORT. Delete the TODO. |
| 12 | `src/CGameDoor.cpp:1487` | 0x48A48B calls TakePartyItem (0x463B30 not ported) | **PORT** (1 call) | 0x463B30 **is** `CGameAIBase::TakePartyItem`, already ported (`src/CGameAIBase.cpp:3934`; callers ExecuteAction and `CGameDoor::ToggleDoor`). The door sets action 116 + string1 = key resref and calls it on itself (`mov ecx,esi; call`): replace the TODO with `TakePartyItem();`. SP-reachable (keyed doors, key consumed on unlock). |
| 13 | `src/CGameDoor.cpp:1528` | 0x487E10-0x488493 special door cursors | **PORT** (block) | Inside `CGameDoor::OnActionButton` (0x487D10–0x488A1A): `m_nState == 2` cursor modes — spell on door (`CInfGame::UseMagicOnObject` 0x5BC450), thieving/bash group actions (`CAIObjectType`/`CAIAction` setup then `CAIGroup::GroupAction` 0x404D00), button-state updates, GetShare/ReleaseShare plumbing; the exe later switches on `m_iconIndex` (0x488A1C/0x488A30). SP-reachable. |
| 14 | `src/CProjectile.cpp:2802` | jump table 0x51EB93-0x528DEF | **PORT** (type 45 arm; rest RESOLVED) | The whole type dispatch lives in `CProjectile::DecodeProjectile` (0x51EAF0). The only missing branch is **type 45 at 0x5201C0-0x520265**: builds `CProjectile84D838` through the `CProjectile84E9C0` ctor (0x535F20), overwrites its vtable with 0x84D838, then sets its resrefs/fields (`+0x152`/`+0x15E` resrefs, `+0x16A`, `+0xE2`, sparkle/colour…). The listed assert-only types (19, 39, 43, 44, 46, 58…) are already reproduced by the default path — RESOLVED, replace the surrounding text. SP-reachable (generic projectile type 45). |
| 15 | `src/CProjectile.cpp:2808` | type 45 builds `CProjectile84E9C0` | **PORT** (same arm) | Duplicate of #14’s arm; merge into one PORT row: range **0x5201C0-0x520265**, class `CProjectile84D838` already declared (`src/CProjectile84E9C0.h:35`) and its `Fire` 0x5367C0 ported, so the arm is portable as-is. |
| 16 | `src/CProjectileBAM.cpp:594` | range note citing the SingleTarget range | **RESOLVED** (stale text) | No missing code: the block was ported in #178 at this function's own **0x52C3D4-0x52C58B**, and the SingleTarget copy at **0x5794F1-0x5796A8**; only the word “TODO” in the historical note triggers the issue. Rewrite as “…; the pre-#173 text here cited the SingleTarget range”. |

## PORT list (ranges, reachability, evidence plan)

1. **`CMessageFireProjectile::Run`** 0x5007F0, store **0x500906-0x500909** — SP
   (whirlwind projectiles); update `docs/evidence/5007F0.md`, test by queueing a
   FireProjectile message (type 305) and checking `m_wanderSeed`.
2. **`CGameEffectFindFamiliar::ApplyEffect`** 0x4B9EB0, call **0x4BA3C6** — SP
   (Find Familiar); update `4B9EB0.md`; the call can be executed in a familiar
   fixture, the whole effect needs a live area → read-only for placement.
3. **`CAIGroup::GroupSetTarget`** 0x4063E0, missing **0x406774-0x4071CD** — SP
   (group move orders); update the 0x4063E0 evidence; tests: two-member group
   order with formation offsets + SmallWait rand pin, else replay.
4. **`CGameDoor::ToggleDoor`** 0x489680, call **0x48A48B** — SP (keyed door);
   evidence 0x489680/463B30, test: locked door with key → TakePartyItem runs
   (key removed).
5. **`CGameDoor::OnActionButton`** 0x487D10, missing **0x487E10-0x488493** — SP
   (cursor modes on doors); update the 0x487D10 evidence; needs a replay for the
   cursor-mode paths, spell-on-door can be a fixture check.
6. **`CProjectile::DecodeProjectile`** 0x51EAF0, missing arm
   **0x5201C0-0x520265** (type 45) — SP (generic projectile); update
   `51EAF0.md`; test: `DecodeProjectile(45)` yields a `CProjectile84D838` and
   the ported Fire path runs.

## KEEP list

None — every line has an exe answer, a small fix, or a block with a verified
boundary.

## Cross-part note: `src/CMessage.h:21/22` PLAYER_ID TODO

`CNetwork.h` defines `typedef DWORD PLAYER_ID` and includes only `mfc.h`, so
including `CNetwork.h` from `CMessage.h` would not create a cycle — but
`CMessage.h` is included almost everywhere, so pulling the network header in is
the wrong direction. Use the neutral-header route (to match part B): move the
single `typedef DWORD PLAYER_ID;` into a shared neutral header (`BalDataTypes.h`
is the natural home) and include that from both `CMessage.h` and `CNetwork.h`,
then delete the duplicate declaration. The TODO becomes a short NOTE pointing at
the neutral header; no behaviour and no forward-declaration changes.

## Note for the survey doc

The two portrait TODOs (#1, #2) and `CMessageDoorOpen::MarshalMessage` (#3) are
**MP-only** paths (character-slot reply / door-open message under ADR 0002), so
their replacement text is a NOTE rather than a port; `src/CProjectile.cpp:2802/2808`
are one PORT (the type-45 arm) with the rest of the jump-table text RESOLVED and
the already-ported assert list kept as-is; `src/CGameDoor.cpp:1487` and the type-45
arm are **already-ported helpers that only need the call/arm wired**. The two
`#178` range references (#16) just need the historical wording cleaned.

# #190 survey — part D: the small-file TODOs

Read-only against main `56e6dddb`; no commits, no git mutation. Method: each TODO read in context; the containing function's exe listing/decompile (`tools/parity/annotate.py`, `ghidra-exports/decompile/`), callers from `callgraph.tsv`, and raw disassembly where the decompile hid stores/branches.

## Counts (part D's unique rows)

| disposition | rows |
|---|---:|
| **RESOLVED** | **13** |
| **PORT** | **1** |
| **KEEP** | **3** |
| **total** | **17** |

The task brief said 18; the lead's bullet list has 17, and the two extra header rows (`src/CGameRemoteObjectArray.h:10`, `src/CMessage.h:21`) are already covered by parts B and C, so they stay there for the unique 70-line accounting (note at the end).

## Per-line table

| where | disp. | answer / range |
|---|---|---|
| `src/CSoundProperties.cpp:6` | **RESOLVED** | Exe `Init` 0x7C20E0 tests **only `KSPROPERTY_SUPPORT_SET`**: at 0x7C21CE/0x7C2229/0x7C2294 the compiled test is `(support & 2) \| 1 == 3` (ebx=1; 0x7C20E8). The tree's parenthesized `(support & SETGET) == SETGET` requires **both** GET and SET -> stricter than the original. The original's unparenthesized macro degenerated to the SET bit. Replace the three tests with `(support & KSPROPERTY_SUPPORT_SET) == KSPROPERTY_SUPPORT_SET` + NOTE; the whole EAX path is dead here anyway because `CChitin::GetEAXActive()` 0x78E6E0 is hard `FALSE`. |
| `src/CImm.cpp:215` | **RESOLVED** | Exe 0x7C2BD0 has exactly `local_40[52]` (and `sprintf(local_40, "%d:%s  ")`); 52 is the original's stack buffer size, not odd. Replace TODO with a NOTE (the original can overflow for candidates >44 chars — kept as the original defect). |
| `src/CAIObjectType.cpp:731` | **RESOLVED** | Exe 0x40AFE0 uses partial alignment masks: low nibble 1/2/3 = good/neutral/evil, high nibble 0x10/0x20/0x30 = lawful/neutral/chaotic. Recommend `CAIOBJECTTYPE_ALIGNMENT_GOOD/_NEUTRAL/_EVIL` (0x01/0x02/0x03) and `_LAWFUL/_NEUTRAL_AXIS/_CHAOTIC` (0x10/0x20/0x30) next to the existing nine combos, and replace the literals; no behaviour change. |
| `src/CInfinity.cpp:787` | **RESOLVED** | Exe 0x5CBC80 byte +0x70 (`m_nVRamFlags`) = `((((a2!=0) ^ old) & 1) ^ old) & 0xFD` -> **bit0 = a2, bit1 = 0, bits 2-7 preserved**. `CResTile::CResTile` 0x780650 never initialises +0x70, so `old` is uninitialised (original defect). Tree's `= 0` is wrong for a2=TRUE; replace with the faithful expression (`m_nVRamFlags = (a2 ? 1 : 0) \| (m_nVRamFlags & 0xFC);`) + NOTE. Unobservable today: only bit1 is manipulated by CInfinity, bit0 is never read. |
| `src/CSound.cpp:132` | **RESOLVED** | Exe 0x7A9020 literally `return nBytesRead != 0x4A6` (1190). `CopyWaveData` returns the decoded byte count for WAVC (and 0 for the uncompressed RIFF memcpy path), so `CopyData` fails only when a compressed stream decodes exactly 1190 bytes. No named constant exists; NOTE the literal and the asymmetry, no code change. |
| `src/CDimm.cpp:50` | **RESOLVED** | Exe 0x782020: the `free` at +0x250 is **CDimmKeyTable's inlined destructor** freeing `m_cKeyTable.m_pResFileNameEntries` (m_cKeyTable at 0x24C, field at +4). Replace TODO with a comment naming the member; the other key-table members are implicitly destroyed. |
| `src/CDimmKeyTable.cpp:19` | **RESOLVED** | "Refactor, looks ugly" is the exe's linear-probing insert with `ExtendTable`/re-hash (0x78AEF0), not a question about behaviour. NOTE: keep the loop shape for parity; any cleanup is optional and out of scope. |
| `src/CDimmKeyTable.cpp:219` | **RESOLVED** | Exe 0x78B410 on a warned miss builds `"Could Not Find Resource: <resref>.<ext>\r\n"` (with `CChitin::TranslateType` vtable+0x4C) and then `strcmp(..., "NONE")` and **discards the result — no output/side effect**. It is reachable (several `FindKey(..., TRUE)` callers) but dead code; the tree's empty branch is faithful. Replace TODO with a NOTE (or delete the empty block). |
| `src/CResFile.cpp:313` | **RESOLVED** | Exe 0x78A280 dereferences: `return *(DWORD*)(field_20 + 2);`; the tree returns **pointer+2** — wrong. `field_20` is a pointer to a 2-byte-prefixed record whose DWORD at +2 is a size (the WSO fork calls it `m_pFileBuffer`; not declared here). Replace with the dereference; NOTE the residual identity: no writer appears in the exported `CResFile`/`ResourceManagerBIFEntry` functions and the fallback never fires in the captured traces (evidence 78A280). |
| `src/CTimerWorld.cpp:227` | **RESOLVED** | Exe 0x54F172-0x54F1A3: `16682716 = 0xFE8EDC = 2^24 - TIME_DUSK` (2^24-94500); after `<<8` the 2^24 wraps, and `0xE90452D5 >> (32+12)` is the `/4500` magic. Simplify to `BYTE nNewPercentage = static_cast<BYTE>(255 - ((time - TIME_DUSK) << 8) / TIMESCALE_MSEC_PER_HOUR);` |
| `src/CTimerWorld.cpp:234` | **RESOLVED** | Same derivation: `16750216 = 0xFF9688 = 2^24 - TIME_DAWN` (2^24-27000) -> `BYTE nNewPercentage = static_cast<BYTE>(((time - TIME_DAWN) << 8) / TIMESCALE_MSEC_PER_HOUR);`. Apply the same simplification to the twin formulas at lines 187/193. |
| `src/CResText.cpp:38` | **RESOLVED** | Exe 0x7808E0: **no store to +0x50 (`m_bParsed`) anywhere** in CResText's five functions except the ctor and `Release` storing 0; `CRes::Demand` 0x77E390 has none either. So the field is never TRUE in the original: the post-Parse `if (!m_bParsed) return NULL` is the original's dead/negative check (Demand answers NULL after parsing). Tree matches; replace TODO with a NOTE. |
| `src/CVidPalette.cpp:1314` | **RESOLVED** | Exe 0x7C04B0: `local_28 = 0xFF << RShift`, `local_30 = (0xFF-1) << RShift`; if the realized colour equals `local_28` it is substituted with `local_30` (green-key avoidance so the mode's 0x00FF00 can't become a palette colour; 16-bit WORD compare). The tree's v10/v11 already does exactly this; remove TODO with a NOTE. |
| `src/CResWave.cpp:150` | **PORT** | Exe 0x77E8A0 advances chunks by **header(8) + padded length**: `piVar5 = piVar4 + ((len+1) & ~1)` with `piVar4 = chunk-header+8`. The tree advances only `(dwLength+1)&~1` from the chunk **header** — 8 bytes short, so multi-chunk RIFF files misparse. |
| `music/sectionsize.cpp:172` | **KEEP** | Third-party yf-derived; per the issue keep as KEEP. Settle with the upstream yf source or a trace/call-site review of `yfSectionSizeManager`'s null-list branch (looks like an unreachable "insert into empty list" cleanup); no exe/project relevance. |
| `src/CChitin.cpp:240` | **KEEP** | Future assembly-parity note for `CChitin::CChitin` 0x78E2A0. Settle by completing the CChitin/CNetwork/CGameSpy member layout (many `#guess` offsets remain), then diff the compiler's generated ctor asm against the exe. |
| `src/CChitin.cpp:322` | **KEEP** | Same for `CChitin::~CChitin` 0x78E930 (dtor body 615 B); same trigger condition. |

## PORT entry

**`CResWave::ParseNormalWave` 0x77E8A0** (function 147 B) — RIFF chunk advance must include the 8-byte chunk header. The exe computes `piVar5 = piVar4 + ((uVar2 + 1) & 0xFFFFFFFE)` where `piVar4 = piVar5 + 2` (the chunk header + 8, i.e. its data start); the tree does `pCurr += (dwLength + 1) & ~1` from the chunk header, so it re-reads the last 8 header bytes as the next chunk type/length and misparses any RIFF with more than one chunk before `data`.

One-line fix at `src/CResWave.cpp:151`:

```cpp
        pCurr += 8 + ((dwLength + 1) & ~1);
```

Test: a synthetic RIFF (`"RIFF"`, size, `"WAVE"`, then a `fmt ` chunk followed by a `data` chunk) through `CResWave::Parse`/`ParseNormalWave`, asserting the wave format/data pointers and sizes are picked up; the WAVC compressed path is separate and unaffected. No `rand`, no area needed.

## KEEP list and what would settle each

1. **`src/music/sectionsize.cpp:172`** — third-party-derived yf code. Settled only by upstream yf source, or a targeted review/trace of `yfSectionSizeManager` showing whether the null-`sectionsizes` branch is reachable; per the issue it stays KEEP.
2. **`src/CChitin.cpp:240`** — generated-asm parity for `CChitin::CChitin` 0x78E2A0: settle once every CChitin/CNetwork/CGameSpy member offset is pinned (the header still carries `#guess` fields) and then compare the compiler's ctor output instruction-by-instruction.
3. **`src/CChitin.cpp:322`** — same for `CChitin::~CChitin` 0x78E930.

## Notable corrections / residuals

- **CResWave is a real 8-byte bug**, not a question — the only PORT in this part: chunk advance must be `8 + ((len+1)&~1)`, not `(len+1)&~1`.
- **CResFile fallback is a genuine code error** (`pointer+2` returned instead of `*(pointer+2)`); the exe dereferences the DWORD at `field_20+2`. `field_20`'s producer is still not located in the exported CResFile/resource-manager functions and the fallback never fires in the Frida captures (evidence 78A280), so the pointed-to C++ type is a residual identity note; the code fix is unambiguous.
- **CSoundProperties**: the original only tests `KSPROPERTY_SUPPORT_SET` at all three sites; the tree's stricter SET+GET test is a divergence, but it is unreachable on this platform (`GetEAXActive` = FALSE), so it is a NOTE-level fix.
- **CInfinity `m_nVRamFlags`**: the exe expression is a bitfield-style update (bit0 = `a2`, bit1 cleared, bits 2-7 preserved from the never-initialised base field) — the tree's plain `0` is wrong for `a2=TRUE`; only bit1 is ever read by CInfinity, so no observable behaviour changes today.
- **CTimerWorld**: both magic constants are `2^24 - TIME_*` (`16682716 = 2^24-TIME_DUSK`, `16750216 = 2^24-TIME_DAWN`); the `2^24` cancels through the `<<8` and the `0xE90452D5 >> 44` is `/4500`, so the two formulas reduce to `255 - ((time-TIME_DUSK)<<8)/H` and `((time-TIME_DAWN)<<8)/H`. The same simplification applies to the twin formulas at `src/CTimerWorld.cpp:187/193`.
- **CResText `m_bParsed`**: never set TRUE — only the ctor and `Release` store 0, and neither `CResText`'s parse (inlined in Demand 0x7808E0) nor `CRes::Demand` 0x77E390 writes +0x50; the original's post-Parse NULL check is dead. Tree is faithful; document with a NOTE.
- **CImm `buffer[52]`**: exactly the exe's stack buffer (`local_40[52]` at 0x7C2BD0); "odd" is the original's sizing, with the original's overflow risk kept.

## Header rows note

`src/CGameRemoteObjectArray.h:10` and `src/CMessage.h:21` ("TODO: Reuse from `CNetwork`") are the same-family header TODOs but are **already covered by parts B and C**, so they are excluded here to keep part D's unique accounting at 17 rows (the brief's "18" counts one of them). Both are code-sharing suggestions only — the `CNetwork` types are DirectPlay-shaped and stay local under ADR 0002; no runtime question.


## Work plan

| stream | rows | files | shape |
|---|---|---|---|
| **N1** `CGameSprite` RESOLVED rewrites | 9 | `CGameSprite.cpp` | TODO → NOTE batch (incl. the two stale area-fifteen leftovers) |
| **N2** `CInfGame`/`CGameArea`/headers RESOLVED rewrites | 16 | `CInfGame.cpp`, `CGameArea.cpp`, `CGameRemoteObjectArray.h`, `CMessage.h` (+ the optional `PLAYER_ID` neutral-header hoist) | TODO → NOTE batch |
| **N3** remaining RESOLVED rewrites | 22 | `CMessage.cpp`, `CGameAIBase.cpp`, `CInfCursor.cpp`, small files | TODO → NOTE batch, one commit per file family |
| **F1** small code corrections from RESOLVED rows | 4 rows | `CResWave.cpp` (bug), `CResFile.cpp` (deref bug), `CInfinity.cpp` (VRam flags), `CSoundProperties.cpp` (SET-bit test) + `CTimerWorld.cpp` formula simplification | one fix PR with tests where drivable (RIFF wave, timer percentages) |
| **P1–P7** `CGameSprite` PORT rows | 12 | `CGameSprite.cpp` | tint block; five dispatch arms (one PR); SetMarkedSpell; SpellWait; MarkSpellAndObject; turn-undead modal; the two `m_wanderSeed` stores (one PR) |
| **P8–P13** part-C PORT rows | 7 | `CMessage.cpp`/`CGameEffect.cpp`/`CAIGroup.cpp`/`CGameDoor.cpp`/`CProjectile.cpp` | one PR per function family |
| **P14** `CResWave` fix | 1 | `CResWave.cpp` | rides with F1 |

KEEP rows need no code: they stay as-is with the "what would settle it" text recorded above.

## Corrections beyond the TODO text (worth a second look in review)

1. **`CSoundProperties::Init` divergence** — the tree requires `(support & (GET|SET)) == (GET|SET)`, the exe
   only tests the SET bit. Unreachable on our platform (`Chitin::GetEAXActive()` is hard FALSE), but it is
   a fidelity divergence; the fix is three one-line tests.
2. **`CInfinity` `m_nVRamFlags`** — the faithful expression sets bit 0 from the argument, clears bit 1, and
   preserves bits 2-7; the tree's `= 0` drops the preserved bits. The field is uninitialised in the
   original, so the original's value is undefined on the first call; the port keeps the write shape but
   should not claim `= 0` is the exe behaviour.
3. **`CResText::m_bParsed`** — the survey's answer is that **no exported function ever sets it TRUE** on the
   parse path: text `Demand` answers NULL after parsing in the original too. The tree matches; the NOTE
   should say so rather than implying a missing setter.
4. **`CMessage`/`CGameRemoteObjectArray.h` `PLAYER_ID`** — three identical `typedef DWORD PLAYER_ID`
   copies. The recommendation is to hoist it to a neutral header (not to include `CNetwork.h` from the
   object-array header, which would drag the network class into a hot include graph). Purely a refactor;
   say if you want it done or documented instead.
5. **`CInfGame`'s four `Move to CRuleTables` rows** — the exe keeps those functions on `CInfGame`
   (`CInfGame::GetSpellcasterIndex`/`Class`/`ClassMask`/`DomainIndex`), and they are literal
   switch/bit-test bodies with no CRuleTables data. The survey recommends leaving them where they are and
   rewriting the TODOs as NOTEs; moving them would diverge from the binary for no behaviour gain.

## Verification

- All 70 lines read in the tree at `56e6dddb`; every answer is backed by the containing function's listing
  or decompile with the address quoted.
- The cast rows were checked at the load/store width level (`word`/`byte` moves), not by type inspection.
- The two bug fixes (CResWave chunk advance, CResFile dereference) were verified from the raw disassembly
  where the decompile obscured the offset arithmetic.
- Read-only: no commits and no git mutation during the survey.
