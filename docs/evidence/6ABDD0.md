---
address: 0x6ABDD0
name: CGameAnimationTypeMonster::SetColorEffect
oracle_case:
kind: trace
trace_source: emu c6abdd0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:b8967ebb962749e6a3955c3fe002c1ead36dc585fad5c1178b67c5fbafced6b3 at:b6d86febe601 sets=13 equal=13
ghidra_version: 12.1.4
---

# 0x6ABDD0 CGameAnimationTypeMonster::SetColorEffect

## Decompiled (Ghidra)

```c
void CGameAnimationTypeMonster::SetColorEffect
               (char param_1,byte param_2,undefined4 param_3,undefined4 param_4)

{
  int in_ECX;
  
  switch(param_2 & 0xf0) {
  case 0:
    if (*(int *)(in_ECX + 0x402) == 0) {
      CUtil::UtilAssert(0x16fb,s_C__Projects_Icewind2_src_Baldur__008b6234,
                        s_m_currentVidCell____NULL_008aeb6c,0);
    }
    if (*(int *)(in_ECX + 0x7c8) == 0) {
      if (param_1 == '\0') {
        CAIObjectType::SetRadius(param_3);
        CAIObjectType::SetRadius(param_3);
        return;
      }
      CVidCell::AddResPaletteAffect(param_1,param_3,param_4);
LAB_006abea4:
      CVidCell::AddResPaletteAffect(param_1,param_3,param_4);
      CVidCell::SuppressTint(0);
      CVidCell::SuppressTint(0);
      return;
    }
    CVidCell::AddRangeAffect(param_1,param_2 & 0xf,param_3,param_4);
    break;
  case 0x10:
    if (*(int *)(in_ECX + 0x5e2) == 0) {
      return;
    }
    if (*(int *)(in_ECX + 0x7c8) == 0) {
      if (param_1 == '\0') {
        CAIObjectType::SetRadius(param_3);
        CAIObjectType::SetRadius(param_3);
        return;
      }
      CVidCell::AddResPaletteAffect(param_1,param_3,param_4);
      goto LAB_006abea4;
    }
    CVidCell::AddRangeAffect(param_1,param_2 & 0xf,param_3,param_4);
    break;
  case 0x20:
  case 0x30:
    goto switchD_006abdf2_caseD_20;
  default:
    CUtil::UtilAssert(0x173c,s_C__Projects_Icewind2_src_Baldur__008b6234,s_FALSE_008a636c,0);
    goto switchD_006abdf2_caseD_20;
  }
  param_2 = param_2 & 0xf;
  CVidCell::AddRangeAffect(param_1,param_2,param_3,param_4);
  if (param_1 != '\0') {
    CVidCell::SuppressTint(param_2);
    CVidCell::SuppressTint(param_2);
    return;
  }
switchD_006abdf2_caseD_20:
  return;
}
```

## Callers

- 0x85B108 (not in a function)

## Callees

- 0x780C00 CUtil::UtilAssert
- 0x7ACD60 CAIObjectType::SetRadius
- 0x7AD280 CVidCell::AddRangeAffect
- 0x7AE320 CVidCell::AddResPaletteAffect
- 0x7AE590 CVidCell::SuppressTint

## Notes

Exe body at 0x6ABDD0 and ours (src/CGameAnimationTypeMonster.cpp:1123 void CGameAnimationTypeMonster::SetColorEffect(BYTE effectType, BYTE colorRange, COLORREF tintColor, BYTE periodLength)) are the same colour-effect/range logic; measured by `tools/emu/cases/c6abdd0.py`. Fixture: c6eda20-style CVidCell colour-method and CVidPalette::SetRange stubs by orig address / ours map symbol, MIRROR_BAM planted per side, the inlined g_pBaldurChitin chain vs GetObjectGame/GetMasterBitmap accessors, a case-owned fake vtable for the virtual All-method loops, and the c55d3a0 live this-shift so every embedded CVidCell receiver coincides; field_map bridges the +2 this-relative writes (incl. the inlined suppressTints byte). Ghidra labels 0x7ACD60 CAIObjectType::SetRadius; the stub is CVidImage::SetTintColor.

## Emulation

- `fc-et0-range0`: EQUAL(layout)
- `fc-et1-range0`: EQUAL(layout)
- `plain-et0-range0`: EQUAL(layout)
- `plain-et1-range0`: EQUAL(layout)
- `weapon-null`: EQUAL(layout)
- `weapon-fc-et1`: EQUAL(layout)
- `weapon-fc-et0`: EQUAL(layout)
- `weapon-plain-et0`: EQUAL(layout)
- `weapon-plain-et1`: EQUAL(layout)
- `range20`: EQUAL(layout)
- `range30`: EQUAL(layout)
- `default-assert`: EQUAL
- `gate-null`: EQUAL

Case module: tools/emu/cases/c6abdd0.py
