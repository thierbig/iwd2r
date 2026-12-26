---
address: 0x6AFDC0
name: CGameAnimationTypeMonsterOld::ClearColorEffectsAll
oracle_case:
kind: trace
trace_source: emu c6afdc0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:b8967ebb962749e6a3955c3fe002c1ead36dc585fad5c1178b67c5fbafced6b3 at:b6d86febe601 sets=5 equal=5
ghidra_version: 12.1.4
---

# 0x6AFDC0 CGameAnimationTypeMonsterOld::ClearColorEffectsAll

## Decompiled (Ghidra)

```c
void CGameAnimationTypeMonsterOld::ClearColorEffectsAll(void)

{
  int *in_ECX;
  byte bVar1;
  uint local_4;
  
  bVar1 = 0;
  if (*(int *)((int)in_ECX + 0x402) == 0) {
    CUtil::UtilAssert(0x1de7,s_C__Projects_Icewind2_src_Baldur__008b6234,
                      s_m_currentVidCell____NULL_008aeb6c,0);
  }
  if (*(int *)((int)in_ECX + 0x79e) != 0) {
    local_4 = (uint)in_ECX & 0xffffff00;
    do {
      (**(code **)(*in_ECX + 0x94))(local_4);
      bVar1 = bVar1 + 1;
      local_4 = CONCAT31(local_4._1_3_,bVar1);
    } while (bVar1 < 7);
    return;
  }
  CAIObjectType::SetRadius(0xffffff);
  CAIObjectType::SetRadius(0xffffff);
  if (DAT_008f8e14 == 0) {
    CAIObjectType::SetRadius(0xffffff);
    CAIObjectType::SetRadius(0xffffff);
  }
  CVidCell::DeleteResPaletteAffect();
  CVidCell::DeleteResPaletteAffect();
  *(undefined1 *)((int)in_ECX + 0x4b1) = 0;
  *(undefined1 *)((int)in_ECX + 0x665) = 0;
  if (DAT_008f8e14 == 0) {
    CVidCell::DeleteResPaletteAffect();
    CVidCell::DeleteResPaletteAffect();
    *(undefined1 *)((int)in_ECX + 0x58b) = 0;
    *(undefined1 *)((int)in_ECX + 0x73f) = 0;
  }
  return;
}
```

## Callers

- 0x85B1D8 (not in a function)

## Callees

- 0x780C00 CUtil::UtilAssert
- 0x7ACD60 CAIObjectType::SetRadius
- 0x7AD3A0 CVidCell::DeleteResPaletteAffect

## Notes

Exe body at 0x6AFDC0 and ours (src/CGameAnimationTypeMonsterOld.cpp:780 void CGameAnimationTypeMonsterOld::ClearColorEffectsAll()) are the same colour-effect/range logic; measured by `tools/emu/cases/c6afdc0.py`. Fixture: c6eda20-style CVidCell colour-method and CVidPalette::SetRange stubs by orig address / ours map symbol, MIRROR_BAM planted per side, the inlined g_pBaldurChitin chain vs GetObjectGame/GetMasterBitmap accessors, a case-owned fake vtable for the virtual All-method loops, and the c55d3a0 live this-shift so every embedded CVidCell receiver coincides; field_map bridges the +2 this-relative writes (incl. the inlined suppressTints byte). Ghidra labels 0x7ACD60 CAIObjectType::SetRadius; the stub is CVidImage::SetTintColor.

## Emulation

- `fc-walk`: EQUAL(layout)
- `fc-walk-mirror`: EQUAL(layout)
- `plain`: EQUAL(layout)
- `plain-mirror`: EQUAL(layout)
- `entry-gate-null`: EQUAL

Case module: tools/emu/cases/c6afdc0.py
