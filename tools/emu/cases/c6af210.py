"""0x6af210 CGameAnimationTypeMonsterOld::DetectedByInfravision(this) -- field getter.

Evidence docs/evidence/6AF210.md: exe `movb 0x864(%ecx), %al; ret` (7 B).  BOOLEAN m_bDetectedByInfravision at exe +0x864.
Ours (src/CGameAnimationType*.cpp, `// 0x6af210`) returns the same
member: BYTE m_bDetectedByInfravision at the live per-side offset (ctx['off']: exe from
the header's /* XXXX */ comment, ours from the build PDB -- nothing
pinned).  The sets vary the member to pin the load and its exact value.
returns 'u8' masks the stale upper EAX bytes (the exe loads only AL); no writes and no calls.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterOld::DetectedByInfravision',
    'short': 'CGameAnimationTypeMonsterOld::DetectedByInfravision',
    'exe': 0x6af210,
    'ours': ('map', '?DetectedByInfravision@CGameAnimationTypeMonsterOld@@UAEEXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterOld',
    'this_size': 0x880,
    'members': ('m_bDetectedByInfravision',),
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
    m.set_this(off['m_bDetectedByInfravision'], struct.pack('<B', inp['v']))
    return m


SETS = {
    'zero': dict(v=0),
    'one': dict(v=1),
    'val-5a': dict(v=90),
    'max-ff': dict(v=255),
}
