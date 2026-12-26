---
address: 0x5CADF0
name: CInfGame::sub_5CADF0
oracle_case:
kind: trace
trace_source: emu c5cadf0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:71e17281d75fe9da5cb36279f7d06e52d17e888a1a22badf3712ff0adf01d360 at:e5054ddb11dd sets=8 equal=8
ghidra_version: 12.1.4
---

# 0x5CADF0 CInfGame::sub_5CADF0

## Decompiled (Ghidra)

```c
void CInfGame::sub_5CADF0(void)

{
  short sVar1;
  int iVar2;
  char cVar3;
  int in_ECX;
  int iVar4;
  undefined4 uVar5;
  int local_4;
  
  sVar1 = *(short *)(in_ECX + 0x3846);
  iVar4 = 0;
  iVar2 = *(int *)(DAT_008cf6dc + 0x1c54);
  local_4 = in_ECX;
  if (0 < sVar1) {
    do {
      if ((short)iVar4 < *(short *)(iVar2 + 0x3846)) {
        uVar5 = *(undefined4 *)(iVar2 + 0x382e + (short)iVar4 * 4);
      }
      else {
        uVar5 = 0xffffffff;
      }
      do {
        do {
          cVar3 = CGameObjectArray::GetShare(uVar5,0,&local_4,0xffffffff);
        } while (cVar3 == '\x04');
      } while (cVar3 == '\x05');
      if (cVar3 == '\0') {
        if (((*(uint *)(local_4 + 0x5bc) & 0x800) == 0) &&
           ((*(uint *)(local_4 + 0x920) & 0x800) == 0)) {
          *(undefined1 *)(local_4 + 0x9d15) = 1;
        }
        CGameObjectArray::ReleaseShare(uVar5,0,0xffffffff);
      }
      iVar4 = iVar4 + 1;
    } while (iVar4 < sVar1);
  }
  return;
}
```

## Callers

- 0x5C1350 CInfGame::RestPartyPrivate (call at 0x5C1488)

## Callees

- 0x599A50 CGameObjectArray::GetShare
- 0x599E70 CGameObjectArray::ReleaseShare

## Notes

## Emulation

- `alive`: EQUAL
- `other-states`: EQUAL
- `dead-base`: EQUAL
- `dead-derived`: EQUAL
- `dead-both`: EQUAL
- `nobody`: EQUAL
- `held`: EQUAL
- `gone`: EQUAL

Case module: tools/emu/cases/c5cadf0.py
