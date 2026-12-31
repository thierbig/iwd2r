---
address: 0x4BEDF0
name: CGameEffectSetLocalVariable::ApplyEffect
kind: trace
trace_source: emu c4bedf0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:0e099eb1080b32d336322c4cd7ec4aa78920b0f0cdfc2309c249e693dfcf4835 at:7ef1ab98c6c2 sets=4 equal=4
ghidra_version: 12.1.4
parity_waiver: "asm 2026-12-30 thierbig: the callees are CString's inlined operators and strncpy"
---

# 0x4BEDF0 CGameEffectSetLocalVariable::ApplyEffect

## Decompiled (Ghidra)

```c
undefined4 CGameEffectSetLocalVariable::ApplyEffect(int param_1)

{
  undefined *_Source;
  undefined4 uVar1;
  int in_ECX;
  undefined *local_74;
  undefined *local_70;
  undefined *local_6c;
  undefined1 local_68 [4];
  undefined1 local_64 [4];
  char local_60 [32];
  undefined2 local_40;
  undefined2 local_3e;
  undefined4 local_3c;
  undefined4 local_38;
  double local_34;
  char local_2c [28];
  void *pvStack_10;
  void *pvStack_c;
  undefined1 *puStack_8;
  undefined4 local_4;
  
  local_4 = 0xffffffff;
  puStack_8 = &LAB_008134b0;
  pvStack_c = ExceptionList;
  ExceptionList = &pvStack_c;
  _strncpy(local_60,&DAT_008c5cf8,0x20);
  local_40 = 0;
  local_3e = 0;
  local_3c = 0;
  local_38 = 0;
  local_34 = 0.0;
  _strncpy(local_2c,&DAT_008c5cf8,0x20);
  _Source = PTR_DAT_008c1758;
  local_6c = PTR_DAT_008c1758;
  local_70 = PTR_DAT_008c1758;
  local_74 = PTR_DAT_008c1758;
  local_4._0_1_ = 3;
  local_4._1_3_ = 0;
  CResRef::CopyToString(&local_6c);
  CResRef::CopyToString(&local_70);
  CResRef::CopyToString(&local_74);
  _strncpy(local_60,(char *)(in_ECX + 0xa4),0x20);
  local_34 = (double)*(int *)(in_ECX + 0x60);
  local_3e = *(undefined2 *)(in_ECX + 0x5c);
  local_40 = *(undefined2 *)(in_ECX + 0x58);
  local_3c = *(undefined4 *)(in_ECX + 0x1c);
  local_38 = *(undefined4 *)(in_ECX + 0x18);
  uVar1 = CString_Concat(local_64,&local_6c,&local_70);
  local_4._0_1_ = 4;
  uVar1 = CString_Concat(local_68,uVar1,&local_74);
  local_4._0_1_ = 5;
  CString_operator_equ(uVar1);
  local_4._0_1_ = 4;
  CString_Destruct();
  local_4 = CONCAT31(local_4._1_3_,3);
  CString_Destruct();
  _strncpy(local_2c,_Source,0x20);
  (**(code **)**(undefined4 **)(param_1 + 0x72b2))(local_60);
  *(undefined4 *)(in_ECX + 0x110) = 1;
  puStack_8._0_1_ = 2;
  CString_Destruct();
  puStack_8._0_1_ = 1;
  CString_Destruct();
  puStack_8 = (undefined1 *)((uint)puStack_8._1_3_ << 8);
  CString_Destruct();
  puStack_8 = (undefined1 *)0xffffffff;
  CString_Destruct();
  ExceptionList = pvStack_10;
  return 1;
}
```

## Callers

- 0x84947C (not in a function)

## Callees

- 0x78A9F0 CResRef::CopyToString
- 0x7E83A0 _strncpy
- 0x7FCC1A CString_Destruct
- 0x7FCD07 CString_operator_equ
- 0x7FCDFD CString_Concat

## Notes

## Emulation

- `draw-0`: EQUAL
- `draw-1`: EQUAL
- `draw-2`: EQUAL
- `float-hi`: EQUAL

Case module: tools/emu/cases/c4bedf0.py

