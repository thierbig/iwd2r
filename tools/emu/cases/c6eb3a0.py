"""0x6EB3A0 CGameAnimationTypeMonsterIcewindNew::GetCurrentFrame(this)

docs/evidence/6EB3A0.md: UTIL_ASSERT(m_currentVidCell != NULL) (Include\\ObjAnimation.h
line 2354), then `mov ax,[cell+0xC4]` -- the 16-bit m_nCurrentFrame of
the current vidcell; the upper EAX bits are dead pointer residue from the
cell load, so the case compares 'u16'.  The cell pointer is planted at
each side's LIVE offset (ctx['off']: exe from the src headers, ours from
the build PDB -- field_mapped normalizes the plant); the frame word is
varied across zero, positive, negative and SHORT edges.  The NULL-cell
assert arm is not driven: both sides plant a cell.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterIcewindNew::GetCurrentFrame',
    'short': 'MonsterIcewindNew::GetCurrentFrame',
    'exe': 0x6eb3a0,
    'ours': 'CGameAnimationTypeMonsterIcewindNew::GetCurrentFrame',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterIcewindNew',
    'this_size': 0x3500,
    'members': ('m_currentVidCell',),
    'field_mapped': True,
    'extra': {},
    'returns': 'u16',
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
