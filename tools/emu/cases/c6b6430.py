"""0x6B6430 CGameAnimationTypeMonsterMulti::GetCastingOffset(this, CPoint& ptOffset)

Exe 0x6B6430-0x6B658D (ret 4): reads SHORT m_currentBamDirection (+0x444)
and BYTE m_extendDirectionTest (+0x7f4).  If direction > test (signed
16-bit compare), nDirection = 16 - direction for the table lookup.  Switch
m_animationID & 0xF00:
  * 0x000 / 0x100 -> no write;
  * 0x200 -> & 0xF 0..8 -> switch nDirection 0..8 writes DWORD pairs into
    ptOffset.x/.y (table 12,163; -96,151; -180,115; -225,59; -233,0;
    -212,-58; -159,-101; -93,-128; -13,-144), else UtilAssert 0x29f3;
    nibble > 8 -> UtilAssert 0x29f8; other group -> UtilAssert 0x29fd.
  * ALWAYS at the tail (0x6B6574): if m_currentBamDirection > test again,
    NEGATES the DWORD at ptOffset.x (`mov (%esi),%eax; neg %eax; mov`).
Ours (src/CGameAnimationTypeMonsterMulti.cpp:559) has the first flip and
the same table/stores but NO tail x negation: this case measures that
divergence (the port fix follows in src).  The ptOffset block is prefilled
0xCC202020 so the two DWORD writes and the unwritten-arm negate of the
poison are visible in the final arg state.  UtilAssert is noreturn on both
sides with all args masked (assert arms stop at the same callee).
Returns 'void'.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterMulti::GetCastingOffset',
    'short': 'Multi::GetCastingOffset',
    'exe': 0x6B6430,
    'ours': 'CGameAnimationTypeMonsterMulti::GetCastingOffset',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterMulti',
    'this_size': 0x820,
    'members': ('m_animationID', 'm_currentBamDirection',
                'm_extendDirectionTest'),
    'field_mapped': True,
    'extra': {
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
    'returns': 'void',
}

POISON = 0xCC202020


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    pt = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('ptOffset', pt, 8, 'ref')])
    off = ctx['off'][side]
    m.set_this(off['m_animationID'], struct.pack('<H', inp['id'] & 0xFFFF))
    m.set_this(off['m_currentBamDirection'],
               struct.pack('<H', inp['dir'] & 0xFFFF))
    m.set_this(off['m_extendDirectionTest'],
               struct.pack('<B', inp['test'] & 0xFF))
    m.set_arg('ptOffset', 0, struct.pack('<II', POISON, POISON))
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0], 'default': {'ret': 0}})
    return m


SETS = {
    # group 0x000 / 0x100: no table write, tail negate only on dir > test
    'g000-d0':          dict(id=0x0000, dir=0, test=15),
    'g000-d9-neg-poison': dict(id=0x0000, dir=9, test=0),
    'g000-d16-neg-poison': dict(id=0x0000, dir=16, test=0),
    'g100-d3':          dict(id=0x0100, dir=3, test=15),
    'g100-d10-neg-poison': dict(id=0x0100, dir=10, test=2),
    # group 0x200 nibble 0..8: full table, unmirrored (test 15 >= dir)
    **{f'g200-n0-d{d}': dict(id=0x0200, dir=d, test=15)
       for d in range(9)},
    # group 0x200 nibble 1/8: mirrored (dir > test) -> 16-dir lookup + negate x
    'g200-n1-d9':       dict(id=0x0201, dir=9, test=0),
    'g200-n1-d10':      dict(id=0x0201, dir=10, test=0),
    'g200-n1-d12':      dict(id=0x0201, dir=12, test=3),
    'g200-n1-d16':      dict(id=0x0201, dir=16, test=0),
    'g200-n8-d16':      dict(id=0x0208, dir=16, test=0),
    # assert arms (noreturn stops both sides at UtilAssert)
    'g200-n0-d9-test15-assert': dict(id=0x0200, dir=9, test=15),
    'g200-n0-negdir-assert':    dict(id=0x0200, dir=-1, test=15),
    'g200-n9-assert':           dict(id=0x0209, dir=0, test=15),
    'g200-n15-assert':          dict(id=0x020F, dir=0, test=15),
    'g300-assert':              dict(id=0x0300, dir=0, test=15),
    'gb00-assert':              dict(id=0x0B00, dir=0, test=15),
}
