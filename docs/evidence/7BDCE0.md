---
address: 0x7BDCE0
name: CVidInf::SetDisplayMode
kind: trace
trace_source: emu c7bdce0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:7d63bf657fa16309bc0b8ce56c3b3f51b594348487b02cc87786ada98f993ce3 at:af659a392f37 sets=16 equal=16
parity_waiver: "asm 2026-12-25 claude: CString_Destruct (0x7FCC1A) and CString_LoadStringA (0x800599) are the exe's out-of-line MFC CString members, spelled `CString sMessage; sMessage.LoadStringA(..)` in ours; CUtil::UtilAssert (0x780C00) is called through the UTIL_ASSERT_MSG macro; the c7bdce0 trace compares their effects"
ghidra_version: 12.1.4
---

# 0x7BDCE0 CVidInf::SetDisplayMode

## Decompiled (Ghidra)

```c
undefined4 CVidInf::SetDisplayMode(void)

{
  undefined *puVar1;
  uint uVar2;
  BOOL BVar3;
  LONG LVar4;
  undefined4 uVar5;
  uint uVar6;
  DWORD iModeNum;
  DWORD iModeNum_00;
  DEVMODEA DStack_a0;
  undefined4 uStack_4;
  
  uStack_4 = 0xffffffff;
  DStack_a0.dmPanningHeight = (DWORD)&LAB_00845b16;
  DStack_a0.dmPanningWidth = (DWORD)ExceptionList;
  iModeNum = 0;
  iModeNum_00 = 0;
  uVar6 = 0;
  ExceptionList = &DStack_a0.dmPanningWidth;
  (**(code **)(*DAT_008cf6d8 + 0xb4))();
  uVar2 = (-(uint)(DAT_008cf6d8[0xbd] != 0) & 0xfffffff0) + 0x20;
  DStack_a0.dmSize = 0x94;
  DStack_a0.dmDriverExtra = 0;
  BVar3 = EnumDisplaySettingsA((LPCSTR)0x0,0,&DStack_a0);
  if (BVar3 == 0) {
LAB_007bddba:
    CUtil::UtilAssert(0x728,s_C__Projects_Icewind2_src_chitin__008bd5a8,&DAT_008bd5e8,
                      s_No_video_modes_supported__008bd5ec);
  }
  else {
    do {
      if ((((DStack_a0.dmBitsPerPel == (uVar2 & 0xffff)) && (DStack_a0.dmPelsWidth == DAT_008ba31c))
          && (DStack_a0.dmPelsHeight == DAT_008ba31e)) &&
         ((DStack_a0.dmDisplayFrequency <= DAT_008ba318 && (uVar6 <= DStack_a0.dmDisplayFrequency)))
         ) {
        uVar6 = DStack_a0.dmDisplayFrequency;
        iModeNum_00 = iModeNum;
      }
      iModeNum = iModeNum + 1;
      BVar3 = EnumDisplaySettingsA((LPCSTR)0x0,iModeNum,&DStack_a0);
    } while (BVar3 != 0);
    if ((int)iModeNum < 1) goto LAB_007bddba;
  }
  EnumDisplaySettingsA((LPCSTR)0x0,iModeNum_00,&DStack_a0);
  LVar4 = ChangeDisplaySettingsA(&DStack_a0,0x40000004);
  if (LVar4 == 0) {
    DAT_008ba318 = DStack_a0.dmDisplayFrequency;
    ExceptionList = (void *)DStack_a0.dmPanningWidth;
    return 1;
  }
  EnumDisplaySettingsA((LPCSTR)0x0,iModeNum_00,&DStack_a0);
  DStack_a0.dmFields = 0x1c0000;
  LVar4 = ChangeDisplaySettingsA(&DStack_a0,0x40000004);
  if (LVar4 == 0) {
    ExceptionList = (void *)DStack_a0.dmPanningWidth;
    return 1;
  }
  uVar6 = GetSystemMetrics(0x10);
  if ((DAT_008ba31c == uVar6) && (uVar6 = GetSystemMetrics(0x11), DAT_008ba31e == uVar6)) {
LAB_007bde87:
    uVar6 = CUtil::GetCurrentBitsPerPixels();
    if (uVar6 != (uVar2 & 0xffff)) {
      EnumDisplaySettingsA((LPCSTR)0x0,iModeNum_00,&DStack_a0);
      DStack_a0.dmFields = 0x40000;
      LVar4 = ChangeDisplaySettingsA(&DStack_a0,0x40000004);
      if (LVar4 != 0) {
        ChangeDisplaySettingsA((DEVMODEA *)0x0,0);
        puVar1 = PTR_DAT_008c1758;
        uStack_4 = 0;
        uVar5 = (**(code **)(*DAT_008cf6d8 + 0x20))();
        CString_LoadStringA(uVar5);
        MessageBoxA((HWND)0x0,puVar1,DAT_008fb944,0);
        goto LAB_007bdf6a;
      }
    }
    uVar5 = 1;
  }
  else {
    EnumDisplaySettingsA((LPCSTR)0x0,iModeNum_00,&DStack_a0);
    DStack_a0.dmFields = 0x180000;
    LVar4 = ChangeDisplaySettingsA(&DStack_a0,0x40000004);
    puVar1 = PTR_DAT_008c1758;
    if (LVar4 == 0) goto LAB_007bde87;
    uStack_4 = 1;
    uVar5 = (**(code **)(*DAT_008cf6d8 + 0x1c))();
    CString_LoadStringA(uVar5);
    MessageBoxA((HWND)0x0,puVar1,DAT_008fb944,0);
LAB_007bdf6a:
    uStack_4 = 0xffffffff;
    CString_Destruct();
    uVar5 = 0;
  }
  ExceptionList = (void *)DStack_a0.dmPanningWidth;
  return uVar5;
}
```

## Callers

- 0x7BBAF0 CVideo::Initialize3d (call at 0x7BBB09)

## Callees

- 0xBC USER32.DLL::EnumDisplaySettingsA
- 0x121 USER32.DLL::GetSystemMetrics
- 0x122 USER32.DLL::MessageBoxA
- 0x128 USER32.DLL::ChangeDisplaySettingsA
- 0x780C00 CUtil::UtilAssert
- 0x780CB0 CUtil::GetCurrentBitsPerPixels
- 0x7FCC1A CString_Destruct
- 0x800599 CString_LoadStringA

## Notes

Fixed: when the fourth try fails the exe calls ChangeDisplaySettings(NULL, 0)
(0x7BDEC6) before it loads the bit depth message, which puts the desktop mode
back; ours left the changed mode. The third try's failure (0x7BDF1B) has no
such call.

In iwd2r both Win32 calls are stubs of the platform layer that change nothing
(platform/win32_stubs.cpp): SDL owns the window. The case stubs them on both
sides, so the call order and arguments are what is measured.

DEVMODE.dmSize is not compared: 0x94 in the exe's SDK, 0x9C in ours. The
expression text of the assertion is `i>0` in the exe and `i > 0` in ours.

Before the fix the same case reported a DIFF for these sets: depth_message, depth_message_no_size and depth_message_16.

## Emulation

- `first_try`: EQUAL(state)
- `depth_16`: EQUAL(state)
- `no_match`: EQUAL(state)
- `zero_frequency`: EQUAL(state)
- `fps_85`: EQUAL(state)
- `wide_screen`: EQUAL(state)
- `second_try`: EQUAL
- `third_try`: EQUAL
- `height_only`: EQUAL
- `metrics_match`: EQUAL
- `fourth_try`: EQUAL
- `size_message`: EQUAL
- `depth_message`: EQUAL
- `depth_message_no_size`: EQUAL
- `depth_message_16`: EQUAL
- `no_modes_asserts`: EQUAL

Case module: tools/emu/cases/c7bdce0.py
