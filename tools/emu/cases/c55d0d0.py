"""0x55d0d0 CGameAnimationType::GetMoveScale(this) -- field getter.

Evidence docs/evidence/55D0D0.md: exe `movb 0x7(%ecx), %al; ret` (4 B).  Loads BYTE m_moveScaleCurrent at exe +0x7 (the field SetMoveScale/ResetMoveScale write; the default m_moveScale sits at +6).
Ours (src/CGameAnimationType*.cpp, `// 0x55d0d0`) returns the same
member: BYTE m_moveScaleCurrent at the live per-side offset (ctx['off']: exe from
the header's /* XXXX */ comment, ours from the build PDB -- nothing
pinned).  The sets vary the member to pin the load and its exact value.
returns 'u8' masks the stale upper EAX bytes (the exe loads only AL); no writes and no calls.
"""

import struct

CASE = {
    'name': 'CGameAnimationType::GetMoveScale',
    'short': 'CGameAnimationType::GetMoveScale',
    'exe': 0x55d0d0,
    'ours': ('map', '?GetMoveScale@CGameAnimationType@@UAEEXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationType',
    'this_size': 0x400,
    'members': ('m_moveScaleCurrent',),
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
    m.set_this(off['m_moveScaleCurrent'], struct.pack('<B', inp['v']))
    return m


SETS = {
    'zero': dict(v=0),
    'val-7e': dict(v=126),
    'max-ff': dict(v=255),
}
