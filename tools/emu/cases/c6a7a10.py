"""0x6A7A10 CGameAnimationTypeAmbient::ChangeDirection(this, SHORT nDirection)

Exe 0x6A7A10-0x6A7AEA (219 B), ours src/CGameAnimationTypeAmbient.cpp:328
identical shape.  Entry UTIL_ASSERT(m_currentVidCell != NULL) is stubbed
noreturn on both sides (UtilAssert 0x780C00, line 0xD96); every normal set
plants a non-null cell.  Stores m_currentBamDirection, selects
m_currentVidCellExtend iff !MIRROR_BAM && dir > m_extendDirectionTest else
m_currentVidCellBase, and calls CVidCell::SequenceSet with
  MIRROR_BAM && dir > test -> 8*seq + ((17 - dir) % 16) / 2
  otherwise               -> 8*seq + dir / 2
MIRROR_BAM is the exe .data dword 0x8F8E14 / ours ?MIRROR_BAM@...@@2HA
resolved from the map and planted per side.  SequenceSet (exe 0x7AE290)
records receiver and 32-bit arg; the m_currentVidCell pointer store is part
of the state (field_mapped offsets from the header comments vs the build
PDB).  Sets sweep MIRROR_BAM 0/1, dir below/equal/above the byte test,
negative dir, zero and large seq.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeAmbient::ChangeDirection',
    'short': 'Ambient::ChangeDirection',
    'exe': 0x6A7A10,
    'ours': ('map', '?ChangeDirection@CGameAnimationTypeAmbient@@UAEXF@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeAmbient',
    'this_size': 0x600,
    'members': ('m_currentVidCell', 'm_currentVidCellBase',
                'm_currentVidCellExtend', 'm_currentBamSequence',
                'm_currentBamDirection', 'm_extendDirectionTest'),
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
    cur0 = blk_alloc(8)
    arg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nDirection', arg, 4, 'val')])
    m.set_arg('nDirection', 0, pack('<i', inp['dir']))

    m.set_this(off['m_currentVidCell'],
               pack('<I', 0 if inp['gate_null'] else cur0))
    m.set_this(off['m_currentVidCellBase'], pack('<I', base))
    m.set_this(off['m_currentVidCellExtend'], pack('<I', ext))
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


_W = dict(seq=3, dir=2, test=15, mirror=0, gate_null=0)
SETS = {
    'mirror0-noextend': dict(_W),
    'mirror0-extend': dict(_W, dir=16),
    'mirror0-dir-eq-test': dict(_W, dir=15, test=15),
    'mirror0-test0-dir1': dict(_W, dir=1, test=0),
    'mirror1-noextend': dict(_W, mirror=1),
    'mirror1-extend': dict(_W, mirror=1, dir=16),
    'mirror1-dir-eq-test': dict(_W, mirror=1, dir=15, test=15),
    'mirror1-extend-dir14': dict(_W, mirror=1, seq=5, dir=14, test=10),
    'mirror0-extend-dir14': dict(_W, seq=5, dir=14, test=10),
    'mirror1-earlier-wrap': dict(_W, mirror=1, seq=2, dir=17),
    'mirror0-neg-dir': dict(_W, seq=3, dir=-1),
    'mirror1-neg-dir': dict(_W, mirror=1, seq=3, dir=-1),
    'zero': dict(_W, seq=0, dir=0, test=0),
    'large-seq': dict(_W, seq=3600, dir=16),
    'gate-null': dict(_W, gate_null=1),
}
