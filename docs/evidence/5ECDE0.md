---
address: 0x5ECDE0
name: CUIControlButtonCharacterBiographyClear::OnLButtonClick
kind: trace
trace_source: emu c5ecde0 orig:0 ours:0 at:0000000 sets=0 equal=0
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
basic blocks of the original. The callees are stand-ins that record their
receiver and arguments; what the function writes is compared byte by byte.
