"""0x6A6CF0 CGameAnimationTypeAmbientStatic::SetSequence(SHORT nSequence)

Exe 0x6A6CF0-0x6A6E84 (404 B), ours 0x4E2090-0x4E21AB.
Same sequence table as TownStatic (1/5/17 seq3; 2/3/7 seq0; 4 seq2; 6 seq1;
8/10-15 -> 7 seq0; 9 seq4; default asserts line 3155), but every arm also
sets m_currentVidCellExtend = &m_g1VidCellExtend, the tail calls the virtual
ChangeDirection(m_currentBamDirection) (exe 0x6A6300, vtable 0x85AEC4 slot
0xC) before the random-frame GetSequenceLength/rand/FrameSet block, and
nSequence 1 calls the virtual DecrementFrame (exe 0x6A60E0).  Fixture:
this-shift +2, fake current cell, planted base as required for the clean
random condition; sets enumerate all 17 sequences, clean/dirty conditions,
non-zero and zero sequence lengths, and the four default-arm edges."""

import struct

CASE = {
    'name': 'CGameAnimationTypeAmbientStatic::SetSequence',
    'short': 'AmbientStatic::SetSequence',
    'exe': 0x6a6cf0,
    'ours': 'CGameAnimationTypeAmbientStatic::SetSequence',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeAmbientStatic',
    'this_size': 0x600,
    'members': (
        'm_currentVidCell',
        'm_currentVidCellBase',
        'm_currentVidCellExtend',
        'm_g1VidCellBase',
        'm_g1VidCellExtend',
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
        'chg_orig': 0x6a6300,
        'chg_ours': ('map', '?ChangeDirection@CGameAnimationTypeAmbientStatic@@UAEXF@Z'),
        'vtable_orig': 0x85aec4,
        'vtable_ours': ('map', '??_7CGameAnimationTypeAmbientStatic@@6B@'),
        'dec_orig': 0x6a60e0,
        'dec_ours': ('map', '?DecrementFrame@CGameAnimationTypeAmbientStatic@@UAEXXZ'),
    },
}

THIS_SIZE = 0x600

_CELL_MEMBERS = (
    'm_currentVidCell',
    'm_currentVidCellBase',
    'm_currentVidCellExtend',
    'm_g1VidCellBase',
    'm_g1VidCellExtend',
)

SETS = {
    's01-g1seq3': {'dir': 4, 'seq': 1},
    's02-dirty': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'seq': 2},
    's02-clean': {'dir': 4, 'bamseq': 0, 'base': 'm_g1VidCellBase', 'seq': 2},
    's02-dirty-len0': {'dir': 4, 'bamseq': 1, 'seqlen': 0, 'seq': 2},
    's03-dirty': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'seq': 3},
    's03-clean': {'dir': 4, 'bamseq': 0, 'base': 'm_g1VidCellBase', 'seq': 3},
    's03-dirty-len0': {'dir': 4, 'bamseq': 1, 'seqlen': 0, 'seq': 3},
    's04-g1seq2': {'dir': 4, 'seq': 4},
    's05-g1seq3': {'dir': 4, 'seq': 5},
    's06-clean': {'dir': 4, 'bamseq': 1, 'base': 'm_g1VidCellBase', 'seq': 6},
    's06-dirty': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'seq': 6},
    's06-dirty-len0': {'dir': 4, 'bamseq': 2, 'seqlen': 0, 'seq': 6},
    's07-dirty': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'seq': 7},
    's07-clean': {'dir': 4, 'bamseq': 0, 'base': 'm_g1VidCellBase', 'seq': 7},
    's07-dirty-len0': {'dir': 4, 'bamseq': 1, 'seqlen': 0, 'seq': 7},
    's08-remap7-clean': {'dir': 4, 'bamseq': 0, 'base': 'm_g1VidCellBase', 'seq': 8},
    's08-remap7-dirty': {'dir': 4, 'bamseq': 1, 'seqlen': 5, 'rand': 7, 'seq': 8},
    's09-g1seq4': {'dir': 4, 'seq': 9},
    's10-remap7-clean': {'dir': 4, 'bamseq': 0, 'base': 'm_g1VidCellBase', 'seq': 10},
    's10-remap7-dirty': {'dir': 4, 'bamseq': 1, 'seqlen': 5, 'rand': 7, 'seq': 10},
    's11-remap7-clean': {'dir': 4, 'bamseq': 0, 'base': 'm_g1VidCellBase', 'seq': 11},
    's11-remap7-dirty': {'dir': 4, 'bamseq': 1, 'seqlen': 5, 'rand': 7, 'seq': 11},
    's12-remap7-clean': {'dir': 4, 'bamseq': 0, 'base': 'm_g1VidCellBase', 'seq': 12},
    's12-remap7-dirty': {'dir': 4, 'bamseq': 1, 'seqlen': 5, 'rand': 7, 'seq': 12},
    's13-remap7-clean': {'dir': 4, 'bamseq': 0, 'base': 'm_g1VidCellBase', 'seq': 13},
    's13-remap7-dirty': {'dir': 4, 'bamseq': 1, 'seqlen': 5, 'rand': 7, 'seq': 13},
    's14-remap7-clean': {'dir': 4, 'bamseq': 0, 'base': 'm_g1VidCellBase', 'seq': 14},
    's14-remap7-dirty': {'dir': 4, 'bamseq': 1, 'seqlen': 5, 'rand': 7, 'seq': 14},
    's15-remap7-clean': {'dir': 4, 'bamseq': 0, 'base': 'm_g1VidCellBase', 'seq': 15},
    's15-remap7-dirty': {'dir': 4, 'bamseq': 1, 'seqlen': 5, 'rand': 7, 'seq': 15},
    's17-g1seq3': {'dir': 4, 'seq': 17},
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
