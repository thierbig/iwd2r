---
address: 0x5EEDA0
name: CUIControlButtonCharacterCustomizeMenu::OnLButtonClick
kind: trace
trace_source: emu c5eeda0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:53412fb87cf36a948fddd08340725b116b6a86b8cf02ef03a38cc6efae2c436f at:bd2e1d992392 sets=7 equal=7
ghidra_version: 12.1.4
---

# 0x5EEDA0 CUIControlButtonCharacterCustomizeMenu::OnLButtonClick

## Decompiled (Ghidra)

```c
void CUIControlButtonCharacterCustomizeMenu::OnLButtonClick(void)

{
  int in_ECX;
  
  if (*(int *)(DAT_008cf6dc + 0x1c60) == 0) {
    CUtil::UtilAssert(0x3af5,s_C__Projects_Icewind2_src_Baldur__008b2afc,
                      s_pCharacter____NULL_008b0b98,0);
  }
  switch(*(undefined4 *)(in_ECX + 10)) {
  case 0:
    CScreenCharacter::OnAppearanceButtonClick();
    return;
  case 1:
    CScreenCharacter::OnSoundsButtonClick();
    return;
  case 3:
    CScreenCharacter::OnScriptButtonClick();
    return;
  case 9:
    CScreenCharacter::OnCustomizeBiographyButtonClick();
  }
  return;
}
```

## Callers

- 0x852914 (not in a function)

## Callees

- 0x5E4900 CScreenCharacter::OnCustomizeBiographyButtonClick
- 0x5E4C40 CScreenCharacter::OnScriptButtonClick
- 0x5E9800 CScreenCharacter::OnAppearanceButtonClick
- 0x5E9910 CScreenCharacter::OnSoundsButtonClick
- 0x780C00 CUtil::UtilAssert

## Notes


## Emulation

- `draw-0`: EQUAL
- `draw-1`: EQUAL
- `draw-2`: EQUAL
- `draw-3`: EQUAL
- `draw-4`: EQUAL
- `draw-5`: EQUAL
- `pchar-null`: EQUAL

Case module: tools/emu/cases/c5eeda0.py

