---
address: 0x4EDCA0
name: CtrlAltDelete_AddSpellClass
kind: trace
trace_source: emu c4edca0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:39eae5c44705b5ab50c01af2aa0b54e27711fc356c3e14d067321d24ab875717 at:298365b462cf sets=12 equal=12
parity_waiver: "asm lints 2026-12-11 port1: body unchanged since it landed; this change only split its // 0xADDR marker onto its own line (cb9510cfa), which made the checker treat it as touched. The flagged callees are the standing CString member spellings (CString_Destruct/operator=), the UTIL_ASSERT expansion (CUtil::UtilAssert) and inlined ctors; the lints (narrow Format literals, sub_ names) predate this change and are left for a dedicated cleanup."
ghidra_version: 12.1.4
---

# 0x4EDCA0 CtrlAltDelete_AddSpellClass

Free function in the original's CtrlAltDelete.cpp, `__stdcall`-shaped
callee-cleaned `void AddSpellClass(const BYTE& nClass, DWORD dwCount)`
(`ret 8`), 692 bytes (0x4EDCA0-0x4EDF53). ecx (the console's this,
forwarded by the dispatcher chain) is not read: it is overwritten at
entry and the game comes from the 0x8CF6DC global. Ported in commit
dcdc1ff05.

## Body

`nClass` arrives as a byte reference (the callers stage a local byte and
push its address); `dwCount` is by value. Resolves the class's grouped
spell list — `&game->m_spellsByClass[game->GetSpellcasterIndex(nClass)]`
(0x5CA5D0, index scaled by the 0x4C CGroupedSpellList stride) — then
walks the party through `m_group.m_memberList` (head node at
game+0x388E; the guard's `add 0x3884` test at 0x4EDCE5 is a dead
null-game artifact) and, per member, GetDeny/ReleaseDeny round trip as
in CAIGroup::GroupAction (0x404D00), retrying SHARED and DENIED;
rc != SUCCESS advances without release (0x4EDF3E).

Per member: `for (nLevel = 0; nLevel < m_nHighestLevel; nLevel++)`
(0x4EDF08 `inc/cmp/jb`, exclusive) and `for (nIndex = 0; nIndex <
m_lists[nLevel].m_nCount; nIndex++)` (0x4EDD9D `jae` exit, exclusive),
with the exe's inlined checked accesses (UTIL_ASSERT 0x780C00 at
0x8A7DCC/0x8AA868/0x8AA844 — CSpellList.cpp lines 772/724/725 and the
m_spells lines 652/653) read as direct member access. Each entry's id
(`m_pList[nIndex].m_nID`, stride 8) indexes the game's master
`m_spells.m_pList` (CResRef, stride 8) for
`AddKnownSpell(nClass, nLevel, m_spells.m_pList[nID], dwCount, dwCount, 0)`
(0x724930 at 0x4EDE8E; a4/a5 both dwCount, a6 0 — all by reference).

Inside the inner loop, immediately after AddKnownSpell (0x4EDE93):
`if (nClass == 2 || nClass == 10)` — BARD and SORCERER, whose casters
draw from a per-level count rather than a book per spell — tops up the
sprite's count with three separate GetSpellsAtLevel calls (0x724790 at
0x4EDEA8/0x4EDEBD/0x4EDEE2), each with the current (nClass, nLevel):
read `field_14`, store `field_14 + dwCount`, then
`sub_725D30(dwCount, FALSE)` (0x725D30; a1/a2 by reference, FALSE a
staged byte). The port spells the three calls out.

## Callers

In tree: CtrlAltDelete_AddSpell 0x4ECC70's "ALL" arm (all 7 spellcaster
indices) and each named-class arm (BARD 2, CLERIC 3, DRUID 4, PALADIN 7,
RANGER 8, SORCERER 10, WIZARD 11) — 8 call sites in the exe, all in the
function ported alongside this one.

## Test

Not driven directly: the effect (known-spell books and per-level cast
counts on party sprites) needs a live world with the game's
m_spellsByClass lists filled and the object array populated, which the
Catch2 suite does not build. The dispatcher arm that reaches it is
covered by tests/test_cluaconsole.cpp [clua].

## Emulation

- `ok`: EQUAL
- `retry`: EQUAL
- `bard`: EQUAL
- `sorcerer`: EQUAL
- `deny-fail-continue`: EQUAL
- `empty-party`: EQUAL
- `highest-zero`: EQUAL
- `empty-bucket`: EQUAL
- `two-members-fail-then-ok`: EQUAL
- `two-entries-count-five`: EQUAL
- `two-members-retry`: EQUAL
- `count-wrap`: EQUAL

Case module: tools/emu/cases/c4edca0.py


## Notes

Re-adds every spell a caster of nClass knows up to m_nHighestLevel:
walks the m_group member CObList head at [pGame+0x388E] inline, GetDeny()s
each member id (retrying on DENIED/SHARED), then per level 0..highest-1
walks m_spellsByClass[idx] = pGame + idx*76 + 0x4C18 ({m_pList,m_nCount}
per level at +n*8, m_nHighestLevel at +0x48) and AddKnownSpell()s each
entry id through m_spells.m_pList at [pGame+0x4BF8] (8-byte CResRef
entries).  A trailing arm gated on the nClass byte (2=BARD or 10=SORCERER)
calls GetSpellsAtLevel() three times, RMWs +0x14 of the returned list
(+= dwCount), and hands the list to sub_725D30.

exe 0x4EDCA0 ret 8 (docs/evidence/4EDCA0.md); ours is a cdecl free
function of the same shape (CtrlAltDelete.cpp).  Divergences the fixture
absorbs, all call-vs-inline only:
  - exe materializes pGame inline from *g_pBaldurChitin+0x1C54;
    ours calls CBaldurChitin::GetObjectGame (stub, ours-only, inline_ok,
    pure ret of the same pGame blob -- rets feed nothing recorded).
  - exe reads the object array inline: CGameObjectArray is EMBEDDED in
    CInfGame (exe materializes the receiver as `lea ecx,[eax+0x372c]`,
    no pointer load); ours calls CInfGame::GetObjectArray twice (stubs,
    ours-only, inline_ok, pure ret of pg + ours' m_cObjectArray offset
    resolved from the build PDB via layout.our_offsets -- the ret IS the
    recorded GetDeny/ReleaseDeny receiver, so both sides record the same
    receiver token, and any ours-side layout drift would diverge it).
  - top-level: exe stdcall ret 8 vs ours cdecl -- top-level callee pops
    are unobserved, both sides run 'cdecl' (c4edf60 precedent).
  - ours pushes the GetDeny/ReleaseDeny BYTE bType argument as `mov cl,
    [constant]` into a dirty ecx (high bits = pGame) while exe does
    `xor edx,edx / mov dl` -- arg_masks 0xFF on the bType slot masks the
    declared BYTE width.

Everything else is checked: both sides branch on their OWN image bytes
for the deny status enum (SUCCESS=0 SHARED=4 DENIED=5 THREAD_ASYNCH=0,
verified equal in both images), the member walk, level loops, entry id
arithmetic (the AddKnownSpell CResRef& argument is &m_pList[id], so the
recorded argument token proves both sides computed the same id) and the
bard arm's +0x14 read-modify-write.

Second read (task 259), whole listing 0x4EDCA0-0x4EDF53 against
CtrlAltDelete.cpp: same, no src change.  Sets added: sorcerer (nClass 10,
the other half of the arm), deny-fail-continue (DELETED: member skipped,
no ReleaseDeny), empty-party, highest-zero, empty-bucket (count 0 skips a
level), two-members-fail-then-ok (second member's id, object, receiver),
two-entries-count-five (inner loop's second round, dwCount 5 on both
lanes), two-members-retry (retries then skip, then retry then SUCCESS),
count-wrap (+0x14 RMW wraps as UINT).  Exe flips after build, each !=
EQUAL on the sets that run the instruction: 0x4EDD46/0x4EDD52 retry je ->
nop (retry DIFF), 0x4EDD5E jne -> je (5 sets DIFF), 0x4EDD6F jbe -> jne
(DIFF), 0x4EDCF0/0x4EDCE5 je -> jne (DIFF), 0x4EDD1D bType byte + 1
(DIFF), 0x4EDDA1 jae -> jb and 0x4EDF12 jb -> jmp (loop bounds, DIFF /
ERROR), 0x4EDE98 je -> jne and 0x4EDE9C jne -> je (class 2 / 10, DIFF on
the set that owns the class, EQUAL on the other, as it must be),
0x4EDE72 SIB scale 8 -> 4 (level stride, DIFF), 0x4EDE8A dwCount lane
(DIFF), 0x4EDEBA [eax+ebx] -> [eax+ebp] (ERROR), 0x4EDEDD flag 0 -> 1
(DIFF), 0x4EDEDE count lane (ERROR).  12 sets EQUAL, 33/45 blocks.

NOT TESTED: the five assert bodies (ids 0x304/0x2D4/0x2D5/0x28C/0x28D,
the 12 missed blocks) -- every set keeps highest <= 2, nLevel/nIndex < 9,
ids < 64 and planted lists non-null; the callee bodies (all stubbed, the
deny status values are bytes of each side's own image, never computed);
the top-level callee pops; the +0x14 RMW is seen through the slist cell
only (GetSpellsAtLevel always answers the same list, so a wrong choice
between its three calls shows only through the call order, which is
recorded). The callees are stand-ins that record their
receiver and arguments; what the function writes is compared byte by byte.

## Emulation

- `ok`: EQUAL
- `retry`: EQUAL
- `bard`: EQUAL
- `sorcerer`: EQUAL
- `deny-fail-continue`: EQUAL
- `empty-party`: EQUAL
- `highest-zero`: EQUAL
- `empty-bucket`: EQUAL
- `two-members-fail-then-ok`: EQUAL
- `two-entries-count-five`: EQUAL
- `two-members-retry`: EQUAL
- `count-wrap`: EQUAL

Case module: tools/emu/cases/c4edca0.py
