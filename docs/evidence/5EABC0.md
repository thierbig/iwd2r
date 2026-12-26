---
address: 0x5EABC0
name: CUIControlButtonCharacter5EAA30::OnLButtonClick
kind: trace
trace_source: emu c5eabc0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:0f45a7bfde534176d8dbfba9cd37bf50246cea9d13d08ab3f2019c2c4c335ad7 at:9431fa1041bf sets=3 equal=3
ghidra_version: 12.1.4
---

# 0x5EABC0 CUIControlButtonCharacter5EAA30::OnLButtonClick

## Decompiled (Ghidra)

```c
void CUIControlButtonCharacter5EAA30::OnLButtonClick(void)

{
  if (*(int *)(DAT_008cf6dc + 0x1c60) == 0) {
    CUtil::UtilAssert(0x303a,s_C__Projects_Icewind2_src_Baldur__008b2afc,
                      s_pCharacter____NULL_008b0b98,0);
  }
  CScreenCharacter::sub_5E4560();
  return;
}
```

## Callers

- 0x851F30 (not in a function)

## Callees

- 0x5E4560 CScreenCharacter::sub_5E4560
- 0x780C00 CUtil::UtilAssert

## Notes

3 sets, found by the search in that module; they reach 3 of the 5
basic blocks of the original.
No set reaches the assertion at 0x5EABD0. The callees are stand-ins that record their
receiver and arguments; what the function writes is compared byte by byte.

## Emulation

- `draw-0`: EQUAL
- `draw-1`: EQUAL
- `draw-2`: EQUAL

Case module: tools/emu/cases/c5eabc0.py
