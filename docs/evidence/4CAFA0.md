---
address: 0x4CAFA0
name: CGameStatsSprite::RecordKill
kind: trace
trace_source: emu c4cafa0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:5a64d2186e0a78f72418e043bc02ad7b723f75854c0697d9263253cff26a2f23 at:006631745be1 sets=4 equal=4
ghidra_version: 12.1.4
---

# 0x4CAFA0 CGameStatsSprite::RecordKill

`void CGameStatsSprite::RecordKill(CGameSprite* pSprite)`, thiscall,
one stack arg (pSprite), ret 4.

## Decompiled

Read against capstone on IWD2.exe at 0x4CAFA0-0x4CB000 (22 instrs);
ours is ?RecordKill@CGameStatsSprite@@QAEXPAVCGameSprite@@@Z
(src/CGameStatsSprite.cpp).

- XP read: the exe inlines CGameSprite::GetDerivedStats() ->
  CDerivedStats::m_nXPValue as `mov edx,[eax+0x980]` (m_derivedStats
  base + m_nXPValue 0x60 combined); name read: inlined
  GetBaseStats() -> CCreatureFileHeader::m_name as
  `mov edx,[eax+0x5a4]`.
- Counters always bump: m_nChapterKillsNumber +0x18 and
  m_nGameKillsNumber +0x20 increment; the kill XP adds to
  m_nChapterKillsXPValue +0x14 and m_nGameKillsXPValue +0x1C.
- Strongest-kill pair (m_strStrongestKillName +0,
  m_nStrongestKillXPValue +4) is replaced only when the new XP is
  STRICTLY greater: `cmp edx,[ecx+4]; jbe skip`.

## Notes

- Callees: none stubbed. GetBaseStats/GetDerivedStats are trivial
  non-virtual member-offset returns in ours
  (src/CGameSprite.cpp:35967/35973) and run natively; ours' image is
  statically linked so its inlined-or-out-of-line split does not
  touch the compared state either way.
- Ours-side sprite cells resolve live from the build PDB
  (layout.nested_offset CGameSprite -> m_derivedStats -> m_nXPValue,
  CGameSprite -> m_baseStats -> m_name); exe cells are the exe
  literals 0x980/0x5a4. CGameStatsSprite offsets come from
  class_layout (src/ static_asserts pin 0x94 / +0x24 / +0x5C).
- No deviations: ours' source body matches the exe arm for arm.
- Sets:
  - stronger-replaces
  - weaker-keeps
  - equal-boundary-keeps
  - prev-zero-replaces

## Emulation

- `stronger-replaces`: EQUAL
- `weaker-keeps`: EQUAL
- `equal-boundary-keeps`: EQUAL
- `prev-zero-replaces`: EQUAL

Case module: tools/emu/cases/c4cafa0.py
