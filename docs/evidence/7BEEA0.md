---
address: 0x7BEEA0
name: CVidPalette::CVidPalette
kind: trace
trace_source: emu c7beea0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:5df3fad211f525970ff65a3d63ac95101c702d2b8c02d35b9077c5789296654e at:e1585f3c5d87 sets=2 equal=2
---

# 0x7BEEA0 CVidPalette::CVidPalette

## Decompiled (Ghidra)

```c
CVidPalette::CVidPalette(USHORT nType)

{
  this = (CVidPalette *)ECX;             // esi @0x7BEEA6
  m_nEntries = 0;                        // dword [esi+0xC]=ebx(0) @0x7BEEAB
  m_bPaletteOwner = FALSE;               // byte [esi+0x16]=bl @0x7BEEAE
  m_bSubRangesCalculated = FALSE;        // dword [esi+0x18]=ebx @0x7BEEB1
  m_pPalette = NULL;                     // dword [esi+8]=ebx @0x7BEEB4
  SetType(nType);                        // 0x7BEEB7 -> 0x7BEF30, ret 4
  rgbGlobalTint = 0x00FFFFFF;            // dword [esi+0x10]=0xffffff @0x7BEEC1
  m_nAUCounterBase = 0;                  // dword [esi+4]=ebx @0x7BEEC8
  m_nAUCounter = 0;                      // dword [esi]=ebx @0x7BEECB
  m_rangeColors[0..3] = 0;               // dword [esi+0x1C]=ecx @0x7BEECD
  return this;                           // eax=esi @0x7BEECF
  m_rangeColors[4..5] = 0;               // word [esi+0x20]=cx @0x7BEED2
  m_rangeColors[6] = 0;                  // byte [esi+0x22]=cl @0x7BEED7
                                         // 0x7BEEDA ret 4 (returns eax=esi)
}
```

## Notes

- thiscall ctor, `ret 4`, returns `this` in eax (0x7BEECF before the
  interleaved rangeColors stores at 0x7BEED2/0x7BEED7 — MSVC scheduled
  the return value ahead of the two trailing zero stores).
- Zero-fill then the REAL SetType (0x7BEF30, see 7BEF30.md): the ctor
  zeroes [+0xC]/[+0x16]/[+0x18]/[+8] BEFORE the call, so SetType's
  TYPE_RANGE arm sees m_pPalette NULL and never reaches operator delete.
- rgbGlobalTint = 0xFFFFFF with alpha byte 0 (dword [esi+0x10]).
- m_rangeColors (7 bytes at +0x1C) zeroed as dword/word/byte — the exe
  inlines the three stores; ours (src/CVidPalette.cpp:544) writes
  `memset(m_rangeColors, 0, sizeof(m_rangeColors))`, which MSVC keeps as
  a CRT memset import.  The memset stub is OURS-SIDE ONLY ('import'
  specs resolve against ours' import table; the exe's CRT is statically
  linked and has no memset import) — kind 'iat', action 'fill',
  inline_ok so it never enters the strict calls comparison.
- this is garbage-seeded 0x99 across all 0x24 bytes before entry: every
  byte the ctor+SetType touch is overwritten, and untouched bytes (only
  possible padding — none at 0x24) would compare anyway.
- Ours (src/CVidPalette.cpp:533) matches field-for-field in the same
  order; SetType is ours' real ?SetType@CVidPalette@@QAEXG@Z on both
  sides, executed as plain code (no stub).

## Emulation

- `type-0`: EQUAL
- `type-1`: EQUAL

Case module: tools/emu/cases/c7beea0.py

