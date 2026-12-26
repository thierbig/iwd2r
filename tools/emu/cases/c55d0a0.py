"""0x55d0a0 CGameAnimationType::GetCastFrame(this) -- field getter.

Evidence docs/evidence/55D0A0.md: exe `movw 0x3e6(%ecx), %ax; ret` (8 B).  Loads WORD m_castFrame at exe +0x3E6; the four sets pin the 16-bit load including the sign-bit pattern 0xFFFF.
Ours (src/CGameAnimationType*.cpp, `// 0x55d0a0`) returns the same
member: WORD m_castFrame at the live per-side offset (ctx['off']: exe from
the header's /* XXXX */ comment, ours from the build PDB -- nothing
pinned).  The sets vary the member to pin the load and its exact value.
returns 'u16' masks the upper EAX half (the exe loads only AX); no writes and no calls.
"""

import struct

CASE = {
    'name': 'CGameAnimationType::GetCastFrame',
    'short': 'CGameAnimationType::GetCastFrame',
    'exe': 0x55d0a0,
    'ours': ('map', '?GetCastFrame@CGameAnimationType@@UAEGXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationType',
    'this_size': 0x400,
    'members': ('m_castFrame',),
    'field_mapped': True,
    'extra': {},
    'returns': 'u16',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    off = ctx['off'][side]
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    m.set_this(off['m_castFrame'], struct.pack('<H', inp['v']))
    return m


SETS = {
    'zero': dict(v=0),
    'val-4': dict(v=4),
    'val-1234': dict(v=4660),
    'max-ffff': dict(v=65535),
}
