---
address: 0x4AFEA0
name: CGameEffectResistCold::ApplyEffect
kind: trace
trace_source: emu c4afea0 orig:0 ours:0 at:0000000 sets=0 equal=0
ghidra_version: 12.1.4
---

# 0x4AFEA0 CGameEffectResistCold::ApplyEffect

## Decompiled (Ghidra)

```c
undefined4 CGameEffectResistCold::ApplyEffect(int param_1)

{
  int in_ECX;
  char cVar1;
  int iVar2;
  
  iVar2 = *(int *)(in_ECX + 0x1c);
  if (iVar2 == 0) {
    if (*(int *)(in_ECX + 0x20) == 1) {
      *(char *)(param_1 + 0x5f2) = *(char *)(param_1 + 0x5f2) + *(char *)(in_ECX + 0x18);
      if ('d' < *(char *)(param_1 + 0x5f2)) {
        *(undefined1 *)(param_1 + 0x5f2) = 100;
      }
      if (*(char *)(param_1 + 0x5f2) < '\0') {
        *(undefined1 *)(param_1 + 0x5f2) = 0;
      }
      *(undefined4 *)(in_ECX + 0x114) = 1;
      *(undefined4 *)(in_ECX + 0x110) = 1;
      return 1;
    }
    *(short *)(param_1 + 0x25f4) = *(short *)(param_1 + 0x25f4) + *(short *)(in_ECX + 0x18);
  }
  else {
    if (iVar2 != 1) {
      if (iVar2 != 2) {
        CUtil::UtilAssert(0x264d,s_C__Projects_Icewind2_src_Baldur__008aa610,s_FALSE_008a636c,0);
        return 1;
      }
      if (*(int *)(in_ECX + 0x20) == 1) {
        iVar2 = (int)*(short *)(in_ECX + 0x18) * (int)*(char *)(param_1 + 0x5f2);
        cVar1 = ((char)(iVar2 / 100) + (char)(iVar2 >> 0x1f)) -
                (char)((longlong)iVar2 * 0x51eb851f >> 0x3f);
        *(char *)(param_1 + 0x5f2) = cVar1;
        if ('d' < cVar1) {
          *(undefined1 *)(param_1 + 0x5f2) = 100;
        }
        if (*(char *)(param_1 + 0x5f2) < '\0') {
          *(undefined1 *)(param_1 + 0x5f2) = 0;
        }
        *(undefined4 *)(in_ECX + 0x114) = 1;
        *(undefined4 *)(in_ECX + 0x110) = 1;
        return 1;
      }
      iVar2 = (int)*(char *)(param_1 + 0x5f2) * (int)*(short *)(in_ECX + 0x18);
      *(short *)(param_1 + 0x944) =
           ((short)(iVar2 / 100) + (short)(iVar2 >> 0x1f)) -
           (short)((longlong)iVar2 * 0x51eb851f >> 0x3f);
      *(undefined4 *)(in_ECX + 0x110) = 0;
      return 1;
    }
    if (*(int *)(in_ECX + 0x20) == 1) {
      cVar1 = *(char *)(in_ECX + 0x18);
      *(char *)(param_1 + 0x5f2) = cVar1;
      if ('d' < cVar1) {
        *(undefined1 *)(param_1 + 0x5f2) = 100;
      }
      if (*(char *)(param_1 + 0x5f2) < '\0') {
        *(undefined1 *)(param_1 + 0x5f2) = 0;
      }
      *(undefined4 *)(in_ECX + 0x114) = 1;
      *(undefined4 *)(in_ECX + 0x110) = 1;
      return 1;
    }
    if ((int)*(short *)(param_1 + 0x944) < *(int *)(in_ECX + 0x18)) {
      *(ushort *)(param_1 + 0x944) = (ushort)*(byte *)(in_ECX + 0x18);
      *(undefined4 *)(in_ECX + 0x110) = 0;
      return 1;
    }
  }
  *(undefined4 *)(in_ECX + 0x110) = 0;
  return 1;
}
```

## Callers

- 0x84ABEC (not in a function)

## Callees

- 0x780C00 CUtil::UtilAssert

## Notes

fix(effects): negative resistance effects lower the resistance (0x4AFCF0 and six more)

Acid, cold, electricity, slashing, crushing, piercing and missile
(0x4AFCF0, 0x4AFEA0, 0x4B0050, 0x4B6400, 0x4B68A0, 0x4B6A50, 0x4B6C00) add
the amount as a signed word (0x4AFE81) and read the percentage the same way
(0x4AFD44); ours cut both to an unsigned byte, so -20 became +236.
