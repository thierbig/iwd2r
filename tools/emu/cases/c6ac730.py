"""0x6AC730 CGameAnimationTypeMonster::SetSequence(SHORT nSequence)

Exe 0x6AC730-0x6ADA23 (4851 B), ours 0x4FE660-0x4FEAD2 after the fixes.
Starts m_renderWeapons = TRUE (+0x88E).  Switch: 1/5/17 render false g1 seq4
split '4' "G1"; 2 render false g2 seq6 split '6' "G2"; 3 render false g2 seq5
split '6' "G2"; 4 g1, weapon g1 pair when weapon present, seq3 split '3' "G1";
6 cond (bamseq!=2 || base!=&g1) g1, weapon g1, seq2 split '2' "G1";
7/14/15 (14/15 remap 7) cond (bamseq!=1 || base!=&g1) g1, weapon g1, seq1
split '\0' "G1"; 8 g2, weapon g2, seq = m_currentShootSequence, split char =
m_currentShootSplit, resref "G2"+char; 9 render false g1 seq5 split '5' "G1";
10 g1, weapon g1, seq0 split '1' "G1"; 11 g2, weapon g2, seq0 split '\0'
"G2"; 12/13 g2, weapon g2, seq1/seq2, split '1'/'2' "G2"; default asserts
line 6437.
FINDINGS fixed in this change: (a) our port was missing switch cases 8-13
entirely -- they fell to the default assert; (b) in cases 4, 6, 7/14/15 our
port wrote m_currentVidCellWeapon = &m_g?VidCellWeaponBase (0x5E2) where the
exe writes m_currentVidCellWeaponBase (0x5E6) after testing
m_currentVidCellWeapon != NULL (exe disasm 0x6AC77B/0x6AC93B/0x6ACA4B/
0x6ACEDF/0x6AD1CC/0x6AD3BB/0x6AD578/0x6AD85D).  (c) the new cases 8-13 use
the same WeaponBase update and the split-BAM SetResRef chain.
Split-BAM path: exe inlines CVidCell::SetResRef through CString/CResRef
helpers + CResHelper<CResCell/CResCellHeader>::SetResRef; ours calls the same
CString/CResRef compat helpers and CVidCell::SetResRef.  All of these are
inline_ok stubs; exe CResRef::operator== stub returns 1 so the resource-request
block is skipped and the only unpaired exe write is cell+0xD6 = 0
(m_bDoubleSize FALSE) -> final state equal, write sequence differs
(EQUAL(state,layout)).
Tail virtual ChangeDirection (exe 0x6AB3F0, vtable 0x85B06C slot 0xC);
random frame via GetSequenceLength/rand when cond fires; FrameSet body; if
renderWeapons && weapon != NULL FrameSet weapon; virtual DecrementFrame (exe
0x6AB0B0) for returned nSeq 1; returns nSequence.
Fixture: this-shift +2 aligns embedded g1/g2 cells and weapon bases; fake
current/weapon cells; clean base g1.  Sets cover all 17 sequences + defaults
non-split, clean/dirty/len0 random conditions, weapon null/present, case 8
shoot-sequence values, split sets for every distinct split arm including case
8 with a non-zero m_currentShootSplit """

import struct

CASE = {
    'name': 'CGameAnimationTypeMonster::SetSequence',
    'short': 'Monster::SetSequence',
    'exe': 0x6ac730,
    'ours': 'CGameAnimationTypeMonster::SetSequence',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonster',
    'this_size': 0x8b0,
    'members': (
        'm_currentVidCell',
        'm_currentVidCellBase',
        'm_g1VidCellBase',
        'm_g2VidCellBase',
        'm_currentVidCellWeapon',
        'm_currentVidCellWeaponBase',
        'm_g1VidCellWeaponBase',
        'm_g2VidCellWeaponBase',
        'm_currentBamSequence',
        'm_currentBamDirection',
        'm_currentShootSequence',
        'm_currentShootSplit',
        'm_renderWeapons',
        'm_bSplitBams',
        'm_splitBamChar',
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
        'x_pbd_orig': 0x7fce63,
        'x_pbd_ours': ('map', '??H@YA?AVCString@@ABV0@PBD@Z'),
        'x_d_orig': 0x7fa83c,
        'x_d_ours': ('map', '??H@YA?AVCString@@ABV0@D@Z'),
        'x_cc_orig': 0x7fcdfd,
        'x_cc_ours': ('map', '??H@YA?AVCString@@ABV0@0@Z'),
        'x_eqd_orig': 0x7fa827,
        'x_eqd_ours': ('map', '??4CString@@QAEAAV0@D@Z'),
        'x_ctor_orig': 0x78a970,
        'x_ctor_ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
        'x_eq_orig': 0x40f940,
        'x_cell_orig': 0x4428a0,
        'x_bah_orig': 0x442990,
        'x_dtor_orig': 0x7fcc1a,
        'x_dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'x_srr_ours': ('map', '?SetResRef@CVidCell@@QAEXABVCResRef@@HHH@Z'),
        'chg_orig': 0x6ab3f0,
        'chg_ours': ('map', '?ChangeDirection@CGameAnimationTypeMonster@@UAEXF@Z'),
        'vtable_orig': 0x85b06c,
        'vtable_ours': ('map', '??_7CGameAnimationTypeMonster@@6B@'),
        'dec_orig': 0x6ab0b0,
        'dec_ours': ('map', '?DecrementFrame@CGameAnimationTypeMonster@@UAEXXZ'),
    },
}

THIS_SIZE = 0x8b0

_CELL_MEMBERS = (
    'm_currentVidCell',
    'm_currentVidCellBase',
    'm_g1VidCellBase',
    'm_g2VidCellBase',
    'm_currentVidCellWeapon',
    'm_currentVidCellWeaponBase',
    'm_g1VidCellWeaponBase',
    'm_g2VidCellWeaponBase',
)

SETS = {
    's01': {'seq': 1, 'dir': 4},
    's02': {'seq': 2, 'dir': 4},
    's03': {'seq': 3, 'dir': 4},
    's04': {'seq': 4, 'dir': 4},
    's05': {'seq': 5, 'dir': 4},
    's06-clean-len5': {'seq': 6, 'dir': 4, 'bamseq': 2, 'base': 'm_g1VidCellBase', 'seqlen': 5, 'rand': 7},
    's06-dirty-len5': {'seq': 6, 'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7},
    's06-dirty-len0': {'seq': 6, 'dir': 4, 'bamseq': 1, 'seqlen': 0},
    's07-clean-len5': {'seq': 7, 'dir': 4, 'bamseq': 1, 'base': 'm_g1VidCellBase', 'seqlen': 5, 'rand': 7},
    's07-dirty-len5': {'seq': 7, 'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7},
    's07-dirty-len0': {'seq': 7, 'dir': 4, 'bamseq': 2, 'seqlen': 0},
    's08-shoot5': {'seq': 8, 'dir': 4, 'shoot': 5},
    's08-shoot0': {'seq': 8, 'dir': 4, 'shoot': 0},
    's09': {'seq': 9, 'dir': 4},
    's10': {'seq': 10, 'dir': 4},
    's11': {'seq': 11, 'dir': 4},
    's12': {'seq': 12, 'dir': 4},
    's13': {'seq': 13, 'dir': 4},
    's14-clean-len5': {'seq': 14, 'dir': 4, 'bamseq': 1, 'base': 'm_g1VidCellBase', 'seqlen': 5, 'rand': 7},
    's14-dirty-len5': {'seq': 14, 'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7},
    's14-dirty-len0': {'seq': 14, 'dir': 4, 'bamseq': 2, 'seqlen': 0},
    's15-clean-len5': {'seq': 15, 'dir': 4, 'bamseq': 1, 'base': 'm_g1VidCellBase', 'seqlen': 5, 'rand': 7},
    's15-dirty-len5': {'seq': 15, 'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7},
    's15-dirty-len0': {'seq': 15, 'dir': 4, 'bamseq': 2, 'seqlen': 0},
    's16': {'seq': 16, 'dir': 4},
    's17': {'seq': 17, 'dir': 4},
    'd-zero': {'seq': 0, 'dir': 4},
    'd-16': {'seq': 16, 'dir': 4},
    'd-18': {'seq': 18, 'dir': 4},
    'd-neg': {'seq': -2, 'dir': 4},
    's04-wnull': {'seq': 4, 'dir': 4, 'wnull': 1},
    's06-wnull': {'seq': 6, 'dir': 4, 'wnull': 1, 'bamseq': 0, 'seqlen': 5, 'rand': 7},
    's09-wnull': {'seq': 9, 'dir': 4, 'wnull': 1},
    'split-s01': {'seq': 1, 'dir': 4, 'split': 1, 'wnull': 1},
    'split-s02': {'seq': 2, 'dir': 4, 'split': 1, 'wnull': 1},
    'split-s03': {'seq': 3, 'dir': 4, 'split': 1, 'wnull': 1},
    'split-s04': {'seq': 4, 'dir': 4, 'split': 1, 'wnull': 1},
    'split-s06': {'seq': 6, 'dir': 4, 'split': 1, 'wnull': 1},
    'split-s07': {'seq': 7, 'dir': 4, 'split': 1, 'wnull': 1},
    'split-s08': {'seq': 8, 'dir': 4, 'split': 1, 'wnull': 1, 'shoot': 5, 'shootsplit': 55},
    'split-s09': {'seq': 9, 'dir': 4, 'split': 1, 'wnull': 1},
    'split-s10': {'seq': 10, 'dir': 4, 'split': 1, 'wnull': 1},
    'split-s11': {'seq': 11, 'dir': 4, 'split': 1, 'wnull': 1},
    'split-s12': {'seq': 12, 'dir': 4, 'split': 1, 'wnull': 1},
    'split-s13': {'seq': 13, 'dir': 4, 'split': 1, 'wnull': 1},
    'split-s14': {'seq': 14, 'dir': 4, 'split': 1, 'wnull': 1},
    'split-s15': {'seq': 15, 'dir': 4, 'split': 1, 'wnull': 1},
    'split-s17': {'seq': 17, 'dir': 4, 'split': 1, 'wnull': 1},
    'split-s01-weapon': {'seq': 1, 'dir': 4, 'split': 1, 'wnull': 0},
    'split-s08-shoot0': {'seq': 8, 'dir': 4, 'split': 1, 'shoot': 0, 'shootsplit': 0},
    'split-s06-len0': {'seq': 6, 'dir': 4, 'split': 1, 'bamseq': 1, 'seqlen': 0},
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
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nSequence', b_seq, 4, 'val')])
    m.set_arg('nSequence', 0, pack('<i', inp['seq']))
    if 'vtable_' + side in addrs:
        m.set_this(0, pack('<I', addrs['vtable_' + side]))
    m.set_this(off['m_animationID'], _pv('<H', inp.get('anim', 0)))
    m.set_this(off['m_currentBamSequence'], _pv('<H', inp.get('bamseq', 0)))
    m.set_this(off['m_currentBamDirection'], _pv('<H', inp.get('dir', 1)))
    m.set_this(off['m_bSplitBams'], _pv('<I', inp.get('split', 0)))
    m.set_this(off['m_currentShootSequence'], _pv('<H', inp.get('shoot', 0)))
    m.set_this(off['m_currentShootSplit'], _pv('<B', inp.get('shootsplit', 0)))
    m.set_this(off['m_currentVidCell'], pack('<I', curcell))
    m.uc.mem_write(curcell + 0xC6, pack('<H', inp.get('cellseq', 1) & 0xFFFF))
    bsel = inp.get('base')
    if bsel:
        m.set_this(off['m_currentVidCellBase'], pack('<I', this + off[bsel]))
    m.set_this(off['m_currentVidCellWeapon'], pack('<I', 0 if inp.get('wnull', 0) else weapon))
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
    m.add_stub({'name': 'CString::operator+(const CString&,const char*)', 'kind': 'code',
                'addr': addrs['x_pbd' + '_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 12 if side == 'orig' else 0, 'inline_ok': True,
                'ret': 'arg0', 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::operator+(const CString&,char)', 'kind': 'code',
                'addr': addrs['x_d' + '_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 12 if side == 'orig' else 0, 'inline_ok': True,
                'ret': 'arg0', 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::operator+(const CString&,const CString&)', 'kind': 'code',
                'addr': addrs['x_cc' + '_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 12 if side == 'orig' else 0, 'inline_ok': True,
                'ret': 'arg0', 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::operator=(char)', 'kind': 'code',
                'addr': addrs['x_eqd' + '_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True,
                'ret': 'ecx', 'default': {'ret': 0}})
    m.add_stub({'name': 'CResRef::CResRef(const CString&)', 'kind': 'code',
                'addr': addrs['x_ctor' + '_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True,
                'ret': 'ecx', 'default': {'ret': 0}})
    if side == 'orig':
        m.add_stub({'name': 'CResRef::operator==(const CResRef&)', 'kind': 'code',
                    'addr': addrs['x_eq_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 1}})
    if side == 'orig':
        m.add_stub({'name': 'CResHelper<CResCell>::SetResRef', 'kind': 'code',
                    'addr': addrs['x_cell_orig'], 'conv': 'thiscall',
                    'nargs': 3, 'pop': 12, 'inline_ok': True,
                    'default': {'ret': 0}})
    if side == 'orig':
        m.add_stub({'name': 'CResHelper<CResCellHeader>::SetResRef', 'kind': 'code',
                    'addr': addrs['x_bah_orig'], 'conv': 'thiscall',
                    'nargs': 3, 'pop': 12, 'inline_ok': True,
                    'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'CVidCell::SetResRef', 'kind': 'code',
                    'addr': addrs['x_srr_ours'], 'conv': 'thiscall',
                    'nargs': 4, 'pop': 16, 'inline_ok': True,
                    'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['x_dtor' + '_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'default': {'ret': 0}})
    return m
