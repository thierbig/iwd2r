"""0x6BAD90 CGameAnimationTypeMonsterQuadrant::DecrementFrame().

Survey-337 batch 7 row.  Body (exe 0x6BAD90): UTIL_ASSERT(m_currentVidCell
!= NULL); for (BYTE quad = 0; quad < m_nQuadrants; quad++) m_currentVidCell[quad].m_nCurrentFrame--.
Ours (src/CGameAnimationTypeMonsterQuadrant.cpp) matches.  m_currentVidCell is the base of an array
of CVidCell (stride 0xDA on both sides, exe disasm lea *27*4*2); the
fixture plants m_nQuadrants cells in one identical block, each with a
fake vtable slot 0 -> CVidCell::FrameAdvance stub (increment) and a
poisoned frame word at +0xC4 (decrement).  The loop bound 0 pins the
zero-quadrant case; gate-null drives the entry UTIL_ASSERT (noreturn
stub both sides, masked args).
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterQuadrant::DecrementFrame',
    'short': 'AnimTypeMonsterQuadrant::DecrementFrame',
    'exe': 0x6bad90,
    'ours': ('map', '?DecrementFrame@CGameAnimationTypeMonsterQuadrant@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterQuadrant',
    'this_size': 0x470,
    'members': ('m_currentVidCell', 'm_nQuadrants'),
    'field_mapped': True,
    'extra': {
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'fa_orig': 0x7ADFE0,
        'fa_ours': ('map', '?FrameAdvance@CVidCell@@UAEHXZ'),
    },
    'returns': 'void',
}

STRIDE = 0xDA


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    n = inp['n']
    cells = blk_alloc(max(1, n) * STRIDE + 0x10)
    vt = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.uc.mem_write(vt, struct.pack('<I', addrs['fa_' + side]))
    for i in range(n):
        cell = cells + i * STRIDE
        m.uc.mem_write(cell, struct.pack('<I', vt))
        m.uc.mem_write(cell + 0xC4,
                       struct.pack('<H', inp['frames'][i] & 0xFFFF))
    m.set_this(off['m_currentVidCell'],
               struct.pack('<I', 0 if inp['null'] else cells))
    m.set_this(off['m_nQuadrants'], struct.pack('<B', n & 0xFF))
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::FrameAdvance', 'kind': 'code',
                'addr': addrs['fa_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 1}})
    return m


SETS = {
    'zero-quads': dict(null=0, n=0, frames=()),
    'one-quad': dict(null=0, n=1, frames=(5,)),
    'two-quads': dict(null=0, n=2, frames=(0, 1)),
    'four-quads': dict(null=0, n=4, frames=(0, 1, 0x8000, 0xFFFF)),
    'five-quads': dict(null=0, n=5, frames=(0x1234, 0, 1, 0xFFFE, 0x7FFF)),
    'gate-null': dict(null=1, n=3, frames=(1, 2, 3)),
}
