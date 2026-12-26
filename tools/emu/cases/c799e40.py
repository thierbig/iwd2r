"""0x799e40 CGameAnimationType::CalculateGCBoundsRect(this) -- empty virtual stub.

Evidence docs/evidence/799E40.md: exe `ret 0x18` (3 B; six stack arguments) -- a bare return with no
memory traffic and no calls: the base virtual does nothing.  The base CalculateGCBoundsRect is the empty virtual stub (the derived classes override it).  Ours (src/CGameAnimationType.cpp, `// 0x799e40`) is the matching
empty body with the same stack pop.  Both sides: no writes, no calls, no EAX
contract -- returns 'void'; one set, nothing seeded.
"""

CASE = {
    'name': 'CGameAnimationType::CalculateGCBoundsRect',
    'short': 'CGameAnimationType::CalculateGCBoundsRect',
    'exe': 0x799e40,
    'ours': ('map', '?CalculateGCBoundsRect@CGameAnimationType@@UAEXAAVCRect@@ABVCPoint@@1HHH@Z'),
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
