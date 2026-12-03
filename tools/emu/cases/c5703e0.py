"""0x5703E0 CProjectileArea::GetDuration(this, BYTE nUnknown) -- the
projectile's duration field.

Evidence docs/evidence/5703E0.md: `mov eax,[ecx+0x4C0]; ret 4` -- dword
load of m_nDuration (/* 04C0 */, src/CProjectileArea.h:114); the BYTE
argument is popped, never read.  Ours (src/CProjectileArea.cpp:285) has
the identical body -- `return m_nDuration;` over an ignored BYTE arg
(mangled UAEHE, callee pops 4; ESP cleanup is not part of the verdict).
field_mapped through CProjectileArea; each set seeds m_nDuration at that
side's own offset.  Sets cover zero, a real duration, and all-ones.
"""

import struct

CASE = {
    'name': 'CProjectileArea::GetDuration',
    'short': 'ProjectileArea::GetDuration',
    'exe': 0x5703E0,
    'ours': '?GetDuration@CProjectileArea@@UAEHE@Z',
    'convention': 'thiscall',
    'this_class': 'CProjectileArea',
    'this_size': 0x4C4,
    'members': ('m_nDuration',),
    'field_mapped': True,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x4C4)
    a0 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x4C4,
                [('nUnknown', a0, 4, 'val')])
    m.set_arg('nUnknown', 0, struct.pack('<B', inp['nUnknown']))
    m.set_this(ctx['off'][side]['m_nDuration'],
               struct.pack('<I', inp['m_nDuration']))
    return m


SETS = {
    'set1-zero':     dict(nUnknown=0, m_nDuration=0),
    'set2-real':     dict(nUnknown=1, m_nDuration=600),
    'set3-ones':     dict(nUnknown=0xFF, m_nDuration=0xFFFFFFFF),
}
