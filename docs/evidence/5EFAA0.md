---
address: 0x5EFAA0
name: FUN_005efaa0
kind: trace
trace_source: emu c5efaa0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:4380e9559a2f17bb97c9de8c7ec2379e901b59d7dd78c9f80050fcc747d5f3c8 at:794fc6ae80c7 sets=3 equal=3
ghidra_version: 12.1.4
---

# 0x5EFAA0 FUN_005efaa0

## Decompiled (Ghidra)

```c
void FUN_005efaa0(undefined4 param_1,undefined4 *param_2,undefined4 param_3,undefined4 param_4,
                 undefined4 param_5)

{
  undefined4 uVar1;
  undefined *local_14;
  undefined *local_10;
  void *local_c;
  undefined1 *puStack_8;
  int local_4;
  
  puStack_8 = &LAB_00827bd0;
  local_c = ExceptionList;
  local_10 = PTR_DAT_008c1758;
  local_14 = PTR_DAT_008c1758;
  local_4._0_1_ = 1;
  local_4._1_3_ = 0;
  ExceptionList = &local_c;
  CString_Format(&local_10,&DAT_008a6a68,*param_2);
  CString_Format(&local_14,param_3,param_4);
  uVar1 = FUN_005ef760(&local_10,&local_14,param_5,param_1);
  FUN_007e8973(uVar1);
  local_4 = (uint)local_4._1_3_ << 8;
  CString_Destruct();
  local_4 = 0xffffffff;
  CString_Destruct();
  ExceptionList = local_c;
  return;
}
```

## Callers

- 0x5EFFD0 FUN_005effd0 (call at 0x5F48D4)
- 0x5EFFD0 FUN_005effd0 (call at 0x5F4958)
- 0x5EFFD0 FUN_005effd0 (call at 0x5F49D1)
- 0x5EFFD0 FUN_005effd0 (call at 0x5F4A47)
- 0x5EFFD0 FUN_005effd0 (call at 0x5F4B15)

## Callees

- 0x5EF760 FUN_005ef760
- 0x7E8973 FUN_007e8973
- 0x7FAEE8 CString_Format
- 0x7FCC1A CString_Destruct

## Notes

`static void CScreenCharacter::sub_5EFAA0(FILE* file, const CString&
sLabel, const char* format, INT nValue, BYTE bIndent)` (__cdecl): as
0x5EF920 with the value formatted by `format` ("%+d" and "%d%%" in the
export).

Tests: through the text character sheet tests in tests/test_ui_misc.cpp.

3 sets, found by the search in that module; they reach 7 of the 7
basic blocks of the original.
Every block is reached. The callees are stand-ins that record their
receiver and arguments; what the function writes is compared byte by byte.

## Emulation

- `draw-0`: EQUAL
- `draw-1`: EQUAL
- `draw-2`: EQUAL

Case module: tools/emu/cases/c5efaa0.py
