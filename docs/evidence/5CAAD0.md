---
address: 0x5CAAD0
name: CInfGame::GetSpellType
oracle_case: inf_game-5CAAD0
parity_waiver: ""asm 2026-12-02 w190-notes2: the three flagged callees are pre-existing inline traffic of the untouched body: CString_Construct/CString_Destruct/CString_Format 0x7FCC88/0x7FCC1A/0x7FAEE8 are the sError CString the port builds and drops; no game call is missing. The change is comment-only (TODO->NOTE). The RE002/RE001/RE003 lints at L12025-12026 are pre-existing at base origin/main (the narrow-literal/LPCSTR Format line was already there).""
kind: oracle
ghidra_version: 12.1.4
---

# 0x5CAAD0 CInfGame::GetSpellType

`GetSpellType` returns 1 for a known spell resref and 0 otherwise. The
comment-only change: `// TODO: Report error.` became a NOTE recording that the
original constructs and formats the "Invalid spell" message and then drops
it - no assert, no log (0x5CABEE Format, 0x5CABFF/0x5CAC10 destructors,
`xor al,al` return at 0x5CAC15).

Parity re-audited the function because the comment line is inside it; the asm
red is the pre-existing CString traffic, waived above.

## Notes

The oracle case inf_game-5CAAD0 compares it with the original: the four flat
{CResRef* m_pList; UINT m_nCount} lists are checked in the exe's order — songs
(3), shapeshifts (4), innate (2), spells (1) — with the invalid-spell path
formatting and dropping its CString (0). Each side's game is built by its own
layout (the exe's m_spells/m_innateSpells/m_songs/m_shapeshifts at
+0x4BF8/+0x4C00/+0x4C08/+0x4C10 on the original's block, our named members on
ours), filled with the same hand-built CResRef arrays; our CInfGame is not
laid out like the exe's. 34 inputs cover a hit in each list, the
first/middle/last entry of multi-entry lists, every pair of lists holding the
same resref (the precedence), each list alone and all four empty (NULL list,
count 0), a non-NULL list with count 0, an empty resref (also as a list entry)
and the fall-through 0 for absent, prefix and over-long resrefs. The exe
overwrites ecx with g_pBaldurChitin->m_pObjectGame and reads the lists off
that object while ours reads this->m_*; the case points the singleton's game
at the original's block and passes that same block as `this`, and does the
same on our side — the normal call shape, since every in-tree caller passes
the game object, so there is no behavioural delta today. The qualification is
a separate decision and is not fixed here.
