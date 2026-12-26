"""0x6A3450 CGameAnimationTypeEffect::ChangeDirection(this, SHORT nDirection)

Exe 0x6A3450-0x6A3549 (251 B), ours src/CGameAnimationTypeEffect.cpp:343
identical shape.  Entry UTIL_ASSERT(m_currentVidCell != NULL) (UtilAssert
0x780C00, line 0x39F, noreturn on both sides).  Stores m_currentBamDirection,
then switches on m_animationID & 0xF00 (base member at +4):
  0x000        -> CUtil::SequenceSet(9*seq - dir + 16 if dir > m_extendDirectionTest
                                     else 9*seq + dir) on m_currentVidCell
  0x100..0x800 -> no-op return
  default      -> UTIL_ASSERT(FALSE) (line 0x3B6) after the direction store
Note this class's entry condition in the switch is the single body cell only
(no gear layers, no base/extend pointer).  SequenceSet is stubbed exe 0x7AE290
/ ours ?SequenceSet@CVidCell@@QAEHF@Z; receiver and full dword arg compare,
plus the direction store.  Sets cover the 0x000 arm (extend/noextend/==/neg),
every no-op group 0x100..0x800, the default group 0x900 (both sides stop at
UtilAssert), the null-cell entry assert, zero and large seq.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeEffect::ChangeDirection',
    'short': 'Effect::ChangeDirection',
    'exe': 0x6A3450,
    'ours': ('map', '?ChangeDirection@CGameAnimationTypeEffect@@UAEXF@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeEffect',
    'this_size': 0x600,
    'members': ('m_currentVidCell', 'm_animationID', 'm_currentBamSequence',
                'm_currentBamDirection', 'm_extendDirectionTest'),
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
    cur = blk_alloc(8)
    arg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nDirection', arg, 4, 'val')])
    m.set_arg('nDirection', 0, pack('<i', inp['dir']))

    m.set_this(off['m_currentVidCell'],
               pack('<I', 0 if inp['gate_null'] else cur))
    m.set_this(off['m_animationID'], pack('<H', inp['anim'] & 0xFFFF))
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


_W = dict(anim=0x0000, seq=3, dir=2, test=15, gate_null=0)
SETS = {
    'g000-noextend': dict(_W),
    'g000-extend': dict(_W, dir=16),
    'g000-dir-eq-test': dict(_W, dir=15, test=15),
    'g000-test0-dir1': dict(_W, dir=1, test=0),
    'g000-neg-dir': dict(_W, dir=-1),
    'g000-zero': dict(_W, seq=0, dir=0, test=0),
    'g000-large-seq': dict(_W, seq=3600, dir=16),
    'g000-lowbits': dict(_W, anim=0x00F0, dir=16),
    'g100-noop': dict(_W, anim=0x0100, dir=16),
    'g200-noop': dict(_W, anim=0x0200, dir=16),
    'g300-noop': dict(_W, anim=0x0300, dir=16),
    'g400-noop': dict(_W, anim=0x0400, dir=16),
    'g500-noop': dict(_W, anim=0x0500, dir=16),
    'g600-noop': dict(_W, anim=0x0600, dir=16),
    'g700-noop': dict(_W, anim=0x0700, dir=16),
    'g800-noop': dict(_W, anim=0x0800, dir=16),
    'g900-default-assert': dict(_W, anim=0x0900, dir=16),
    'a000-default-assert': dict(_W, anim=0xA000, dir=16),
    'gate-null': dict(_W, gate_null=1),
}
