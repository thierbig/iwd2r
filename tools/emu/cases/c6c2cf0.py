"""0x6C2CF0 CGameAnimationTypeMonsterAnkheg::DecrementFrame().

Survey-337 batch 7 row.  Body (exe 0x6C2CF0): UTIL_ASSERT(m_currentVidCell
!= NULL); m_currentVidCell->m_nCurrentFrame--; UTIL_ASSERT(m_currentVidCellHole != NULL); m_currentVidCellHole->m_nCurrentFrame--.
Ours (src/CGameAnimationTypeMonsterAnkheg.cpp) matches.  The two assert gates are both driven:
gate-null stops at the first UtilAssert, hole-null performs the body
cell update and stops at the second (noreturn stub on both sides,
masked args).  Cells are identical fake CVidCell blocks with fake
vtable slot 0 -> FrameAdvance (exe 0x7ADFE0 / ours map) and poisoned
+0xC4 frames.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterAnkheg::DecrementFrame',
    'short': 'AnimTypeMonsterAnkheg::DecrementFrame',
    'exe': 0x6c2cf0,
    'ours': ('map', '?DecrementFrame@CGameAnimationTypeMonsterAnkheg@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterAnkheg',
    'this_size': 0xe70,
    'members': ('m_currentVidCell', 'm_currentVidCellHole'),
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
    body = blk_alloc(0x100)
    hole = blk_alloc(0x100)
    vt = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.uc.mem_write(vt, struct.pack('<I', addrs['fa_' + side]))
    for blk, frm in ((body, inp['bframe']), (hole, inp['hframe'])):
        m.uc.mem_write(blk, struct.pack('<I', vt))
        m.uc.mem_write(blk + 0xC4, struct.pack('<H', frm & 0xFFFF))
    m.set_this(off['m_currentVidCell'],
               struct.pack('<I', 0 if inp['body_null'] else body))
    m.set_this(off['m_currentVidCellHole'],
               struct.pack('<I', 0 if inp['hole_null'] else hole))
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::FrameAdvance', 'kind': 'code',
                'addr': addrs['fa_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 1}})
    return m


SETS = {
    'both': dict(body_null=0, hole_null=0, bframe=5, hframe=7),
    'both-zero': dict(body_null=0, hole_null=0, bframe=0, hframe=0),
    'both-edges': dict(body_null=0, hole_null=0, bframe=0x8000,
                       hframe=0xFFFF),
    'body-null': dict(body_null=1, hole_null=0, bframe=5, hframe=7),
    'hole-null': dict(body_null=0, hole_null=1, bframe=5, hframe=7),
    'both-null': dict(body_null=1, hole_null=1, bframe=5, hframe=7),
}
