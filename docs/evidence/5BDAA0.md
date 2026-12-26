---
address: 0x5BDAA0
name: CInfGame::AddCharacterToFamiliars
oracle_case:
kind: trace
trace_source: emu c5bdaa0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:71e17281d75fe9da5cb36279f7d06e52d17e888a1a22badf3712ff0adf01d360 at:e5054ddb11dd sets=9 equal=9
ghidra_version: 12.1.4
---

# 0x5BDAA0 CInfGame::AddCharacterToFamiliars

## Decompiled (Ghidra)

```c
undefined4 CInfGame::AddCharacterToFamiliars(int param_1)

{
  short sVar1;
  int iVar2;
  int in_ECX;
  
  if (param_1 != -1) {
    sVar1 = 0;
    do {
      if (*(int *)(in_ECX + 0x382e + sVar1 * 4) == param_1) {
        if (sVar1 != -1) {
          return 0;
        }
        break;
      }
      sVar1 = sVar1 + 1;
    } while (sVar1 < 6);
  }
  iVar2 = CPtrList_Find(param_1,0);
  if (iVar2 != 0) {
    return 0;
  }
  iVar2 = CPtrList_Find(param_1,0);
  if (iVar2 != 0) {
    return 0;
  }
  CPtrList_AddTail(param_1);
  return 1;
}
```

## Callers

- 0x4B9EB0 CGameEffectFindFamiliar::ApplyEffect (call at 0x4BA197)
- 0x500170 CMessageFamiliarAdd::Run (call at 0x500278)
- 0x42FFD0 FUN_0042ffd0 (call at 0x4305FD)

## Callees

- 0x7FB41A CPtrList_Find
- 0x7FBE4E CPtrList_AddTail

## Notes

## Emulation

- `new`: EQUAL(state)
- `third`: EQUAL(state)
- `in-party`: EQUAL
- `last-in-party`: EQUAL
- `ally`: EQUAL
- `familiar`: EQUAL
- `no-id`: EQUAL(state)
- `no-id-twice`: EQUAL
- `zero`: EQUAL(state)

Case module: tools/emu/cases/c5bdaa0.py
