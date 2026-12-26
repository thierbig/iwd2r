"""0x6AB3F0 CGameAnimationTypeMonster::ChangeDirection(this, SHORT nDirection)

Exe 0x6AB3F0-0x6AB4C4 (212 B), ours src/CGameAnimationTypeMonster.cpp:928
identical shape.  Entry UTIL_ASSERT(m_currentVidCell != NULL) (UtilAssert
0x780C00, line 0x14A7) is stubbed noreturn on both sides.  Stores
m_currentBamDirection, sets m_currentVidCell = m_currentVidCellBase, and
calls CVidCell::SequenceSet with
  9*seq - dir + 16  if dir > m_extendDirectionTest
  9*seq + dir       otherwise
Then, when m_currentVidCellWeapon is non-NULL, sets it to
m_currentVidCellWeaponBase and repeats the same SequenceSet formula on the
stored m_currentBamDirection.  No MIRROR_BAM path.  SequenceSet stubbed
(exe 0x7AE290 / ours ?SequenceSet@CVidCell@@QAEHF@Z); receiver tokens and
full dword args compare.  Sets sweep weapon NULL/present x extend/noextend x
dir == test edge, zero and large seq.  As in c6c6320, a negative dir is
driven only with the weapon NULL (the exe's stored-direction arm re-reads
the zero-extended word while ours' SHORT codegen differs in dead upper bits
of the pushed dword; the callee reads the low word).
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonster::ChangeDirection',
    'short': 'Monster::ChangeDirection',
    'exe': 0x6AB3F0,
    'ours': ('map', '?ChangeDirection@CGameAnimationTypeMonster@@UAEXF@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonster',
    'this_size': 0x900,
    'members': ('m_currentVidCell', 'm_currentVidCellBase',
                'm_currentVidCellWeapon', 'm_currentVidCellWeaponBase',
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
    wbase = blk_alloc(8)
    cur0 = blk_alloc(8)
    wcur0 = blk_alloc(8)
    arg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nDirection', arg, 4, 'val')])
    m.set_arg('nDirection', 0, pack('<i', inp['dir']))

    m.set_this(off['m_currentVidCell'],
               pack('<I', 0 if inp['gate_null'] else cur0))
    m.set_this(off['m_currentVidCellBase'], pack('<I', base))
    m.set_this(off['m_currentVidCellWeapon'],
               pack('<I', 0 if inp['wnull'] else wcur0))
    m.set_this(off['m_currentVidCellWeaponBase'], pack('<I', wbase))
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


_W = dict(seq=3, dir=2, test=15, wnull=True, gate_null=0)
SETS = {
    'noextend-nogear': dict(_W),
    'extend-nogear': dict(_W, dir=16),
    'dir-eq-test-nogear': dict(_W, dir=15, test=15),
    'test0-dir1-nogear': dict(_W, dir=1, test=0),
    'noextend-gear': dict(_W, wnull=False),
    'extend-gear': dict(_W, dir=16, wnull=False),
    'dir-eq-test-gear': dict(_W, dir=15, test=15, wnull=False),
    'test0-dir1-gear': dict(_W, dir=1, test=0, wnull=False),
    'zero-gear': dict(_W, seq=0, dir=0, test=0, wnull=False),
    'large-seq-gear': dict(_W, seq=3600, dir=16, wnull=False),
    'neg-dir-nogear': dict(_W, dir=-1),
    'neg-dir-ext-gear': dict(_W, seq=3, dir=-16, test=15, wnull=False),
    'gate-null': dict(_W, gate_null=1),
}
