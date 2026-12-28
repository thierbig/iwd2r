---
address: 0x5EEDA0
name: CUIControlButtonCharacterCustomizeMenu::OnLButtonClick
kind: trace
trace_source: emu c5eeda0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:4380e9559a2f17bb97c9de8c7ec2379e901b59d7dd78c9f80050fcc747d5f3c8 at:794fc6ae80c7 sets=6 equal=6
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

Case module: tools/emu/cases/c5eeda0.py

7 sets; the six search draws reach 11 of the 13 basic blocks of the
original.
'pchar-null' plants chitin.m_pEngineCharacter = 0 and drives the
pCharacter-null assert at 0x5EEDB3 (both sides terminate in assert());
the last miss is the dead `add esp,0x10` tail 0x5EEDC8 behind the
noreturn UtilAssert 0x780C00. The callees are stand-ins that record their
receiver and arguments; what the function writes is compared byte by byte.
