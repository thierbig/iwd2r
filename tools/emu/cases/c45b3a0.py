"""0x45b3a0 CGameAnimationType::GetMoveScaleDefault(this) -- field getter.

Evidence docs/evidence/45B3A0.md: exe `movb 0x6(%ecx), %al; ret` (4 B).  Ghidra names the folded body CAIObjectType::GetRace (`mov al,[ecx+6]`, same byte shape: CAIObjectType.m_race and CGameAnimationType.m_moveScale both sit at +6); the row is CGameAnimationType::GetMoveScaleDefault.
Ours (src/CGameAnimationType*.cpp, `// 0x45b3a0`) returns the same
member: BYTE m_moveScale at the live per-side offset (ctx['off']: exe from
the header's /* XXXX */ comment, ours from the build PDB -- nothing
pinned).  The sets vary the member to pin the load and its exact value.
returns 'u8' masks the stale upper EAX bytes (the exe loads only AL); no writes and no calls.
"""

import struct

CASE = {
    'name': 'CGameAnimationType::GetMoveScaleDefault',
    'short': 'CGameAnimationType::GetMoveScaleDefault',
    'exe': 0x45b3a0,
    'ours': ('map', '?GetMoveScaleDefault@CGameAnimationType@@UAEEXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationType',
    'this_size': 0x400,
    'members': ('m_moveScale',),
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
    m.set_this(off['m_moveScale'], struct.pack('<B', inp['v']))
    return m


SETS = {
    'zero': dict(v=0),
    'val-37': dict(v=55),
    'max-ff': dict(v=255),
}
