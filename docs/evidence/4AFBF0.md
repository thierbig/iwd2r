---
address: 0x4AFBF0
name: CGameEffectPoison::OnRemove
kind: trace
trace_source: emu c4afbf0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:2684688d47b1e8c38fa0b43b47d827c17520d55948fe60b7bdf264060ea47e0b at:5e57c5dd9f86 sets=6 equal=6
ghidra_version: 12.1.4
---

# 0x4AFBF0 CGameEffectPoison::OnRemove

## Decompiled (Ghidra)

```c
void CGameEffectPoison::OnRemove(int *param_1)

{
  int iVar1;
  int iVar2;
  undefined4 *puVar3;
  int in_ECX;
  undefined4 local_40;
  undefined4 local_3c;
  undefined4 local_38;
  undefined4 local_34;
  undefined2 local_30;
  undefined1 local_2e;
  undefined1 local_2d;
  int local_2c;
  undefined4 local_28;
  undefined2 local_24;
  undefined4 local_22;
  undefined1 local_1e;
  undefined1 local_1d;
  undefined4 local_14;
  undefined4 local_10;
  undefined4 local_c;
  undefined4 local_8;
  undefined4 local_4;
  
  if (*(int *)(in_ECX + 0x1c) == 8) {
    local_30 = 10;
    local_2d = 10;
    local_2c = *(int *)(in_ECX + 0x44) + *(int *)(in_ECX + 0x18);
    local_40 = 0xffffffff;
    local_3c = 0xffffffff;
    local_38 = 0xffffffff;
    local_34 = 0xffffffff;
    local_1e = 100;
    local_1d = 0;
    local_14 = 0;
    local_10 = 0;
    local_8 = 0;
    local_4 = 0;
    local_2e = 2;
    local_28 = 0;
    local_24 = 0;
    local_22 = 0x46;
    local_c = 4;
    iVar2 = CGameEffect::DecodeEffect(&local_30,&local_38,0xffffffff,&local_40);
    puVar3 = (undefined4 *)(**(code **)(*param_1 + 0x1c))();
    *(undefined4 *)(iVar2 + 0x7c) = *puVar3;
    *(undefined4 *)(iVar2 + 0x80) = puVar3[1];
    *(int *)(iVar2 + 0x10c) = param_1[0x17];
    *(uint *)(iVar2 + 0x58) = *(uint *)(iVar2 + 0x58) & 0xfffffffe;
    puVar3 = (undefined4 *)operator_new(0x10);
    if (puVar3 == (undefined4 *)0x0) {
      puVar3 = (undefined4 *)0x0;
    }
    else {
      iVar1 = param_1[0x17];
      puVar3[2] = iVar1;
      puVar3[1] = iVar1;
      *puVar3 = &PTR_FUN_008487cc;
      puVar3[3] = iVar2;
    }
    CMessageHandler::AddMessage(puVar3,0);
  }
  return;
}
```

## Callers

- 0x84AC80 (not in a function)

## Callees

- 0x48C800 CGameEffect::DecodeEffect
- 0x4F7500 CMessageHandler::AddMessage
- 0x7FC95B operator_new

## Notes

## Emulation

- `f0-a5-d1-s1-clear`: EQUAL
- `f0-a-20-d1-s1-clear`: EQUAL
- `f8-a5-d1-s1-clear`: EQUAL(state)
- `f8-a-20-d1-s1-clear`: EQUAL(state)
- `f9-a5-d1-s1-clear`: EQUAL
- `f9-a-20-d1-s1-clear`: EQUAL

Case module: tools/emu/cases/c4afbf0.py
