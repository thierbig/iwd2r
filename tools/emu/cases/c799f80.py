"""0x799F80 CVidMode::GetNumSurfaces(this) -- primary/backbuffer surface
count of the video mode.

Evidence docs/evidence/799F80.md: `mov eax,[ecx+0x9C]; ret` -- dword
load of m_nSurfaces (/* 009C */, src/CVidMode.h:203).  Ours is the same
getter, un-inlined in src/CVidMode.cpp (before that it was a header inline
and a build with every use site inlined emitted no out-of-line body, so
this case could not resolve its symbol).  field_mapped through CVidMode;
each set seeds m_nSurfaces at that side's own offset.  Sets cover zero, a
real double-buffered count, and all-ones.
"""

import struct

CASE = {
    'name': 'CVidMode::GetNumSurfaces',
    'short': 'VidMode::GetNumSurfaces',
    'exe': 0x799F80,
    'ours': '?GetNumSurfaces@CVidMode@@QAEHXZ',
    'convention': 'thiscall',
    'this_class': 'CVidMode',
    'this_size': 0xA0,
    'members': ('m_nSurfaces',),
    'field_mapped': True,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0xA0)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xA0, [])
    m.set_this(ctx['off'][side]['m_nSurfaces'],
               struct.pack('<I', inp['m_nSurfaces']))
    return m


SETS = {
    'set1-zero':      dict(m_nSurfaces=0),
    'set2-two':       dict(m_nSurfaces=2),
    'set3-ones':      dict(m_nSurfaces=0xFFFFFFFF),
}
