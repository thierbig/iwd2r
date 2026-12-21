"""0x6A3F60 CGameAnimationTypeFlying::ChangeDirection(this, SHORT nDirection)

Exe 0x6A3F60-0x6A3FF2 (147 B), ours src/CGameAnimationTypeFlying.cpp:112
identical shape.  Entry UTIL_ASSERT(m_currentVidCell != NULL) (UtilAssert
0x780C00, line 0x563) stubbed noreturn; normal sets plant non-null cells.
Stores m_currentBamDirection and a copy of m_currentVidCellBase into
m_currentVidCell, then calls CVidCell::SequenceSet with
  dir > m_extendDirectionTest : ((16 - dir) % 16) + 9*seq
  otherwise                   : dir + 9*seq
No MIRROR_BAM.  SequenceSet stubbed (exe 0x7AE290 / ours
?SequenceSet@CVidCell@@QAEHF@Z); receiver, dword arg, direction and
current-cell stores compare.  Sets cover dir below/equal/above test, the
modulo edge dir=17, negative dir, zero and large seq, plus the null-cell
assert termination.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeFlying::ChangeDirection',
    'short': 'Flying::ChangeDirection',
    'exe': 0x6A3F60,
    'ours': ('map', '?ChangeDirection@CGameAnimationTypeFlying@@UAEXF@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeFlying',
    'this_size': 0x540,
    'members': ('m_currentVidCell', 'm_currentVidCellBase',
                'm_currentBamSequence', 'm_currentBamDirection',
                'm_extendDirectionTest'),
    'field_mapped': True,
    'extra': {
        'seqset_orig': 0x7AE290,
        'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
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
    cur0 = blk_alloc(8)
    arg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nDirection', arg, 4, 'val')])
    m.set_arg('nDirection', 0, pack('<i', inp['dir']))

    m.set_this(off['m_currentVidCell'],
               pack('<I', 0 if inp['gate_null'] else cur0))
    m.set_this(off['m_currentVidCellBase'], pack('<I', base))
    m.set_this(off['m_currentBamSequence'], pack('<H', inp['seq'] & 0xFFFF))
    m.set_this(off['m_currentBamDirection'], pack('<H', inp['dir'] & 0xFFFF))
    m.set_this(off['m_extendDirectionTest'], pack('<B', inp['test'] & 0xFF))

    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['seqset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 1}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0], 'default': {'ret': 0}})
    return m


_W = dict(seq=3, dir=2, test=15, gate_null=0)
SETS = {
    'noextend': dict(_W),
    'extend-dir16': dict(_W, dir=16),
    'dir-eq-test': dict(_W, dir=15, test=15),
    'test0-dir1': dict(_W, dir=1, test=0),
    'extend-dir17': dict(_W, seq=2, dir=17, test=15),
    'extend-dir14': dict(_W, seq=5, dir=14, test=10),
    'extend-neg-dir': dict(_W, seq=3, dir=-1, test=15),
    'zero': dict(_W, seq=0, dir=0, test=0),
    'large-seq': dict(_W, seq=3600, dir=16),
    'gate-null': dict(_W, gate_null=1),
}
