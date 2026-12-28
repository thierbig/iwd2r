"""0x7ACE50 CVidCell::CVidCell(CResRef, BOOL) -- construct the cell: base
CVidImage init, zero both request helpers, fully inline SetResRef against
both slots, cache the header-empty flag, store the tail fields.

exe (listing /tmp/t209/7ace50.txt, ret 0xC): SEH frame; base ctor
CVidImage::CVidImage 0x7ACA60 on this+4 (out of line, real on both
sides); helper init 0x7ACE7A-0x7ACED7 zeroing BOTH CResHelper records
(pRes/bLoading stores + CResRef::CResRef 0x78A960 + operator=
0x78AD40(&EMPTY 0x8C5CF8) for cResRef@0xAC and m_header.cResRef@0xBC);
derived vtable store `mov [esi],0x85e6f4` at 0x7ACEE7 (mid-body, after
the helper init); then the FULLY INLINED SetResRef body -- part 1
(CResHelper<CResCell,1000>, nType 0x3E8, bWarning = ebx = TRUE, no
bSetAutoRequest branch: the constant TRUE is folded, the assign arm
ALWAYS does bLoading=TRUE + CRes::Request 0x77E610) and part 2
(CResHelper<CResCellHeader,1100> at 0xB4/0xB8/0xBC, nType 0x44C,
bWarning = ebp = FALSE, fast compare via ILT thunk 0x40F940 ->
0x78ABB0); tail (0x7AD081): if pRes(0xA8) != NULL, operator==(&
headerRef, &EMPTY) -> header block [pRes+0x7E] = result
(CRes::m_bCacheHeader); then the tail field stores 0xD6 =
bDoubleSize([esp+0x3c]), dword 0xC8 = 1, word 0xC4 = 0, word 0xC6 =
0, dword 0xCC = 0, dword 0xD0 = 0, byte 0xD4 = 1; `mov eax,esi` --
ctors return this in eax, hence 'returns': 'ptr'.
ours (src/CVidCell.cpp:32) is the same shape but calls the out-of-
line SetResRef (NOTE: Uninline. -- DELIBERATE DEVIATION, do not
"fix"); non-stubbed real calls are invisible to the compared call
list, so only the three shared callees are stubbed and they fire at
the same callee addresses from whichever body issued them.

The ctor case starts from ZEROED this-resident memory (both sides),
so the cancel chain (pRes != NULL && ref != EMPTY && bLoading) is
UNREACHABLE -- the ctor's own helper init wipes any preset before
part 1 reads it -- and a part-2 fast-compare skip is unreachable too
(m_header.cResRef starts EMPTY, so part 2 only skips when cNew is
EMPTY, which skips part 1 the same way: that is set ct-empty).  The
sets cover: both fast compares (ct-empty), fresh assign + Request on
both parts with the tail header cache store (ct-fresh), and the
stub-ret flip GetResObject NULL on part 1 (EMPTY arm) / block on
part 2 (assign arm), which also compares bWarning TRUE vs the part-2
constant FALSE through arg_masks (ct-missing).

Second read (Task 259): the listing (0x7ACE50..0x7AD0E6) against
src/CVidCell.cpp:34, CVidCell::SetResRef (0x58FC70) and the CResHelper
body, same -- base ctor on this+4, both helper records built as CResRef()
/ pRes=NULL / cResRef="" / bLoading=0, the derived vtable store at
0x7ACEE7 between the helper init and SetResRef, part 1 GetResObject(ref,
1000, TRUE), part 2 (ref, 1100, FALSE), bLoading=1 + Request in the
assign arm of each part, the tail store pRes->m_bCacheHeader (+0x7E) =
(m_header.cResRef == ""), then 0xD6 = bDoubleSize, 0xC8 = 1, words 0xC4 /
0xC6 = 0, 0xCC = 0, 0xD0 = 0, byte 0xD4 = 1, eax = this.  Corrections to
the text above: the GetResObject bWarning slot was masked to 0 on both
sides, so "compares bWarning TRUE vs the part-2 constant FALSE" was not
true; it compares now, as does the low word of nType.  ct-no-header is the
tail arm the three older sets missed (cell found, header not: the cache
flag gets the TRUE result over the 0x77 sentinel; bDoubleSize = 2 passes
through); ct-fresh reads 0 there (header found, ref not empty).

cNewResRef is a BY-VALUE CResRef: VC6 pushes the 8 POD bytes as two
consecutive dwords (exe reads them back from its frame at
[esp+0x34]/[esp+0x38]; ret 0xC = 2 ref dwords + BOOL).  Machine has
no 8-byte inline push, so the fixture uses two adjacent 4-byte 'val'
blocks over one planted CResRef (start() reads the dword AT each
address and pushes the value; arg_blocks[0] lands at entry+4, so the
low dword must come first).  The exe operates on its stack copy --
the ref block itself is never written, so it is invisible to the
state compare, which is exactly right for a by-value arg.

Base-ctor callee contract (c7ACA60 precedent, same CRT hazard): the
base ctor builds the blend table on the refs 0-> transition, and its
exe build arm ends in `push 0x20000; call 0x7FC95B` (operator new,
ILT) -- unstubbed, VC6's static-CRT heap path crawls an unbound
import into the zero bytes at 0x4a3a90 (`add [eax], al`,
UC_ERR_READ_UNMAPPED at eip=0x4a3a91, EMU_DEBUG_TRACE window
0x7e9772..0x7e9897).  So operator_new is stubbed both sides (exe
0x7FC95B / ours ??_U@YAPAXI@Z) retting a fixed 0x20000 heap block,
and the table fill stays REAL code on both sides (exe inlined triple
loop, ours live BuildBlendTable) -- the refs gate itself is 7ACA60's
dedicated row; here it runs as unavoidable shared-callee context,
seeded refs=0 so every set takes the first-image path.  The nested
CVidPalette::CVidPalette (0x7BEEA0) is stubbed inline_ok per side
(member writes out of scope symmetrically, ret = the member this+8),
and OURS-side only a memset iat 'fill' stub (the exe inlines its
zero-fills, ours imports memset).  refs/blend statics are seeded
(refs from inp, blend 0) and watched as image lanes so the 0->1 and
table-pointer stores land in the compared state.

vptr_norm is REQUIRED: both sides store a per-image vtable at
[this+0] (exe 0x85e6f4 at 0x7ACEE7, ours its own) and the base ctor
stores one at [this+4]; zapping own-image pointers makes the state
compare data-only, which is the Task-178 plain-ctor precedent.
Ours-side offsets asserted via layout against the exe literals
(0xA4/0xA8/0xAC helper base, 0xB4/0xB8/0xBC m_header, 0xC4/0xC6
words, 0xC8/0xCC/0xD0/0xD4/0xD6 tail stores, CResCell::m_bCacheHeader
0x7E).  g_pChitin stays zero on both sides (GetResObject receiver is
pure pointer arithmetic, masked with arg_masks slot 0).
"""

import struct
from pathlib import Path

EXE_RUN = 0x7ACE50
EXE_GETRES = 0x786DF0        # CDimm::GetResObject
EXE_REQUEST = 0x77E610       # CRes::Request
EXE_CANCEL = 0x77E370        # CRes::CancelRequest (unreachable here,
                             # stubbed anyway so a surprise call is visible)
EXE_PAL_CTOR = 0x7BEEA0      # CVidPalette::CVidPalette (base-ctor callee)
EXE_NEW = 0x7FC95B           # operator new (VC6, one for all flavors)
EXE_BLEND = 0x9060F0         # CVidImage::m_pBlendTable
EXE_REFS = 0x9068F8          # CVidImage::m_nBlendTableRefs

CASE = {
    'name': 'CVidCell::CVidCell',
    'short': 'VidCell::ctor',
    'exe': EXE_RUN,
    'ours': ('map', '??0CVidCell@@QAE@VCResRef@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidCell',
    'this_size': 0xE0,        # covers m_bShadowOn 0xD4 / m_bDoubleSize 0xD6
    'members': ('m_header', 'm_bDoubleSize', 'm_nCurrentFrame',
                'm_nCurrentSequence', 'field_C8', 'm_bPaletteChanged',
                'm_pFrame', 'm_bShadowOn', 'm_nFxSurface'),
    'field_mapped': False,
    'vptr_norm': True,        # ctor stores per-image vtables at +0/+4
    # rgbTintColor 0xFFFFFF lands inside OURS' image span (0x400000 +
    # ~0xD00000) but outside the exe's, so the vptr_norm zap zeroes it
    # one-sidedly; the whole paletteAffects block is plain data (colors
    # + range arrays, no pointers stored here) -- c43f6d0 precedent
    'vptr_keep_members': ('m_paletteAffects',),
    'extra': {
        'getres_ours': ('map',
            '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'req_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'cnl_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'pc_ours': ('map', '??0CVidPalette@@QAE@G@Z'),
        'nw_ours': ('map', '??_U@YAPAXI@Z'),
        # memset exists only in OURS' import table (the exe's CRT is
        # statically linked and inlines it) -- ours-side stub only
        'ms_ours': ('import', 'memset'),
        'refs': EXE_REFS,
        'refs_ours': ('map', '?m_nBlendTableRefs@CVidImage@@2HA'),
        'blend': EXE_BLEND,
        'blend_ours': ('map', '?m_pBlendTable@CVidImage@@2PAEA'),
    },
    # the blend statics land in the compared state (refs 0->1,
    # m_pBlendTable 0->block on every set: first-image path)
    'image': [
        {'name': 'refs', 'orig': EXE_REFS,
         'ours': ('map', '?m_nBlendTableRefs@CVidImage@@2HA'), 'size': 4},
        {'name': 'blend', 'orig': EXE_BLEND,
         'ours': ('map', '?m_pBlendTable@CVidImage@@2PAEA'), 'size': 4},
    ],
    'returns': 'ptr',         # `mov eax,esi`: ctors return this
}


def _refbytes(s):
    b = s.encode() if s else b''
    assert len(b) <= 8, s
    return b.ljust(8, b'\x00')


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import (BLK_LO, BLK_PTR, HEAP_LO, HEAP_SZ, Machine,
                         blk_alloc)
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    table = HEAP_LO + HEAP_SZ - 0x30000   # blend table: 0x20000 does not
    assert table + 0x20000 <= HEAP_LO + HEAP_SZ   # fit the blk area

    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        co = layout.our_offsets(pdb, 'CVidCell')
        for nm, x in (('bLoading', 0xA4), ('pRes', 0xA8),
                      ('cResRef', 0xAC), ('m_header', 0xB4),
                      ('m_nCurrentFrame', 0xC4), ('m_nCurrentSequence', 0xC6),
                      ('field_C8', 0xC8), ('m_bPaletteChanged', 0xCC),
                      ('m_pFrame', 0xD0), ('m_bShadowOn', 0xD4),
                      ('m_bDoubleSize', 0xD6)):
            assert co[nm][0] == x, (nm, hex(co[nm][0]))
        assert layout.nested_offset(
            pdb, 'CVidCell', ('m_header', 'bLoading')) == 0xB4
        assert layout.nested_offset(
            pdb, 'CVidCell', ('m_header', 'pRes')) == 0xB8
        assert layout.nested_offset(
            pdb, 'CVidCell', ('m_header', 'cResRef')) == 0xBC
        assert layout.our_offsets(
            pdb, 'CResCell')['m_bCacheHeader'][0] == 0x7E

    this = blk_alloc(CASE['this_size'])
    ha = blk_alloc(0x90)      # CResCell slot block (helper 1 pRes)
    hb = blk_alloc(0x90)      # CResCellHeader slot block (header pRes)
    refblk = blk_alloc(8)     # by-value CResRef content
    vals = blk_alloc(4)       # bDoubleSize ('val' mode reads the dword AT
                              # the address, so it needs a planted block)

    # NO set_this calls: the ctor must build the cell from zeroed memory,
    # exactly like the process would.
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('cNewResRef_lo', refblk, 4, 'val'),
                 ('cNewResRef_hi', refblk + 4, 4, 'val'),
                 ('bDoubleSize', vals, 4, 'val')])

    # ---- pRes blocks: sentinel at m_bCacheHeader so the tail store
    # shows up as 0-over-0x77 in the compared heap ----
    for blk in (ha, hb):
        m.uc.mem_write(blk + 0x7E, p('<I', 0x77))

    m.uc.mem_write(refblk, _refbytes(inp['cnew']))
    m.uc.mem_write(vals, p('<I', inp['ds']))

    # blend statics: refs seeded 0 (first image -> both sides build the
    # real 0x20000 table), blend pointer seeded 0
    m.uc.mem_write(addrs['refs' if side == 'orig' else 'refs_ours'],
                   p('<I', inp.get('refs', 0)))
    m.uc.mem_write(addrs['blend' if side == 'orig' else 'blend_ours'],
                   p('<I', 0))

    # scripted GetResObject rets: '0' = NULL (EMPTY arm), 'a'/'b' =
    # the pool blocks (assign arm)
    rets = {'0': 0, 'a': ha, 'b': hb}
    getres = [rets[t] for t in inp['getres']]

    for spec in ({'name': 'CDimm::GetResObject', 'kind': 'code',
                  'addr': EXE_GETRES, 'conv': 'thiscall',
                  'nargs': 3, 'pop': 12,
                  'arg_masks': [0, None, 0xFFFF, None],
                  'default': {'ret': 0}, 'rets': getres},
                 {'name': 'CRes::Request', 'kind': 'code',
                  'addr': EXE_REQUEST, 'conv': 'thiscall',
                  'nargs': 0, 'pop': 0, 'arg_masks': [None],
                  'default': {'ret': 1}, 'rets': list(inp['req'])},
                 {'name': 'CRes::CancelRequest', 'kind': 'code',
                  'addr': EXE_CANCEL, 'conv': 'thiscall',
                  'nargs': 0, 'pop': 0, 'arg_masks': [None],
                  'default': {'ret': 1}, 'rets': list(inp['cnl'])},
                 {'name': 'CVidPalette_ctor', 'kind': 'code',
                  'addr': EXE_PAL_CTOR, 'conv': 'thiscall',
                  'nargs': 1, 'pop': 4,
                  'default': {'ret': this + 8}, 'inline_ok': True},
                 {'name': 'operator_new', 'kind': 'code',
                  'addr': EXE_NEW, 'conv': 'cdecl',
                  'nargs': 1, 'pop': 0, 'arg_masks': [0],
                  'default': {'ret': table}, 'inline_ok': True}):
        m.add_stub(spec)
    if side == 'ours':
        for spec in ({'name': 'CDimm::GetResObject', 'kind': 'code',
                      'addr': addrs['getres_ours'], 'conv': 'thiscall',
                      'nargs': 3, 'pop': 12,
                      'arg_masks': [0, None, 0xFFFF, None],
                      'default': {'ret': 0}, 'rets': getres},
                     {'name': 'CRes::Request', 'kind': 'code',
                      'addr': addrs['req_ours'], 'conv': 'thiscall',
                      'nargs': 0, 'pop': 0, 'arg_masks': [None],
                      'default': {'ret': 1}, 'rets': list(inp['req'])},
                     {'name': 'CRes::CancelRequest', 'kind': 'code',
                      'addr': addrs['cnl_ours'], 'conv': 'thiscall',
                      'nargs': 0, 'pop': 0, 'arg_masks': [None],
                      'default': {'ret': 1}, 'rets': list(inp['cnl'])},
                     {'name': 'CVidPalette_ctor', 'kind': 'code',
                      'addr': addrs['pc_ours'], 'conv': 'thiscall',
                      'nargs': 1, 'pop': 4,
                      'default': {'ret': this + 8}, 'inline_ok': True},
                     {'name': 'operator_new', 'kind': 'code',
                      'addr': addrs['nw_ours'], 'conv': 'cdecl',
                      'nargs': 1, 'pop': 0, 'arg_masks': [0],
                      'default': {'ret': table}, 'inline_ok': True},
                     {'name': 'memset', 'kind': 'iat',
                      'addr': addrs['ms_ours'], 'conv': 'cdecl',
                      'nargs': 3, 'pop': 0, 'action': 'fill',
                      'inline_ok': True}):
            m.add_stub(spec)
    return m


def _s(**kw):
    base = dict(cnew='DEFRES', ds=0, getres=(), req=(), cnl=())
    base.update(kw)
    return base


SET_LIST = (
    # cNew all-zero == the freshly-emptied refs -> BOTH inline fast
    # compares take the skip arm; tail pRes==NULL skips the cache;
    # only the helper init + tail field stores differ-making writes
    ('ct-empty', _s(cnew='', ds=0)),
    # fresh assign + Request on BOTH parts (bWarning TRUE part 1 /
    # FALSE part 2 through arg_masks), tail header cache 0x77->0,
    # m_bDoubleSize = 1
    ('ct-fresh', _s(cnew='DEFRES', ds=1,
                    getres=('a', 'b'), req=(1, 1))),
    # STUB-RET FLIP: part-1 GetResObject NULL (EMPTY arm: pRes=NULL,
    # cResRef=EMPTY), part-2 a block (assign arm + Request) -> tail
    # pRes==NULL skips the cache; one call per branch
    ('ct-missing', _s(cnew='NEWREF', ds=1,
                      getres=('0', 'b'), req=(1,))),
    ('ct-no-header', _s(cnew='HASCELL', ds=2,
                        getres=('a', '0'), req=(1,))),
)

SETS = dict(SET_LIST)
