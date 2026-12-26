"""0x6EBA10 CGameAnimationTypeMonsterIcewindNew::ChangeDirection(this, SHORT nDirection)

Exe 0x6EBA10-0x6EBB9C (397 B), ours src/CGameAnimationTypeMonsterIcewindNew.cpp:467
identical shape.  Entry UTIL_ASSERT(m_currentVidCell != NULL) (UtilAssert
0x780C00, line 0x6CA4) noreturn both sides.  Stores m_currentBamDirection,
picks m_currentVidCellExtend iff !MIRROR_BAM && dir > m_extendDirectionTest
else m_currentVidCellBase, and calls CVidCell::SequenceSet with
  MIRROR_BAM && dir > test -> 8*seq + ((17 - dir) % 16) / 2
  otherwise               -> 8*seq + dir / 2
Then, when m_currentVidCellWeapon is non-NULL, selects
m_currentVidCellWeaponExtend iff !MIRROR_BAM && dir > test else
m_currentVidCellWeaponBase and repeats the same sequence formula on it.
MIRROR_BAM planted exe 0x8F8E14 / ours map static.  SequenceSet stubbed exe
0x7AE290 / ours ?SequenceSet@CVidCell@@QAEHF@Z; ordered body+weapon receiver
tokens and args compare, plus the pointer stores.  Sets sweep MIRROR_BAM
0/1, weapon NULL/present, dir below/equal/above test, negative dir, zero and
large seq (seq != dir pins the 8*sequence term on the weapon too).
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterIcewindNew::ChangeDirection',
    'short': 'MonsterIcewindNew::ChangeDirection',
    'exe': 0x6EBA10,
    'ours': ('map', '?ChangeDirection@CGameAnimationTypeMonsterIcewindNew@@UAEXF@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterIcewindNew',
    'this_size': 0x34F0,
    'members': ('m_currentVidCell', 'm_currentVidCellBase',
                'm_currentVidCellExtend', 'm_currentVidCellWeapon',
                'm_currentVidCellWeaponBase', 'm_currentVidCellWeaponExtend',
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
    wbase = blk_alloc(8)
    wext = blk_alloc(8)
    cur0 = blk_alloc(8)
    wcur0 = blk_alloc(8)
    arg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nDirection', arg, 4, 'val')])
    m.set_arg('nDirection', 0, pack('<i', inp['dir']))

    m.set_this(off['m_currentVidCell'],
               pack('<I', 0 if inp['gate_null'] else cur0))
    m.set_this(off['m_currentVidCellBase'], pack('<I', base))
    m.set_this(off['m_currentVidCellExtend'], pack('<I', ext))
    m.set_this(off['m_currentVidCellWeapon'],
               pack('<I', 0 if inp['wnull'] else wcur0))
    m.set_this(off['m_currentVidCellWeaponBase'], pack('<I', wbase))
    m.set_this(off['m_currentVidCellWeaponExtend'], pack('<I', wext))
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


_W = dict(seq=5, dir=2, test=15, mirror=0, wnull=True, gate_null=0)
SETS = {
    'mirror0-noextend-nogear': dict(_W),
    'mirror0-extend-nogear': dict(_W, dir=16),
    'mirror0-dir-eq-test-nogear': dict(_W, dir=15, test=15),
    'mirror1-noextend-nogear': dict(_W, mirror=1),
    'mirror1-extend-nogear': dict(_W, mirror=1, dir=16),
    'mirror0-noextend-gear': dict(_W, wnull=False),
    'mirror0-extend-gear': dict(_W, dir=16, wnull=False),
    'mirror0-dir-eq-test-gear': dict(_W, dir=15, test=15, wnull=False),
    'mirror1-noextend-gear': dict(_W, mirror=1, wnull=False),
    'mirror1-extend-gear': dict(_W, mirror=1, dir=16, wnull=False),
    'mirror1-extend-gear-dir14': dict(_W, mirror=1, seq=7, dir=14, test=10, wnull=False),
    'zero-gear': dict(_W, seq=0, dir=0, test=0, wnull=False),
    'large-seq-gear': dict(_W, seq=3600, dir=16, wnull=False),
    'gate-null': dict(_W, gate_null=1),
}
