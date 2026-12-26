"""0x6E4F90 CGameAnimationTypeMonsterIcewind::DecrementFrame().

Survey-337 batch 7 row.  Body (exe 0x6E4F90): UTIL_ASSERT(m_currentVidCell
!= NULL) then m_currentVidCell->m_nCurrentFrame-- (decw [cell+0xC4])..  Ours (src/CGameAnimationTypeMonsterIcewind.cpp) is the same one-entry assert gate + word decrement.  The cell
pointer is planted at each side's LIVE offset (ctx['off']: exe from the src
headers, ours from the build PDB); a planted fake CVidCell carries a fake
vtable whose slot 0 is the CVidCell::FrameAdvance stub (exe 0x7ADFE0, ours
from the map), so the virtual dispatch receiver and call count compare
directly.  Decrement writes the frame word at CVidCell+0xC4 (both sides
packed CVidCell, c6c6320 precedent); the cell block address is identical
on both sides, so the write-seq compares its poisoned frame update.  The
NULL-cell set drives the entry UtilAssert (stubbed noreturn on both sides,
all args masked, c6eda20 precedent).
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterIcewind::DecrementFrame',
    'short': 'AnimTypeMonsterIcewind::DecrementFrame',
    'exe': 0x6e4f90,
    'ours': ('map', '?DecrementFrame@CGameAnimationTypeMonsterIcewind@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterIcewind',
    'this_size': 0x1c30,
    'members': ('m_currentVidCell',),
    'field_mapped': True,
    'extra': {
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'fa_orig': 0x7ADFE0,
        'fa_ours': ('map', '?FrameAdvance@CVidCell@@UAEHXZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    cell = blk_alloc(0x100)
    vt = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.uc.mem_write(cell + 0xC4, struct.pack('<H', inp['frame'] & 0xFFFF))
    m.uc.mem_write(vt, struct.pack('<I', addrs['fa_' + side]))
    m.uc.mem_write(cell, struct.pack('<I', vt))
    m.set_this(off['m_currentVidCell'],
               struct.pack('<I', 0 if inp['null'] else cell))
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::FrameAdvance', 'kind': 'code',
                'addr': addrs['fa_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 1}})
    return m


SETS = {
    'frame-zero': dict(null=0, frame=0),
    'frame-one': dict(null=0, frame=1),
    'frame-mid': dict(null=0, frame=0x1234),
    'frame-smin': dict(null=0, frame=0x8000),
    'frame-neg1': dict(null=0, frame=0xFFFF),
    # UTIL_ASSERT(m_currentVidCell != NULL) -> both sides stop.
    'gate-null': dict(null=1, frame=5),
}
