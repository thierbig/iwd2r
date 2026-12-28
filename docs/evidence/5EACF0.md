---
address: 0x5EACF0
name: CUIControlButtonCharacterCustomize::~CUIControlButtonCharacterCustomize
kind: trace
trace_source: emu c5eacf0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:0f45a7bfde534176d8dbfba9cd37bf50246cea9d13d08ab3f2019c2c4c335ad7 at:9431fa1041bf sets=3 equal=3
ghidra_version: 12.1.4
---

# 0x5EACF0 CUIControlButtonCharacterCustomize::~CUIControlButtonCharacterCustomize

## Decompiled (Ghidra)

```c
void CUIControlButtonCharacterCustomize::~CUIControlButtonCharacterCustomize(void)

{
  int iVar1;
  undefined4 *in_ECX;
  void *local_c;
  code *pcStack_8;
  int local_4;
  
  pcStack_8 = SEH_5EACF0;
  local_c = ExceptionList;
  ExceptionList = &local_c;
  *in_ECX = &PTR_CUIControlButton_AutoDestructor_0084c984;
  iVar1 = *(int *)((int)in_ECX + 0x13a);
  local_4 = 2;
  if (iVar1 != 0) {
    array_destruct(iVar1,4,*(undefined4 *)(iVar1 + -4),CString_Destruct);
    operator_delete(iVar1 + -4);
  }
  local_4._0_1_ = 1;
  CVidFont::~CVidFont();
  local_4 = (uint)local_4._1_3_ << 8;
  CVidCell::~CVidCell();
  local_4 = 0xffffffff;
  *in_ECX = &PTR_FUN_0084c8a0;
  CString_Destruct();
  ExceptionList = local_c;
  return;
}
```

## Callers

- 0x5EACD0 FUN_005eacd0 (call at 0x5EACD3)

## Callees

- 0x792D10 CVidFont::~CVidFont
- 0x7AD0F0 CVidCell::~CVidCell
- 0x7E78DE array_destruct
- 0x7FC984 operator_delete
- 0x7FCC1A CString_Destruct

## Notes


## Emulation

- `draw-0`: EQUAL
- `draw-1`: EQUAL
- `draw-2`: EQUAL

Case module: tools/emu/cases/c5eacf0.py

4 sets; they reach all 8 basic blocks of the original.
0x5EAD44 is the je 0x5ead44 target behind the m_pText (CString* at
this+0x13a) null-check; with m_pText non-null the block only runs as
mid-TB fallthrough (never counts). text-null pins it NULL so the je is
taken: both sides then skip the delete and agree call-for-call. The callees are stand-ins that record their
receiver and arguments; what the function writes is compared byte by byte.
