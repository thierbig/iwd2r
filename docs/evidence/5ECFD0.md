---
address: 0x5ECFD0
name: CUIControlButtonCharacterError::CUIControlButtonCharacterError
kind: trace
trace_source: emu c5ecfd0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:0f45a7bfde534176d8dbfba9cd37bf50246cea9d13d08ab3f2019c2c4c335ad7 at:9431fa1041bf sets=3 equal=3
ghidra_version: 12.1.4
---

# 0x5ECFD0 CUIControlButtonCharacterError::CUIControlButtonCharacterError

## Decompiled (Ghidra)

```c
void CUIControlButtonCharacterError::CUIControlButtonCharacterError
               (undefined4 param_1,undefined4 param_2)

{
  undefined4 *in_ECX;
  
  CUIControlButton::CUIControlButton(param_1,param_2,1,0);
  *in_ECX = &PTR_FUN_00852558;
  return;
}
```

## Callers

- 0x76D370 CUIControlBase::CreateControl (call at 0x772B56)

## Callees

- 0x4D47D0 CUIControlButton::CUIControlButton

## Notes

3 sets, found by the search in that module; they reach 2 of the 2
basic blocks of the original.
Every block is reached. The callees are stand-ins that record their
receiver and arguments; what the function writes is compared byte by byte.

## Emulation

- `draw-0`: EQUAL
- `draw-1`: EQUAL
- `draw-2`: EQUAL

Case module: tools/emu/cases/c5ecfd0.py
