---
address: 0x4FFEB0
name: CMessageFadeColor::Run
kind: trace
trace_source: emu c4ffeb0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:44f05993e143e6c2535e1d33bd927e706116327e6942aa52b032d45532a9e8f2 at:b1cc092a844b sets=4 equal=4
ghidra_version: 12.1.4
---

# 0x4FFEB0 CMessageFadeColor::Run

## Decompiled (Ghidra)

```c
/* WARNING: Globals starting with '_' overlap smaller symbols at the same address */

void CMessageFadeColor::Run(void)

{
  char cVar1;
  int iVar2;
  int in_ECX;
  int iVar3;
  
  *(undefined4 *)(*(int *)(DAT_008cf6dc + 0x1c88) + 0x1200) = 0;
  cVar1 = *(char *)(in_ECX + 0xc);
  if (*(int *)(DAT_008cf6d8 + 0x3c4) == 0) {
    iVar3 = 0;
  }
  else {
    iVar3 = *(int *)(*(int *)(DAT_008cf6d8 + 0x3c4) + 4);
  }
  if (*(byte *)(in_ECX + 0xd) != 0) {
    DAT_008ba322 = *(byte *)(in_ECX + 0xd);
  }
  *(char *)(iVar3 + 0x48) = cVar1;
  if (cVar1 == '\0') {
    *(undefined1 *)(iVar3 + 0x49) = 0;
  }
  else {
    *(byte *)(iVar3 + 0x49) = DAT_008ba322;
  }
  _DAT_008f85bc = 3;
  if (*(byte *)(in_ECX + 0xd) < 10) {
    iVar3 = 0x14;
    do {
      if (*(int *)(DAT_008cf6d8 + 0x3c4) == 0) {
        iVar2 = 0;
      }
      else {
        iVar2 = *(int *)(*(int *)(DAT_008cf6d8 + 0x3c4) + 4);
      }
      if (*(char *)(iVar2 + 0x48) == '\0') {
LAB_004fff63:
        if (*(byte *)(iVar2 + 0x49) < DAT_008ba322) {
          *(byte *)(iVar2 + 0x49) = *(byte *)(iVar2 + 0x49) + 1;
        }
      }
      else {
        if (*(char *)(iVar2 + 0x49) != '\0') {
          *(char *)(iVar2 + 0x49) = *(char *)(iVar2 + 0x49) + -1;
        }
        if (*(char *)(iVar2 + 0x48) == '\0') goto LAB_004fff63;
      }
      *(undefined4 *)(DAT_008cf6d8 + 0x193a) = 1;
      SleepEx(0x3c,0);
      iVar3 = iVar3 + -1;
    } while (iVar3 != 0);
  }
  return;
}
```

## Callers

- 0x4EE020 CMessageHandler::AsynchronousUpdate (call at 0x4F05BE)
- 0x848CE0 (not in a function)

## Callees

- 0xB8 KERNEL32.DLL::SleepEx

## Notes

verification area: see the CMessage verification issues

## Emulation

- `fade-out`: EQUAL(state)
- `fade-in`: EQUAL(state)
- `edge10`: EQUAL(state)
- `noloop`: EQUAL(state)

Case module: tools/emu/cases/c4ffeb0.py
