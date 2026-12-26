"""0x6b5880 CGameAnimationTypeMonsterMulti::IsMirroring(this) -- ungated direction compare.

Evidence docs/evidence/6B5880.md: exe `movzbw 0x7f4(%ecx),%ax; xor edx,edx; cmpw %ax,0x444(%ecx); setg %dl; mov %edx,%eax; ret` (23 B).  
It is the 23-byte shape with no MIRROR_BAM gate: `movzx ax, BYTE
[ecx+ext]; xor edx,edx; cmp ax,WORD [ecx+dir]; setg dl; mov eax,edx`.
Ours (src, `// 0x6b5880`) is `return m_currentBamDirection >
m_extendDirectionTest;` (the other 23-byte T1/T2 classes; the 35-byte
classes carry the MIRROR_BAM gate).  Planted at each side's LIVE offsets
(ctx['off']: exe header comments vs build PDB -- nothing pinned).  Sets
cover gt / lt / eq / negative direction / extend 0xFF compared as a
zero-extended byte.  returns 'u32' pins setg's 0/1; no writes, no calls.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterMulti::IsMirroring',
    'short': 'CGameAnimationTypeMonsterMulti::IsMirroring',
    'exe': 0x6b5880,
    'ours': ('map', '?IsMirroring@CGameAnimationTypeMonsterMulti@@UAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterMulti',
    'this_size': 0x820,
    'members': ('m_currentBamDirection', 'm_extendDirectionTest'),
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
    m.set_this(off['m_currentBamDirection'], struct.pack('<h', inp['dir']))
    m.set_this(off['m_extendDirectionTest'], struct.pack('<B', inp['ext']))
    return m


SETS = {
    'gt': dict(dir=5, ext=1),
    'lt': dict(dir=1, ext=5),
    'eq': dict(dir=2, ext=2),
    'neg': dict(dir=-2, ext=0),
    'ext-ff-gt': dict(dir=300, ext=255),
    'ext-ff-lt': dict(dir=200, ext=255),
}
