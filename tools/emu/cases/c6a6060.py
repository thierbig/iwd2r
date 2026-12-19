"""0x6a6060 CGameAnimationTypeAmbientStatic::IsFalseColor(this) -- field getter.

Evidence docs/evidence/6A6060.md: exe `movl 0x5e6(%ecx), %eax; ret` (7 B).  Loads BOOL m_falseColor at exe +0x5E6; survey says "byte" but the exe loads the full 32-bit BOOL (member is BOOL 4 bytes), so the sets include 0x00010000 to pin the dword load.
Ours (src/CGameAnimationType*.cpp, `// 0x6a6060`) returns the same
member: DWORD m_falseColor at the live per-side offset (ctx['off']: exe from
the header's /* XXXX */ comment, ours from the build PDB -- nothing
pinned).  The sets vary the member to pin the load and its exact value.
returns 'u32' pins the full 32-bit EAX load; no writes and no calls.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeAmbientStatic::IsFalseColor',
    'short': 'CGameAnimationTypeAmbientStatic::IsFalseColor',
    'exe': 0x6a6060,
    'ours': ('map', '?IsFalseColor@CGameAnimationTypeAmbientStatic@@UAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeAmbientStatic',
    'this_size': 0x620,
    'members': ('m_falseColor',),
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
    m.set_this(off['m_falseColor'], struct.pack('<I', inp['v']))
    return m


SETS = {
    'zero': dict(v=0),
    'one': dict(v=1),
    'val-1234': dict(v=4660),
    'val-10000': dict(v=65536),
}
