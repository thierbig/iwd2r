---
address: 0x6CCAB0
name: CGameAnimationTypeCharacter::SetColorEffect
kind: trace
trace_source: emu c6ccab0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:c0595667b0d1c5e32ba2c75300981beedfa76f7ab3cb5a85486f13db11c263b9 at:f5e5a9ea174c sets=18 equal=18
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

Emu trace (case c6ccab0, 18 sets, 18/18 EQUAL): character body(ca/a1-a3)/weapon/shield/helmet cells: m_falseColor and m_bEquipHelmet gates, weapon/shield/helmet pointer gates on SetColorEffect, self-dispatch loops in the *All methods (helmet loops gated on m_bEquipHelmet && m_currentVidCellHelmet != NULL), palette SetRange per layer. SetColorEffect(effectType, colorRange, tintColor, periodLength): the switch on colorRange & 0xF0, effectType / falseColor / mirror / layer-pointer arms and the default assert.

Coverage sets: body-fc0-et0, body-fc0-et1, body-fc1-et0, body-fc1-et1, body-nibble5-fc1-et1, weapon-null, weapon-et0, weapon-et1, shield-null, shield-et0, shield-et1, helmet-helm0-heok, helmet-helm1-henull, helmet-et0, helmet-et1, helmet-nibble35-et1, default-assert-40, gate-null-assert.

Fixture: every state field is planted at its side's live offset (ctx['off']); MIRROR_BAM is planted at each image's global; the CVidCell touch methods, CResRef validity check (exe GetResRef 0x78AA20 / ours CResRef::IsValid) and CUtil::UtilAssert are stubbed by exe address or build map name; self-dispatch runs the real per-side bodies through a synthetic vtable (slots 0x94/0x98/0x9C/0xA0/0xA4/0xA8); the g_pBaldurChitin -> CInfGame -> m_rgbMasterBitmap chain is planted so SetRange receives the same bitmap pointer on both sides. UtilAssert is noreturn on both sides: the entry m_currentVidCell assert and the switch default assert compare as matching terminations (the exe's returning assert continuation is the kept divergence, c6eda20 precedent).
Embedded CVidCell receivers are masked (the derived class offsets differ per side between the packed exe and the aligned MSVC build); member offsets come from ctx['off'] and the callee/argument sequence pins every arm. Ours' out-of-line UnsuppressTintAllRanges is an inline_ok stub (the exe inlines the suppressTints byte store = 0), which is why arms using it report EQUAL(state).


## Emulation

- `body-fc0-et0`: EQUAL
- `body-fc0-et1`: EQUAL
- `body-fc1-et0`: EQUAL
- `body-fc1-et1`: EQUAL
- `body-nibble5-fc1-et1`: EQUAL
- `weapon-null`: EQUAL
- `weapon-et0`: EQUAL
- `weapon-et1`: EQUAL
- `shield-null`: EQUAL
- `shield-et0`: EQUAL
- `shield-et1`: EQUAL
- `helmet-helm0-heok`: EQUAL
- `helmet-helm1-henull`: EQUAL
- `helmet-et0`: EQUAL
- `helmet-et1`: EQUAL
- `helmet-nibble35-et1`: EQUAL
- `default-assert-40`: EQUAL
- `gate-null-assert`: EQUAL

Case module: tools/emu/cases/c6ccab0.py
