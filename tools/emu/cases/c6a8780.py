"""0x6A8780 CGameAnimationTypeAmbient::SetSequence(SHORT nSequence)

Exe 0x6A8780-0x6A8A0A (??), ours 0x4E0A60-0x4E0BA8.
Top gate: m_listType == 2 (CGAMEOBJECT_LIST_FLIGHT, char at +0x5F6) and
nSequence != 10 remaps nSequence to 7 before the switch.  Switch: 1/5/17 g1
seq4; 2/3/7 cond (bamseq!=1 || base!=&g1) g1 seq1; 4 g1 seq3; 6 cond
(bamseq!=2 || base!=&g1) g1 seq2; 8/11-15 -> 7 then 2/3/7 body g1 seq1; 9 g1
seq5; 10 g1 seq0; default asserts line 4312.  Tail ChangeDirection virtual
(exe 0x6A7A10, vtable 0x85AF98 slot 0xC), random-frame GetSequenceLength/rand
when condition true, FrameSet, virtual DecrementFrame (exe 0x6A77E0) when
nSequence == 1.  Fixture: this-shift +2, planted listtype default 0 with
listtype=2 arms on several sequences (including 10 which stays), clean/dirty
conditions, non-zero and zero lengths."""

import struct

CASE = {
    'name': 'CGameAnimationTypeAmbient::SetSequence',
    'short': 'Ambient::SetSequence',
    'exe': 0x6a8780,
    'ours': 'CGameAnimationTypeAmbient::SetSequence',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeAmbient',
    'this_size': 0x600,
    'members': (
        'm_currentVidCell',
        'm_currentVidCellBase',
        'm_currentVidCellExtend',
        'm_g1VidCellBase',
        'm_g1VidCellExtend',
        'm_currentBamSequence',
        'm_currentBamDirection',
        'm_listType',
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
        'chg_orig': 0x6a7a10,
        'chg_ours': ('map', '?ChangeDirection@CGameAnimationTypeAmbient@@UAEXF@Z'),
        'vtable_orig': 0x85af98,
        'vtable_ours': ('map', '??_7CGameAnimationTypeAmbient@@6B@'),
        'dec_orig': 0x6a77e0,
        'dec_ours': ('map', '?DecrementFrame@CGameAnimationTypeAmbient@@UAEXXZ'),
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
    's01-g1seq4': {'dir': 4, 'seq': 1},
    's01-flight-remap': {'dir': 4, 'listtype': 2, 'seq': 1},
    's02-dirty': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'seq': 2},
    's02-clean': {'dir': 4, 'bamseq': 1, 'base': 'm_g1VidCellBase', 'seq': 2},
    's02-dirty-len0': {'dir': 4, 'bamseq': 0, 'seqlen': 0, 'seq': 2},
    's02-flight-remap': {'dir': 4, 'listtype': 2, 'seq': 2},
    's03-dirty': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'seq': 3},
    's03-clean': {'dir': 4, 'bamseq': 1, 'base': 'm_g1VidCellBase', 'seq': 3},
    's03-dirty-len0': {'dir': 4, 'bamseq': 0, 'seqlen': 0, 'seq': 3},
    's03-flight-remap': {'dir': 4, 'listtype': 2, 'seq': 3},
    's04-g1seq3': {'dir': 4, 'seq': 4},
    's05-g1seq4': {'dir': 4, 'seq': 5},
    's05-flight-remap': {'dir': 4, 'listtype': 2, 'seq': 5},
    's06-clean': {'dir': 4, 'bamseq': 2, 'base': 'm_g1VidCellBase', 'seq': 6},
    's06-dirty': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'seq': 6},
    's06-dirty-len0': {'dir': 4, 'bamseq': 1, 'seqlen': 0, 'seq': 6},
    's07-dirty': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'seq': 7},
    's07-clean': {'dir': 4, 'bamseq': 1, 'base': 'm_g1VidCellBase', 'seq': 7},
    's07-dirty-len0': {'dir': 4, 'bamseq': 0, 'seqlen': 0, 'seq': 7},
    's07-flight-remap': {'dir': 4, 'listtype': 2, 'seq': 7},
    's08-remap7-dirty': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'seq': 8},
    's08-remap7-clean': {'dir': 4, 'bamseq': 1, 'base': 'm_g1VidCellBase', 'seq': 8},
    's08-flight-remap': {'dir': 4, 'listtype': 2, 'seq': 8},
    's09-g1seq5': {'dir': 4, 'seq': 9},
    's10-g1seq0': {'dir': 4, 'seq': 10},
    's10-flight-keeps10': {'dir': 4, 'listtype': 2, 'seq': 10},
    's11-remap7-dirty': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'seq': 11},
    's11-remap7-clean': {'dir': 4, 'bamseq': 1, 'base': 'm_g1VidCellBase', 'seq': 11},
    's11-flight-remap': {'dir': 4, 'listtype': 2, 'seq': 11},
    's12-remap7-dirty': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'seq': 12},
    's12-remap7-clean': {'dir': 4, 'bamseq': 1, 'base': 'm_g1VidCellBase', 'seq': 12},
    's12-flight-remap': {'dir': 4, 'listtype': 2, 'seq': 12},
    's13-remap7-dirty': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'seq': 13},
    's13-remap7-clean': {'dir': 4, 'bamseq': 1, 'base': 'm_g1VidCellBase', 'seq': 13},
    's13-flight-remap': {'dir': 4, 'listtype': 2, 'seq': 13},
    's14-remap7-dirty': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'seq': 14},
    's14-remap7-clean': {'dir': 4, 'bamseq': 1, 'base': 'm_g1VidCellBase', 'seq': 14},
    's14-flight-remap': {'dir': 4, 'listtype': 2, 'seq': 14},
    's15-remap7-dirty': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'seq': 15},
    's15-remap7-clean': {'dir': 4, 'bamseq': 1, 'base': 'm_g1VidCellBase', 'seq': 15},
    's15-flight-remap': {'dir': 4, 'listtype': 2, 'seq': 15},
    's17-g1seq4': {'dir': 4, 'seq': 17},
    's17-flight-remap': {'dir': 4, 'listtype': 2, 'seq': 17},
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
    m.set_this(off['m_listType'], _pv('<B', inp.get('listtype', 0)))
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
