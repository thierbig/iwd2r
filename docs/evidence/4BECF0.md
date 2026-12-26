---
address: 0x4BECF0
name: CGameEffectSetDoNoJump::ApplyEffect
kind: trace
trace_source: emu c4becf0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:61b404eec074f485db286a7f7fb7b6d9a1d14faf1c9a1b1d3301059a94932397 at:e61dea94796f sets=3 equal=3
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

## Emulation

- `draw-0`: EQUAL
- `draw-1`: EQUAL
- `draw-2`: EQUAL

Case module: tools/emu/cases/c4becf0.py

