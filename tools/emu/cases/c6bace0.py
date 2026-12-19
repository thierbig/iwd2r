"""0x6bace0 CGameAnimationTypeMonsterQuadrant::IsFalseColor(this) -- field getter.

Evidence docs/evidence/6BACE0.md: exe `movl 0x44e(%ecx), %eax; ret` (7 B).  Loads BOOL m_falseColor at exe +0x44E.
Ours (src/CGameAnimationType*.cpp, `// 0x6bace0`) returns the same
member: DWORD m_falseColor at the live per-side offset (ctx['off']: exe from
the header's /* XXXX */ comment, ours from the build PDB -- nothing
pinned).  The sets vary the member to pin the load and its exact value.
returns 'u32' pins the full 32-bit EAX load; no writes and no calls.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterQuadrant::IsFalseColor',
    'short': 'CGameAnimationTypeMonsterQuadrant::IsFalseColor',
    'exe': 0x6bace0,
    'ours': ('map', '?IsFalseColor@CGameAnimationTypeMonsterQuadrant@@UAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterQuadrant',
    'this_size': 0x480,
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
    'val-10000': dict(v=65536),
}
