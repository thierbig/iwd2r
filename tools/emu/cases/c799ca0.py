"""0x799CA0 CMessageProjectileTrailingVFX::Run(this) -- the empty virtual.

Evidence docs/evidence/799CA0.md: the exe body is a bare `ret`
(objdump 0x799ca0: c3, nops follow) -- the class only announces a
trailing effect to the other players, so Run does nothing.  Ours is the
matching empty override in src/CMessage.cpp (// 0x799CA0 marker).
returns 'void'; one set.
"""

CASE = {
    'name': 'CMessageProjectileTrailingVFX::Run',
    'short': 'CMessageProjectileTrailingVFX::Run',
    'exe': 0x799CA0,
    'ours': '?Run@CMessageProjectileTrailingVFX@@UAEXXZ',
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
    'set1-const': dict(),
}
