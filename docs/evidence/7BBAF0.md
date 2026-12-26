---
address: 0x7BBAF0
name: CVideo::Initialize3d
kind: trace
trace_source: emu c7bbaf0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:7d63bf657fa16309bc0b8ce56c3b3f51b594348487b02cc87786ada98f993ce3 at:af659a392f37 sets=8 equal=8
ghidra_version: 12.1.4
---

# 0x7BBAF0 CVideo::Initialize3d

## Decompiled (Ghidra)

```c
undefined4 CVideo::Initialize3d(HWND param_1,int param_2,int param_3)

{
  int iVar1;
  DWORD dwExStyle;
  HMENU pHVar2;
  DWORD dwStyle;
  HDC hdc;
  BOOL BVar3;
  undefined4 uVar4;
  int in_ECX;
  PIXELFORMATDESCRIPTOR *unaff_ESI;
  int unaff_EDI;
  uint bMenu;
  tagRECT local_10;
  
  *(char *)(in_ECX + 0x163) = (char)param_2;
  if (param_2 == 0) {
    CVidMode::SetWindowedMode(param_1);
  }
  else {
    iVar1 = CVidInf::SetDisplayMode();
    if (iVar1 == 0) {
      return 0;
    }
    if (param_3 != 0) {
      OpenIcon(param_1);
    }
    SetRect(&local_10,0,0,(uint)DAT_008ba31c,(uint)DAT_008ba31e);
    dwExStyle = GetWindowLongA(param_1,-0x14);
    pHVar2 = GetMenu(param_1);
    bMenu = (uint)(pHVar2 != (HMENU)0x0);
    dwStyle = GetWindowLongA(param_1,-0x10);
    AdjustWindowRectEx(&local_10,dwStyle,bMenu,dwExStyle);
    SetWindowPos(param_1,(HWND)0xfffffffe,0,0,local_10.right - local_10.left,
                 local_10.bottom - local_10.top,0);
  }
  hdc = GetDC(param_1);
  *(HDC *)(in_ECX + 0x12a) = hdc;
  BVar3 = SetPixelFormat(hdc,unaff_EDI,unaff_ESI);
  if (BVar3 == 0) {
    return 0;
  }
  uVar4 = (*DAT_00a0e178)(*(undefined4 *)(in_ECX + 0x12a));
  *(undefined4 *)(in_ECX + 0x12e) = uVar4;
  (*DAT_00a0e174)(*(undefined4 *)(in_ECX + 0x12a),uVar4);
  InitializeRenderEnv();
  if (*(int **)(in_ECX + 0x15e) != (int *)0x0) {
    (**(code **)(**(int **)(in_ECX + 0x15e) + 300))(0,param_1,*(undefined1 *)(in_ECX + 0x163));
  }
  return 1;
}
```

## Callers

- 0x7914D0 CChitin::OnAltTab (call at 0x791531)
- 0x790240 CChitin::InitializeServices (call at 0x790264)

## Callees

- 0xED USER32.DLL::OpenIcon
- 0xF0 USER32.DLL::GetWindowLongA
- 0xF2 USER32.DLL::GetMenu
- 0xF3 USER32.DLL::AdjustWindowRectEx
- 0xF4 USER32.DLL::SetWindowPos
- 0x110 USER32.DLL::GetDC
- 0x11B USER32.DLL::SetRect
- 0x79AC20 CVidMode::SetWindowedMode
- 0x7BBC20 CVideo::InitializeRenderEnv
- 0x7BBF50 CVideo::SetPixelFormat
- 0x7BDCE0 CVidInf::SetDisplayMode

## Notes

- The exe tests the full pushed dword of bFullscreen (0x7BBAF7) but stores one byte at +0x163; ours takes a BOOLEAN. The two callers pass 0 or 1, so the difference cannot show, and the case does not cover it.
- SetWindowPos gets HWND_NOTOPMOST (-2) and right-left, bottom-top of the adjusted rectangle (0x7BBB7B-0x7BBB98).
- m_hDC is stored before SetPixelFormat is tested, so a failure returns FALSE with m_hDC set (0x7BBBB8, 0x7BBBC3); ours too.
- The GL context is not checked for NULL in either.

## Emulation

- `windowed`: EQUAL
- `windowed_a4`: EQUAL
- `fullscreen`: EQUAL
- `fullscreen_a4`: EQUAL
- `mode_fails`: EQUAL
- `format_fails`: EQUAL
- `format_fails_full`: EQUAL
- `no_vidmode`: EQUAL

Case module: tools/emu/cases/c7bbaf0.py
