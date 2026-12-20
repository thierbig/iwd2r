---
address: 0x6BAFF0
name: CGameAnimationTypeMonsterQuadrant::CalculateFxRect
ghidra_version: 12.1.4
kind: trace
trace_source: emu c6baff0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:2f2e7e934e3467d897f54becfcd333beb204df5e86a6a14fc9781d2f76979ab9 at:5fbd1a43fda1 sets=7 equal=7
---

# 0x6BAFF0 CGameAnimationTypeMonsterQuadrant::CalculateFxRect

## Decompiled (Ghidra)

```c
void CGameAnimationTypeMonsterQuadrant::CalculateFxRect(LPRECT param_1,int *param_2)

{
  int *piVar1;
  int in_ECX;
  byte bVar2;
  int iStack_18;
  int iStack_14;
  int iStack_10;
  int iStack_c;
  int local_8;
  int iStack_4;
  
  piVar1 = param_2;
  if (*(int *)(in_ECX + 0x402) == 0) {
    CUtil::UtilAssert(0x2de2,s_C__Projects_Icewind2_src_Baldur__008b6234,
                      s_m_currentVidCell____NULL_008aeb6c,0);
  }
  CVidCell::GetCurrentCenterPoint(&local_8,0);
  *param_2 = local_8;
  param_2[1] = iStack_4;
  bVar2 = 1;
  if (1 < *(byte *)(in_ECX + 0x453)) {
    do {
      CVidCell::GetCurrentCenterPoint(&iStack_10,0);
      if (*param_2 < iStack_10) {
        *param_2 = iStack_10;
      }
      if (param_2[1] < iStack_c) {
        param_2[1] = iStack_c;
      }
      bVar2 = bVar2 + 1;
    } while (bVar2 < *(byte *)(in_ECX + 0x453));
  }
  CVidCell::GetCurrentFrameSize(&iStack_18,0);
  iStack_18 = iStack_18 + (*param_2 - local_8);
  iStack_14 = iStack_14 + (param_2[1] - iStack_4);
  SetRect(param_1,0,0,iStack_18,iStack_14);
  param_2._0_1_ = 1;
  if (1 < *(byte *)(in_ECX + 0x453)) {
    do {
      CVidCell::GetCurrentFrameSize(&iStack_18,0);
      CVidCell::GetCurrentCenterPoint(&iStack_10,0);
      iStack_18 = iStack_18 + (*piVar1 - iStack_10);
      iStack_14 = iStack_14 + (piVar1[1] - iStack_c);
      if (param_1->right < iStack_18) {
        param_1->right = iStack_18;
      }
      if (param_1->bottom < iStack_14) {
        param_1->bottom = iStack_14;
      }
      param_2._0_1_ = (byte)param_2 + 1;
    } while ((byte)param_2 < *(byte *)(in_ECX + 0x453));
  }
  return;
}
```

## Callers

- 0x85B498 (not in a function)

## Callees

- 0x11B USER32.DLL::SetRect
- 0x780C00 CUtil::UtilAssert
- 0x7AD520 CVidCell::GetCurrentCenterPoint
- 0x7AD800 CVidCell::GetCurrentFrameSize

## Notes

CGameAnimationTypeMonsterQuadrant::CalculateFxRect (slot 4), ObjAnimation.cpp line 11746. 411-byte array walk over m_nQuadrants BYTE (+0x453) CVidCell entries (stride 0xDA): identical body shape to MonsterMulti::CalculateFxRect. Case c6baff0 plants 0/1/2/4/3 cells, per-ECX getter returns, signs, edge and entry assert.

## Emulation

- `s01-zero-quads`: EQUAL(state,layout)
- `s02-one-quad`: EQUAL(state,layout)
- `s03-two-quads`: EQUAL(state,layout)
- `s04-four-quads`: EQUAL(state,layout)
- `s05-negatives`: EQUAL(state,layout)
- `s06-edge`: EQUAL(state,layout)
- `s07-gate-null`: EQUAL

Case module: tools/emu/cases/c6baff0.py
