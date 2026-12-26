"""0x55D0F0 CGameAnimationType::ResetMoveScale(this).

Evidence docs/evidence/55D0F0.md: exe `movb 0x6(%ecx),%al; movb %al,0x7(%ecx);
ret` (7 B) -- copies m_moveScale (+6) into m_moveScaleCurrent (+7) and
returns void.  Ours (src/CGameAnimationType.cpp, `// 0x55D0F0`) is
`m_moveScaleCurrent = m_moveScale;`.  Both members are planted at each side's
LIVE offsets (ctx['off']: exe header comments vs build PDB -- nothing pinned);
the only compared effect is the recorded store into m_moveScaleCurrent, its
value pinned to the planted m_moveScale (distinct from the planted current).
No calls; returns 'void'.
"""

import struct

CASE = {
    'name': 'CGameAnimationType::ResetMoveScale',
    'short': 'CGameAnimationType::ResetMoveScale',
    'exe': 0x55D0F0,
    'ours': ('map', '?ResetMoveScale@CGameAnimationType@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationType',
    'this_size': 0x400,
    'members': ('m_moveScale', 'm_moveScaleCurrent'),
    'field_mapped': True,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    off = ctx['off'][side]
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    m.set_this(off['m_moveScale'], struct.pack('<B', inp['src']))
    m.set_this(off['m_moveScaleCurrent'], struct.pack('<B', inp['dst']))
    return m


SETS = {
    'copy-7e': dict(src=0x7E, dst=0x11),
    'copy-zero': dict(src=0x00, dst=0xFF),
    'copy-ff': dict(src=0xFF, dst=0x00),
    'copy-same': dict(src=0x55, dst=0x55),
}
