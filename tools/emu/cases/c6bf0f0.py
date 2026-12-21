"""0x6BF0F0 CGameAnimationTypeMonsterLayered::SetSequence(SHORT nSequence)

Exe 0x6BF0F0-0x6BF4B8, ours 0x5140D0-0x5144BE.
Starts m_renderWeapons = TRUE (dword +0xB36).  Switch: 1/5/17 -> g1, render
false, seq4; 2/3/7 cond (bamseq!=1 || base!=&g1) g1 seq1; 4 g1 seq3; 6 cond
(bamseq!=2 || base!=&g1) g1 seq2; 8 g2 seq2; 9 render false g1 seq5; 10 g1
seq0; 11 g2, melee!=0 ? seq2 : seq0, return 0; 12 g2, melee!=0 ? seq2 : seq1,
return 0; 13 g2, melee!=0 ? seq2 : rand()%2 (0 -> 0, 1 -> 1), return 0;
14/15 remap 7 then cond (bamseq!=2 || base!=&g1) g1 seq2; default asserts
line 14024.  Every arm with m_currentVidCellWeapon != NULL sets the g1 or g2
weapon base/extend pointer pair.  Tail virtual ChangeDirection (exe 0x6BDB20,
vtable 0x85B568 slot 0xC), random frame, FrameSet; if renderWeapons and
weapon != NULL and CResRef::GetResRef()->first-byte test passes, FrameSet on
the weapon (exe 0x78AA20 returns the resref pointer; ours IsValid BOOL stub
returns the same vstr pointer); virtual DecrementFrame (exe 0x6BD660) for
returned nSequence 1.  Fixture: this-shift +2, fake current/weapon cells,
vstr 'A' block, clean base g1; sets cover all 17 sequences, clean/dirty
conditions, len 0/non-zero, melee 0/1, rand 0/1, weapon null, weapon present
valid and IsValid-reject arms, plus four default edges."""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterLayered::SetSequence',
    'short': 'MonsterLayered::SetSequence',
    'exe': 0x6bf0f0,
    'ours': 'CGameAnimationTypeMonsterLayered::SetSequence',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterLayered',
    'this_size': 0xb50,
    'members': (
        'm_currentVidCell',
        'm_currentVidCellBase',
        'm_currentVidCellExtend',
        'm_g1VidCellBase',
        'm_g1VidCellExtend',
        'm_g2VidCellBase',
        'm_g2VidCellExtend',
        'm_currentVidCellWeapon',
        'm_currentVidCellWeaponBase',
        'm_currentVidCellWeaponExtend',
        'm_g1VidCellWeaponBase',
        'm_g1VidCellWeaponExtend',
        'm_g2VidCellWeaponBase',
        'm_g2VidCellWeaponExtend',
        'm_currentBamSequence',
        'm_currentBamDirection',
        'm_renderWeapons',
        'm_nMeleeWeaponReady',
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
        'chg_orig': 0x6bdb20,
        'chg_ours': ('map', '?ChangeDirection@CGameAnimationTypeMonsterLayered@@UAEXF@Z'),
        'vtable_orig': 0x85b568,
        'vtable_ours': ('map', '??_7CGameAnimationTypeMonsterLayered@@6B@'),
        'dec_orig': 0x6bd660,
        'dec_ours': ('map', '?DecrementFrame@CGameAnimationTypeMonsterLayered@@UAEXXZ'),
        'resref_orig': 0x78aa20,
        'resref_ours': ('map', '?IsValid@CResRef@@QBEHXZ'),
    },
}

THIS_SIZE = 0xb50

_CELL_MEMBERS = (
    'm_currentVidCell',
    'm_currentVidCellBase',
    'm_currentVidCellExtend',
    'm_g1VidCellBase',
    'm_g1VidCellExtend',
    'm_g2VidCellBase',
    'm_g2VidCellExtend',
    'm_currentVidCellWeapon',
    'm_currentVidCellWeaponBase',
    'm_currentVidCellWeaponExtend',
    'm_g1VidCellWeaponBase',
    'm_g1VidCellWeaponExtend',
    'm_g2VidCellWeaponBase',
    'm_g2VidCellWeaponExtend',
)

SETS = {
    's01-g1seq4-rw0': {'dir': 4, 'seq': 1},
    's01-wnull': {'dir': 4, 'wnull': 1, 'seq': 1},
    's02-clean': {'dir': 4, 'bamseq': 1, 'base': 'm_g1VidCellBase', 'seqlen': 5, 'rand': 7, 'seq': 2},
    's02-dirty': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'seq': 2},
    's02-dirty-len0': {'dir': 4, 'bamseq': 0, 'seqlen': 0, 'seq': 2},
    's02-wnull': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'wnull': 1, 'seq': 2},
    's03-clean': {'dir': 4, 'bamseq': 1, 'base': 'm_g1VidCellBase', 'seqlen': 5, 'rand': 7, 'seq': 3},
    's03-dirty': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'seq': 3},
    's03-dirty-len0': {'dir': 4, 'bamseq': 0, 'seqlen': 0, 'seq': 3},
    's03-wnull': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'wnull': 1, 'seq': 3},
    's04-g1seq3': {'dir': 4, 'seqlen': 5, 'rand': 7, 'bamseq': 0, 'seq': 4},
    's04-wv-invalid': {'dir': 4, 'wv': 0, 'seq': 4},
    's04-wnull': {'dir': 4, 'wnull': 1, 'seq': 4},
    's05-g1seq4-rw0': {'dir': 4, 'seq': 5},
    's05-wnull': {'dir': 4, 'wnull': 1, 'seq': 5},
    's06-clean': {'dir': 4, 'bamseq': 2, 'base': 'm_g1VidCellBase', 'seq': 6},
    's06-dirty': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'seq': 6},
    's06-dirty-len0': {'dir': 4, 'bamseq': 1, 'seqlen': 0, 'seq': 6},
    's07-clean': {'dir': 4, 'bamseq': 1, 'base': 'm_g1VidCellBase', 'seqlen': 5, 'rand': 7, 'seq': 7},
    's07-dirty': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'seq': 7},
    's07-dirty-len0': {'dir': 4, 'bamseq': 0, 'seqlen': 0, 'seq': 7},
    's07-wnull': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'wnull': 1, 'seq': 7},
    's08-g2seq2': {'dir': 4, 'seq': 8},
    's08-g2seq2-wv-invalid': {'dir': 4, 'wv': 0, 'seq': 8},
    's09-g1seq5-rw0': {'dir': 4, 'seq': 9},
    's10-g1seq0': {'dir': 4, 'seq': 10},
    's11-melee0-seq0': {'dir': 4, 'melee': 0, 'seq': 11},
    's11-melee1-seq2': {'dir': 4, 'melee': 1, 'seq': 11},
    's11-melee0-wnull': {'dir': 4, 'melee': 0, 'wnull': 1, 'seq': 11},
    's12-melee0-seq1': {'dir': 4, 'melee': 0, 'seq': 12},
    's12-melee1-seq2': {'dir': 4, 'melee': 1, 'seq': 12},
    's13-melee0-rand0-seq0': {'dir': 4, 'melee': 0, 'rand': 0, 'seq': 13},
    's13-melee0-rand1-seq1': {'dir': 4, 'melee': 0, 'rand': 1, 'seq': 13},
    's13-melee1-seq2': {'dir': 4, 'melee': 1, 'seq': 13},
    's14-remap7-clean': {'dir': 4, 'bamseq': 2, 'base': 'm_g1VidCellBase', 'seq': 14},
    's14-remap7-dirty': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'seq': 14},
    's15-remap7-clean': {'dir': 4, 'bamseq': 2, 'base': 'm_g1VidCellBase', 'seq': 15},
    's15-remap7-dirty': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'seq': 15},
    's17-g1seq4-rw0': {'dir': 4, 'seq': 17},
    's17-wnull': {'dir': 4, 'wnull': 1, 'seq': 17},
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
    weapon = blk_alloc(0x100)
    vstr = blk_alloc(16)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nSequence', b_seq, 4, 'val')])
    m.set_arg('nSequence', 0, pack('<i', inp['seq']))
    if 'vtable_' + side in addrs:
        m.set_this(0, pack('<I', addrs['vtable_' + side]))
    m.set_this(off['m_animationID'], _pv('<H', inp.get('anim', 0)))
    m.set_this(off['m_currentBamSequence'], _pv('<H', inp.get('bamseq', 0)))
    m.set_this(off['m_currentBamDirection'], _pv('<H', inp.get('dir', 1)))
    m.set_this(off['m_nMeleeWeaponReady'], _pv('<B', inp.get('melee', 0)))
    m.set_this(off['m_currentVidCell'], pack('<I', curcell))
    m.uc.mem_write(curcell + 0xC6, pack('<H', inp.get('cellseq', 1) & 0xFFFF))
    bsel = inp.get('base')
    if bsel:
        m.set_this(off['m_currentVidCellBase'], pack('<I', this + off[bsel]))
    m.set_this(off['m_currentVidCellWeapon'], pack('<I', 0 if inp.get('wnull', 0) else weapon))
    m.uc.mem_write(vstr, b'A\0')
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
    m.add_stub({'name': 'CResRef::IsValid', 'kind': 'code',
                'addr': addrs['resref_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'ret_by_ecx': {weapon + 0xac: {'ret': vstr if inp.get('wv', 0) else 0}},
                'default': {'ret': 0}})
    return m
