"""0x7b5450 CGameAnimationType::SetColorEffect(this) -- empty virtual stub.

Evidence docs/evidence/7B5450.md: exe `ret 0x10` (3 B; four arguments) -- a bare return with no
memory traffic and no calls: the base virtual does nothing.  Ghidra labels the byte CGameAnimationType::EquipWeapon (the base EquipWeapon is the same `ret 0x10` body and the source comment shares it); the row is the base SetColorEffect stub and our side uses that symbol.  Ours (src/CGameAnimationType.cpp, `// 0x7b5450`) is the matching
empty body with the same stack pop.  Both sides: no writes, no calls, no EAX
contract -- returns 'void'; one set, nothing seeded.
"""

CASE = {
    'name': 'CGameAnimationType::SetColorEffect',
    'short': 'CGameAnimationType::SetColorEffect',
    'exe': 0x7b5450,
    'ours': ('map', '?SetColorEffect@CGameAnimationType@@UAEXEEIE@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])


SETS = {
    'set1-empty': dict(),
}
