"""0x6a7760 CGameAnimationTypeAmbient::IsInvulnerable(this) -- field getter.

Evidence docs/evidence/6A7760.md: exe `movl 0x5ee(%ecx), %eax; ret` (7 B).  Loads BOOL m_bInvulnerable at exe +0x5EE.
Ours (src/CGameAnimationType*.cpp, `// 0x6a7760`) returns the same
member: DWORD m_bInvulnerable at the live per-side offset (ctx['off']: exe from
the header's /* XXXX */ comment, ours from the build PDB -- nothing
pinned).  The sets vary the member to pin the load and its exact value.
returns 'u32' pins the full 32-bit EAX load; no writes and no calls.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeAmbient::IsInvulnerable',
    'short': 'CGameAnimationTypeAmbient::IsInvulnerable',
    'exe': 0x6a7760,
    'ours': ('map', '?IsInvulnerable@CGameAnimationTypeAmbient@@UAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeAmbient',
    'this_size': 0x620,
    'members': ('m_bInvulnerable',),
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
    m.set_this(off['m_bInvulnerable'], struct.pack('<I', inp['v']))
    return m


SETS = {
    'zero': dict(v=0),
    'one': dict(v=1),
    'val-10000': dict(v=65536),
}
