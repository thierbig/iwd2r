"""0x6B7660 CGameAnimationTypeMonsterMulti::SetSequence(SHORT nSequence)

Exe 0x6B7660-0x6B9C59 (9721 B), ours 0x51ACF0-0x51AFC5 plus the out-of-line
setSplitBams lambda 0x5188F0.  Cell pointers m_g1..m_g5 point to arrays of
CVidCell (stride 0xDA); field_44A points at the concurrent CVidBitmap field.
Switch: 1/5/17 -> g4 base, field_44A=&field_67C, seq 1, split '1' group "4";
2/8 -> g5, &field_736, seq1, split '1' "5"; 3 -> g2, &field_508, seq0, split
'0' "2"; 4 -> g4, &field_67C, seq0, split '0' "4"; 6 cond (bamseq!=0 ||
base!=g2) -> g2, &field_508, seq0, split '0' "2"; 9 -> g4, &field_67C, seq2,
split '2' "4"; 10 -> g1, &field_44E, seq0, split '0' "1"; 11/12/13 -> g3,
&field_5C2, seq0, return 0, split '0' "3"; 14/15 remap 7 then the 2/3/7 body
(g2, seq0, split '0' "2"); default asserts line 11505.  Tail virtual
ChangeDirection (exe 0x6B5D80, vtable 0x85B3BC slot 0xC); random frame via
GetSequenceLength/rand when the condition fired; FrameSet(frame) on each of
m_nQuadrants cells (stride 0xDA); virtual DecrementFrame (exe 0x6B5910) when
nSequence == 1; field_800 = (BYTE)nSequence; returns nSequence.
Split-BAM arm: exe inlines CVidCell::SetResRef per quadrant through
CString/CResRef helpers plus CResHelper<CResCell/ Header>::SetResRef and
writes each cell's m_cPalette.m_nAUCounterBase (+0xC) = pCells.  All exe
helper calls and ours CString/CResRef/SetResRef calls are inline_ok stubs;
exe CResRef::operator== stub returns 1 so the resource-request block is
skipped, leaving only the extra exe cell+0xD6 = m_bDoubleBlit write (0 ->
final state equal; write sequence differs -> EQUAL(state,layout)).  Sets:
all 17 sequences + 4 defaults in non-split mode, quadrant counts 0/1/2/4,
non-zero/zero sequence lengths, clean/dirty random conditions, and a split
set for every distinct switch group (plus quadrants=0 and len=0)."""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterMulti::SetSequence',
    'short': 'MonsterMulti::SetSequence',
    'exe': 0x6b7660,
    'ours': 'CGameAnimationTypeMonsterMulti::SetSequence',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterMulti',
    'this_size': 0x810,
    'members': (
        'm_currentVidCell',
        'm_currentVidCellBase',
        'm_g1VidCellBase',
        'm_g2VidCellBase',
        'm_g3VidCellBase',
        'm_g4VidCellBase',
        'm_g5VidCellBase',
        'm_currentBamSequence',
        'm_currentBamDirection',
        'field_44A',
        'field_44E',
        'field_508',
        'field_5C2',
        'field_67C',
        'field_736',
        'm_nQuadrants',
        'm_bDoubleBlit',
        'm_bSplitBams',
        'm_splitBamChar',
        'm_splitDirectionBamChar',
        'field_800',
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
        'chg_orig': 0x6b5d80,
        'chg_ours': ('map', '?ChangeDirection@CGameAnimationTypeMonsterMulti@@UAEXF@Z'),
        'vtable_orig': 0x85b3bc,
        'vtable_ours': ('map', '??_7CGameAnimationTypeMonsterMulti@@6B@'),
        'dec_orig': 0x6b5910,
        'dec_ours': ('map', '?DecrementFrame@CGameAnimationTypeMonsterMulti@@UAEXXZ'),
    },
}

THIS_SIZE = 0x810

_CELL_MEMBERS = (
    'm_currentVidCell',
    'm_currentVidCellBase',
    'field_44A',
    'field_44E',
    'field_508',
    'field_5C2',
    'field_67C',
    'field_736',
)

SETS = {
    's01': {'seq': 1, 'dir': 4, 'base': None},
    's02': {'seq': 2, 'dir': 4, 'base': None},
    's03': {'seq': 3, 'dir': 4, 'base': None},
    's04': {'seq': 4, 'dir': 4, 'base': None},
    's05': {'seq': 5, 'dir': 4, 'base': None},
    's06-dirty': {'seq': 6, 'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7},
    's06-clean': {'seq': 6, 'dir': 4, 'bamseq': 0, 'base': 'g2'},
    's06-dirty-len0': {'seq': 6, 'dir': 4, 'bamseq': 1, 'seqlen': 0},
    's07-dirty': {'seq': 7, 'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7},
    's07-clean': {'seq': 7, 'dir': 4, 'bamseq': 0, 'base': 'g2'},
    's08': {'seq': 8, 'dir': 4, 'base': None},
    's09': {'seq': 9, 'dir': 4, 'base': None},
    's10': {'seq': 10, 'dir': 4, 'base': None},
    's11': {'seq': 11, 'dir': 4, 'base': None},
    's12': {'seq': 12, 'dir': 4, 'base': None},
    's13': {'seq': 13, 'dir': 4, 'base': None},
    's14-dirty': {'seq': 14, 'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7},
    's14-clean': {'seq': 14, 'dir': 4, 'bamseq': 0, 'base': 'g2'},
    's15-dirty': {'seq': 15, 'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7},
    's15-clean': {'seq': 15, 'dir': 4, 'bamseq': 0, 'base': 'g2'},
    's16': {'seq': 16, 'dir': 4, 'base': None},
    's17': {'seq': 17, 'dir': 4, 'base': None},
    'd-zero': {'seq': 0, 'dir': 4},
    'd-16': {'seq': 16, 'dir': 4},
    'd-18': {'seq': 18, 'dir': 4},
    'd-neg': {'seq': -2, 'dir': 4},
    'quads-0': {'seq': 4, 'dir': 4, 'quads': 0},
    'quads-1': {'seq': 4, 'dir': 4, 'quads': 1},
    'quads-4': {'seq': 4, 'dir': 4, 'quads': 4},
    'quads-4-len0': {'seq': 6, 'dir': 4, 'quads': 4, 'bamseq': 1, 'seqlen': 0},
    'quads-4-rand': {'seq': 6, 'dir': 4, 'quads': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7},
    'split-s01': {'seq': 1, 'dir': 4, 'split': 1, 'quads': 2, 'bamseq': 0, 'base': None},
    'split-s02': {'seq': 2, 'dir': 4, 'split': 1, 'quads': 2, 'bamseq': 0, 'base': None},
    'split-s03': {'seq': 3, 'dir': 4, 'split': 1, 'quads': 2, 'bamseq': 0, 'base': None},
    'split-s04': {'seq': 4, 'dir': 4, 'split': 1, 'quads': 2, 'bamseq': 0, 'base': None},
    'split-s06': {'seq': 6, 'dir': 4, 'split': 1, 'quads': 2, 'bamseq': 0, 'base': None},
    'split-s07': {'seq': 7, 'dir': 4, 'split': 1, 'quads': 2, 'bamseq': 0, 'base': 'g2'},
    'split-s08': {'seq': 8, 'dir': 4, 'split': 1, 'quads': 2, 'bamseq': 0, 'base': None},
    'split-s09': {'seq': 9, 'dir': 4, 'split': 1, 'quads': 2, 'bamseq': 0, 'base': None},
    'split-s10': {'seq': 10, 'dir': 4, 'split': 1, 'quads': 2, 'bamseq': 0, 'base': None},
    'split-s11': {'seq': 11, 'dir': 4, 'split': 1, 'quads': 2, 'bamseq': 0, 'base': None},
    'split-s12': {'seq': 12, 'dir': 4, 'split': 1, 'quads': 2, 'bamseq': 0, 'base': None},
    'split-s13': {'seq': 13, 'dir': 4, 'split': 1, 'quads': 2, 'bamseq': 0, 'base': None},
    'split-s14': {'seq': 14, 'dir': 4, 'split': 1, 'quads': 2, 'bamseq': 0, 'base': 'g2'},
    'split-s15': {'seq': 15, 'dir': 4, 'split': 1, 'quads': 2, 'bamseq': 0, 'base': 'g2'},
    'split-s17': {'seq': 17, 'dir': 4, 'split': 1, 'quads': 2, 'bamseq': 0, 'base': None},
    'split-s01-quads0': {'seq': 1, 'dir': 4, 'split': 1, 'quads': 0},
    'split-s06-len0': {'seq': 6, 'dir': 4, 'split': 1, 'quads': 1, 'bamseq': 1, 'seqlen': 0},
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
    a_cur = blk_alloc(0x380)
    arr = {}
    for _n in ('m_g1VidCellBase', 'm_g2VidCellBase', 'm_g3VidCellBase', 'm_g4VidCellBase', 'm_g5VidCellBase'):
        arr[_n] = blk_alloc(0x380)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nSequence', b_seq, 4, 'val')])
    m.set_arg('nSequence', 0, pack('<i', inp['seq']))
    if 'vtable_' + side in addrs:
        m.set_this(0, pack('<I', addrs['vtable_' + side]))
    m.set_this(off['m_animationID'], _pv('<H', inp.get('anim', 0)))
    m.set_this(off['m_currentBamSequence'], _pv('<H', inp.get('bamseq', 0)))
    m.set_this(off['m_currentBamDirection'], _pv('<H', inp.get('dir', 1)))
    m.set_this(off['m_bSplitBams'], _pv('<I', inp.get('split', 0)))
    m.set_this(off['m_bDoubleBlit'], _pv('<I', inp.get('doubleblit', 0)))
    m.set_this(off['m_nQuadrants'], _pv('<B', inp.get('quads', 2)))
    m.set_this(off['m_currentVidCell'], pack('<I', curcell))
    m.uc.mem_write(curcell + 0xC6, pack('<H', inp.get('cellseq', 1) & 0xFFFF))
    m.set_this(off['m_currentVidCell'], pack('<I', a_cur))
    m.uc.mem_write(a_cur + 0xC6, pack('<H', inp.get('cellseq', 1) & 0xFFFF))
    for _n, _a in arr.items():
        m.set_this(off[_n], pack('<I', _a))
    # m_currentVidCellBase starts at the planted g2 array when clean
    if inp.get('base') == 'g2':
        m.set_this(off['m_currentVidCellBase'], pack('<I', arr['m_g2VidCellBase']))
    elif inp.get('base') is None:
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
