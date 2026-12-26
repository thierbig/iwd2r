"""0x6C2BA0 CGameAnimationTypeMonsterAnkheg::GetMoveScale(this) -> BYTE

Exe 0x6C2BA0-0x6C2BB0: `mov eax,[ecx+0xe56]` (m_bAboveGround BOOL); if
nonzero -> AL = 0; else `mov al,[ecx+7]` (m_moveScaleCurrent).  Ours
(src/CGameAnimationTypeMonsterAnkheg.cpp:99) is the same `if
(m_bAboveGround) return 0; else return m_moveScaleCurrent;`.  Fields are
planted at each side's live offsets (ctx['off']; exe +0xe56/+7, ours
+0xe58/+7 after the +2 derived-class drift); poison values prove both
arms.  Returns 'u8' (AL; upper EAX residue is dead).
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterAnkheg::GetMoveScale',
    'short': 'Ankheg::GetMoveScale',
    'exe': 0x6C2BA0,
    'ours': 'CGameAnimationTypeMonsterAnkheg::GetMoveScale',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterAnkheg',
    'this_size': 0xE60,
    'members': ('m_bAboveGround', 'm_moveScaleCurrent'),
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
    m.set_this(off['m_moveScaleCurrent'],
               struct.pack('<B', inp['scale'] & 0xFF))
    return m


SETS = {
    'ground-0':      dict(above=0, scale=0),
    'ground-37':     dict(above=0, scale=0x37),
    'ground-ff':     dict(above=0, scale=0xFF),
    'above-1':       dict(above=1, scale=0x37),
    'above-100':     dict(above=0x100, scale=0xFE),
    'above-neg':     dict(above=-1, scale=0x80),
}
