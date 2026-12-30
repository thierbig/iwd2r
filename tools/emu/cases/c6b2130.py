"""0x6B2130 CGameAnimationTypeMonsterLarge::SetSequence(SHORT nSequence)

Exe 0x6B2130-0x6B2340, ours 0x50F730-0x50F892.
Switch: 1/5/17 g3 seq2; 2 g3 seq0; 4 g3 seq1; 6 cond (bamseq!=0 ||
base!=&g1) g1 seq0; 3/7 and remapped 8/14/15 (nSequence=7) cond (bamseq!=1 ||
base!=&g1) g1 seq1; 9 g3 seq3; 10 g1 seq2; 11/13 g2 seq0 return 0; 12 g2
seq1 return 0; default asserts line 8985 (push 0x2319 @0x6b22ee).  Tail virtual ChangeDirection (exe
0x6B1310, vtable 0x85B214 slot 0xC), random frame, FrameSet, virtual
DecrementFrame (exe 0x6B10A0) when nSequence == 1.  Fixture: this-shift +2,
fake current cell, planted direction/base; all 17 sequences, clean/dirty
conditions, non-zero/zero lengths."""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterLarge::SetSequence',
    'short': 'MonsterLarge::SetSequence',
    'exe': 0x6b2130,
    'ours': 'CGameAnimationTypeMonsterLarge::SetSequence',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterLarge',
    'this_size': 0x960,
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
        'm_currentBamSequence',
        'm_currentBamDirection',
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
        'chg_orig': 0x6b1310,
        'chg_ours': ('map', '?ChangeDirection@CGameAnimationTypeMonsterLarge@@UAEXF@Z'),
        'vtable_orig': 0x85b214,
        'vtable_ours': ('map', '??_7CGameAnimationTypeMonsterLarge@@6B@'),
        'dec_orig': 0x6b10a0,
        'dec_ours': ('map', '?DecrementFrame@CGameAnimationTypeMonsterLarge@@UAEXXZ'),
    },
}

THIS_SIZE = 0x960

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
)

SETS = {
    's01-g3seq2': {'dir': 4, 'seq': 1},
    's02-g3seq0': {'dir': 4, 'seq': 2},
    's03-clean': {'dir': 4, 'bamseq': 1, 'base': 'm_g1VidCellBase', 'seq': 3},
    's03-dirty': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'seq': 3},
    's03-dirty-len0': {'dir': 4, 'bamseq': 2, 'seqlen': 0, 'seq': 3},
    's04-g3seq1': {'dir': 4, 'seq': 4},
    's05-g3seq2': {'dir': 4, 'seq': 5},
    's06-clean': {'dir': 4, 'bamseq': 0, 'base': 'm_g1VidCellBase', 'seq': 6},
    's06-dirty': {'dir': 4, 'bamseq': 1, 'seqlen': 5, 'rand': 7, 'seq': 6},
    's06-dirty-len0': {'dir': 4, 'bamseq': 2, 'seqlen': 0, 'seq': 6},
    's07-clean': {'dir': 4, 'bamseq': 1, 'base': 'm_g1VidCellBase', 'seq': 7},
    's07-dirty': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'seq': 7},
    's07-dirty-len0': {'dir': 4, 'bamseq': 2, 'seqlen': 0, 'seq': 7},
    's08-remap7-clean': {'dir': 4, 'bamseq': 1, 'base': 'm_g1VidCellBase', 'seq': 8},
    's08-remap7-dirty': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'seq': 8},
    's09-g3seq3': {'dir': 4, 'seq': 9},
    's10-g1seq2': {'dir': 4, 'seq': 10},
    's11-g2seq0-ret0': {'dir': 4, 'seq': 11},
    's12-g2seq1-ret0': {'dir': 4, 'seq': 12},
    's13-g2seq0-ret0': {'dir': 4, 'seq': 13},
    's14-remap7-clean': {'dir': 4, 'bamseq': 1, 'base': 'm_g1VidCellBase', 'seq': 14},
    's14-remap7-dirty': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'seq': 14},
    's15-remap7-clean': {'dir': 4, 'bamseq': 1, 'base': 'm_g1VidCellBase', 'seq': 15},
    's15-remap7-dirty': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'seq': 15},
    's17-g3seq2': {'dir': 4, 'seq': 17},
    'd-zero': {'seq': 0},
    'd-16': {'seq': 16},
    'd-18': {'seq': 18},
    'd-neg': {'seq': -2},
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
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nSequence', b_seq, 4, 'val')])
    m.set_arg('nSequence', 0, pack('<i', inp['seq']))
    if 'vtable_' + side in addrs:
        m.set_this(0, pack('<I', addrs['vtable_' + side]))
    m.set_this(off['m_animationID'], _pv('<H', inp.get('anim', 0)))
    m.set_this(off['m_currentBamSequence'], _pv('<H', inp.get('bamseq', 0)))
    m.set_this(off['m_currentBamDirection'], _pv('<H', inp.get('dir', 1)))
    m.set_this(off['m_currentVidCell'], pack('<I', curcell))
    m.uc.mem_write(curcell + 0xC6, pack('<H', inp.get('cellseq', 1) & 0xFFFF))
    bsel = inp.get('base')
    if bsel:
        m.set_this(off['m_currentVidCellBase'], pack('<I', this + off[bsel]))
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
