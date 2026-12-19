"""0x55D130 CGameAnimationType::GetSndDeath(this) -> const char*.

Evidence docs/evidence/55D130.md: exe `movl 0x1e(%ecx), %eax; ret` (4 B) --
returns the member pointer m_pSndDeath at exe +0x1E.  Ours
(src/CGameAnimationType.cpp, `// 0x55D130`) is `return m_pSndDeath;`.  The
member is planted at each side's LIVE offset (ctx['off']: exe header comments
vs build PDB -- the base class is packed on both sides, static_asserted) with
either the same fixture-block pointer (a NUL-terminated "FAL_02B") or NULL;
returns 'ptr' compares through the runner's pointer normalization.  No writes,
no calls.
"""

import struct

CASE = {
    'name': 'CGameAnimationType::GetSndDeath',
    'short': 'CGameAnimationType::GetSndDeath',
    'exe': 0x55D130,
    'ours': ('map', '?GetSndDeath@CGameAnimationType@@UAEPBDXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationType',
    'this_size': 0x400,
    'members': ('m_pSndDeath',),
    'field_mapped': True,
    'extra': {},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    off = ctx['off'][side]
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    fixture = blk_alloc(16)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    m.uc.mem_write(fixture, b'FAL_02B\x00')
    m.set_this(off['m_pSndDeath'], struct.pack('<I', fixture if inp['fixture'] else 0))
    return m


SETS = {
    'fixture-ptr': dict(fixture=1),
    'null-ptr': dict(fixture=0),
}
