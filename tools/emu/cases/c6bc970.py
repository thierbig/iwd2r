"""0x6BC970 CGameAnimationTypeMonsterQuadrant::SetSequence(SHORT nSequence)

Exe 0x6BC970-0x6BCBAC, ours 0x520B00-0x520DCF.
Cell pointers are arrays of CVidCell (stride 0xDA); m_nQuadrants loop drives
FrameSet calls.  Switch: 1/5/17 g2 seq3; 2 non-caster g2 seq1 / caster g3
seq2; 3/7 and remapped 8/14/15 g2 seq1; 4 g2 seq2; 6 cond (bamseq!=0 ||
base!=m_g2VidCellBase) g2 seq0; 9 g2 seq4; 10 g1 seq0; 11 g3 seq0 return 0;
12 g3 seq1 return 0; 13 g3; caster 0 -> seq 2 (FINDING fixed: exe arm
0x6BC9E0 writes word 2 to +0x44A m_currentBamSequence; our port wrote
m_currentBamDirection = 2), caster 1 -> seq 0, both return 0; default
asserts line 12798.  Tail virtual ChangeDirection (exe 0x6BB240, vtable
0x85B494 slot 0xC), random frame on condition, FrameSet per quadrant,
virtual DecrementFrame (exe 0x6BAD90) for nSeq 1.
Fixture: pointer members planted to distinct blocks, fake current-cell array
for the quadrant loop, clean base = g2 pointer; sets cover all 17 sequences,
caster 0/1 for 2 and 13, clean/dirty condition, quadrant counts 0/1/2/4 and
non-zero/zero lengths, plus the four default-arm edges."""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterQuadrant::SetSequence',
    'short': 'MonsterQuadrant::SetSequence',
    'exe': 0x6bc970,
    'ours': 'CGameAnimationTypeMonsterQuadrant::SetSequence',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterQuadrant',
    'this_size': 0x470,
    'members': (
        'm_currentVidCell',
        'm_currentVidCellBase',
        'm_currentVidCellExtend',
        'm_g1VidCellBase',
        'm_g2VidCellBase',
        'm_g3VidCellBase',
        'm_g1VidCellExtend',
        'm_g2VidCellExtend',
        'm_g3VidCellExtend',
        'm_currentBamSequence',
        'm_currentBamDirection',
        'm_nQuadrants',
        'm_bCaster',
    ),
    'field_mapped': True,
    'returns': 'u16',
    'extra': {
        'frameset_orig': 0x7adff0,
        'frameset_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
        'getseq_orig': 0x7adae0,
        'getseq_ours': ('map', '?GetSequenceLength@CVidCell@@QAEEGE@Z'),
        'rand_orig': 0x7e8160,
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'assert_orig': 0x780c00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'chg_orig': 0x6bb240,
        'chg_ours': ('map', '?ChangeDirection@CGameAnimationTypeMonsterQuadrant@@UAEXF@Z'),
        'vtable_orig': 0x85b494,
        'vtable_ours': ('map', '??_7CGameAnimationTypeMonsterQuadrant@@6B@'),
        'dec_orig': 0x6bad90,
        'dec_ours': ('map', '?DecrementFrame@CGameAnimationTypeMonsterQuadrant@@UAEXXZ'),
    },
}

THIS_SIZE = 0x470

_CELL_MEMBERS = (
    'm_currentVidCell',
    'm_currentVidCellBase',
    'm_currentVidCellExtend',
    'm_g1VidCellBase',
    'm_g2VidCellBase',
    'm_g3VidCellBase',
    'm_g1VidCellExtend',
    'm_g2VidCellExtend',
    'm_g3VidCellExtend',
)

SETS = {
    's01': {'seq': 1, 'dir': 4},
    's02-noncaster': {'seq': 2, 'dir': 4, 'caster': 0},
    's02-caster': {'seq': 2, 'dir': 4, 'caster': 1},
    's03': {'seq': 3, 'dir': 4},
    's04': {'seq': 4, 'dir': 4},
    's05': {'seq': 5, 'dir': 4},
    's06-dirty': {'seq': 6, 'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'quads': 2},
    's06-clean': {'seq': 6, 'dir': 4, 'bamseq': 0, 'base': 'g2', 'quads': 2},
    's06-dirty-len0': {'seq': 6, 'dir': 4, 'bamseq': 1, 'seqlen': 0, 'quads': 2},
    's07': {'seq': 7, 'dir': 4},
    's08-remap7': {'seq': 8, 'dir': 4},
    's09': {'seq': 9, 'dir': 4},
    's10': {'seq': 10, 'dir': 4},
    's11': {'seq': 11, 'dir': 4},
    's12': {'seq': 12, 'dir': 4},
    's13-noncaster': {'seq': 13, 'dir': 4, 'caster': 0},
    's13-caster': {'seq': 13, 'dir': 4, 'caster': 1},
    's14-remap7': {'seq': 14, 'dir': 4},
    's15-remap7': {'seq': 15, 'dir': 4},
    's16': {'seq': 16, 'dir': 4},
    's17': {'seq': 17, 'dir': 4},
    'd-zero': {'seq': 0, 'dir': 4},
    'd-16': {'seq': 16, 'dir': 4},
    'd-18': {'seq': 18, 'dir': 4},
    'd-neg': {'seq': -2, 'dir': 4},
    'quads-0': {'seq': 6, 'dir': 4, 'quads': 0, 'bamseq': 1, 'seqlen': 0},
    'quads-1': {'seq': 6, 'dir': 4, 'quads': 1, 'bamseq': 0, 'seqlen': 5, 'rand': 7},
    'quads-4': {'seq': 6, 'dir': 4, 'quads': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7},
    'quads-4-clean': {'seq': 6, 'dir': 4, 'quads': 4, 'bamseq': 0, 'base': 'g2'},
}


def _pv(fmt, v):
    if fmt == "<B":
        v &= 0xFF
    elif fmt == "<H":
        v &= 0xFFFF
    else:
        v &= 0xFFFFFFFF
    return struct.pack(fmt, v)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    off = ctx['off'][side]
    size = max(THIS_SIZE, ctx.get('our_end') or 0)
    shift = ctx['off']['ours']['m_currentVidCellBase'] - ctx['off']['orig']['m_currentVidCellBase']
    assert shift > 0, shift
    for n in _CELL_MEMBERS:
        assert ctx['off']['ours'][n] - ctx['off']['orig'][n] == shift, n
    base = blk_alloc(size + shift + 16)
    this = base + (shift if side == 'orig' else 0)
    b_seq = blk_alloc(4)
    curcell = blk_alloc(0x100)
    g1 = blk_alloc(0x100)
    g2 = blk_alloc(0x100)
    g3 = blk_alloc(0x100)
    e1 = blk_alloc(0x100)
    e2 = blk_alloc(0x100)
    e3 = blk_alloc(0x100)
    a_cur = blk_alloc(0x380)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nSequence', b_seq, 4, 'val')])
    m.set_arg('nSequence', 0, pack('<i', inp['seq']))
    if 'vtable_' + side in addrs:
        m.set_this(0, pack('<I', addrs['vtable_' + side]))
    m.set_this(off['m_animationID'], _pv('<H', inp.get('anim', 0)))
    m.set_this(off['m_currentBamSequence'], _pv('<H', inp.get('bamseq', 0)))
    m.set_this(off['m_currentBamDirection'], _pv('<H', inp.get('dir', 1)))
    m.set_this(off['m_nQuadrants'], _pv('<B', inp.get('quads', 2)))
    m.set_this(off['m_bCaster'], _pv('<I', inp.get('caster', 0)))
    m.set_this(off['m_currentVidCell'], pack('<I', curcell))
    m.uc.mem_write(curcell + 0xC6, pack('<H', inp.get('cellseq', 1) & 0xFFFF))
    m.set_this(off['m_g1VidCellBase'], pack('<I', g1))
    m.set_this(off['m_g2VidCellBase'], pack('<I', g2))
    m.set_this(off['m_g3VidCellBase'], pack('<I', g3))
    m.set_this(off['m_g1VidCellExtend'], pack('<I', e1))
    m.set_this(off['m_g2VidCellExtend'], pack('<I', e2))
    m.set_this(off['m_g3VidCellExtend'], pack('<I', e3))
    m.set_this(off['m_currentVidCell'], pack('<I', a_cur))
    m.uc.mem_write(a_cur + 0xC6, pack('<H', inp.get('cellseq', 1) & 0xFFFF))
    if inp.get('base') == 'g2':
        m.set_this(off['m_currentVidCellBase'], pack('<I', g2))
    else:
        m.set_this(off['m_currentVidCellBase'], pack('<I', 0))
    m.add_stub({'name': 'CVidCell::FrameSet', 'kind': 'code',
                'addr': addrs['frameset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFFFF],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CVidCell::GetSequenceLength', 'kind': 'code',
                'addr': addrs['getseq_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, 0xFFFF, 0xFF],
                'default': {'ret': inp.get('seqlen', 0)}})
    m.add_stub({'name': 'rand', 'kind': 'code',
                'addr': addrs['rand_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp.get('rand', 0)}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0], 'default': {'ret': 0}})
    m.add_stub({'name': 'ChangeDirection', 'kind': 'code',
                'addr': addrs['chg_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFFFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'DecrementFrame', 'kind': 'code',
                'addr': addrs['dec_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    return m
