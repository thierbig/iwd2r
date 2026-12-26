---
address: 0x4BECF0
name: CGameEffectSetDoNoJump::ApplyEffect
kind: trace
trace_source: emu c4becf0 orig:0 ours:0 at:0000000 sets=0 equal=0
ghidra_version: 12.1.4
---

# 0x4BECF0 CGameEffectSetDoNoJump::ApplyEffect

## Decompiled (Ghidra)

```c
undefined4 CGameEffectSetDoNoJump::ApplyEffect(int param_1)

{
  int in_ECX;
  
  *(undefined4 *)(param_1 + 0x9dc) = *(undefined4 *)(in_ECX + 0x1c);
  return 1;
}
```

## Callers

- 0x8494CC (not in a function)

## Callees

None.

## Notes
