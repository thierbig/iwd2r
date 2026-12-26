---
address: 0x6AAFA0
name: CGameAnimationTypeMonster::DetectedByInfravision
oracle_case:
kind: trace
trace_source: emu c6aafa0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:5f7aadba0d872e4da3688b19a3d5a491a5f5e600256d18dbb0a1d0679586584f at:e11da6eab8d1 sets=4 equal=4
ghidra_version: 12.1.4
---

# 0x6AAFA0 CGameAnimationTypeMonster::DetectedByInfravision

## Decompiled (Ghidra)

```c
undefined1 CGameAnimationTypeMonster::DetectedByInfravision(void)

{
  int in_ECX;
  
  return *(undefined1 *)(in_ECX + 0x896);
}
```

## Callers

- 0x85B098 (not in a function)

## Callees

None.

## Notes

## Emulation

- `zero`: EQUAL(layout)
- `one`: EQUAL(layout)
- `val-5a`: EQUAL(layout)
- `max-ff`: EQUAL(layout)

Case module: tools/emu/cases/c6aafa0.py
