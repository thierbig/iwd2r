---
address: 0x5EADD0
name: CUIControlButtonCharacterInformation::CUIControlButtonCharacterInformation
kind: trace
trace_source: emu c5eadd0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:0f45a7bfde534176d8dbfba9cd37bf50246cea9d13d08ab3f2019c2c4c335ad7 at:9431fa1041bf sets=3 equal=3
ghidra_version: 12.1.4
---

# 0x5EADD0 CUIControlButtonCharacterInformation::CUIControlButtonCharacterInformation

## Decompiled (Ghidra)

```c
void CUIControlButtonCharacterInformation::CUIControlButtonCharacterInformation
               (undefined4 param_1,undefined4 param_2)

{
  undefined4 *in_ECX;
  undefined *local_74 [26];
  void *local_c;
  undefined1 *puStack_8;
  int local_4;
  
  local_4 = 0xffffffff;
  puStack_8 = &LAB_008273b0;
  local_c = ExceptionList;
  ExceptionList = &local_c;
  CUIControlButton::CUIControlButton(param_1,param_2,1,1);
  *in_ECX = &PTR_FUN_00851fb8;
  local_74[0] = PTR_DAT_008c1758;
  local_4._0_1_ = 1;
  local_4._1_3_ = 0;
  CSound::CSound();
  local_4._0_1_ = 2;
  CTlkTable::Fetch(0x2eaa,local_74);
  CUIControlButton::SetText(local_74);
  local_4._0_1_ = 3;
  CSound::~CSound();
  local_4 = (uint)local_4._1_3_ << 8;
  CString_Destruct();
  ExceptionList = local_c;
  return;
}
```

## Callers

- 0x76D370 CUIControlBase::CreateControl (call at 0x772536)

## Callees

- 0x4D47D0 CUIControlButton::CUIControlButton
- 0x4D58A0 CUIControlButton::SetText
- 0x7941D0 CTlkTable::Fetch
- 0x7A8BB0 CSound::CSound
- 0x7A8E20 CSound::~CSound
- 0x7FCC1A CString_Destruct

## Notes

3 sets, found by the search in that module; they reach 7 of the 7
basic blocks of the original.
Every block is reached. The callees are stand-ins that record their
receiver and arguments; what the function writes is compared byte by byte.

## Emulation

- `draw-0`: EQUAL
- `draw-1`: EQUAL
- `draw-2`: EQUAL

Case module: tools/emu/cases/c5eadd0.py
