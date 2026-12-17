---
address: 0x4CECB0
name: CGameTrigger::IsOverActivate
kind: trace
trace_source: emu c4cecb0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:1735fbaa037a77da9879413a27f244c9a799abdebb5d82f256c4c39a856e7934 at:ee2496b95848 sets=9 equal=9
ghidra_version: 12.1.4
---

# 0x4CECB0 CGameTrigger::IsOverActivate

## Decompiled (Ghidra)

```c
undefined1 CGameTrigger::IsOverActivate(POINT *param_1)

{
  undefined1 uVar1;
  BOOL BVar2;
  int in_ECX;
  
  BVar2 = PtInRect((RECT *)(in_ECX + 0x59a),*param_1);
  if (BVar2 == 0) {
    return 0;
  }
  if (*(int *)(in_ECX + 0x5de) == 0) {
    return 1;
  }
  uVar1 = CVidPoly::IsPtInPoly(*(int *)(in_ECX + 0x5de),*(undefined2 *)(in_ECX + 0x5e2),param_1);
  return uVar1;
}
```

## Callers

- 0x84C874 (not in a function)

## Callees

- 0x126 USER32.DLL::PtInRect
- 0x7C0E40 CVidPoly::IsPtInPoly

## Notes

Checked against the disassembly (0x4CECB0-0x4CED04).
`PtInRect(&m_rBounding, pt)` (+0x59A): a zero result returns FALSE
(`test eax, eax; jne 0x4CECD5` at 0x4CECCC). Without a polygon (+0x5DE)
the trigger is set off anywhere in its rectangle; otherwise IsPtInPoly
(0x7C0E40) with the polygon and its count (+0x5E2) decides.

Fixed: ours returned FALSE inside the rectangle, as IsOver (0x4CEBE0)
did. So CGameTrigger::DoAIUpdate (0x4CD220), which asks this of each
sprite's position, never set off a trap or a travel region.

The replays of walk_and_talk and world_entry (seed 1) still match the
original's recorded dumps at every checkpoint: 35 and 27. The party does
not enter a region in either.

## Emulation

- `basic`: EQUAL(layout)
- `rect-out`: EQUAL(layout)
- `rect-edge`: EQUAL(layout)
- `rect-corner`: EQUAL(layout)
- `neg-out`: EQUAL(layout)
- `poly-in`: EQUAL(layout)
- `poly-out`: EQUAL(layout)
- `poly-count`: EQUAL(layout)
- `trunc`: EQUAL(layout)

Case module: tools/emu/cases/c4cecb0.py
