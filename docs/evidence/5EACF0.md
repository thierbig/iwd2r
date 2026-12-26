---
address: 0x5EACF0
name: CUIControlButtonCharacterCustomize::~CUIControlButtonCharacterCustomize
kind: trace
trace_source: emu c5eacf0 orig:0 ours:0 at:0000000 sets=0 equal=0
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

3 sets, found by the search in that module; they reach 7 of the 8
basic blocks of the original.
No set reaches 0x5EAD44 (CVidFont::~CVidFont). The callees are stand-ins that record their
receiver and arguments; what the function writes is compared byte by byte.
