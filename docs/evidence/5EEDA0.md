---
address: 0x5EEDA0
name: CUIControlButtonCharacterCustomizeMenu::OnLButtonClick
kind: trace
trace_source: emu c5eeda0 orig:0 ours:0 at:0000000 sets=0 equal=0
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

6 sets, found by the search in that module; they reach 11 of the 13
basic blocks of the original. The callees are stand-ins that record their
receiver and arguments; what the function writes is compared byte by byte.
