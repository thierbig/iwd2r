---
address: 0x4CAFF0
name: CGameStatsSprite::GetStrongestKill
kind: trace
trace_source: emu c4caff0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:3f4e84d94220efdc416a676cca613c75bd3cd6d379704b731ba242757501e6ec at:9384e89e7c73 sets=2 equal=2
ghidra_version: 12.1.4
---

# 0x4CAFF0 CGameStatsSprite::GetStrongestKill

## Decompiled (Ghidra)

```c
void CGameStatsSprite::GetStrongestKill(undefined4 *param_1)

{
  undefined4 *in_ECX;
  
  *param_1 = *in_ECX;
  return;
}
```

## Callers

- 0x5E0200 CScreenCharacter::UpdateMiscInformation (call at 0x5E060F)
- 0x5DB200 CScreenCharacter::sub_5DB200 (call at 0x5DB285)

## Callees

None.

## Notes

Decode, fixture and input sets: tools/emu/cases/c4caff0.py.

## Emulation

- `known`: EQUAL
- `none`: EQUAL

Case module: tools/emu/cases/c4caff0.py
