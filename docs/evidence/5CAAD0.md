---
address: 0x5CAAD0
name: CInfGame::GetSpellType
exemption: ""comment-only change (#190 part B): the TODO at src/CInfGame.cpp:12008 was rewritten to a NOTE after checking the exe; the body is unchanged. The NOTE records that the original formats the invalid-spell message and drops it (0x5CABEE-0x5CAC15).""
parity_waiver: ""asm 2026-12-02 w190-notes2: the three flagged callees are pre-existing inline traffic of the untouched body: CString_Construct/CString_Destruct/CString_Format 0x7FCC88/0x7FCC1A/0x7FAEE8 are the sError CString the port builds and drops; no game call is missing. The change is comment-only (TODO->NOTE). The RE002/RE001/RE003 lints at L12025-12026 are pre-existing at base origin/main (the narrow-literal/LPCSTR Format line was already there).""
kind: read-only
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
