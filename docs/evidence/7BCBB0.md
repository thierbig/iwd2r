---
address: 0x7BCBB0
name: CVidMode::DrawEllipseHOctant3d
kind: trace
trace_source: emu c7bcbb0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:7d63bf657fa16309bc0b8ce56c3b3f51b594348487b02cc87786ada98f993ce3 at:af659a392f37 sets=9 equal=9
ghidra_version: 12.1.4
---

# 0x7BCBB0 CVidMode::DrawEllipseHOctant3d

## Decompiled (Ghidra)

```c
LONG CVidMode::DrawEllipseHOctant3d(char *param_1,undefined4 param_2)

{
  char cVar1;
  POINT pt;
  BOOL BVar2;
  int unaff_EBX;
  uint in_stack_00000018;
  int iVar3;
  int iVar4;
  int iVar5;
  int iVar6;
  RECT *lprc;
  
  iVar6 = 0xbe2;
  (*DAT_00907610)(0xbe2,param_1,param_2);
  CheckResults3d(0);
  iVar5 = 0xde1;
  (*DAT_00907610)();
  CheckResults3d(0);
  iVar4 = 0x3f800000;
  lprc = (RECT *)(float)(in_stack_00000018 & 0xff);
  (*DAT_009075a8)((float)lprc / 255.0,(float)(in_stack_00000018 >> 8 & 0xff) / 255.0,
                  (float)(in_stack_00000018 >> 0x10 & 0xff) / 255.0);
  CheckResults3d(0);
  iVar3 = 0x3f800000;
  (*DAT_00907830)();
  CheckResults3d(0);
  (*DAT_00907524)(0);
  if (lprc == (RECT *)0x0) {
    for (; iVar4 != 0; iVar4 = iVar4 + -1) {
      (*DAT_00907a14)((float)unaff_EBX + 0.2,(float)iVar3 + 0.2,0);
      cVar1 = *param_1;
      param_1 = param_1 + 1;
      if (cVar1 != '\0') {
        iVar3 = iVar3 + iVar6;
      }
      unaff_EBX = unaff_EBX + iVar5;
    }
  }
  else {
    for (; iVar4 != 0; iVar4 = iVar4 + -1) {
      pt.y = iVar3;
      pt.x = unaff_EBX;
      BVar2 = PtInRect(lprc,pt);
      if (BVar2 != 0) {
        (*DAT_00907a14)((float)unaff_EBX + 0.2,(float)iVar3 + 0.2,0);
      }
      cVar1 = *param_1;
      param_1 = param_1 + 1;
      if (cVar1 != '\0') {
        iVar3 = iVar3 + iVar6;
      }
      unaff_EBX = unaff_EBX + iVar5;
    }
  }
  (*DAT_0090763c)();
  if (*(int *)(DAT_008cf6d8 + 0x3c4) == 0) {
    CheckResults3d(0);
    return iVar3;
  }
  CheckResults3d(0);
  return iVar3;
}
```

## Callers

- 0x7BC580 CVidMode::DrawEllipse3d (call at 0x7BC603)
- 0x7BC580 CVidMode::DrawEllipse3d (call at 0x7BC63B)
- 0x7BC580 CVidMode::DrawEllipse3d (call at 0x7BC662)
- 0x7BC580 CVidMode::DrawEllipse3d (call at 0x7BC693)
- 0x7BC7A0 CVidMode::DrawRecticle3d (call at 0x7BC876)
- 0x7BC7A0 CVidMode::DrawRecticle3d (call at 0x7BC8D6)
- 0x7BC7A0 CVidMode::DrawRecticle3d (call at 0x7BC92A)
- 0x7BC7A0 CVidMode::DrawRecticle3d (call at 0x7BC996)

## Callees

- 0x126 USER32.DLL::PtInRect
- 0x7BEA80 CVidMode::CheckResults3d

## Notes

- Kept difference: ours adds 0.5 to each coordinate where the exe adds SUB_PIXEL_SHIFT (0.2f, `fadd [0x848398]` at 0x7BCD2B/0x7BCD41 and 0x7BCDA1/0x7BCDB7). The NOTE in the source says why: at 0.2 the points fall between pixels and the arc is not drawn. The case plants 0.5 in the exe's cell; every other command, argument and the returned y compare as they are.

## Emulation

- `noclip`: EQUAL
- `noclip_back`: EQUAL
- `inside`: EQUAL
- `partial`: EQUAL
- `edges`: EQUAL
- `outside`: EQUAL
- `empty`: EQUAL
- `empty_noclip`: EQUAL
- `noengine`: EQUAL

Case module: tools/emu/cases/c7bcbb0.py
