---
address: 0x5ECDE0
name: CUIControlButtonCharacterBiographyClear::OnLButtonClick
kind: trace
trace_source: emu c5ecde0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:4380e9559a2f17bb97c9de8c7ec2379e901b59d7dd78c9f80050fcc747d5f3c8 at:794fc6ae80c7 sets=4 equal=4
ghidra_version: 12.1.4
---

# 0x5ECDE0 CUIControlButtonCharacterBiographyClear::OnLButtonClick

## Decompiled (Ghidra)

```c
void CUIControlButtonCharacterBiographyClear::OnLButtonClick(void)

{
  HWND hWnd;
  int in_ECX;
  
  if (*(int *)(in_ECX + 0x646) != 0) {
    hWnd = (HWND)CUIPanel::GetControl(4);
    CUIControlEditMultiLine::Remove();
    *(undefined1 *)(*(int *)(DAT_008cf6dc + 0x1c60) + 0x1b8) = 1;
    (**(code **)(**(int **)(DAT_008cf6dc + 0x1c60) + 0xcc))(hWnd,2);
    CUIManager::SetCapture(hWnd);
  }
  return;
}
```

## Callers

- 0x8524D0 (not in a function)

## Callees

- 0x4D2CA0 CUIPanel::GetControl
- 0x4D4030 CUIManager::SetCapture
- 0x4D9800 CUIControlEditMultiLine::Remove

## Notes

4 sets, found by the search in that module; they reach 7 of the 7
basic blocks of the original.
Every block is reached. The callees are stand-ins that record their
receiver and arguments; what the function writes is compared byte by byte.

## Emulation

- `draw-0`: EQUAL
- `draw-1`: EQUAL
- `draw-2`: EQUAL
- `draw-3`: EQUAL

Case module: tools/emu/cases/c5ecde0.py
