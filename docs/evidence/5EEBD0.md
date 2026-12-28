---
address: 0x5EEBD0
name: CUIControlButtonCharacterCustomizeMenu::CUIControlButtonCharacterCustomizeMenu
kind: trace
trace_source: emu c5eebd0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:0f45a7bfde534176d8dbfba9cd37bf50246cea9d13d08ab3f2019c2c4c335ad7 at:9431fa1041bf sets=7 equal=7
ghidra_version: 12.1.4
---

# 0x5EEBD0 CUIControlButtonCharacterCustomizeMenu::CUIControlButtonCharacterCustomizeMenu

## Decompiled (Ghidra)

```c
void CUIControlButtonCharacterCustomizeMenu::CUIControlButtonCharacterCustomizeMenu
               (undefined4 param_1,undefined4 param_2)

{
  undefined4 uVar1;
  undefined4 *in_ECX;
  void *pvStack_c;
  undefined1 *puStack_8;
  int local_4;
  
  local_4 = 0xffffffff;
  puStack_8 = &LAB_00827a30;
  pvStack_c = ExceptionList;
  ExceptionList = &pvStack_c;
  CUIControlButton::CUIControlButton(param_1,param_2,1,0);
  *in_ECX = &PTR_FUN_008528ac;
  local_4 = 0;
  if (*(int *)(DAT_008cf6dc + 0x1c60) == 0) {
    CUtil::UtilAssert(0x3abf,s_C__Projects_Icewind2_src_Baldur__008b2afc,
                      s_pCharacter____NULL_008b0b98,0);
  }
  switch(*(undefined4 *)((int)in_ECX + 10)) {
  case 0:
    uVar1 = 0x2eb9;
    break;
  case 1:
    uVar1 = 0x2997;
    break;
  default:
    uVar1 = 0xffffffff;
    break;
  case 3:
    uVar1 = 0x42d7;
    break;
  case 9:
    uVar1 = 0x4653;
  }
  uVar1 = CBaldurEngine::FetchString(&param_2,uVar1);
  local_4._0_1_ = 1;
  CUIControlButton::SetText(uVar1);
  local_4 = (uint)local_4._1_3_ << 8;
  CString_Destruct();
  ExceptionList = pvStack_c;
  return;
}
```

## Callers

- 0x76D370 CUIControlBase::CreateControl (call at 0x77349C)

## Callees

- 0x427B60 CBaldurEngine::FetchString
- 0x4D47D0 CUIControlButton::CUIControlButton
- 0x4D58A0 CUIControlButton::SetText
- 0x780C00 CUtil::UtilAssert
- 0x7FCC1A CString_Destruct

## Notes


## Emulation

- `draw-0`: EQUAL
- `draw-1`: EQUAL
- `draw-2`: EQUAL
- `draw-3`: EQUAL
- `draw-4`: EQUAL
- `draw-5`: EQUAL
- `draw-6`: EQUAL

Case module: tools/emu/cases/c5eebd0.py

8 sets; they reach 14 of the 15 basic blocks of the original.
The last miss is the dead `add esp,0x10` tail 0x5EEC3B behind the
noreturn UtilAssert 0x780C00. The callees are stand-ins that record their
receiver and arguments; what the function writes is compared byte by byte.
