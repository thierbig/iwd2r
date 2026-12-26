---
address: 0x5ECFD0
name: CUIControlButtonCharacterError::CUIControlButtonCharacterError
kind: trace
trace_source: emu c5ecfd0 orig:0 ours:0 at:0000000 sets=0 equal=0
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
