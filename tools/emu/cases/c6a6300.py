"""0x6A6300 CGameAnimationTypeAmbientStatic::ChangeDirection(this, SHORT nDirection)

Exe 0x6A6300-0x6A63DA (219 B), ours src/CGameAnimationTypeAmbientStatic.cpp:228
identical shape.  The entry UTIL_ASSERT(m_currentVidCell != NULL) guard
(UtilAssert 0x780C00, line 0xA84) is stubbed noreturn on both sides; every
normal set plants a non-null cell.  The body stores m_currentBamDirection,
then the MIRROR_BAM global (exe .data dword 0x8F8E14, ours the class static
resolved from the build map) decides the base/extend cell:
  !MIRROR_BAM && dir > m_extendDirectionTest  -> m_currentVidCellExtend
  otherwise                                   -> m_currentVidCellBase
and the SequenceSet argument:
  MIRROR_BAM && dir > test  -> 8*seq + ((15 - dir) % 16) / 2
  otherwise                -> 8*seq + dir / 2
(15, not 17: this class's mirrored wrap constant is different from its
siblings).  Both sides use CVidCell::SequenceSet (exe 0x7AE290 / ours
?SequenceSet@CVidCell@@QAEHF@Z) as a direct thiscall; the recorded receiver
tokens and full 32-bit pushed argument compare the contract.  m_currentVidCell
is written to the chosen cell pointer, so its store is part of the state.

Sets sweep MIRROR_BAM 0/1 x dir below/equal/above m_extendDirectionTest x
negative dir; this-shift is not needed because every cell receiver is an
external planted block (same address both sides).
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeAmbientStatic::ChangeDirection',
    'short': 'AmbientStatic::ChangeDirection',
    'exe': 0x6A6300,
    'ours': ('map', '?ChangeDirection@CGameAnimationTypeAmbientStatic@@UAEXF@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeAmbientStatic',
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
