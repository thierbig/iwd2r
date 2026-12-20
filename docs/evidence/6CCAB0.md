---
address: 0x6CCAB0
name: CGameAnimationTypeCharacter::SetColorEffect
kind: read-only
exemption: unmeasured WSO import (pending emu c6ccab0 measurement)
ghidra_version: 12.1.4
---

# 0x6CCAB0 CGameAnimationTypeCharacter::SetColorEffect

## Decompiled (Ghidra)

```c
void CGameAnimationTypeCharacter::SetColorEffect
               (char param_1,byte param_2,undefined4 param_3,undefined4 param_4)

{
  int in_ECX;
  
  if (*(int *)(in_ECX + 0x414) == 0) {
    CUtil::UtilAssert(0x4d8a,s_C__Projects_Icewind2_src_Baldur__008b6234,
                      s_m_currentVidCell____NULL_008aeb6c,0);
  }
  switch(param_2 & 0xf0) {
  case 0:
    if (*(int *)(in_ECX + 0x1438) == 0) {
      if (param_1 != '\0') {
        CVidCell::AddResPaletteAffect(param_1,param_3,param_4);
        CVidCell::AddResPaletteAffect(param_1,param_3,param_4);
        CVidCell::AddResPaletteAffect(param_1,param_3,param_4);
        CVidCell::AddResPaletteAffect(param_1,param_3,param_4);
        CVidCell::AddResPaletteAffect(param_1,param_3,param_4);
        CVidCell::SuppressTint(0);
        CVidCell::SuppressTint(0);
        CVidCell::SuppressTint(0);
        CVidCell::SuppressTint(0);
        CVidCell::SuppressTint(0);
        return;
      }
      CAIObjectType::SetRadius(param_3);
      CAIObjectType::SetRadius(param_3);
      CAIObjectType::SetRadius(param_3);
      CAIObjectType::SetRadius(param_3);
      CAIObjectType::SetRadius(param_3);
      return;
    }
    param_2 = param_2 & 0xf;
    CVidCell::AddRangeAffect(param_1,param_2,param_3,param_4);
    CVidCell::AddRangeAffect(param_1,param_2,param_3,param_4);
    CVidCell::AddRangeAffect(param_1,param_2,param_3,param_4);
    CVidCell::AddRangeAffect(param_1,param_2,param_3,param_4);
    CVidCell::AddRangeAffect(param_1,param_2,param_3,param_4);
    if (param_1 != '\0') {
      CVidCell::SuppressTint(param_2);
      CVidCell::SuppressTint(param_2);
      CVidCell::SuppressTint(param_2);
      CVidCell::SuppressTint(param_2);
      CVidCell::SuppressTint(param_2);
      return;
    }
    break;
  case 0x10:
    if (*(int *)(in_ECX + 0x886) != 0) {
      param_2 = param_2 & 0xf;
      CVidCell::AddRangeAffect(param_1,param_2,param_3,param_4);
      CVidCell::AddRangeAffect(param_1,param_2,param_3,param_4);
      CVidCell::AddRangeAffect(param_1,param_2,param_3,param_4);
      CVidCell::AddRangeAffect(param_1,param_2,param_3,param_4);
      if (param_1 != '\0') {
        CVidCell::SuppressTint(param_2);
        CVidCell::SuppressTint(param_2);
        CVidCell::SuppressTint(param_2);
        CVidCell::SuppressTint(param_2);
        return;
      }
    }
    break;
  case 0x20:
    if (*(int *)(in_ECX + 0xc1e) != 0) {
      param_2 = param_2 & 0xf;
      CVidCell::AddRangeAffect(param_1,param_2,param_3,param_4);
      CVidCell::AddRangeAffect(param_1,param_2,param_3,param_4);
      CVidCell::AddRangeAffect(param_1,param_2,param_3,param_4);
      CVidCell::AddRangeAffect(param_1,param_2,param_3,param_4);
      if (param_1 != '\0') {
        CVidCell::SuppressTint(param_2);
        CVidCell::SuppressTint(param_2);
        CVidCell::SuppressTint(param_2);
        CVidCell::SuppressTint(param_2);
        return;
      }
    }
    break;
  case 0x30:
    if ((*(int *)(in_ECX + 0x1430) != 0) && (*(int *)(in_ECX + 0xfb6) != 0)) {
      param_2 = param_2 & 0xf;
      CVidCell::AddRangeAffect(param_1,param_2,param_3,param_4);
      CVidCell::AddRangeAffect(param_1,param_2,param_3,param_4);
      CVidCell::AddRangeAffect(param_1,param_2,param_3,param_4);
      CVidCell::AddRangeAffect(param_1,param_2,param_3,param_4);
      CVidCell::AddRangeAffect(param_1,param_2,param_3,param_4);
      if (param_1 != '\0') {
        CVidCell::SuppressTint(param_2);
        CVidCell::SuppressTint(param_2);
        CVidCell::SuppressTint(param_2);
        CVidCell::SuppressTint(param_2);
        CVidCell::SuppressTint(param_2);
        return;
      }
    }
    break;
  default:
    CUtil::UtilAssert(0x4df0,s_C__Projects_Icewind2_src_Baldur__008b6234,s_FALSE_008a636c,0);
  }
  return;
}
```

## Callers

- 0x85B880 (not in a function)

## Callees

- 0x780C00 CUtil::UtilAssert
- 0x7ACD60 CAIObjectType::SetRadius
- 0x7AD280 CVidCell::AddRangeAffect
- 0x7AE320 CVidCell::AddResPaletteAffect
- 0x7AE590 CVidCell::SuppressTint

## Notes
