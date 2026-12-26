---
address: 0x6BACE0
name: CGameAnimationTypeMonsterQuadrant::IsFalseColor
oracle_case:
kind: trace
trace_source: emu c6bace0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:5f7aadba0d872e4da3688b19a3d5a491a5f5e600256d18dbb0a1d0679586584f at:e11da6eab8d1 sets=3 equal=3
ghidra_version: 12.1.4
---

# 0x6BACE0 CGameAnimationTypeMonsterQuadrant::IsFalseColor

## Decompiled (Ghidra)

```c
undefined4 CGameAnimationTypeMonsterQuadrant::IsFalseColor(void)

{
  int in_ECX;
  
  return *(undefined4 *)(in_ECX + 0x44e);
}
```

## Callers

- 0x85B508 (not in a function)

## Callees

None.

## Notes

## Emulation

- `zero`: EQUAL(layout)
- `one`: EQUAL(layout)
- `val-10000`: EQUAL(layout)

Case module: tools/emu/cases/c6bace0.py
