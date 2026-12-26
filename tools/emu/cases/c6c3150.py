"""0x6C3150 CGameAnimationTypeMonsterAnkheg::ChangeDirection(this, SHORT nDirection)

Exe 0x6C3150-0x6C3285 (310 B), ours src/CGameAnimationTypeMonsterAnkheg.cpp:256
identical shape.  Entry UTIL_ASSERT(m_currentVidCell != NULL &&
m_currentVidCellHole != NULL) (UtilAssert 0x780C00, line 0x3D1A, noreturn
both sides).  Stores m_currentBamDirection, then chooses the body pair
(base/extend) and the hole pair (holeBase/holeExtend) with
!MIRROR_BAM && dir > m_extendDirectionTest -> extend else base.  Body and
hole SequenceSet arguments are the same:
  MIRROR_BAM && dir > test -> 8*seq + ((17 - dir) % 16) / 2
  otherwise               -> 8*seq + dir / 2
MIRROR_BAM planted exe 0x8F8E14 / ours map static.  SequenceSet stubbed
exe 0x7AE290 / ours ?SequenceSet@CVidCell@@QAEHF@Z; the ordered body+hole
receiver tokens and args compare, plus the two current pointer stores.
Sets cover MIRROR_BAM 0/1, dir below/equal/above test, negative dir, zero
and large seq, plus the null-cell entry assert.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterAnkheg::ChangeDirection',
    'short': 'MonsterAnkheg::ChangeDirection',
    'exe': 0x6C3150,
    'ours': ('map', '?ChangeDirection@CGameAnimationTypeMonsterAnkheg@@UAEXF@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterAnkheg',
    'this_size': 0xE60,
    'members': ('m_currentVidCell', 'm_currentVidCellBase',
                'm_currentVidCellExtend', 'm_currentVidCellHole',
                'm_currentVidCellHoleBase', 'm_currentVidCellHoleExtend',
                'm_currentBamSequence', 'm_currentBamDirection',
                'm_extendDirectionTest'),
    'field_mapped': True,
    'extra': {
        'seqset_orig': 0x7AE290,
        'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'mirror_orig': 0x8F8E14,
        'mirror_ours': ('map', '?MIRROR_BAM@CGameAnimationType@@2HA'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    base = blk_alloc(8)
    ext = blk_alloc(8)
    hbase = blk_alloc(8)
    hext = blk_alloc(8)
    cur0 = blk_alloc(8)
    hcur0 = blk_alloc(8)
    arg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nDirection', arg, 4, 'val')])
    m.set_arg('nDirection', 0, pack('<i', inp['dir']))

    m.set_this(off['m_currentVidCell'],
               pack('<I', 0 if inp['gate_null'] else cur0))
    m.set_this(off['m_currentVidCellBase'], pack('<I', base))
    m.set_this(off['m_currentVidCellExtend'], pack('<I', ext))
    m.set_this(off['m_currentVidCellHole'],
               pack('<I', 0 if inp['hgate_null'] else hcur0))
    m.set_this(off['m_currentVidCellHoleBase'], pack('<I', hbase))
    m.set_this(off['m_currentVidCellHoleExtend'], pack('<I', hext))
    m.set_this(off['m_currentBamSequence'], pack('<H', inp['seq'] & 0xFFFF))
    m.set_this(off['m_currentBamDirection'], pack('<H', inp['dir'] & 0xFFFF))
    m.set_this(off['m_extendDirectionTest'], pack('<B', inp['test'] & 0xFF))
    m.uc.mem_write(addrs['mirror_' + side], pack('<I', inp['mirror']))

    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['seqset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 1}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0], 'default': {'ret': 0}})
    return m


_W = dict(seq=3, dir=2, test=15, mirror=0, gate_null=0, hgate_null=0)
SETS = {
    'mirror0-noextend': dict(_W),
    'mirror0-extend': dict(_W, dir=16),
    'mirror0-dir-eq-test': dict(_W, dir=15, test=15),
    'mirror1-noextend': dict(_W, mirror=1),
    'mirror1-extend': dict(_W, mirror=1, dir=16),
    'mirror1-extend-dir14': dict(_W, mirror=1, seq=5, dir=14, test=10),
    'mirror0-extend-dir14': dict(_W, seq=5, dir=14, test=10),
    'mirror1-neg-dir': dict(_W, mirror=1, seq=3, dir=-1),
    'zero': dict(_W, seq=0, dir=0, test=0),
    'large-seq': dict(_W, seq=3600, dir=16),
    'gate-null': dict(_W, gate_null=1),
    'hole-gate-null': dict(_W, hgate_null=1),
}
