---
address: 0x4FFDA0
name: CMessageFadeColor::MarshalMessage
kind: trace
trace_source: emu c4ffda0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:92d9a2ffd81424f102ee3a6345497e708a8c2a289a436fa3dd410d41bb6ffd43 at:1b36678bbc17 sets=2 equal=2
ghidra_version: 12.1.4
---

# 0x4FFDA0 CMessageFadeColor::MarshalMessage

## Decompiled (Ghidra)

```c
void CMessageFadeColor::MarshalMessage(int *param_1,int *param_2)

{
  int in_ECX;
  
  if ((param_1 == (int *)0x0) || (param_2 == (int *)0x0)) {
    CUtil::UtilAssert(0x2dfc,s_C__Projects_Icewind2_src_Baldur__008abe54,
                      s_pData____NULL____dwSize____NULL_008abe84,0);
  }
  *param_2 = 4;
  if (DAT_008abe0c < 4) {
    CUtil::UtilAssert(0x2e04,s_C__Projects_Icewind2_src_Baldur__008abe54,
                      s__dwSize_<__STATICBUFFERSIZE_008abe38,0);
  }
  *(undefined1 *)*param_1 = *(undefined1 *)(in_ECX + 0xc);
  *(undefined1 *)(*param_1 + 1) = *(undefined1 *)(in_ECX + 0xd);
  *(undefined1 *)(*param_1 + 2) = *(undefined1 *)(in_ECX + 0xe);
  *(undefined1 *)(*param_1 + 3) = *(undefined1 *)(in_ECX + 0xf);
  if (*param_2 != 4) {
    CUtil::UtilAssert(0x2e1e,s_C__Projects_Icewind2_src_Baldur__008abe54,s_cnt_____dwSize_008a89ec,0
                     );
  }
  return;
}
```

## Callers

- 0x848CD8 (not in a function)

## Callees

- 0x780C00 CUtil::UtilAssert

## Notes

verification area: see the CMessage verification issues

## Emulation

- `ok`: EQUAL
- `ok-2`: EQUAL

Case module: tools/emu/cases/c4ffda0.py
