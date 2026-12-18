---
address: 0x4FFBB0
name: CMessageExitStoreMode::MarshalMessage
exemption: "unmeasured: no emu case or reading yet; awaits its emu case (CMessage verification issues)"
kind: read-only
ghidra_version: 12.1.4
---

# 0x4FFBB0 CMessageExitStoreMode::MarshalMessage

## Decompiled (Ghidra)

```c
void CMessageExitStoreMode::MarshalMessage(int *param_1,int *param_2)

{
  int *piVar1;
  int *piVar2;
  char cVar3;
  int in_ECX;
  undefined4 uVar4;
  undefined4 uVar5;
  
  piVar1 = param_1;
  if ((param_1 == (int *)0x0) || (param_2 == (int *)0x0)) {
    CUtil::UtilAssert(0x2d61,s_C__Projects_Icewind2_src_Baldur__008abe54,
                      s_pData____NULL____dwSize____NULL_008abe84,0);
  }
  do {
    do {
      cVar3 = CGameObjectArray::GetShare(*(undefined4 *)(in_ECX + 4),0,&param_1,0xffffffff);
    } while (cVar3 == '\x04');
  } while (cVar3 == '\x05');
  if (cVar3 == '\0') {
    uVar4 = *(undefined4 *)((int)param_1 + 0x66);
    uVar5 = *(undefined4 *)((int)param_1 + 0x62);
    CGameObjectArray::ReleaseShare(*(undefined4 *)(in_ECX + 4),0,0xffffffff);
  }
  else {
    uVar4 = 0xffffffff;
    uVar5 = 0;
  }
  piVar2 = param_2;
  *param_2 = 8;
  if (DAT_008abe0c < 8) {
    CUtil::UtilAssert(0x2d78,s_C__Projects_Icewind2_src_Baldur__008abe54,
                      s__dwSize_<__STATICBUFFERSIZE_008abe38,0);
  }
  *(undefined4 *)*piVar1 = uVar5;
  *(undefined4 *)(*piVar1 + 4) = uVar4;
  if (*piVar2 != 8) {
    CUtil::UtilAssert(0x2d8c,s_C__Projects_Icewind2_src_Baldur__008abe54,s_cnt_____dwSize_008a89ec,0
                     );
  }
  return;
}
```

## Callers

- 0x84D194 (not in a function)

## Callees

- 0x599A50 CGameObjectArray::GetShare
- 0x599E70 CGameObjectArray::ReleaseShare
- 0x780C00 CUtil::UtilAssert

## Notes

verification area: see the CMessage verification issues
