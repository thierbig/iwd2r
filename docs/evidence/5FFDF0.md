---
address: 0x5FFDF0
name: CScreenConnection::UpdateMissionPackPanel
kind: trace
trace_source: emu c5ffdf0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:e404df6748881e083ce60732c2e2a7875185017743ed9d4660c11fa97236d8d1 at:0bd7ce2c70d2 sets=6 equal=6
ghidra_version: 12.1.4
---

# 0x5FFDF0 CScreenConnection::UpdateMissionPackPanel

## Decompiled (Ghidra)

```c
void CScreenConnection::UpdateMissionPackPanel(void)

{
  int iVar1;
  int iVar2;
  undefined4 uVar3;
  uint in_ECX;
  uint uVar4;
  
  iVar1 = CUIManager::GetPanel(0x18);
  if (iVar1 == 0) {
    CUtil::UtilAssert(0x11d3,s_C__Projects_Icewind2_src_Baldur__008b3390,s_pPanel____NULL_008a76c0,0
                     );
  }
  iVar2 = CUIPanel::GetControl(2);
  if (iVar2 == 0) {
    CUtil::UtilAssert(0x11d8,s_C__Projects_Icewind2_src_Baldur__008b3390,s_pDone____NULL_008b2cd0,0)
    ;
  }
  uVar3 = IsDoneButtonClickable();
  CUIControlButton::SetEnabled(uVar3);
  iVar2 = CUIPanel::GetControl(4);
  if (iVar2 == 0) {
    CUtil::UtilAssert(0x11dd,s_C__Projects_Icewind2_src_Baldur__008b3390,s_pButton3____NULL_008b3538
                      ,0);
  }
  CUIControlButton::SetEnabled(1);
  iVar2 = CUIPanel::GetControl(5);
  if (iVar2 == 0) {
    CUtil::UtilAssert(0x11e2,s_C__Projects_Icewind2_src_Baldur__008b3390,s_pButton3____NULL_008b3538
                      ,0);
  }
  CUIControlButton::SetEnabled(1);
  iVar2 = *(int *)(in_ECX + 0xfb4);
  if (iVar2 == 1) {
    UpdateHelp(*(undefined4 *)(iVar1 + 0x20),3,0x6126);
    in_ECX = 4;
  }
  else if (iVar2 == 2) {
    UpdateHelp(*(undefined4 *)(iVar1 + 0x20),3,0x6128);
    in_ECX = 5;
  }
  else if (iVar2 == 3) {
    UpdateHelp(*(undefined4 *)(iVar1 + 0x20),3,0x612a);
    in_ECX = 6;
  }
  uVar4 = 4;
  do {
    iVar1 = CUIPanel::GetControl(uVar4);
    if (iVar1 == 0) {
      CUtil::UtilAssert(0x1209,s_C__Projects_Icewind2_src_Baldur__008b3390,
                        s_pButton3____NULL_008b3538,0);
    }
    CUIControlButton3State::SetSelected(in_ECX == uVar4);
    uVar4 = uVar4 + 1;
  } while (uVar4 < 6);
  return;
}
```

## Callers

- 0x5FC3A0 CScreenConnection::UpdatePopupPanel (call at 0x5FC5DD)

## Callees

- 0x4D2CA0 CUIPanel::GetControl
- 0x4D4000 CUIManager::GetPanel
- 0x4D57C0 CUIControlButton::SetEnabled
- 0x4D5AE0 CUIControlButton3State::SetSelected
- 0x5FD670 CScreenConnection::IsDoneButtonClickable
- 0x602060 CScreenConnection::UpdateHelp
- 0x780C00 CUtil::UtilAssert

## Notes


## Emulation

- `draw-0`: EQUAL
- `draw-1`: EQUAL
- `draw-2`: EQUAL
- `draw-3`: EQUAL
- `draw-4`: EQUAL
- `draw-5`: EQUAL

Case module: tools/emu/cases/c5ffdf0.py

6 sets, found by the search in that module; they reach 28 of the 38
basic blocks of the original.
No set reaches the assertions at 0x5FFE07, 0x5FFE2E, 0x5FFE64, 0x5FFE94,
0x5FFF26. The callees are stand-ins that record their
receiver and arguments; what the function writes is compared byte by byte.
