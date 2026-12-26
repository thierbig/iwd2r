"""0x6BDB20 CGameAnimationTypeMonsterLayered::ChangeDirection(this, SHORT nDirection)

Exe 0x6BDB20-0x6BDBAC (397 B), ours src/CGameAnimationTypeMonsterLayered.cpp:239.
Entry UTIL_ASSERT(m_currentVidCell != NULL) (UtilAssert 0x780C00, line
0x32EE) noreturn both sides.  Stores m_currentBamDirection, picks the body
cell (extend iff !MIRROR_BAM && dir > m_extendDirectionTest else base) and
calls CVidCell::SequenceSet on the body with 8*seq + ((17 - dir) % 16) / 2
when MIRROR_BAM && dir > test else 8*seq + dir / 2.  When
m_currentVidCellWeapon is non-NULL it selects weaponExtend/weaponBase the
same way (base when MIRROR_BAM) and calls SequenceSet with
  8*m_currentBamSequence + ((17 - dir) % 16) / 2 when MIRROR_BAM && dir > test
  8*m_currentBamSequence + dir / 2 otherwise.
MIRROR_BAM planted exe 0x8F8E14 / ours map static.  SequenceSet stubbed
(exe 0x7AE290 / ours ?SequenceSet@CVidCell@@QAEHF@Z); ordered body+weapon
receivers and args compare, plus pointer stores.  Sets use seq != dir on
the weapon path to pin the 8*sequence term: the exe loads m_currentBamSequence
at 0x6BDB... both arms; our port used m_currentBamDirection there, the sweep
measured that divergence and the fix is in this branch.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterLayered::ChangeDirection',
    'short': 'MonsterLayered::ChangeDirection',
    'exe': 0x6BDB20,
    'ours': ('map', '?ChangeDirection@CGameAnimationTypeMonsterLayered@@UAEXF@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterLayered',
    'this_size': 0xB80,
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
    'seq-dir-differ-gear': dict(_W, seq=9, dir=3, test=15, wnull=False),
    'zero-gear': dict(_W, seq=0, dir=0, test=0, wnull=False),
    'large-seq-gear': dict(_W, seq=3600, dir=16, wnull=False),
    'gate-null': dict(_W, gate_null=1),
}
