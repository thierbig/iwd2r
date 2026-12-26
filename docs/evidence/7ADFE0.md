---
address: 0x7ADFE0
name: CVidCell::FrameAdvance
oracle_case: tools/emu/cases/c7adfe0.py
kind: trace
trace_source: emu c7adfe0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:7d63bf657fa16309bc0b8ce56c3b3f51b594348487b02cc87786ada98f993ce3 at:af659a392f37 sets=4 equal=4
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

## Emulation

- `from-0`: EQUAL
- `carry`: EQUAL
- `wrap`: EQUAL
- `pattern`: EQUAL

Case module: tools/emu/cases/c7adfe0.py
