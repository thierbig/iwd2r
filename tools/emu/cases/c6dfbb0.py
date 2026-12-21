"""0x6DFBB0 CGameAnimationTypeCharacterOld::SetSequence(SHORT nSequence)

Exe 0x6DFBB0-0x6E03A9 (2041 B), ours 0x4F8170-...; starts m_renderWeapons = 1
and m_renderHelmet = 1 (dwords +0x349C/+0x34A0).  The exe preloads
ChangeDirection's argument as m_currentBamDirection & 0xFE (low byte, bit 0
cleared; arm entry 0x6DFBBA-0x6DFBE1) for every arm except case 10, which
spills raw m_currentBamDirection low word from EAX (0x6E02B5) -- an odd
direction probes that.
Switch: 1/5/17 g1 base/ext + g1 shadow, render flags 0, seq6; 2 ca base/ext
+ shadow, renderWeapons 0, helmet ca base/ext when present, rand()%4 -> 1/3/5/7;
3 same -> rand()%4 -> 0/2/4/6; 4 g1 + shadow, weapon/shield/helmet g1 pairs
when present, seq5; 6 cond (bamseq!=2 || base!=&g1) + g1 + shadow + gear, seq2;
7/14/15 remap nSequence 7, g1 + shadow + weapon/helmet pairs; low weaponCode
(byte & 0xE0 == 0): cond (bamseq!=1), seq1 and shield pair; high weaponCode:
cond (bamseq!=3), seq3 and UTIL_ASSERT(m_currentVidCellShield == NULL) (assert
terminates both sides); 8 a1 + shadow + gear, seq = weaponCode==3 ? 1 : 0;
9 g1 + shadow, render flags 0, seq7; 10 g1 base only, seq0; 11/12/13 a1/a2/a3
+ shadow + gear, seq0 return 0; default asserts line 24321.
Tail virtual ChangeDirection (exe 0x6D4A30, vtable 0x85B8B8 slot 0xC); random
frame via GetSequenceLength/rand when cond; FrameSet on body and shadow;
if renderWeapons && weapon != NULL && IsValid (exe 0x78AA20 / ours IsValid,
vstr 'A' block) FrameSet weapon; if renderHelmet && helmet != NULL FrameSet
helmet; virtual DecrementFrame (exe 0x6DD940) for returned nSeq 1.
Fixture: this-shift +4 aligns every embedded body/shadow/gear cell; fake
cells for current body, shadow, weapon, shield, helmet; clean base g1.
Sets: all 17 sequences, all four rand picks each for seq 2/3, helmet
present/null, gear present/null mixes, both weaponCode quadrants and the
assert arm, clean/dirty random frame with len 0/5, IsValid true/false,
defaults 0/16/18/negative, and odd-direction probes for seq 4 and 10."""

import struct

CASE = {
    'name': 'CGameAnimationTypeCharacterOld::SetSequence',
    'short': 'CharacterOld::SetSequence',
    'exe': 0x6dfbb0,
    'ours': 'CGameAnimationTypeCharacterOld::SetSequence',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeCharacterOld',
    'this_size': 0x34c0,
    'members': (
        'm_currentVidCell',
        'm_currentVidCellBase',
        'm_currentVidCellExtend',
        'm_currentVidCellWeapon',
        'm_currentVidCellWeaponBase',
        'm_currentVidCellWeaponExtend',
        'm_currentVidCellShield',
        'm_currentVidCellShieldBase',
        'm_currentVidCellShieldExtend',
        'm_currentVidCellHelmet',
        'm_currentVidCellHelmetBase',
        'm_currentVidCellHelmetExtend',
        'm_currentVidCellShadow',
        'm_currentVidCellShadowBase',
        'm_currentVidCellShadowExtend',
        'm_g1VidCellBase',
        'm_g1VidCellExtend',
        'm_caVidCellBase',
        'm_caVidCellExtend',
        'm_a1VidCellBase',
        'm_a1VidCellExtend',
        'm_a2VidCellBase',
        'm_a2VidCellExtend',
        'm_a3VidCellBase',
        'm_a3VidCellExtend',
        'm_g1VidCellWeaponBase',
        'm_g1VidCellWeaponExtend',
        'm_a1VidCellWeaponBase',
        'm_a1VidCellWeaponExtend',
        'm_a2VidCellWeaponBase',
        'm_a2VidCellWeaponExtend',
        'm_a3VidCellWeaponBase',
        'm_a3VidCellWeaponExtend',
        'm_g1VidCellShieldBase',
        'm_g1VidCellShieldExtend',
        'm_a1VidCellShieldBase',
        'm_a1VidCellShieldExtend',
        'm_a2VidCellShieldBase',
        'm_a2VidCellShieldExtend',
        'm_a3VidCellShieldBase',
        'm_a3VidCellShieldExtend',
        'm_g1VidCellHelmetBase',
        'm_g1VidCellHelmetExtend',
        'm_caVidCellHelmetBase',
        'm_caVidCellHelmetExtend',
        'm_a1VidCellHelmetBase',
        'm_a1VidCellHelmetExtend',
        'm_a2VidCellHelmetBase',
        'm_a2VidCellHelmetExtend',
        'm_a3VidCellHelmetBase',
        'm_a3VidCellHelmetExtend',
        'm_g1VidCellShadowBase',
        'm_g1VidCellShadowExtend',
        'm_caVidCellShadowBase',
        'm_caVidCellShadowExtend',
        'm_a1VidCellShadowBase',
        'm_a1VidCellShadowExtend',
        'm_a2VidCellShadowBase',
        'm_a2VidCellShadowExtend',
        'm_a3VidCellShadowBase',
        'm_a3VidCellShadowExtend',
        'm_currentBamSequence',
        'm_currentBamDirection',
        'm_renderWeapons',
        'm_renderHelmet',
        'm_weaponCode',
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
        'chg_orig': 0x6d4a30,
        'chg_ours': ('map', '?ChangeDirection@CGameAnimationTypeCharacterOld@@UAEXF@Z'),
        'vtable_orig': 0x85b8b8,
        'vtable_ours': ('map', '??_7CGameAnimationTypeCharacterOld@@6B@'),
        'dec_orig': 0x6dd940,
        'dec_ours': ('map', '?DecrementFrame@CGameAnimationTypeCharacterOld@@UAEXXZ'),
        'resref_orig': 0x78aa20,
        'resref_ours': ('map', '?IsValid@CResRef@@QBEHXZ'),
    },
}

THIS_SIZE = 0x34c0

_CELL_MEMBERS = (
    'm_currentVidCell',
    'm_currentVidCellBase',
    'm_currentVidCellExtend',
    'm_currentVidCellShadow',
    'm_currentVidCellShadowBase',
    'm_currentVidCellShadowExtend',
    'm_currentVidCellWeapon',
    'm_currentVidCellWeaponBase',
    'm_currentVidCellWeaponExtend',
    'm_currentVidCellShield',
    'm_currentVidCellShieldBase',
    'm_currentVidCellShieldExtend',
    'm_currentVidCellHelmet',
    'm_currentVidCellHelmetBase',
    'm_currentVidCellHelmetExtend',
    'm_g1VidCellBase',
    'm_g1VidCellExtend',
    'm_caVidCellBase',
    'm_caVidCellExtend',
    'm_a1VidCellBase',
    'm_a1VidCellExtend',
    'm_a2VidCellBase',
    'm_a2VidCellExtend',
    'm_a3VidCellBase',
    'm_a3VidCellExtend',
)

SETS = {
    's01-g1seq6': {'seq': 1, 'dir': 4},
    's05-g1seq6': {'seq': 5, 'dir': 4},
    's17-g1seq6': {'seq': 17, 'dir': 4},
    's02-rand0': {'seq': 2, 'dir': 4, 'rand': 0},
    's02-rand1': {'seq': 2, 'dir': 4, 'rand': 1},
    's02-rand2': {'seq': 2, 'dir': 4, 'rand': 2},
    's02-rand3': {'seq': 2, 'dir': 4, 'rand': 3},
    's02-rand3-helmet-null': {'seq': 2, 'dir': 4, 'rand': 3, 'hnull': 1},
    's03-rand0': {'seq': 3, 'dir': 4, 'rand': 0},
    's03-rand1': {'seq': 3, 'dir': 4, 'rand': 1},
    's03-rand2': {'seq': 3, 'dir': 4, 'rand': 2},
    's03-rand3': {'seq': 3, 'dir': 4, 'rand': 3},
    's03-rand2-helmet-null': {'seq': 3, 'dir': 4, 'rand': 2, 'hnull': 1},
    's04-all-present': {'seq': 4, 'dir': 4},
    's04-all-null': {'seq': 4, 'dir': 4, 'wnull': 1, 'snull': 1, 'hnull': 1},
    's04-mixed': {'seq': 4, 'dir': 4, 'wnull': 0, 'snull': 1, 'hnull': 0},
    's06-clean-len5': {'seq': 6, 'dir': 4, 'bamseq': 2, 'base': 'm_g1VidCellBase', 'seqlen': 5, 'rand': 7},
    's06-dirty-len5': {'seq': 6, 'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7},
    's06-dirty-len0': {'seq': 6, 'dir': 4, 'bamseq': 1, 'seqlen': 0},
    's06-clean-all-null': {'seq': 6, 'dir': 4, 'bamseq': 2, 'base': 'm_g1VidCellBase', 'wnull': 1, 'snull': 1, 'hnull': 1},
    's07-low-clean-len5': {'seq': 7, 'dir': 4, 'bamseq': 1, 'base': 'm_g1VidCellBase', 'seqlen': 5, 'rand': 7},
    's07-low-dirty-len5': {'seq': 7, 'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7},
    's07-low-dirty-len0': {'seq': 7, 'dir': 4, 'bamseq': 2, 'seqlen': 0},
    's07-low-all-null': {'seq': 7, 'dir': 4, 'wnull': 1, 'snull': 1, 'hnull': 1},
    's07-low-shield-null': {'seq': 7, 'dir': 4, 'snull': 1},
    's14-low-clean-len5': {'seq': 14, 'dir': 4, 'bamseq': 1, 'base': 'm_g1VidCellBase', 'seqlen': 5, 'rand': 7},
    's14-low-dirty-len5': {'seq': 14, 'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7},
    's14-low-dirty-len0': {'seq': 14, 'dir': 4, 'bamseq': 2, 'seqlen': 0},
    's14-low-all-null': {'seq': 14, 'dir': 4, 'wnull': 1, 'snull': 1, 'hnull': 1},
    's14-low-shield-null': {'seq': 14, 'dir': 4, 'snull': 1},
    's15-low-clean-len5': {'seq': 15, 'dir': 4, 'bamseq': 1, 'base': 'm_g1VidCellBase', 'seqlen': 5, 'rand': 7},
    's15-low-dirty-len5': {'seq': 15, 'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7},
    's15-low-dirty-len0': {'seq': 15, 'dir': 4, 'bamseq': 2, 'seqlen': 0},
    's15-low-all-null': {'seq': 15, 'dir': 4, 'wnull': 1, 'snull': 1, 'hnull': 1},
    's15-low-shield-null': {'seq': 15, 'dir': 4, 'snull': 1},
    's07-high-clean': {'seq': 7, 'dir': 4, 'wcode': 32, 'snull': 1, 'bamseq': 3, 'base': 'm_g1VidCellBase'},
    's07-high-dirty': {'seq': 7, 'dir': 4, 'wcode': 32, 'snull': 1, 'bamseq': 0, 'seqlen': 5, 'rand': 7},
    's14-high': {'seq': 14, 'dir': 4, 'wcode': 128, 'snull': 1},
    's07-high-shield-present-assert': {'seq': 7, 'dir': 4, 'wcode': 32, 'snull': 0},
    's08-wcode3-seq1': {'seq': 8, 'dir': 4, 'wcode': 3},
    's08-wcode0-seq0': {'seq': 8, 'dir': 4, 'wcode': 0},
    's08-wcode3-all-null': {'seq': 8, 'dir': 4, 'wcode': 3, 'wnull': 1, 'snull': 1, 'hnull': 1},
    's09-g1seq7-rw0': {'seq': 9, 'dir': 4},
    's09-wv-invalid': {'seq': 9, 'dir': 4, 'wv': 0},
    's09-all-null': {'seq': 9, 'dir': 4, 'wnull': 1, 'snull': 1, 'hnull': 1},
    's10-g1seq0': {'seq': 10, 'dir': 4},
    's10-wv-invalid': {'seq': 10, 'dir': 4, 'wv': 0},
    's10-all-null': {'seq': 10, 'dir': 4, 'wnull': 1, 'snull': 1, 'hnull': 1},
    's11-all-present': {'seq': 11, 'dir': 4},
    's11-all-null': {'seq': 11, 'dir': 4, 'wnull': 1, 'snull': 1, 'hnull': 1},
    's12-all-present': {'seq': 12, 'dir': 4},
    's12-all-null': {'seq': 12, 'dir': 4, 'wnull': 1, 'snull': 1, 'hnull': 1},
    's13-all-present': {'seq': 13, 'dir': 4},
    's13-all-null': {'seq': 13, 'dir': 4, 'wnull': 1, 'snull': 1, 'hnull': 1},
    's11-wv-invalid': {'seq': 11, 'dir': 4, 'wv': 0},
    'd-zero': {'seq': 0, 'dir': 4},
    'd-16': {'seq': 16, 'dir': 4},
    'd-18': {'seq': 18, 'dir': 4},
    'd-neg': {'seq': -2, 'dir': 4},
    'odd-dir5-s04': {'seq': 4, 'dir': 5},
    'odd-dir5-s10': {'seq': 10, 'dir': 5},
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
    shield = blk_alloc(0x100)
    helmet = blk_alloc(0x100)
    shadow = blk_alloc(0x100)
    vstr = blk_alloc(16)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nSequence', b_seq, 4, 'val')])
    m.set_arg('nSequence', 0, pack('<i', inp['seq']))
    if 'vtable_' + side in addrs:
        m.set_this(0, pack('<I', addrs['vtable_' + side]))
    m.set_this(off['m_animationID'], _pv('<H', inp.get('anim', 0)))
    m.set_this(off['m_currentBamSequence'], _pv('<H', inp.get('bamseq', 0)))
    m.set_this(off['m_currentBamDirection'], _pv('<H', inp.get('dir', 1)))
    m.set_this(off['m_weaponCode'], _pv('<B', inp.get('wcode', 0)))
    m.set_this(off['m_renderWeapons'], _pv('<I', inp.get('rw', 0)))
    m.set_this(off['m_renderHelmet'], _pv('<I', inp.get('rh', 0)))
    m.set_this(off['m_currentVidCell'], pack('<I', curcell))
    m.uc.mem_write(curcell + 0xC6, pack('<H', inp.get('cellseq', 1) & 0xFFFF))
    bsel = inp.get('base')
    if bsel:
        m.set_this(off['m_currentVidCellBase'], pack('<I', this + off[bsel]))
    m.set_this(off['m_currentVidCellWeapon'], pack('<I', 0 if inp.get('wnull', 0) else weapon))
    m.set_this(off['m_currentVidCellShield'], pack('<I', 0 if inp.get('snull', 0) else shield))
    m.set_this(off['m_currentVidCellHelmet'], pack('<I', 0 if inp.get('hnull', 0) else helmet))
    m.set_this(off['m_currentVidCellShadow'], pack('<I', shadow))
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
