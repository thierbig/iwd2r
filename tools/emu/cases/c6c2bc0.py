"""0x6C2BC0 CGameAnimationTypeMonsterAnkheg::GetMoveScaleDefault(this) -> BYTE

Exe 0x6C2BC0-0x6C2BD0: same gate as GetMoveScale 0x6C2BA0 but the second
arm reads `mov al,[ecx+6]` (m_moveScale) instead of +7.  Ours
(src/CGameAnimationTypeMonsterAnkheg.cpp:109) returns 0 when m_bAboveGround
else m_moveScale.  Fields planted at each side's live ctx offsets.  Returns
'u8'.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterAnkheg::GetMoveScaleDefault',
    'short': 'Ankheg::GetMoveScaleDefault',
    'exe': 0x6C2BC0,
    'ours': 'CGameAnimationTypeMonsterAnkheg::GetMoveScaleDefault',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterAnkheg',
    'this_size': 0xE60,
    'members': ('m_bAboveGround', 'm_moveScale'),
    'field_mapped': True,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    off = ctx['off'][side]
    m.set_this(off['m_bAboveGround'],
               struct.pack('<I', inp['above'] & 0xFFFFFFFF))
    m.set_this(off['m_moveScale'], struct.pack('<B', inp['scale'] & 0xFF))
    return m


SETS = {
    'ground-0':      dict(above=0, scale=0),
    'ground-37':     dict(above=0, scale=0x37),
    'ground-ff':     dict(above=0, scale=0xFF),
    'above-1':       dict(above=1, scale=0x37),
    'above-100':     dict(above=0x100, scale=0xFE),
    'above-neg':     dict(above=-1, scale=0x80),
}
