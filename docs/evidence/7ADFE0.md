---
address: 0x7ADFE0
name: CVidCell::FrameAdvance
oracle_case: tools/emu/cases/c7adfe0.py
kind: trace
trace_source: emu c7adfe0 orig:0 ours:0 at:0000000 sets=0 equal=0
ghidra_version: 12.1.4
---

# 0x7ADFE0 CVidCell::FrameAdvance

## Decompiled (Ghidra)

```c
undefined4 CVidCell::FrameAdvance(void)

{
  int in_ECX;
  
  *(short *)(in_ECX + 0xc4) = *(short *)(in_ECX + 0xc4) + 1;
  return 1;
}
```

## Callers

- 0x85DD44 (not in a function)
- 0x85E6F4 (not in a function)

## Callees

None.

## Notes

Increments the word at +0xC4 and returns 1 (0x7adfe0): no check of the
sequence length, and a word that wraps leaves +0xC6 alone.
