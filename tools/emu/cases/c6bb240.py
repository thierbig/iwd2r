"""0x6BB240 CGameAnimationTypeMonsterQuadrant::ChangeDirection(this, SHORT nDirection)

Exe 0x6BB240-0x6BB421 (482 B), ours src/CGameAnimationTypeMonsterQuadrant.cpp:339
identical shape.  Entry UTIL_ASSERT(m_currentVidCell != NULL) (UtilAssert
0x780C00, line 0x2E53) noreturn both sides.  Stores m_currentBamDirection,
then:
  current = extend if m_bExtendDir && !MIRROR_BAM && dir > test else base
  sequence:
    if (!m_bExtendDir || MIRROR_BAM) && dir > test:
      if m_currentVidCellBase != m_g1VidCellBase || seq != 0
          -> 16*seq + (17 - dir) % 16
      else -> 16*seq + (16 - dir) % 16
    else -> 16*seq + dir
and calls CVidCell::SequenceSet over m_nQuadrants cells starting at the
chosen m_currentVidCell (stride 0xDA, CVidCell pack(2) on both sides).
MIRROR_BAM planted exe 0x8F8E14 / ours map static.  m_g1VidCellBase is a
pointer member here (exe 0x40A / ours 0x40C): equality is driven by planting
it equal to the base array pointer.  Receiver tokens are base_arr/ext_arr +
quad*0xDA (same absolute arrays on both sides); SequenceSet stubbed exe
0x7AE290 / ours ?SequenceSet@CVidCell@@QAEHF@Z.  Sets sweep m_bExtendDir
0/1, MIRROR_BAM 0/1, dir vs test, special base with seq 0/nonzero,
m_nQuadrants 0/1/3, negative dir, zero and large seq.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterQuadrant::ChangeDirection',
    'short': 'MonsterQuadrant::ChangeDirection',
    'exe': 0x6BB240,
    'ours': ('map', '?ChangeDirection@CGameAnimationTypeMonsterQuadrant@@UAEXF@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterQuadrant',
    'this_size': 0x480,
    'members': ('m_currentVidCell', 'm_currentVidCellBase',
                'm_currentVidCellExtend', 'm_g1VidCellBase',
                'm_currentBamSequence', 'm_currentBamDirection',
                'm_extendDirectionTest', 'm_nQuadrants', 'm_bExtendDir'),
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

STRIDE = 0xDA


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    base_arr = blk_alloc(0x400)
    ext_arr = blk_alloc(0x400)
    dummy = blk_alloc(8)
    cur0 = blk_alloc(8)
    arg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nDirection', arg, 4, 'val')])
    m.set_arg('nDirection', 0, pack('<i', inp['dir']))

    m.set_this(off['m_currentVidCell'],
               pack('<I', 0 if inp['gate_null'] else cur0))
    m.set_this(off['m_currentVidCellBase'], pack('<I', base_arr))
    m.set_this(off['m_currentVidCellExtend'], pack('<I', ext_arr))
    m.set_this(off['m_g1VidCellBase'],
               pack('<I', base_arr if inp['special'] else dummy))
    m.set_this(off['m_currentBamSequence'], pack('<H', inp['seq'] & 0xFFFF))
    m.set_this(off['m_currentBamDirection'], pack('<H', inp['dir'] & 0xFFFF))
    m.set_this(off['m_extendDirectionTest'], pack('<B', inp['test'] & 0xFF))
    m.set_this(off['m_nQuadrants'], pack('<B', inp['nquad'] & 0xFF))
    m.set_this(off['m_bExtendDir'], pack('<I', inp['extdir']))
    m.uc.mem_write(addrs['mirror_' + side], pack('<I', inp['mirror']))

    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['seqset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 1}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0], 'default': {'ret': 0}})
    return m


_W = dict(seq=3, dir=16, test=15, mirror=0, extdir=0, special=False,
          nquad=1, gate_null=0)
SETS = {
    'extdir1-mirror0-extend-elsebranch': dict(_W, extdir=1),
    'extdir0-mirror0-extend': dict(_W),
    'extdir0-mirror0-noextend': dict(_W, dir=2),
    'extdir0-mirror0-dir-eq-test': dict(_W, dir=15, test=15),
    'extdir0-mirror0-special-seq0': dict(_W, seq=0, special=True),
    'extdir0-mirror0-special-seq3': dict(_W, seq=3, special=True),
    'extdir0-mirror0-dir17-nonspecial': dict(_W, seq=2, dir=17),
    'extdir0-mirror1-extend-nonspecial': dict(_W, mirror=1),
    'extdir0-mirror1-extend-special-seq0': dict(_W, mirror=1, seq=0, special=True),
    'extdir1-mirror1-extend': dict(_W, extdir=1, mirror=1),
    'nquad0': dict(_W, nquad=0, dir=2),
    'nquad3': dict(_W, nquad=3, dir=2),
    'nquad3-special-extend': dict(_W, nquad=3, special=True),
    'neg-dir': dict(_W, dir=-1, test=15),
    'zero': dict(_W, seq=0, dir=0, test=0),
    'large-seq': dict(_W, seq=3600),
    'gate-null': dict(_W, gate_null=1),
}
