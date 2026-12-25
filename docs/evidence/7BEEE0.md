---
address: 0x7BEEE0
name: CVidPalette::~CVidPalette
oracle_case: tools/emu/cases/c7beee0.py
kind: trace
trace_source: emu c7beee0 orig:0 ours:0 at:0000000 sets=0 equal=0
ghidra_version: 12.1.4
parity_waiver: "asm 2026-12-23 claude: the change only respells a free, a shift or a wrapping sum and removes no call; the flagged callees (operator_delete) were flagged before it and are CRT, CString, list, lock and destructor helpers the port spells inline or through its own classes"
---

# 0x7BEEE0 CVidPalette::~CVidPalette

## The frees (2026-12-23)

```
0x7beef2  call 0x7fc984              ; operator delete
```

VC6 has one operator delete for `delete` and `delete[]`, so the exe does not show
which the source used. Ours allocates `m_pPalette` with new[]; `delete` on it is
undefined and now is `delete[]`. The element types have no destructor, so nothing
else runs.

## Notes

Frees the palette only when the type at +0x14 is 1 (range) and the owner flag
at +0x16 is set (0x7beee0-0x7beef2).
