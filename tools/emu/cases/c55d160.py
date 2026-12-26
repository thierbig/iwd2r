"""0x55d160 CGameAnimationType::GetSndWalkFreq(this) -- field getter.

Evidence docs/evidence/55D160.md: exe `movl 0x1a(%ecx), %eax; ret` (4 B).  Loads DWORD m_nSndFreq at exe +0x1A (constructor default -1); sets cover zero, all-ones and a full 32-bit pattern so the dword load width is pinned.
Ours (src/CGameAnimationType*.cpp, `// 0x55d160`) returns the same
member: DWORD m_nSndFreq at the live per-side offset (ctx['off']: exe from
the header's /* XXXX */ comment, ours from the build PDB -- nothing
pinned).  The sets vary the member to pin the load and its exact value.
returns 'u32' pins the full 32-bit EAX load; no writes and no calls.
"""

import struct

CASE = {
    'name': 'CGameAnimationType::GetSndWalkFreq',
    'short': 'CGameAnimationType::GetSndWalkFreq',
    'exe': 0x55d160,
    'ours': ('map', '?GetSndWalkFreq@CGameAnimationType@@UAEIXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationType',
    'this_size': 0x400,
    'members': ('m_nSndFreq',),
    'field_mapped': True,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    off = ctx['off'][side]
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    m.set_this(off['m_nSndFreq'], struct.pack('<I', inp['v']))
    return m


SETS = {
    'zero': dict(v=0),
    'neg-one': dict(v=0xFFFFFFFF),
    'val-12345678': dict(v=0x12345678),
}
