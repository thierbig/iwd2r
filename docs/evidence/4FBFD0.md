---
address: 0x4FBFD0
name: CMessageCutSceneModeStatus::Run
kind: trace
trace_source: emu c4fbfd0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:d40c2b2f4926031f6a1a660aac8da761bcbafc4225a62f6ced38d8bad9019703 at:bea8ecd122e0 sets=13 equal=13
ghidra_version: 12.1.4
---

# 0x4FBFD0 CMessageCutSceneModeStatus::Run

## Decompiled (Ghidra)

```c
void CMessageCutSceneModeStatus::Run(void)

{
  int iVar1;
  int in_ECX;
  RECT *unaff_ESI;
  undefined4 uVar2;
  undefined4 uVar3;
  HWND hWnd;
  
  iVar1 = *(int *)(DAT_008cf6dc + 0x1c54);
  if (*(int *)(iVar1 + 0x43e2) == 0x502) {
    *(undefined4 *)(iVar1 + 0x43e6) = 0;
    CString_Construct(s_Trying_to_start_a_cut_scene_whil_008abec8);
    CString_Destruct();
    return;
  }
  if (*(char *)(in_ECX + 0xc) == '\0') {
    if (*(int *)(iVar1 + 0x43e2) == 0x142) {
      *(undefined4 *)(iVar1 + 0x43e2) = 0xffffffff;
      uVar3 = 1;
      uVar2 = 1;
      (**(code **)(**(int **)(DAT_008cf6dc + 0x1c88) + 0xcc))(1,1);
      CUIManager::GetPanel(uVar2);
      CUIPanel::SetActive(uVar3);
      hWnd = (HWND)0x0;
      uVar2 = 1;
      (**(code **)(**(int **)(DAT_008cf6dc + 0x1c88) + 0xcc))(1);
      CUIManager::GetPanel(uVar2);
      CUIPanel::InvalidateRect(hWnd,unaff_ESI,in_ECX);
    }
    *(undefined4 *)(*(int *)(DAT_008cf6dc + 0x1c54) + 0x43e6) = 0;
    return;
  }
  if (((*(char *)(*(int *)(DAT_008cf6dc + 0x1c88) + 0x13e) == '\x01') &&
      (*(char *)(DAT_008cf6d8 + 0x1033) == '\x01')) &&
     (iVar1 = CScreenWorld::TogglePauseGame(0,1,0), iVar1 == 0)) {
    CUtil::UtilAssert(0x20cc,s_C__Projects_Icewind2_src_Baldur__008abe54,s_FALSE_008a636c,0);
  }
  *(undefined4 *)(*(int *)(DAT_008cf6dc + 0x1c54) + 0x43e2) = 0x142;
  *(undefined4 *)(*(int *)(DAT_008cf6dc + 0x1c54) + 0x43e6) = 1;
  CInfCursor::SetCursor((HCURSOR)0x0);
  *(undefined1 *)(*(int *)(DAT_008cf6dc + 0x1c54) + 0x1ba1) = 4;
  *(undefined4 *)
   (*(int *)(*(int *)(DAT_008cf6dc + 0x1c54) + 0x37e2 +
            (uint)*(byte *)(*(int *)(DAT_008cf6dc + 0x1c54) + 0x37e0) * 4) + 0x238) = 0;
  (**(code **)(**(int **)(DAT_008cf6dc + 0x3c4) + 0x2c))(*(undefined4 *)(DAT_008cf6dc + 0x1c88));
  return;
}
```

## Callers

- 0x4EE020 CMessageHandler::AsynchronousUpdate (call at 0x4EFD08)
- 0x848790 (not in a function)

## Callees

- 0x4D3810 CUIPanel::InvalidateRect
- 0x4D3980 CUIPanel::SetActive
- 0x4D4000 CUIManager::GetPanel
- 0x5972E0 CInfCursor::SetCursor
- 0x68DFD0 CScreenWorld::TogglePauseGame
- 0x780C00 CUtil::UtilAssert
- 0x7FCC1A CString_Destruct
- 0x7FCC88 CString_Construct

## Notes

verification area: see the CMessage verification issues

## Emulation

- `on`: EQUAL
- `on-other-byte`: EQUAL
- `on-paused-host`: EQUAL
- `on-paused-client`: EQUAL
- `on-running-host`: EQUAL
- `on-pause-stays`: EQUAL
- `on-from-cutscene`: EQUAL
- `on-in-dialog`: EQUAL
- `off-from-cutscene`: EQUAL
- `off-other-mode`: EQUAL
- `off-in-dialog`: EQUAL
- `off-paused-host`: EQUAL
- `second-area`: EQUAL

Case module: tools/emu/cases/c4fbfd0.py
