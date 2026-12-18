"""0x7AD0F0 CVidCell::~CVidCell -- palette-affect loop + two CResHelper
releases + the inherited blend guard.

Listing 0x7AD0F0..0x7AD273, four pieces:

  1. vtable store 0x7AD110 (0x85E6F4) and the palette-affect loop gated by
     `cmp word ptr [0x85E84E], bx` -- the count is CVidPalette::NUM_RANGES,
     a RUNTIME static on both sides (ours' CVidPalette.cpp defines it at
     0x85E84E, map ?NUM_RANGES@CVidPalette@@2GB), re-read per iteration
     (0x7AD160).  Per k, NULL-guarded operator delete 0x7FC984 of
     pRangeTints[k] (this+0x38), pRangeAdds[k] (this+0x5C), pRangeLights[k]
     (this+0x80) -- the CVIDIMG_PALETTEAFFECT field strides (0xC/0x30/0x54
     from m_paletteAffects at this+0x2C).

  2. m_header CResHelper<CResCellHeader,1100> at this+0xB4 (0x7AD16D..):
     pRes != NULL && cResRef != "" (case-insensitive 0x78AB40 vs the ""
     literal 0x8C5CF8) -> if bLoading, CRes::CancelRequest 0x77E370 and
     bLoading=FALSE, then CDimm::ReleaseResObject 0x787CE0 on
     [g_pChitin]+0x542; pRes=NULL unconditionally (0x7AD1C3, the store
     sits OUTSIDE the resref gate).

  3. base CResHelper<CResCell,1000> at this+0xA4 -- the same shape
     (0x7AD1CD..0x7AD211), destroyed second (reverse construction order
     matches ours).

  4. CVidImage's inherited tail: blend-table guard on
     m_nBlendTableRefs [0x9068F8] / m_pBlendTable [0x9060F0] (identical to
     the ~CVidImage row c7acc40) then the CVidPalette member dtor 0x7BEEE0
     at this+0x8, LIVE on both sides (c7acc40 verified that body; ours
     compiled the same guards into 0x844CD0).

The deleted range pointers are seeded to real BLK blocks, but the loop's
frees are invisible by construction: the VC6 ONE operator delete vs ours'
split ??_V/??3 flavors is a compiler-codegen placement difference, so the
delete stubs ride inline_ok (c5549d0 treatment) and drop from calls_eq;
the exe zeroes neither the entries nor anything else per iteration.  The
OBSERVABLE carriers of this row are the two CResHelper releases (the
bLoading/pRes writes into `this` are compared in the write-seq and the
CancelRequest/ReleaseResObject stubs are NOT inline_ok, so a reordered or
skipped arm shifts the call stream), the blend guard (image lane), and
the live resref compares -- exe 0x78AB40 and ours' compiled
??8CResRef@@QBEHPBD@Z both run for real over the seeded 8 resref bytes.

Statics -- NUM_RANGES, m_nBlendTableRefs, m_pBlendTable are class-scope
runtime statics, .bss zero at load (the exe's dynamic initializers never
run under emulation), seeded identically per set through the ('map', ...)
resolutions in extra.  g_pChitin is planted to a fake chitin block so the
release call's this = chitin+cDimm (+0x542 both sides, ours' static_assert
at src/CChitin.h) is honest memory.

Sets -- defaults: nranges=2 with entries 0 and 6 of each array present,
header trio LOADING with resref "RES1", base trio not-loading with
resref "RES2" (so s02 runs cancel+release on the header and release-only
on the base), blend refs=2 (dec only), palette ntype=1/owner=1/pPal set:
  s01-empty         everything zeroed: vptr, blend dec, nothing else
  s02-defaults      THE arm set: both trios, mixed array frees
  s03-h-noloading   header bLoading=0: release without CancelRequest
  s04-h-resref-""   header resref all-zero: gate shuts, pRes STILL zeroed
  s05-h-null-res    header pRes NULL with resref set: first conjunct fails
  s06-b-loading     base bLoading=1: CancelRequest + release both
  s07-b-null-res    base pRes NULL: skipped
  s08-blend-free    refs=1: the blend table freed + NULLed (c7acc40 arm)
  s09-nranges0      loop count 0: all array frees skipped
  s10-nranges7      full loop: all 7 entries of all three arrays deleted
  s11-nranges8      raw count 8: iteration 7 reads aRangeTintPeriods bytes
                    (seeded 11 22 33 44) as the pointer and deletes them
                    -- the unclamped read, same bytes both sides
  s12-ntype2        palette dtor skips the free on TYPE_RANGE mismatch
  s13-ppal-null     palette dtor deletes NULL (no NULL guard in 0x7BEEE0)

No Catch2 test: the interesting behavior needs the dtor call chain over
fake CRes/chitin objects; the differential case is the verification.
"""

from pathlib import Path
import struct

import layout

# exe literals (vanilla iwd2.exe, listing-verified 0x7AD0F0..0x7AD273)
EXE_NRANGES = 0x85E84E     # WORD, == CVidPalette::NUM_RANGES
EXE_REFS = 0x9068F8        # CVidImage::m_nBlendTableRefs
EXE_BLEND = 0x9060F0       # CVidImage::m_pBlendTable
EXE_DEL = 0x7FC984         # operator delete (VC6: one for all flavors)
EXE_CANCEL = 0x77E370      # CRes::CancelRequest
EXE_RELEASE = 0x787CE0     # CDimm::ReleaseResObject
EXE_CHITIN = 0x8CF6D8      # g_pChitin
EXE_CDIMM = 0x542          # CChitin::cDimm
EXE_PAL = 0x8              # m_cPalette (lea ecx,[esi+4] with esi=this+4)
EXE_P_OFF = 0x8            # CVidPalette::m_pPalette
EXE_TYPE_OFF = 0x14        # CVidPalette::m_nType (word)
EXE_OWNER_OFF = 0x16       # CVidPalette::m_bPaletteOwner (byte)
EXE_PA = 0x2C              # m_paletteAffects
EXE_H = (0xB4, 0xB8, 0xBC)   # m_header trio: bLoading, pRes, cResRef
EXE_B = (0xA4, 0xA8, 0xAC)   # base CResHelper trio

CASE = {
    'name': 'CVidCell::~CVidCell',
    'short': '0x7AD0F0 ~CVidCell',
    'exe': 0x7AD0F0,
    'ours': ('map', '??1CVidCell@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': None,          # raw member block; trio writes compared
    'this_size': 0x120,
    'members': (),
    'field_mapped': False,
    # 0x7AD110 stores each image's own vtable (0x85E6F4 / ours'); the zap
    # keeps "a vptr was stored at +0" as the observable (c5549d0 treatment)
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'nranges_orig': EXE_NRANGES,
        'nranges_ours': ('map', '?NUM_RANGES@CVidPalette@@2GB'),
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
        'chitin_orig': EXE_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'image': [
        {'name': 'nranges', 'orig': EXE_NRANGES,
         'ours': ('map', '?NUM_RANGES@CVidPalette@@2GB'), 'size': 2},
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

    this = blk_alloc(0x120)
    tint_blocks = [blk_alloc(0x10) for _ in range(7)]
    add_blocks = [blk_alloc(0x10) for _ in range(7)]
    light_blocks = [blk_alloc(0x10) for _ in range(7)]
    pblend = blk_alloc(0x10)
    ppal = blk_alloc(0x10)
    pres1 = blk_alloc(0x20)   # fake CResCellHeader for m_header
    pres2 = blk_alloc(0x20)   # fake CResCell for the base helper
    chitin = blk_alloc(0x2000)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x120, [])

    if side == 'orig':
        pal = EXE_PAL
        p_off, type_off, owner_off = EXE_P_OFF, EXE_TYPE_OFF, EXE_OWNER_OFF
        pa = EXE_PA
        h, b = EXE_H, EXE_B
        cdimm = EXE_CDIMM
    else:
        vc = layout.our_offsets(pdb, 'CVidCell')
        pal = vc['m_cPalette'][0]
        po = layout.our_offsets(pdb, 'CVidPalette')
        p_off = po['m_pPalette'][0]
        type_off = po['m_nType'][0]
        owner_off = po['m_bPaletteOwner'][0]
        pa = vc['m_paletteAffects'][0]
        # the range-pointer arrays inside CVIDIMG_PALETTEAFFECT
        try:
            arrays = (layout.nested_offset(pdb, 'CVidCell',
                                           ('m_paletteAffects', 'pRangeTints')),
                      layout.nested_offset(pdb, 'CVidCell',
                                           ('m_paletteAffects', 'pRangeAdds')),
                      layout.nested_offset(pdb, 'CVidCell',
                                           ('m_paletteAffects', 'pRangeLights')))
            h = (layout.nested_offset(pdb, 'CVidCell', ('m_header', 'bLoading')),
                 layout.nested_offset(pdb, 'CVidCell', ('m_header', 'pRes')),
                 layout.nested_offset(pdb, 'CVidCell', ('m_header', 'cResRef')))
        except Exception:
            arrays = (pa + 0xC, pa + 0x30, pa + 0x54)
            h = (vc['m_header'][0], vc['m_header'][0] + 4,
                 vc['m_header'][0] + 8)
        b = (vc['bLoading'][0], vc['pRes'][0], vc['cResRef'][0])
        cdimm = layout.nested_offset(pdb, 'CChitin', ('cDimm',))
    arrays_orig = (EXE_PA + 0xC, EXE_PA + 0x30, EXE_PA + 0x54)
    arrays = arrays_orig if side == 'orig' else arrays

    # statics: loop count, blend refs/table
    m.uc.mem_write(addrs['nranges_' + side],
                   struct.pack('<H', inp.get('nranges', 2)))
    blend = 0 if inp.get('no_blend') else pblend
    m.uc.mem_write(addrs['refs_' + side],
                   struct.pack('<I', inp.get('refs', 2)))
    m.uc.mem_write(addrs['blend_' + side], struct.pack('<I', blend))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    # CVidPalette member (ntype=1 TYPE_RANGE, owner, palette array present)
    m.uc.mem_write(this + pal + type_off,
                   struct.pack('<H', inp.get('nt', 1)))
    m.uc.mem_write(this + pal + owner_off, bytes([inp.get('ow', 1)]))
    m.uc.mem_write(this + pal + p_off,
                   struct.pack('<I', 0 if inp.get('no_ppal') else ppal))

    # the three range arrays, 7 slots each; entries 0 and 6 present by
    # default (mixed NULL/pattern), all 7 with arr_full, none with arr_none
    for base, blocks in zip(arrays, (tint_blocks, add_blocks, light_blocks)):
        for k in range(7):
            v = 0
            if not inp.get('arr_none') and (inp.get('arr_full') or k in (0, 6)):
                v = blocks[k]
            m.uc.mem_write(this + base + 4 * k, struct.pack('<I', v))
    # the count==8 read walks past pRangeTints[7] into aRangeTintPeriods
    m.uc.mem_write(this + arrays[0] + 0x1C, bytes([0x11, 0x22, 0x33, 0x44]))

    # the two CResHelper trios: (bLoading, pRes, cResRef[8])
    def seed_trio(trio, resblk, present, loading, empty, tag):
        m.uc.mem_write(this + trio[0], struct.pack('<I', loading))
        m.uc.mem_write(this + trio[1],
                       struct.pack('<I', resblk if present else 0))
        m.uc.mem_write(this + trio[2],
                       bytes(8) if empty else tag.encode()[:8].ljust(8, b'\0'))
    seed_trio(h, pres1, not inp.get('h_none'), inp.get('h_load', 1),
              bool(inp.get('h_empty')), 'RES1')
    seed_trio(b, pres2, not inp.get('b_none'), inp.get('b_load', 0),
              bool(inp.get('b_empty')), 'RES2')

    # operator delete: exe ONE flavor (cdecl, callers clean); ours splits
    # unsized ??_V (range arrays) / sized ??3 (palette) -- inline_ok, the
    # c5549d0 treatment (c7acc40 hit the same split; ILT hops are bare
    # jmps so the wrapper entry sees the caller stack unchanged)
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

    # CRes::CancelRequest (non-virtual on both sides: exe calls 0x77E370
    # directly with ecx=pRes) and CDimm::ReleaseResObject (ecx=cDimm,
    # push pRes) -- NOT inline_ok: these carry the row's call stream
    m.add_stub({'name': 'CRes::CancelRequest', 'kind': 'code',
                'addr': addrs['cancel_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': 'plain', 'ret': 0})
    m.add_stub({'name': 'CDimm::ReleaseResObject', 'kind': 'code',
                'addr': addrs['release_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'plain', 'ret': 0})
    return m


SETS = {
    's01-empty': dict(nranges=0, arr_none=1, h_none=1, h_empty=1,
                      b_none=1, b_empty=1, nt=0, ow=0, no_ppal=1),
    's02-defaults': {},
    's03-h-noloading': dict(h_load=0),
    's04-h-resref-empty': dict(h_empty=1),
    's05-h-null-res': dict(h_none=1),
    's06-b-loading': dict(b_load=1),
    's07-b-null-res': dict(b_none=1),
    's08-blend-free': dict(refs=1),
    's09-nranges0': dict(nranges=0),
    's10-nranges7': dict(nranges=7, arr_full=1),
    's11-nranges8-ovf': dict(nranges=8, arr_full=1),
    's12-ntype2': dict(nt=2),
    's13-ppal-null': dict(no_ppal=1),
}
