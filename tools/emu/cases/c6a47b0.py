"""0x6A47B0 CGameAnimationTypeFlying::SetSequence(SHORT nSequence)

Exe 0x6A47B0-0x6A48C4 (268 B), ours 0x4FAF60-0x4FB062.
Switch remaps the 11 non-stand sequences (1/4/5/6/8/11-15/17) to 7 and passes
2/3/7/9 unchanged; case 10 selects m_g1VidCellBase and draws one rand() byte
(not the frame) for m_currentBamSequence by the m_animationID & 0xF00 group:
0x000 -> rand()%3 != 0 ? 1 : 0, 0x100 -> %5, 0x200 -> %4, 0x300 -> %6,
0x400 -> 1; every other group and every default sequence asserts (line 1800 /
1805, UtilAssert 0x780C00, noreturn both sides).  Then the virtual
ChangeDirection(m_currentBamDirection) (vtable slot 0xC -> exe 0x6A3F60 stubbed)
and CVidCell::FrameSet(0) on m_currentVidCell; no DecrementFrame arm.
Fixture: this-shift +2 aligns all embedded CVidCell pointers, fake current
cell block, planted direction; level sets cover every sequence, both rand
outcomes per animation group, the 0x400 arm and both assert default groups."""

import struct

CASE = {
    'name': 'CGameAnimationTypeFlying::SetSequence',
    'short': 'Flying::SetSequence',
    'exe': 0x6a47b0,
    'ours': 'CGameAnimationTypeFlying::SetSequence',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeFlying',
    'this_size': 0x520,
    'members': (
        'm_currentVidCell',
        'm_currentVidCellBase',
        'm_g1VidCellBase',
        'm_currentBamSequence',
        'm_currentBamDirection',
        'm_animationID',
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
        'chg_orig': 0x6a3f60,
        'chg_ours': ('map', '?ChangeDirection@CGameAnimationTypeFlying@@UAEXF@Z'),
        'vtable_orig': 0x85ad1c,
        'vtable_ours': ('map', '??_7CGameAnimationTypeFlying@@6B@'),
    },
}

THIS_SIZE = 0x520

_CELL_MEMBERS = (
    'm_currentVidCell',
    'm_currentVidCellBase',
    'm_g1VidCellBase',
)

SETS = {
    's01-remap7': {'seq': 1},
    's02-pass': {'dir': 4, 'seq': 2},
    's03-pass': {'dir': 4, 'seq': 3},
    's04-remap7': {'seq': 4},
    's05-remap7': {'seq': 5},
    's06-remap7': {'seq': 6},
    's07-pass': {'dir': 4, 'seq': 7},
    's08-remap7': {'seq': 8},
    's09-pass': {'dir': 4, 'seq': 9},
    's11-remap7': {'seq': 11},
    's12-remap7': {'seq': 12},
    's13-remap7': {'seq': 13},
    's14-remap7': {'seq': 14},
    's15-remap7': {'seq': 15},
    's17-remap7': {'seq': 17},
    'd-zero': {'seq': 0},
    'd-16': {'seq': 16},
    'd-18': {'seq': 18},
    'd-neg': {'seq': -2},
    'seq10-a0': {'seq': 10, 'anim': 0, 'rand': 1, 'dir': 4},
    'seq10-a0z': {'seq': 10, 'anim': 0, 'rand': 0, 'dir': 4},
    'seq10-a100': {'seq': 10, 'anim': 256, 'rand': 4, 'dir': 4},
    'seq10-a100z': {'seq': 10, 'anim': 256, 'rand': 0, 'dir': 4},
    'seq10-a200': {'seq': 10, 'anim': 512, 'rand': 1, 'dir': 4},
    'seq10-a200z': {'seq': 10, 'anim': 512, 'rand': 0, 'dir': 4},
    'seq10-a300': {'seq': 10, 'anim': 768, 'rand': 1, 'dir': 4},
    'seq10-a300z': {'seq': 10, 'anim': 768, 'rand': 0, 'dir': 4},
    'seq10-a400': {'seq': 10, 'anim': 1024, 'rand': 0, 'dir': 4},
    'seq10-a500-assert': {'seq': 10, 'anim': 1280, 'rand': 0, 'dir': 4},
    'seq10-ab00-assert': {'seq': 10, 'anim': 2816, 'rand': 0, 'dir': 4},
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
    return m
