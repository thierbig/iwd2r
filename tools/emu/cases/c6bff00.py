"""0x6BFF00 CGameAnimationTypeMonsterLayeredSpell::IsBeginningOfSequence(this)

docs/evidence/6BFF00.md: UTIL_ASSERT(m_currentVidCell != NULL) (Include\\ObjAnimation.h
line 1548), then reads the 16-bit m_nCurrentFrame at +0xC4 of the
current vidcell and returns m_nCurrentFrame == 0 as a BOOLEAN (the exe
builds a full clean EAX 0/1).  The cell pointer is planted at each side's
LIVE offset (ctx['off']: exe from the src headers, ours from the build
PDB -- field_mapped normalizes the plant); the frame word is varied across
zero, non-zero, negative and SHORT edges.  The NULL-cell assert arm is
not driven: both sides plant a cell, same choice as c6c6320.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterLayeredSpell::IsBeginningOfSequence',
    'short': 'MonsterLayeredSpell::IsBeginningOfSequence',
    'exe': 0x6bff00,
    'ours': 'CGameAnimationTypeMonsterLayeredSpell::IsBeginningOfSequence',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterLayeredSpell',
    'this_size': 0xB60,
    'members': ('m_currentVidCell',),
    'field_mapped': True,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    cell_off = ctx['off'][side]['m_currentVidCell']
    BLK_PTR[0] = BLK_LO
    cell = blk_alloc(0x100)
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.uc.mem_write(this + cell_off, struct.pack('<I', cell))
    m.uc.mem_write(cell + 0xC4, struct.pack('<h', inp['frame']))
    return m


SETS = {
    'zero':    dict(frame=0),
    'one':     dict(frame=1),
    'neg-one': dict(frame=-1),
    'max':     dict(frame=0x7FFF),
    'min':     dict(frame=-0x8000),
}
