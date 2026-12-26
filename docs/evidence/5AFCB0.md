---
address: 0x5AFCB0
name: CInfGame::OnPortraitLDblClick
oracle_case:
kind: trace
trace_source: emu c5afcb0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:71e17281d75fe9da5cb36279f7d06e52d17e888a1a22badf3712ff0adf01d360 at:e5054ddb11dd sets=7 equal=7
ghidra_version: 12.1.4
---

# 0x5AFCB0 CInfGame::OnPortraitLDblClick

## Decompiled (Ghidra)

```c
void CInfGame::OnPortraitLDblClick(int *param_1)

{
  int *piVar1;
  char cVar2;
  int *piVar3;
  int in_ECX;
  tagRECT local_10;
  
  piVar1 = param_1;
  if ((short)param_1 < *(short *)(in_ECX + 0x3846)) {
    do {
      do {
        cVar2 = CGameObjectArray::GetShare
                          (*(undefined4 *)(in_ECX + 0x382e + (int)piVar1 * 4),0,&param_1,0xffffffff)
        ;
      } while (cVar2 == '\x04');
    } while (cVar2 == '\x05');
    if (cVar2 == '\0') {
      if (*(int *)((int)param_1 + 0x12) != 0) {
        CopyRect(&local_10,(RECT *)(*(int *)((int)param_1 + 0x12) + 0x514));
        piVar3 = (int *)(**(code **)(*param_1 + 0x1c))();
        CInfinity::SetViewPosition
                  (*piVar3 - (local_10.right - local_10.left) / 2,
                   piVar3[1] - (local_10.bottom - local_10.top) / 2,1);
      }
      CGameObjectArray::ReleaseShare
                (*(undefined4 *)(in_ECX + 0x382e + (int)piVar1 * 4),0,0xffffffff);
    }
  }
  return;
}
```

## Callers

- 0x68C3D0 CScreenWorld::AsynchronousUpdate (call at 0x68D5CD)
- 0x635040 CUIControlPortraitGeneral::OnRButtonClick (call at 0x63508E)
- 0x779F70 CUIControlPortraitWorld::OnLButtonDoubleClick (call at 0x779F80)
- 0x6872D0 CScreenWorld::OnKeyDown (call at 0x687D21)
- 0x6872D0 CScreenWorld::OnKeyDown (call at 0x6881BF)
- 0x6872D0 CScreenWorld::OnKeyDown (call at 0x68830A)
- 0x6872D0 CScreenWorld::OnKeyDown (call at 0x688445)

## Callees

- 0x11E USER32.DLL::CopyRect
- 0x599A50 CGameObjectArray::GetShare
- 0x599E70 CGameObjectArray::ReleaseShare
- 0x5D11F0 CInfinity::SetViewPosition

## Notes

## Emulation

- `plain`: EQUAL
- `odd-sizes`: EQUAL
- `wrong-way-round`: EQUAL
- `near-the-corner`: EQUAL
- `past-the-party`: EQUAL
- `no-area`: EQUAL
- `gone`: EQUAL

Case module: tools/emu/cases/c5afcb0.py
