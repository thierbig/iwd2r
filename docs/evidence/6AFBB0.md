---
address: 0x6AFBB0
name: CGameAnimationTypeMonsterOld::ClearColorEffects
oracle_case:
kind: trace
trace_source: emu c6afbb0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:b8967ebb962749e6a3955c3fe002c1ead36dc585fad5c1178b67c5fbafced6b3 at:b6d86febe601 sets=10 equal=10
ghidra_version: 12.1.4
---

# 0x6AFBB0 CGameAnimationTypeMonsterOld::ClearColorEffects

## Decompiled (Ghidra)

```c
void CGameAnimationTypeMonsterOld::ClearColorEffects(byte param_1)

{
  int in_ECX;
  
  if (*(int *)(in_ECX + 0x402) == 0) {
    CUtil::UtilAssert(0x1d9f,s_C__Projects_Icewind2_src_Baldur__008b6234,
                      s_m_currentVidCell____NULL_008aeb6c,0);
  }
  switch(param_1 & 0xf0) {
  case 0:
    if (*(int *)(in_ECX + 0x79e) == 0) {
      CAIObjectType::SetRadius(0xffffff);
      CAIObjectType::SetRadius(0xffffff);
      if (DAT_008f8e14 == 0) {
        CAIObjectType::SetRadius(0xffffff);
        CAIObjectType::SetRadius(0xffffff);
      }
      CVidCell::DeleteResPaletteAffect();
      CVidCell::DeleteResPaletteAffect();
      *(undefined1 *)(in_ECX + 0x4b1) = 0;
      *(undefined1 *)(in_ECX + 0x665) = 0;
      if (DAT_008f8e14 == 0) {
        CVidCell::DeleteResPaletteAffect();
        CVidCell::DeleteResPaletteAffect();
        *(undefined1 *)(in_ECX + 0x58b) = 0;
        *(undefined1 *)(in_ECX + 0x73f) = 0;
        return;
      }
    }
    else {
      param_1 = param_1 & 0xf;
      CVidCell::DeleteRangeAffects(param_1);
      CVidCell::DeleteRangeAffects(param_1);
      CVidCell::UnsuppressTint(param_1);
      CVidCell::UnsuppressTint(param_1);
      if (DAT_008f8e14 == 0) {
        CVidCell::DeleteRangeAffects(param_1);
        CVidCell::DeleteRangeAffects(param_1);
        CVidCell::UnsuppressTint(param_1);
        CVidCell::UnsuppressTint(param_1);
        return;
      }
    }
    break;
  case 0x10:
  case 0x20:
  case 0x30:
    break;
  default:
    CUtil::UtilAssert(0x1dce,s_C__Projects_Icewind2_src_Baldur__008b6234,s_FALSE_008a636c,0);
  }
  return;
}
```

## Callers

- 0x85B1D4 (not in a function)

## Callees

- 0x780C00 CUtil::UtilAssert
- 0x7ACD60 CAIObjectType::SetRadius
- 0x7AD3A0 CVidCell::DeleteResPaletteAffect
- 0x7AD400 CVidCell::DeleteRangeAffects
- 0x7AE5B0 CVidCell::UnsuppressTint

## Notes

Exe body at 0x6AFBB0 and ours (src/CGameAnimationTypeMonsterOld.cpp:720 void CGameAnimationTypeMonsterOld::ClearColorEffects(BYTE colorRange)) are the same colour-effect/range logic; measured by `tools/emu/cases/c6afbb0.py`. Fixture: c6eda20-style CVidCell colour-method and CVidPalette::SetRange stubs by orig address / ours map symbol, MIRROR_BAM planted per side, the inlined g_pBaldurChitin chain vs GetObjectGame/GetMasterBitmap accessors, a case-owned fake vtable for the virtual All-method loops, and the c55d3a0 live this-shift so every embedded CVidCell receiver coincides; field_map bridges the +2 this-relative writes (incl. the inlined suppressTints byte). Ghidra labels 0x7ACD60 CAIObjectType::SetRadius; the stub is CVidImage::SetTintColor.

## Emulation

- `fc-range0`: EQUAL(layout)
- `fc-range5`: EQUAL(layout)
- `fc-range5-mirror`: EQUAL(layout)
- `plain-range0`: EQUAL(layout)
- `plain-range0-mirror`: EQUAL(layout)
- `range10`: EQUAL(layout)
- `range20`: EQUAL(layout)
- `range30`: EQUAL(layout)
- `default-assert`: EQUAL
- `entry-gate-null`: EQUAL

Case module: tools/emu/cases/c6afbb0.py
