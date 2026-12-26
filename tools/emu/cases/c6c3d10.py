"""0x6C3D10 CGameAnimationTypeMonsterAnkheg::SetSequence(SHORT nSequence)

Exe 0x6C3D10-0x6C3F62, ours 0x500840-0x500A71.
Two switches keyed on m_bAboveGround (BOOL +0xE56).
Above: 1/5/17 g1/hole g1 seq1; 2/3/7 cond (bamseq!=3 || base!=&g1) g1 seq3;
4/6/8/10/14 remap 7 then same condition/body seq3; 9 g1 seq0; 11/13 g3 seq0
return 0; 12 g3 seq1 return 0; 15 g2 seq2 and m_bAboveGround = FALSE; default
assert line 16089.
Below: 1/2/3/4/7/8/11/12/13/15 remap 7, cond (bamseq!=0 || base!=&g2) g2 seq0;
5/9/10/17 g1 seq0; 6 cond (bamseq!=0 || base!=&g2) g2 seq0; 14 g2 seq1 and
m_bAboveGround = TRUE; default assert line 16140.
Every arm sets both the body current base/extend/hole-base/hole-extend member
pointers.  Tail virtual ChangeDirection (exe 0x6C3150, vtable 0x85B710 slot
0xC); random frame via GetSequenceLength/rand on the condition; FrameSet on
m_currentVidCell and m_currentVidCellHole (both receive the same frame);
virtual DecrementFrame (exe 0x6C2CF0) for returned nSeq 1.
Fixture: this-shift +2 aligns all 8 embedded body/hole cells; fake current
body/hole cell blocks; clean base uses &m_g1VidCellBase or &m_g2VidCellBase.
Sets sweep all 17 sequences in both above/below modes, clean/dirty conditions,
zero/non-zero lengths, quadrant counts 0/2/4, both aboveground flip arms and
the four default edges in each mode."""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterAnkheg::SetSequence',
    'short': 'MonsterAnkheg::SetSequence',
    'exe': 0x6c3d10,
    'ours': 'CGameAnimationTypeMonsterAnkheg::SetSequence',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterAnkheg',
    'this_size': 0xe70,
    'members': (
        'm_currentVidCell',
        'm_currentVidCellBase',
        'm_currentVidCellExtend',
        'm_g1VidCellBase',
        'm_g1VidCellExtend',
        'm_g2VidCellBase',
        'm_g2VidCellExtend',
        'm_g3VidCellBase',
        'm_g3VidCellExtend',
        'm_currentVidCellHole',
        'm_currentVidCellHoleBase',
        'm_currentVidCellHoleExtend',
        'm_g1VidCellHoleBase',
        'm_g1VidCellHoleExtend',
        'm_g2VidCellHoleBase',
        'm_g2VidCellHoleExtend',
        'm_g3VidCellHoleBase',
        'm_g3VidCellHoleExtend',
        'm_currentBamSequence',
        'm_currentBamDirection',
        'm_bAboveGround',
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
        'chg_orig': 0x6c3150,
        'chg_ours': ('map', '?ChangeDirection@CGameAnimationTypeMonsterAnkheg@@UAEXF@Z'),
        'vtable_orig': 0x85b710,
        'vtable_ours': ('map', '??_7CGameAnimationTypeMonsterAnkheg@@6B@'),
        'dec_orig': 0x6c2cf0,
        'dec_ours': ('map', '?DecrementFrame@CGameAnimationTypeMonsterAnkheg@@UAEXXZ'),
    },
}

THIS_SIZE = 0xe70

_CELL_MEMBERS = (
    'm_currentVidCell',
    'm_currentVidCellBase',
    'm_currentVidCellExtend',
    'm_g1VidCellBase',
    'm_g1VidCellExtend',
    'm_g2VidCellBase',
    'm_g2VidCellExtend',
    'm_g3VidCellBase',
    'm_g3VidCellExtend',
    'm_currentVidCellHole',
    'm_currentVidCellHoleBase',
    'm_currentVidCellHoleExtend',
    'm_g1VidCellHoleBase',
    'm_g1VidCellHoleExtend',
    'm_g2VidCellHoleBase',
    'm_g2VidCellHoleExtend',
    'm_g3VidCellHoleBase',
    'm_g3VidCellHoleExtend',
)

SETS = {
    'above-s01': {'seq': 1, 'dir': 4, 'above': 1, 'quads': 2},
    'above-s02-clean': {'seq': 2, 'dir': 4, 'above': 1, 'bamseq': 3, 'base': 'm_g1VidCellBase', 'quads': 2},
    'above-s02-dirty': {'seq': 2, 'dir': 4, 'above': 1, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'quads': 2},
    'above-s02-len0': {'seq': 2, 'dir': 4, 'above': 1, 'bamseq': 0, 'seqlen': 0, 'quads': 2},
    'above-s03-clean': {'seq': 3, 'dir': 4, 'above': 1, 'bamseq': 3, 'base': 'm_g1VidCellBase', 'quads': 2},
    'above-s03-dirty': {'seq': 3, 'dir': 4, 'above': 1, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'quads': 2},
    'above-s03-len0': {'seq': 3, 'dir': 4, 'above': 1, 'bamseq': 0, 'seqlen': 0, 'quads': 2},
    'above-s04-remap7-clean': {'seq': 4, 'dir': 4, 'above': 1, 'bamseq': 3, 'base': 'm_g1VidCellBase', 'quads': 2},
    'above-s04-remap7-dirty': {'seq': 4, 'dir': 4, 'above': 1, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'quads': 2},
    'above-s05': {'seq': 5, 'dir': 4, 'above': 1, 'quads': 2},
    'above-s06-remap7-clean': {'seq': 6, 'dir': 4, 'above': 1, 'bamseq': 3, 'base': 'm_g1VidCellBase', 'quads': 2},
    'above-s06-remap7-dirty': {'seq': 6, 'dir': 4, 'above': 1, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'quads': 2},
    'above-s07-clean': {'seq': 7, 'dir': 4, 'above': 1, 'bamseq': 3, 'base': 'm_g1VidCellBase', 'quads': 2},
    'above-s07-dirty': {'seq': 7, 'dir': 4, 'above': 1, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'quads': 2},
    'above-s07-len0': {'seq': 7, 'dir': 4, 'above': 1, 'bamseq': 0, 'seqlen': 0, 'quads': 2},
    'above-s08-remap7-clean': {'seq': 8, 'dir': 4, 'above': 1, 'bamseq': 3, 'base': 'm_g1VidCellBase', 'quads': 2},
    'above-s08-remap7-dirty': {'seq': 8, 'dir': 4, 'above': 1, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'quads': 2},
    'above-s09': {'seq': 9, 'dir': 4, 'above': 1, 'quads': 2},
    'above-s10-remap7-clean': {'seq': 10, 'dir': 4, 'above': 1, 'bamseq': 3, 'base': 'm_g1VidCellBase', 'quads': 2},
    'above-s10-remap7-dirty': {'seq': 10, 'dir': 4, 'above': 1, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'quads': 2},
    'above-s11': {'seq': 11, 'dir': 4, 'above': 1, 'quads': 2},
    'above-s12': {'seq': 12, 'dir': 4, 'above': 1, 'quads': 2},
    'above-s13': {'seq': 13, 'dir': 4, 'above': 1, 'quads': 2},
    'above-s14-remap7-clean': {'seq': 14, 'dir': 4, 'above': 1, 'bamseq': 3, 'base': 'm_g1VidCellBase', 'quads': 2},
    'above-s14-remap7-dirty': {'seq': 14, 'dir': 4, 'above': 1, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'quads': 2},
    'above-s15': {'seq': 15, 'dir': 4, 'above': 1, 'quads': 2},
    'above-s16': {'seq': 16, 'dir': 4, 'above': 1, 'quads': 2},
    'above-s17': {'seq': 17, 'dir': 4, 'above': 1, 'quads': 2},
    'below-s01-remap7-clean': {'seq': 1, 'dir': 4, 'above': 0, 'bamseq': 0, 'base': 'm_g2VidCellBase', 'quads': 2},
    'below-s01-remap7-dirty': {'seq': 1, 'dir': 4, 'above': 0, 'bamseq': 1, 'seqlen': 5, 'rand': 7, 'quads': 2},
    'below-s01-remap7-len0': {'seq': 1, 'dir': 4, 'above': 0, 'bamseq': 1, 'seqlen': 0, 'quads': 2},
    'below-s02-remap7-clean': {'seq': 2, 'dir': 4, 'above': 0, 'bamseq': 0, 'base': 'm_g2VidCellBase', 'quads': 2},
    'below-s02-remap7-dirty': {'seq': 2, 'dir': 4, 'above': 0, 'bamseq': 1, 'seqlen': 5, 'rand': 7, 'quads': 2},
    'below-s03-remap7-clean': {'seq': 3, 'dir': 4, 'above': 0, 'bamseq': 0, 'base': 'm_g2VidCellBase', 'quads': 2},
    'below-s03-remap7-dirty': {'seq': 3, 'dir': 4, 'above': 0, 'bamseq': 1, 'seqlen': 5, 'rand': 7, 'quads': 2},
    'below-s04-remap7-clean': {'seq': 4, 'dir': 4, 'above': 0, 'bamseq': 0, 'base': 'm_g2VidCellBase', 'quads': 2},
    'below-s04-remap7-dirty': {'seq': 4, 'dir': 4, 'above': 0, 'bamseq': 1, 'seqlen': 5, 'rand': 7, 'quads': 2},
    'below-s05': {'seq': 5, 'dir': 4, 'above': 0, 'quads': 2},
    'below-s06-clean': {'seq': 6, 'dir': 4, 'above': 0, 'bamseq': 0, 'base': 'm_g2VidCellBase', 'quads': 2},
    'below-s06-dirty': {'seq': 6, 'dir': 4, 'above': 0, 'bamseq': 1, 'seqlen': 5, 'rand': 7, 'quads': 2},
    'below-s06-len0': {'seq': 6, 'dir': 4, 'above': 0, 'bamseq': 2, 'seqlen': 0, 'quads': 2},
    'below-s07-remap7-clean': {'seq': 7, 'dir': 4, 'above': 0, 'bamseq': 0, 'base': 'm_g2VidCellBase', 'quads': 2},
    'below-s07-remap7-dirty': {'seq': 7, 'dir': 4, 'above': 0, 'bamseq': 1, 'seqlen': 5, 'rand': 7, 'quads': 2},
    'below-s08-remap7-clean': {'seq': 8, 'dir': 4, 'above': 0, 'bamseq': 0, 'base': 'm_g2VidCellBase', 'quads': 2},
    'below-s08-remap7-dirty': {'seq': 8, 'dir': 4, 'above': 0, 'bamseq': 1, 'seqlen': 5, 'rand': 7, 'quads': 2},
    'below-s09': {'seq': 9, 'dir': 4, 'above': 0, 'quads': 2},
    'below-s10': {'seq': 10, 'dir': 4, 'above': 0, 'quads': 2},
    'below-s11-remap7-clean': {'seq': 11, 'dir': 4, 'above': 0, 'bamseq': 0, 'base': 'm_g2VidCellBase', 'quads': 2},
    'below-s11-remap7-dirty': {'seq': 11, 'dir': 4, 'above': 0, 'bamseq': 1, 'seqlen': 5, 'rand': 7, 'quads': 2},
    'below-s12-remap7-clean': {'seq': 12, 'dir': 4, 'above': 0, 'bamseq': 0, 'base': 'm_g2VidCellBase', 'quads': 2},
    'below-s12-remap7-dirty': {'seq': 12, 'dir': 4, 'above': 0, 'bamseq': 1, 'seqlen': 5, 'rand': 7, 'quads': 2},
    'below-s13-remap7-clean': {'seq': 13, 'dir': 4, 'above': 0, 'bamseq': 0, 'base': 'm_g2VidCellBase', 'quads': 2},
    'below-s13-remap7-dirty': {'seq': 13, 'dir': 4, 'above': 0, 'bamseq': 1, 'seqlen': 5, 'rand': 7, 'quads': 2},
    'below-s14-flips-above': {'seq': 14, 'dir': 4, 'above': 0, 'quads': 2},
    'below-s15-remap7-clean': {'seq': 15, 'dir': 4, 'above': 0, 'bamseq': 0, 'base': 'm_g2VidCellBase', 'quads': 2},
    'below-s15-remap7-dirty': {'seq': 15, 'dir': 4, 'above': 0, 'bamseq': 1, 'seqlen': 5, 'rand': 7, 'quads': 2},
    'below-s16': {'seq': 16, 'dir': 4, 'above': 0, 'quads': 2},
    'below-s17': {'seq': 17, 'dir': 4, 'above': 0, 'quads': 2},
    'above-d-zero': {'seq': 0, 'dir': 4, 'above': 1, 'quads': 1},
    'above-d-16': {'seq': 16, 'dir': 4, 'above': 1, 'quads': 1},
    'above-d-18': {'seq': 18, 'dir': 4, 'above': 1, 'quads': 1},
    'above-d-neg': {'seq': -2, 'dir': 4, 'above': 1, 'quads': 1},
    'below-d-zero': {'seq': 0, 'dir': 4, 'above': 0, 'quads': 1},
    'below-d-16': {'seq': 16, 'dir': 4, 'above': 0, 'quads': 1},
    'below-d-18': {'seq': 18, 'dir': 4, 'above': 0, 'quads': 1},
    'below-d-neg': {'seq': -2, 'dir': 4, 'above': 0, 'quads': 1},
    'above-s15-flips-below': {'seq': 15, 'dir': 4, 'above': 1, 'quads': 2},
    'above-quads0': {'seq': 15, 'dir': 4, 'above': 1, 'quads': 0},
    'above-quads4': {'seq': 2, 'dir': 4, 'above': 1, 'quads': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7},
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
    hole = blk_alloc(0x100)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nSequence', b_seq, 4, 'val')])
    m.set_arg('nSequence', 0, pack('<i', inp['seq']))
    if 'vtable_' + side in addrs:
        m.set_this(0, pack('<I', addrs['vtable_' + side]))
    m.set_this(off['m_animationID'], _pv('<H', inp.get('anim', 0)))
    m.set_this(off['m_currentBamSequence'], _pv('<H', inp.get('bamseq', 0)))
    m.set_this(off['m_currentBamDirection'], _pv('<H', inp.get('dir', 1)))
    m.set_this(off['m_bAboveGround'], _pv('<I', inp.get('above', 1)))
    m.set_this(off['m_currentVidCell'], pack('<I', curcell))
    m.uc.mem_write(curcell + 0xC6, pack('<H', inp.get('cellseq', 1) & 0xFFFF))
    bsel = inp.get('base')
    if bsel:
        m.set_this(off['m_currentVidCellBase'], pack('<I', this + off[bsel]))
    m.set_this(off['m_currentVidCellHole'], pack('<I', hole))
    m.uc.mem_write(hole + 0xC6, pack('<H', 1))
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
