"""0x6d3cc0 CGameAnimationTypeCharacterOld::CanLieDown(this) -- field getter.

Evidence docs/evidence/6D3CC0.md: exe `movb 0x34b4(%ecx), %al; ret` (7 B).  BOOLEAN m_bCanLieDown at exe +0x34B4.
Ours (src/CGameAnimationType*.cpp, `// 0x6d3cc0`) returns the same
member: BYTE m_bCanLieDown at the live per-side offset (ctx['off']: exe from
the header's /* XXXX */ comment, ours from the build PDB -- nothing
pinned).  The sets vary the member to pin the load and its exact value.
returns 'u8' masks the stale upper EAX bytes (the exe loads only AL); no writes and no calls.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeCharacterOld::CanLieDown',
    'short': 'CGameAnimationTypeCharacterOld::CanLieDown',
    'exe': 0x6d3cc0,
    'ours': ('map', '?CanLieDown@CGameAnimationTypeCharacterOld@@UAEEXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeCharacterOld',
    'this_size': 0x3600,
    'members': ('m_bCanLieDown',),
    'field_mapped': True,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    off = ctx['off'][side]
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    m.set_this(off['m_bCanLieDown'], struct.pack('<B', inp['v']))
    return m


SETS = {
    'zero': dict(v=0),
    'one': dict(v=1),
    'val-5a': dict(v=90),
    'max-ff': dict(v=255),
}
