"""0x6A1F20 CGameAnimationType::CalculateFxRectMax(this, rFx, ptReference, posZ)

Exe 0x6A1F20-0x6A1F4E (ret 0xC): six constant stores, never reading rFx,
ptReference, posZ or this: ptReference = (0x100, 0x100) first, then rFx =
(0, 0, 0x200, 0x200) in left, top, right, bottom dword order.  Same shape
as the MonsterQuadrant/ Monster folded body c6bb190 (evidence 6BB190.md)
but half the values (CGameAnimationType's own vtable slot 0xB0 entry).
Poisoned argument blocks 0xCC pin every store; the posZ sets prove the
stores are constants and not reads.  Returns 'void'.
"""

import struct

CASE = {
    'name': 'CGameAnimationType::CalculateFxRectMax',
    'short': 'AnimType::CalculateFxRectMax',
    'exe': 0x6A1F20,
    'ours': 'CGameAnimationType::CalculateFxRectMax',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 16,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(16)
    rfx = blk_alloc(16)
    pt = blk_alloc(8)
    pz = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 16,
                [('rFx', rfx, 16, 'ref'), ('ptReference', pt, 8, 'ref'),
                 ('posZ', pz, 4, 'val')])
    m.set_arg('rFx', 0, b'\xCC' * 16)
    m.set_arg('ptReference', 0, b'\xCC' * 8)
    m.set_arg('posZ', 0, struct.pack('<I', inp['posz'] & 0xFFFFFFFF))
    return m


SETS = {
    'posz-0':   dict(posz=0),
    'posz-1':   dict(posz=1),
    'posz-neg': dict(posz=-1),
    'posz-max': dict(posz=0x7FFFFFFF),
    'posz-ff':  dict(posz=0xFFFFFFFF),
}
