---
address: 0x6BACF0
name: CGameAnimationTypeMonsterQuadrant::IsMirroring
oracle_case:
kind: trace
trace_source: emu c6bacf0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:5f7aadba0d872e4da3688b19a3d5a491a5f5e600256d18dbb0a1d0679586584f at:e11da6eab8d1 sets=7 equal=7
ghidra_version: 12.1.4
---

# 0x6BACF0 CGameAnimationTypeMonsterQuadrant::IsMirroring

## Decompiled (Ghidra)

```c
undefined4 CGameAnimationTypeMonsterQuadrant::IsMirroring(void)

{
  int in_ECX;
  
  if ((DAT_008f8e14 != 0) && ((short)(ushort)*(byte *)(in_ECX + 0x452) < *(short *)(in_ECX + 0x44c))
     ) {
    return 1;
  }
  return 0;
}
```

## Callers

- 0x85B510 (not in a function)

## Callees

None.

## Notes

## Emulation

- `gate-off-gt`: EQUAL(layout)
- `on-gt`: EQUAL(layout)
- `on-lt`: EQUAL(layout)
- `on-eq`: EQUAL(layout)
- `on-neg`: EQUAL(layout)
- `on-ext-ff-gt`: EQUAL(layout)
- `on-ext-ff-lt`: EQUAL(layout)

Case module: tools/emu/cases/c6bacf0.py
