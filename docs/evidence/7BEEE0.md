---
address: 0x7BEEE0
name: CVidPalette::~CVidPalette
kind: trace
trace_source: emu c7beee0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:7d63bf657fa16309bc0b8ce56c3b3f51b594348487b02cc87786ada98f993ce3 at:af659a392f37 sets=12 equal=12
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

## Emulation

- `type0-owner0-colours0`: EQUAL
- `type0-owner0-colours1`: EQUAL
- `type0-owner1-colours0`: EQUAL
- `type0-owner1-colours1`: EQUAL
- `type1-owner0-colours0`: EQUAL
- `type1-owner0-colours1`: EQUAL
- `type1-owner1-colours0`: EQUAL
- `type1-owner1-colours1`: EQUAL
- `type2-owner0-colours0`: EQUAL
- `type2-owner0-colours1`: EQUAL
- `type2-owner1-colours0`: EQUAL
- `type2-owner1-colours1`: EQUAL

Case module: tools/emu/cases/c7beee0.py
