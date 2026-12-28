"""Shared fixture for the seventeen CGameAnimationType* constructor emu
cases (survey batch 14, issue #337).

Copy of the c55cd70 Explosion2 constructor fixture shape: the base
CGameAnimationType ctor, the embedded CVidCell/CVidPalette/CVidBitmap
ctors, the per-class ChangeDirection (left REAL on both sides so its
SequenceSet calls and member stores compare) and SetNeckOffsets (left
real) are driven; the VC6-inlined CVidCell::SetResRef / CResRef / CString
helper chains on the exe side and the out-of-line compat CString /
CResRef / CResHelper / array-ctor helpers on our side are stubbed
inline_ok so the compared call log is the semantic one.

Layout: the exe packs its derived headers at 2 bytes while our build
uses natural alignment, and member shifts are not uniform across a
class (CVidCell members +2, some trailing byte/dword flags +4..+8, or
CharacterOld cells +4).  Every case picks an anchor member (the first
embedded CVidCell, or m_charPalette for the heap-array classes) and
places our fixture `this` at exe_this + (exe_off - ours_off) so every
member call receiver and internal self-pointer whose shift equals the
anchor's has the same absolute address on both sides; run.py's
field_map reconciles the differing write offsets.

The master-bitmap chain is planted like c5319a0/c532000: fake chitin
and CInfGame in blk scratch, the exe inline `[chitin+0x1C54] ->
game+0x3672` and ours' real GetObjectGame/GetMasterBitmap pair both
returning game+0x3672 (live PDB deltas).  A fake CVidMode wrapper and
vtable serve GetCurrentVideoMode()->GetTransparentColor() when
MIRROR_BAM is set.  MIRROR_BAM is planted per side in image .data.
"""

import struct

STUB_TRANS = 0x61000F00


BASE_EXTRA = {
    'base_orig': 0x6A15F0,
    'base_ours': ('map', '??0CGameAnimationType@@QAE@XZ'),
    'vidcell_orig': 0x7ACD70,
    'vidcell_ours': ('map', '??0CVidCell@@QAE@XZ'),
    'palette_orig': 0x7BEEA0,
    'palette_ours': ('map', '??0CVidPalette@@QAE@G@Z'),
    'vidbitmap_orig': 0x7B2A40,
    'vidbitmap_ours': ('map', '??0CVidBitmap@@QAE@XZ'),
    'setrange_orig': 0x7BF7D0,
    'setrange_ours': ('map', '?SetRange@CVidPalette@@QAEXGGAAVCVidBitmap@@@Z'),
    'setpalette_orig': 0x7AE300,
    'setpalette_ours': ('map', '?SetPalette@CVidCell@@QAEXABVCVidPalette@@@Z'),
    'setpaletteentry_orig': 0x7BF3F0,
    'setpaletteentry_ours': ('map',
                             '?SetPaletteEntry@CVidPalette@@QAE?AURGBQUAD@@GI@Z'),
    'seqset_orig': 0x7AE290,
    'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
    'frameset_orig': 0x7ADFF0,
    'frameset_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
    'nseq_orig': 0x7ADF40,
    'nseq_ours': ('map', '?GetNumberSequences@CVidCell@@QAEFE@Z'),
    'seqlen_orig': 0x7ADAE0,
    'seqlen_ours': ('map', '?GetSequenceLength@CVidCell@@QAEEGE@Z'),
    'rand_orig': 0x7E8160,
    'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
    'assert_orig': 0x780C00,
    'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    'mirror_orig': 0x8F8E14,
    'mirror_ours': ('map', '?MIRROR_BAM@CGameAnimationType@@2HA'),
    'chitin_orig': 0x8CF6DC,
    'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    # exe-side VC6 inline helper leaves
    'csop_pbd_orig': 0x7FCD57,
    'csop_cs_orig': 0x7FCD07,
    'csop_pbe_orig': 0x7FA827,
    'csdtor_orig': 0x7FCC1A,
    'csconcat_inplace_orig': 0x7FCE63,
    'csconcat_orig': 0x7FCDFD,
    'csplus_orig': 0x7FA83C,
    'cspluseq_orig': 0x7FCFAA,
    'csformat_orig': 0x7FAEE8,
    'csleft_orig': 0x7FAA72,
    'getresstr_orig': 0x78AA30,
    'cresref_pbd_orig': 0x78A990,
    'cresref_cs_orig': 0x78A970,
    'cresref_op_orig': 0x78AD40,
    'cresref_op2_orig': 0x78AC30,
    'cresref_eq_orig': 0x78ABB0,
    'cresref_ne_orig': 0x78AB40,
    'cresref_eq2_orig': 0x40F940,
    'cres_req_orig': 0x77E610,
    'cres_cancel_orig': 0x77E370,
    'getres_orig': 0x786DF0,
    'crh_cell_orig': 0x4428A0,
    'crh_bah_orig': 0x442990,
    'crh_bmp_orig': 0x47A5C0,
    'new_orig': 0x7FC95B,
    'vec_ctor_orig': 0x7E79D2,
    # our-side out-of-line compat/template helpers
    'csctor0_ours': ('map', '??0CString@@QAE@XZ'),
    'csctor_pbd_ours': ('map', '??0CString@@QAE@PBD@Z'),
    'csctor_ch_ours': ('map', '??0CString@@QAE@DH@Z'),
    'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
    'csrelease_ours': ('map', '?Release@CString@@AAEXXZ'),
    'csop_pbd_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
    'csop_cs_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
    'csplus_pbd_ours': ('map', '??H@YA?AVCString@@ABV0@PBD@Z'),
    'csplus_cs_ours': ('map', '??H@YA?AVCString@@ABV0@0@Z'),
    'csplus_ch_ours': ('map', '??H@YA?AVCString@@ABV0@D@Z'),
    'cspluseq_pbd_ours': ('map', '??YCString@@QAEAAV0@PBD@Z'),
    'csfmt_ours': ('map', '?FormatPrintf@CString@@AAAXPBDZZ'),
    'fmtarg_ours': ('map', '??$FormatArg@AAG@detail@compat@@YA?A_PAAG@Z'),
    'csconv_ours': ('map', '??BCString@@QBEPBDXZ'),
    'csleft_ours': ('map', '?Left@CString@@QBE?AV1@H@Z'),
    'getresstr_ours': ('map', '?GetResRefStr@CResRef@@QBE?AVCString@@XZ'),
    'cresref_pbd_ours': ('map', '??0CResRef@@QAE@PBD@Z'),
    'cresref_cs_ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
    'setresref_vc_ours': ('map', '?SetResRef@CVidCell@@QAEXABVCResRef@@HHH@Z'),
    'setresref_crh_ours': ('map',
                           '?SetResRef@?$CResHelper@VCResBitmap@@$00@@QAEXABVCResRef@@HH@Z'),
    'newarr_ours': ('map', '??_U@YAPAXI@Z'),
    'ehvec_ours': ('map', '??_L@YGXPAXIIP6EX0@Z1@Z'),
}


def prepare(case):
    """Fill the shared extra map into a case's CASE table."""
    extra = dict(BASE_EXTRA)
    extra.update(case.get('extra', {}))
    case['extra'] = extra
    return case


def build_anim(case, side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, HEAP_LO, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    off_o, off_u = ctx['off']['orig'], ctx['off']['ours']
    off = ctx['off'][side]
    anchor = case['anchor']
    d = off_o[anchor] - off_u[anchor]          # exe_off - ours_off

    size_u = max(case['this_size'], ctx.get('our_end') or 0)
    size_side = size_u if side == 'ours' else case['this_size']
    span = max(size_u, case['this_size']) + abs(d) + 32

    # argument blocks and scratch fixtures (identical allocation order both sides)
    idb = blk_alloc(4)
    crv = blk_alloc(8)
    fb = blk_alloc(4)
    SCRATCH = HEAP_LO + 0x80000
    game = SCRATCH
    chitin = SCRATCH + 0x4000
    vidwrap = SCRATCH + 0x7000
    vidmode = SCRATCH + 0x7010
    vidvt = SCRATCH + 0x7040
    this_block = blk_alloc(span)
    pad = max(0, -d)
    exe_this = this_block + pad
    this = exe_this + d if side == 'ours' else exe_this
    # ours' allocation cursor is already past this_block

    m = Machine(side, pe, addrs[side], 'thiscall', this, size_side,
                [('animationID', idb, 4, 'val'),
                 ('colorRangeValues', crv, 8, 'ref'),
                 ('facing', fb, 4, 'val')])
    m.set_arg('animationID', 0, pack('<I', inp['id'] & 0xFFFF))
    m.set_arg('colorRangeValues', 0,
              bytes((inp.get('cr0', 0x11) + i * 0x11) & 0xFF for i in range(8)))
    m.set_arg('facing', 0, pack('<I', inp.get('facing', 3) & 0xFFFF))
    # optional pre-planted member (add-only steering): the zero-initialized
    # fixture cannot catch a missing zero-store, so a set may plant a nonzero
    # m_currentBamSequence to expose one (exe 0x6a2223 vs ours' bare arm).
    if inp.get('seq') is not None:
        m.set_this(off['m_currentBamSequence'], pack('<H', inp['seq'] & 0xFFFF))

    # optional heap CVidCell-array offset reconciliation (MonsterMulti /
    # MonsterQuadrant new[] arrays): our CVidCell inner offsets differ from
    # the exe's (field_map exe->ours), so map the array cell bytes back to
    # the exe's intra-cell offsets in the heap write lane.
    if case.get('heap_cells'):
        from machine import HEAP_LO as _HL
        import layout as _layout
        cfm = _layout.field_map('CVidCell', 'src', ctx['pdb']).map
        inv = {}
        for eo, uo in cfm.items():
            inv.setdefault(uo, eo)
        if side == 'orig':
            m.heap_map = None
        else:
            nq = case['heap_cells'](inp)
            arrays = []
            raw = _HL + 0x1000
            cell = 0xDA
            for cnt in nq:
                ncells = cnt * (5 if case['heap_cells_mode'] == 'multi' else 3)
                # first allocation: exe/ours call new with size + 4 cookie
                size = ncells * cell + 4
                base = raw + 4
                arrays.append((base, base + ncells * cell))
                raw = ((raw + size + 1) + 7) & ~7

            def hmap(off, arrays=arrays, cell=cell, inv=inv):
                for lo, hi in arrays:
                    if lo <= off < hi:
                        k = (off - lo) // cell
                        intra = (off - lo) % cell
                        return lo + k * cell + inv.get(intra, intra)
                return off
            m.heap_map = hmap

    # master bitmap chain
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    if side == 'orig':
        m.uc.mem_write(chitin + 0x1C54, pack('<I', game))
    else:
        import layout
        gog = layout.our_offsets(ctx['pdb'], 'CBaldurChitin')['m_pObjectGame'][0]
        master = layout.our_offsets(ctx['pdb'], 'CInfGame')['m_rgbMasterBitmap'][0]
        m.uc.mem_write(chitin + gog, pack('<I', game + (0x3672 - master)))
    # fake video mode chain for MIRROR_BAM's SetPaletteEntry path
    m.uc.mem_write(chitin + 0x3C4, pack('<I', vidwrap))
    m.uc.mem_write(vidwrap + 4, pack('<I', vidmode))
    m.uc.mem_write(vidmode, pack('<I', vidvt))
    m.uc.mem_write(vidvt + 0xDC, pack('<I', STUB_TRANS))

    # MIRROR_BAM static
    m.uc.mem_write(addrs['mirror_' + side], pack('<I', inp.get('mirror', 0)))

    # semantic stubs
    def code(name, key, conv, nargs, pop, **kw):
        spec = dict(name=name, kind='code', addr=addrs[key + '_' + side],
                    conv=conv, nargs=nargs, pop=pop, **kw)
        m.add_stub(spec)

    code('CGameAnimationType::CGameAnimationType', 'base', 'thiscall', 0, 0,
         ret='ecx')
    code('CVidCell::CVidCell', 'vidcell', 'thiscall', 0, 0, ret='ecx')
    code('CVidBitmap::CVidBitmap', 'vidbitmap', 'thiscall', 0, 0, ret='ecx',
         inline_ok=True)
    pal_inline = False
    for pal_member in (n for n in off_o if 'Palette' in n or n == 'm_palette'):
        if pal_member not in off_u or (off_o[pal_member] - off_u[pal_member]) != d:
            pal_inline = True
    code('CVidPalette::CVidPalette', 'palette', 'thiscall', 1, 4, ret='ecx',
         inline_ok=pal_inline)
    code('CVidPalette::SetRange', 'setrange', 'thiscall', 3, 12,
         inline_ok=True)
    code('CVidCell::SetPalette', 'setpalette', 'thiscall', 1, 4,
         inline_ok=True)
    code('CVidPalette::SetPaletteEntry', 'setpaletteentry', 'thiscall', 3, 12,
         inline_ok=True)
    code('CVidCell::SequenceSet', 'seqset', 'thiscall', 1, 4,
         arg_masks=[None, 0xFFFF], default={'ret': 1})
    code('CVidCell::FrameSet', 'frameset', 'thiscall', 1, 4,
         arg_masks=[None, 0xFFFF], default={'ret': 1})
    code('CVidCell::GetNumberSequences', 'nseq', 'thiscall', 1, 4,
         arg_masks=[None, 0xFF], default={'ret': inp.get('nseq', 5)})
    code('CVidCell::GetSequenceLength', 'seqlen', 'thiscall', 2, 8,
         arg_masks=[None, 0xFFFF, 0xFF], default={'ret': inp.get('seqlen', 5)})
    code('rand', 'rand', 'cdecl', 0, 0, default={'ret': inp.get('rnd', 17)})
    code('CUtil::UtilAssert', 'assert', 'cdecl', 4, 0, noreturn=True,
         arg_masks=[0, 0, 0, 0], default={'ret': 0})
    m.uc.mem_write(STUB_TRANS, b'\xc3')
    m.add_stub(dict(name='CVidMode::GetTransparentColor', kind='code',
                    addr=STUB_TRANS, conv='thiscall', nargs=0, pop=0,
                    default={'ret': inp.get('trans', 0x123456)}))

    if side == 'orig':
        code('CString::operator=(const char*)', 'csop_pbd', 'thiscall', 1, 4,
             ret='ecx', inline_ok=True)
        code('CString::operator=(const CString&)', 'csop_cs', 'thiscall', 1, 4,
             ret='ecx', inline_ok=True)
        code('CString::operator=(const unsigned char*)', 'csop_pbe',
             'thiscall', 1, 4, ret='ecx', inline_ok=True)
        code('CString::~CString', 'csdtor', 'thiscall', 0, 0, inline_ok=True)
        code('CString::Concat', 'csconcat_inplace', 'cdecl', 3, 12,
             ret='arg0', inline_ok=True)
        code('CString::Concat', 'csconcat', 'cdecl', 3, 12,
             ret='arg0', inline_ok=True)
        code('CString::operator+', 'csplus', 'cdecl', 3, 12,
             ret='arg0', inline_ok=True)
        code('CString::operator+=', 'cspluseq', 'thiscall', 1, 4,
             ret='ecx', inline_ok=True)
        code('CString::Format', 'csformat', 'cdecl', 3, 0, inline_ok=True)
        code('CString::Left', 'csleft', 'thiscall', 2, 8, ret='arg0',
             inline_ok=True)
        code('CResRef::GetResRefStr', 'getresstr', 'thiscall', 1, 4,
             ret='arg0', inline_ok=True)
        code('CResRef::CResRef(const char*)', 'cresref_pbd', 'thiscall', 1, 4,
             ret='ecx', inline_ok=True)
        code('CResRef::CResRef(const CString&)', 'cresref_cs', 'thiscall', 1, 4,
             ret='ecx', inline_ok=True)
        code('CResRef::operator=', 'cresref_op', 'thiscall', 2, 8,
             ret='ecx', inline_ok=True)
        code('CResRef::operator=', 'cresref_op2', 'thiscall', 2, 8,
             ret='ecx', inline_ok=True)
        code('CResRef::operator==', 'cresref_eq', 'thiscall', 1, 4,
             default={'ret': 1}, inline_ok=True)
        code('CResRef::operator!=', 'cresref_ne', 'thiscall', 1, 4,
             default={'ret': 0}, inline_ok=True)
        code('CResRef::operator==', 'cresref_eq2', 'thiscall', 1, 4,
             default={'ret': 1}, inline_ok=True)
        code('CRes::Request', 'cres_req', 'thiscall', 0, 0,
             default={'ret': 0}, inline_ok=True)
        code('CRes::CancelRequest', 'cres_cancel', 'thiscall', 0, 0,
             default={'ret': 0}, inline_ok=True)
        code('CDimm::GetResObject', 'getres', 'thiscall', 3, 12,
             default={'ret': 0}, inline_ok=True)
        code('CResHelper::SetResRef', 'crh_cell', 'thiscall', 3, 12,
             inline_ok=True)
        code('CResHelper::SetResRef', 'crh_bah', 'thiscall', 3, 12,
             inline_ok=True)
        code('CResHelper::SetResRef', 'crh_bmp', 'thiscall', 3, 12,
             inline_ok=True)
        code('operator new', 'new', 'cdecl', 1, 0, action='bump_new',
             inline_ok=True)
        code('construct_array', 'vec_ctor', 'cdecl', 5, 20, inline_ok=True)
    else:
        code('CString::CString()', 'csctor0', 'thiscall', 0, 0, inline_ok=True)
        code('CString::CString(const char*)', 'csctor_pbd', 'thiscall', 1, 4,
             inline_ok=True)
        code('CString::CString(char, int)', 'csctor_ch', 'thiscall', 2, 8,
             inline_ok=True)
        code('CString::~CString', 'csdtor', 'thiscall', 0, 0, inline_ok=True)
        code('CString::Release', 'csrelease', 'thiscall', 0, 0, inline_ok=True)
        code('CString::operator=(const char*)', 'csop_pbd', 'thiscall', 1, 4,
             ret='ecx', inline_ok=True)
        code('CString::operator=(const CString&)', 'csop_cs', 'thiscall', 1, 4,
             ret='ecx', inline_ok=True)
        code('CString::operator+', 'csplus_pbd', 'cdecl', 3, 0,
             ret='arg0', inline_ok=True)
        code('CString::operator+', 'csplus_cs', 'cdecl', 3, 0,
             ret='arg0', inline_ok=True)
        code('CString::operator+', 'csplus_ch', 'cdecl', 3, 0,
             ret='arg0', inline_ok=True)
        code('CString::operator+=', 'cspluseq_pbd', 'thiscall', 1, 4,
             ret='ecx', inline_ok=True)
        code('CString::FormatPrintf', 'csfmt', 'thiscall', 1, 0,
             inline_ok=True)
        code('CString::Left', 'csleft', 'thiscall', 2, 8, ret='arg0',
             inline_ok=True)
        code('CResRef::GetResRefStr', 'getresstr', 'thiscall', 1, 4,
             ret='arg0', inline_ok=True)
        code('FormatArg', 'fmtarg', 'cdecl', 1, 0, default={'ret': 0},
             inline_ok=True)
        code('CString::operator const char*', 'csconv', 'thiscall', 0, 0,
             default={'ret': 0}, inline_ok=True)
        code('CResRef::CResRef(const char*)', 'cresref_pbd', 'thiscall', 1, 4,
             ret='ecx', inline_ok=True)
        code('CResRef::CResRef(const CString&)', 'cresref_cs', 'thiscall', 1, 4,
             ret='ecx', inline_ok=True)
        code('CVidCell::SetResRef', 'setresref_vc', 'thiscall', 4, 16,
             inline_ok=True)
        code('CResHelper::SetResRef', 'setresref_crh', 'thiscall', 3, 12,
             inline_ok=True)
        code('operator new[]', 'newarr', 'cdecl', 1, 0, action='bump_new',
             inline_ok=True)
        code('__ehvec_ctor', 'ehvec', 'cdecl', 5, 20, inline_ok=True)
    return m
