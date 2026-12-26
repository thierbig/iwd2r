"""0x7B2DB0 CVidBitmap::~CVidBitmap -- empty body, compiler teardown.

Listing 0x7B2DB0..0x7B2E8D (exe), four inlined pieces in order:

  1. field_B2 CString_Destruct 0x7FCC1A (lea ecx,[edi+0xB2], 0x7b2dd8/ddc).
  2. the CResHelper<CResBitmap,1> trio at (0xA0,0xA4,0xA8): test edi,edi
     localizes the subobject (0x7b2de1, esi=this+0xA0 or 0); pRes!=0
     (0x7b2df4) && CResRef::operator!= 0x78AB40 vs the "" literal
     0x8C5CF8 (0x7b2e03) -> if bLoading (0x7b2e0c): CRes::CancelRequest
     0x77E370 (0x7b2e14) and bLoading=0 (0x7b2e19); CDimm::ReleaseResObject
     0x787CE0 on [g_pChitin 0x8CF6D8]+0x542 (0x7b2e2f); pRes=0
     UNCONDITIONALLY outside the gate (0x7b2e34).
  3. the CVidImage tail: --m_nBlendTableRefs [0x9068F8] (0x7b2e3b-e49);
     at zero, if m_pBlendTable [0x9060F0]: operator delete 0x7FC984 and
     m_pBlendTable=0 (0x7b2e50-e62) -- the c7acc40 ~CVidImage arm.
  4. ~CVidPalette 0x7BEEE0 at this+0x4 (0x7b2e77), LIVE both sides
     (c7acc40/c7ad0f0 verified that body: TYPE_RANGE + owner gate over
     m_pPalette, delete + zero, no NULL guard).

ours (src/CVidBitmap.cpp:17-19) has an EMPTY user body, so the compiler
emits the teardown itself: ~CString member via ILT 0x420266 ->
??1CString@@QAE@XZ (0x817d4b), the SAME trio walk inlined at
0x817d50-0x817da4 (pRes 0x817d50, op!= via ILT 0x40a420 pushing our own
"" literal 0xc494eb at 0x817d60, bLoading 0x817d74, CancelRequest via ILT
0x41dafc at 0x817d83, bLoading=0 0x817d88, ReleaseResObject via ILT
0x40e70f off [g_pChitin 0xecc280]+0x542 at 0x817da4), pRes=0 0x817dab,
then ??1CVidImage@@QAE@XZ via ILT 0x408e9f (0x817db5) which carries the
blend guard + ~CVidPalette.  Same work, same order; ours splits the CVidImage
piece into a real call where the exe inlined it -- live code, invisible to
the call lane.  ours' compiled dtor is at 0x817d20 (map ??1CVidBitmap@@QAE@XZ),
SEH handler __ehhandler$ 0xc31900 vs the exe's 0x8459cc.

Waivers (fixture, not ported diffs):
  - CString_Destruct runs as a record-only stub on BOTH sides (not
    inline_ok: the call stream must show both sides calling their dtor
    with ecx=this+0xB2).  A seeded-0 field would drive the exe's free arm
    (the guard compares data-0xc against the sentinel [0x8c175c]) into its
    IAT import call 0x7fcc2e call [0x847140] with header=0xfffffff4, and
    ours' compat dtor walks a fake header the same way; in a real run a
    default-state CString holds each image's own empty-static sentinel and
    destructs without touching the heap.  Seeding the sentinels would only
    re-import each image's private static -- stubbed, the observable (the
    call with this+0xB2) is kept.
  - operator delete: VC6 ships ONE flavor (0x7FC984), ours splits
    ??_V@YAXPAX@Z / ??3@YAXPAXI@Z (compiler codegen placement) -- both
    sides inline_ok action free, the c5549d0/c7acc40 treatment.  The free
    arm's OBSERVABLE is the m_pBlendTable=0 store (0x7b2e5e / ours'
    CVidImage code) plus the counter on the image lane.
  - the exe's test edi,edi subobject localization (0x7b2de1) is absent in
    ours (mov esi,ecx); unreachable with this!=NULL, all sets non-NULL.
  - CancelRequest/ReleaseResObject stubs are NOT inline_ok -- they carry
    the row's call stream (a skipped or reordered arm shifts it); the
    CResRef op!= runs LIVE on both sides over the seeded 8 resref bytes.
  - the exe's dynamic initializers never run under emulation, so
    m_nBlendTableRefs / m_pBlendTable are seeded per set on both sides
    through the ('map', ...) resolutions (c7ad0f0 treatment).

No Catch2 test: the interesting behavior needs the dtor call chain over
fake CRes/chitin objects; the differential case is the verification.
"""

import struct
from pathlib import Path

import layout

# exe literals (vanilla iwd2.exe, listing-verified 0x7B2DB0..0x7B2E8D)
EXE_REFS = 0x9068F8        # CVidImage::m_nBlendTableRefs
EXE_BLEND = 0x9060F0       # CVidImage::m_pBlendTable
EXE_DEL = 0x7FC984         # operator delete (VC6: one for all flavors)
EXE_CANCEL = 0x77E370      # CRes::CancelRequest
EXE_RELEASE = 0x787CE0     # CDimm::ReleaseResObject
EXE_CSTR = 0x7FCC1A        # CString_Destruct
EXE_CHITIN = 0x8CF6D8      # g_pChitin
EXE_CDIMM = 0x542          # CChitin::cDimm
EXE_H = (0xA0, 0xA4, 0xA8)   # CResHelper trio: bLoading, pRes, cResRef
EXE_PAL = 0x4              # m_cPalette
EXE_P_OFF = 0x8            # CVidPalette::m_pPalette
EXE_TYPE_OFF = 0x14        # CVidPalette::m_nType (word)
EXE_OWNER_OFF = 0x16       # CVidPalette::m_bPaletteOwner (byte)

CASE = {
    'name': 'CVidBitmap::~CVidBitmap',
    'short': 'CVidBitmap::dtor',
    'exe': 0x7B2DB0,
    'ours': ('map', '??1CVidBitmap@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CVidBitmap',
    'this_size': 0xBA,
    'members': ('m_nBitCount', 'field_B2', 'm_bDoubleSize'),
    'field_mapped': False,
    # nothing image-span is written on this path: the vtable store at +0
    # is the exe dtor's only own-image write and vptr_norm asks "a vptr
    # was stored at +0" (c5549d0 treatment).
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'refs_orig': EXE_REFS,
        'refs_ours': ('map', '?m_nBlendTableRefs@CVidImage@@2HA'),
        'blend_orig': EXE_BLEND,
        'blend_ours': ('map', '?m_pBlendTable@CVidImage@@2PAEA'),
        'del_ours': ('map', '??_V@YAXPAX@Z'),    # unsized delete[] flavor
        'del2_ours': ('map', '??3@YAXPAXI@Z'),   # sized scalar delete flavor
        'cancel_orig': EXE_CANCEL,
        'cancel_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'release_orig': EXE_RELEASE,
        'release_ours': ('map', '?ReleaseResObject@CDimm@@QAEXPAVCRes@@@Z'),
        'cstr_orig': EXE_CSTR,
        'cstr_ours': ('map', '??1CString@@QAE@XZ'),
        'chitin_orig': EXE_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'image': [
        {'name': 'refs', 'orig': EXE_REFS,
         'ours': ('map', '?m_nBlendTableRefs@CVidImage@@2HA'), 'size': 4},
        {'name': 'blend', 'orig': EXE_BLEND,
         'ours': ('map', '?m_pBlendTable@CVidImage@@2PAEA'), 'size': 4},
    ],
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pdb = Path(pe.path).with_suffix('.pdb')

    this = blk_alloc(max(CASE['this_size'], ctx.get('our_end') or 0))
    pblend = blk_alloc(0x10)
    ppal = blk_alloc(0x10)
    fakeres = blk_alloc(0x20)   # fake CResBitmap for the helper trio
    chitin = blk_alloc(0x2000)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    if side == 'orig':
        pal = EXE_PAL
        p_off, type_off, owner_off = EXE_P_OFF, EXE_TYPE_OFF, EXE_OWNER_OFF
        h = EXE_H
        cdimm = EXE_CDIMM
    else:
        vb = layout.our_offsets(pdb, 'CVidBitmap')
        pal = vb['m_cPalette'][0]
        po = layout.our_offsets(pdb, 'CVidPalette')
        p_off = po['m_pPalette'][0]
        type_off = po['m_nType'][0]
        owner_off = po['m_bPaletteOwner'][0]
        h = (vb['bLoading'][0], vb['pRes'][0], vb['cResRef'][0])
        cdimm = layout.nested_offset(pdb, 'CChitin', ('cDimm',))

    # statics: blend refs/table (the exe's dynamic initializers never run)
    m.uc.mem_write(addrs['refs_' + side],
                   struct.pack('<I', inp.get('refs', 2)))
    m.uc.mem_write(addrs['blend_' + side], struct.pack('<I', pblend))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    # CVidPalette member (ntype=1 TYPE_RANGE, owner, palette array present)
    m.uc.mem_write(this + pal + type_off,
                   struct.pack('<H', inp.get('nt', 1)))
    m.uc.mem_write(this + pal + owner_off, bytes([inp.get('ow', 1)]))
    m.uc.mem_write(this + pal + p_off,
                   struct.pack('<I', 0 if inp.get('no_ppal') else ppal))

    # the CResHelper trio: (bLoading, pRes, cResRef[8]); field_B2 stays 0
    m.uc.mem_write(this + h[0], struct.pack('<I', inp.get('h_load', 0)))
    m.uc.mem_write(this + h[1],
                   struct.pack('<I', fakeres if not inp.get('h_none') else 0))
    m.uc.mem_write(this + h[2],
                   bytes(8) if inp.get('h_empty')
                   else b'AR1000'.ljust(8, b'\0'))

    # operator delete: exe ONE flavor (cdecl, callers clean); ours splits
    # unsized ??_V (blend delete[]) / sized ??3 (palette array) -- both
    # inline_ok action free, the c5549d0/c7acc40 treatment (ILT hops are
    # bare jmps so the wrapper entry sees the caller stack unchanged)
    if side == 'orig':
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': EXE_DEL, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
    else:
        m.add_stub({'name': 'operator delete[]', 'kind': 'code',
                    'addr': addrs['del_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['del2_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})

    # CString_Destruct / ??1CString: record-only BOTH sides, NOT
    # inline_ok -- the call stream must show the call with ecx=this+0xB2
    # (see docstring waiver for why it is not live)
    m.add_stub({'name': 'CString_Destruct', 'kind': 'code',
                'addr': addrs['cstr_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': 'plain', 'ret': 0})

    # CRes::CancelRequest (ecx=pRes) and CDimm::ReleaseResObject
    # (ecx=cDimm, push pRes) -- NOT inline_ok: these carry the row's call
    # stream (a skipped or reordered arm shifts it)
    m.add_stub({'name': 'CRes::CancelRequest', 'kind': 'code',
                'addr': addrs['cancel_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': 'plain', 'ret': 0})
    m.add_stub({'name': 'CDimm::ReleaseResObject', 'kind': 'code',
                'addr': addrs['release_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'plain', 'ret': 0})
    return m


SETS = {
    # everything zeroed: dec refs only, no release, palette array deleted
    'd1-empty': dict(h_none=1, h_empty=1),
    # THE arm set: bLoading=1 + pRes + resref -> CancelRequest,
    # bLoading=0, ReleaseResObject, pRes=0
    'd2-loading': dict(h_load=1),
    # pRes + resref, not loading: ReleaseResObject only
    'd3-noloading': {},
    # bLoading=1 + pRes but EMPTY resref: gate shuts on the ref compare,
    # no cancel, no release, pRes STILL zeroed
    'd4-ref-empty': dict(h_load=1, h_empty=1),
    # resref present but pRes NULL: first conjunct fails, nothing runs,
    # pRes stays 0
    'd5-null-res': dict(h_none=1),
    # refs=1: the blend table freed + NULLed (the c7acc40 arm)
    'd6-blend-free': dict(refs=1, h_none=1, h_empty=1),
    # palette dtor skips the array free on TYPE_RANGE mismatch
    'd7-ntype2': dict(nt=2, h_none=1, h_empty=1),
    # palette dtor deletes NULL (no NULL guard in 0x7BEEE0)
    'd8-no-ppal': dict(no_ppal=1, h_none=1, h_empty=1),
}
