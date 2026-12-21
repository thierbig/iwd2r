"""0x6B2D60 CGameAnimationTypeMonsterLarge16::ChangeDirection(this, SHORT nDirection)

Exe 0x6B2D60-0x6B2E74 (274 B), ours src/CGameAnimationTypeMonsterLarge16.cpp:207
identical shape.  Entry UTIL_ASSERT(m_currentVidCell != NULL) (UtilAssert
0x780C00, line 0x23ED) stubbed noreturn; normal sets plant a non-null cell.
Stores m_currentBamDirection, then selects m_currentVidCellExtend iff
!MIRROR_BAM && dir > m_extendDirectionTest else m_currentVidCellBase.
SequenceSet argument:
  MIRROR_BAM && dir > test:
    if m_currentVidCellBase != &m_g1VidCellBase || seq != 0
        -> 16*seq + (17 - dir) % 16
    else (base is the embedded m_g1VidCellBase and seq == 0)
        -> (16 - dir) % 16
  otherwise -> 16*seq + dir
The embedded cell pointer comparison uses the internal address
&m_g1VidCellBase: the exe/ours derived layouts drift by 2 (ours member at
0x410 vs exe 0x40E), so this fixture uses the c6e7df0 this-shift -- both
external blocks and the anchor block are allocated identically, then the
exe's `this` is placed 2 bytes above ours so every internal pointer VALUE
coincides while field_map reconciles write offsets.  Sets cover MIRROR_BAM
0/1, normal and special base, seq 0/non-zero, dir edges, zero and large seq.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterLarge16::ChangeDirection',
    'short': 'MonsterLarge16::ChangeDirection',
    'exe': 0x6B2D60,
    'ours': ('map', '?ChangeDirection@CGameAnimationTypeMonsterLarge16@@UAEXF@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterLarge16',
    'this_size': 0xA00,
    'members': ('m_currentVidCell', 'm_currentVidCellBase',
                'm_currentVidCellExtend', 'm_g1VidCellBase',
                'm_g1VidCellExtend', 'm_currentBamSequence',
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
    off_o = ctx['off']['orig']
    shift = off_o['m_currentVidCell'] - ctx['off']['ours']['m_currentVidCell']
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    base = blk_alloc(8)
    ext = blk_alloc(8)
    cur0 = blk_alloc(8)
    arg = blk_alloc(4)
    anchor = blk_alloc(size + 32)
    this = anchor + 8 - (shift if side == 'orig' else 0)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nDirection', arg, 4, 'val')])
    m.set_arg('nDirection', 0, pack('<i', inp['dir']))

    if inp.get('special'):
        base_val = this + off['m_g1VidCellBase']
        ext_val = this + off['m_g1VidCellExtend']
    else:
        base_val = base
        ext_val = ext

    m.set_this(off['m_currentVidCell'],
               pack('<I', 0 if inp['gate_null'] else cur0))
    m.set_this(off['m_currentVidCellBase'], pack('<I', base_val))
    m.set_this(off['m_currentVidCellExtend'], pack('<I', ext_val))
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


_W = dict(seq=3, dir=2, test=15, mirror=0, special=False, gate_null=0)
SETS = {
    'mirror0-noextend': dict(_W),
    'mirror0-extend': dict(_W, dir=16),
    'mirror0-dir-eq-test': dict(_W, dir=15, test=15),
    'mirror0-test0-dir1': dict(_W, dir=1, test=0),
    'mirror1-noextend': dict(_W, mirror=1),
    'mirror1-dir-eq-test': dict(_W, mirror=1, dir=15, test=15),
    'mirror1-extend-external': dict(_W, mirror=1, dir=16),
    'mirror1-extend-external-dir17': dict(_W, mirror=1, seq=2, dir=17),
    'mirror1-extend-special-seq0': dict(_W, mirror=1, seq=0, dir=16, special=True),
    'mirror1-extend-special-seq3': dict(_W, mirror=1, seq=3, dir=16, special=True),
    'mirror1-extend-special-dir15-eq': dict(_W, mirror=1, seq=0, dir=15, test=15, special=True),
    'mirror1-special-noextend': dict(_W, mirror=1, seq=4, dir=2, special=True),
    'zero': dict(_W, seq=0, dir=0, test=0),
    'large-seq': dict(_W, seq=3600, dir=16, mirror=1),
    'gate-null': dict(_W, gate_null=1),
}
