"""0x6aaf90 CGameAnimationTypeMonster::CanLieDown(this) -- field getter.

Evidence docs/evidence/6AAF90.md: exe `movb 0x898(%ecx), %al; ret` (7 B).  The exe loads only the low BYTE of BOOL m_bCanLieDown at exe +0x898; our signature returns BOOLEAN (one byte) from the BOOL member.  The members are planted as full dwords, including non-zero upper bytes, to pin the low-byte truncation on both sides.
Ours (src/CGameAnimationType*.cpp, `// 0x6aaf90`) returns the same
member: DWORD m_bCanLieDown at the live per-side offset (ctx['off']: exe from
the header's /* XXXX */ comment, ours from the build PDB -- nothing
pinned).  The sets vary the member to pin the load and its exact value.
returns 'u8' masks the stale upper EAX bytes (the exe loads only AL); no writes and no calls.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonster::CanLieDown',
    'short': 'CGameAnimationTypeMonster::CanLieDown',
    'exe': 0x6aaf90,
    'ours': ('map', '?CanLieDown@CGameAnimationTypeMonster@@UAEEXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonster',
    'this_size': 0x8c0,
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
    m.set_this(off['m_bCanLieDown'], struct.pack('<I', inp['v']))
    return m


SETS = {
    'zero': dict(v=0),
    'one': dict(v=1),
    'low-ff': dict(v=511),
    'val-123400': dict(v=1192960),
}
