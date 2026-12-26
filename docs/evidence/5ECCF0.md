---
address: 0x5ECCF0
name: CUIControlButtonJournalAnnotate::OnLButtonDown
kind: trace
trace_source: emu c5eccf0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:0f45a7bfde534176d8dbfba9cd37bf50246cea9d13d08ab3f2019c2c4c335ad7 at:9431fa1041bf sets=4 equal=4
ghidra_version: 12.1.4
---

# 0x5ECCF0 CUIControlButtonJournalAnnotate::OnLButtonDown

## Decompiled (Ghidra)

```c
undefined4 CUIControlButtonJournalAnnotate::OnLButtonDown(undefined4 param_1,undefined4 param_2)

{
  undefined4 uVar1;
  int in_ECX;
  
  if (*(int *)(in_ECX + 0x646) == 0) {
    return 0;
  }
  uVar1 = CUIControlButton::OnLButtonDown(param_1,param_2);
  return uVar1;
}
```

## Callers

- 0x852408 (not in a function)
- 0x852480 (not in a function)
- 0x854D88 (not in a function)
- 0x854E00 (not in a function)
- 0x854E78 (not in a function)
- 0x85D03C (not in a function)

## Callees

- 0x4D4D70 CUIControlButton::OnLButtonDown

## Notes

4 sets, found by the search in that module; they reach 4 of the 4
basic blocks of the original.
Every block is reached. The callees are stand-ins that record their
receiver and arguments; what the function writes is compared byte by byte.

One body for six classes (vtable slot 0x18): the journal's annotate buttons and the biography buttons of the record and
character generation screens. A set per class runs what our vtable holds there.

## Emulation

- `draw-0`: EQUAL
- `draw-1`: EQUAL
- `draw-2`: EQUAL
- `draw-3`: EQUAL

Case module: tools/emu/cases/c5eccf0.py
