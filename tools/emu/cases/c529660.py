"""emu case 0x529660 CProjectileBAM::SetAltPalette -- the alt-palette BAM load.

exe body (0x529660..0x5297A7, `ret 4`; docs/evidence/529660.md): the arg at
[esp+0x28] is a CString BY VALUE (data pointer; the empty pre-check reads its
nDataLength at [eax-8] and `je 0x529783` skips EVERYTHING -- member writes
included -- straight to the tail destruct).  Non-empty: CResRef ctor 0x78A970
builds a stack CResRef from the chars; CResHelper<CResBitmap,1>::SetResRef is
inlined here (the docs/evidence/529660.md parity_waiver names the flagged
callees):
  - op!= 0x78AB40 vs empty sentinel 0x8C5CF8 -> same-resref `je 0x529775`
    jumps to the TAIL stores (so they run even on the early-out);
  - cancel guard pRes [esi+0x286] != 0 AND op!= "" AND bLoading
    [esi+0x282] -> CRes::CancelRequest 0x77E370;
  - op== 0x78ABB0 vs "" -> empty arm (pRes = 0, op= 0x78AD40) else
    CDimm::GetResObject(&resref, 1, 1) 0x786DF0 through [[0x8CF6D8]+0x542]:
    NULL -> pRes = 0 / cResRef = "";  non-NULL -> pRes = res,
    bLoading = 1, CRes::Request 0x77E610, op= 0x78AC30;
  - tail 0x529775: [esi+0x298] = 0 (CVidBitmap m_bDoubleSize, DWORD) and
    [esi+0x29C] = 1 (BYTE), then ~CString 0x7FCC1A on the temp at
    0x52978F (that dtor compares the header ADDRESS against the static
    empty-string header [0x8C175C] and otherwise calls free() through the
    IAT -- real CRT heap traffic on a fixture block, so it is STUBBED).

ours (src/CProjectile.cpp:3298): `if (sName == NULL || sName[0] == '\\0')
return;` then field_1E2.SetResRef(CResRef(sName), TRUE, TRUE),
field_1E2.m_bDoubleSize = FALSE, field_29C = 1.  CResHelper<CResBitmap,1>::
SetResRef is the src/CRes.h:93 header template (inlined into ours too), whose
arm order matches the exe listing above step for step.

Signature shape: the exe's by-value CString pops 4 and destructs the temp;
ours takes `const char*` (the decode path owns the CString).  The fixture
pushes the same data pointer to both sides and plants a CStringData header
(nDataLength at ptr-8 feeds the empty pre-check); the exe tail's dtor runs
on its own copy -- callee-internal cleanup -- and is stubbed ORIG-SIDE ONLY
(inline_ok, single-side stubs are legal): ours has nothing to destruct.

Stub plan (both sides, at the resource-manager seam; everything between the
seam calls -- CResRef ctor/ops, the compares -- runs REAL natively):
  gro    CDimm::GetResObject -- plain, ret = the set's object block (or 0
         for the missing set); args masked [this, &resref, 1, 1] (per-image
         manager pointer and stack temp), the two constant args compared.
  cancel CRes::CancelRequest -- plain ret 0 (both sides' guard must fire it
         on the replace set and skip it otherwise).
  request CRes::Request -- plain ret 0 (only the success arm fires it).
  memset ours-only IAT 'fill' -- ours' `cResRef = ""` zeroes through the CRT
         (the exe's VC6 static CRT stores inline), inline_ok (c52f260 idiom).
  secchk ours-only @__security_check_cookie@4, inline_ok.

Fixture: this = CProjectileBAM (field_mapped -- the compared cells are
field_1E2's nested bLoading/pRes/cResRef/m_bDoubleSize, joined by the field
map at 0x282/0x286/0x28A/0x298, and field_29C at 0x29C; ours-side offsets
live via layout.nested_offset, exe-side from the frozen CVidBitmap.h/CRes.h
comments).  m_bDoubleSize and field_29C are pre-seeded with sentinels so a
skipped tail store shows against the exe's unconditional one.  g_pChitin
planted on both sides (same fake block); obj/obj2 fake CRes blocks are the
GetResObject result and the preseeded pRes -- identical addresses both sides
so the stored pointers and the seam calls' this-pointers compare.

Sets: empty name (no writes anywhere, sentinels survive), fresh load
(success arm), missing resource (pRes/cResRef cleared arm), replace
(CancelRequest arm then success), same-resref early-out (only the tail
stores run; the helper body is skipped on both sides).

Second read (listing 0x529660-0x5297A7 against src/CProjectile.cpp:3298
and src/CRes.h:93): same, store for store, call for call.  What the five
sets above left open, and the sets that close it:
  - the CancelRequest guard has three terms (0x5296C1 pRes, 0x5296D7
    cResRef != "", 0x5296DF bLoading); no set turned the THIRD one alone:
    s06 / s07 keep a live pRes and a non-empty cResRef with bLoading 0, so
    0x5296D9 takes `je 0x5296EC` and CancelRequest is never called;
  - the GetResObject stub recorded only the ADDRESS of the CResRef built
    from the name (masked), so the name -> resref step (0x78A970, real on
    both sides: eight bytes, zero filled, lower case folded) was compared
    only through the final cResRef; the stub now records the eight bytes
    behind that argument (arg_dwords), so s08 (lower case, 12 chars) and
    s11 (one char) compare what is ASKED FOR as well as what is kept;
  - the early-out at 0x5296AA/0x5296B8 is a RAW two-dword compare (not
    the case-folding op!= used by the guard): s09 asks for the same eight
    bytes with a longer name (early-out, tail stores only) and s10 keeps
    a lower-case cResRef (raw compare misses -> the whole body runs:
    CancelRequest, GetResObject, Request).

NOT TESTED: the arm 0x5296FE-0x529715 (`op== ""` after the non-empty
pre-check: pRes = 0, cResRef = "", then the tail stores).  It needs a
CString whose length is not 0 and whose first char is NUL -- the exe's
operator=(const CString&) 0x78ACC0 copies nDataLength bytes -- which no
caller can build from a literal; ours takes the char* and returns at
sName[0], so the fixture cannot give both sides the same input there.
The sName == NULL guard is ours (the exe would read [eax-8] at 0x529680).
"""

import struct

# exe listing literals (docs/evidence/529660.md; CVidBitmap.h/CRes.h comments)
EXE_GETRES = 0x786DF0        # CDimm::GetResObject
EXE_CANCEL = 0x77E370        # CRes::CancelRequest
EXE_REQUEST = 0x77E610       # CRes::Request
EXE_GCHITIN = 0x8CF6D8       # data: g_pChitin

CASE = {
    'name': 'CProjectileBAM::SetAltPalette',
    'short': 'CProjectileBAM::SetAltPalette',
    'exe': 0x529660,
    'ours': ('map', '?SetAltPalette@CProjectileBAM@@QAEXPBD@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectileBAM',
    'this_size': 0x2A0,     # exe tail field_29C byte ends 0x2A0
    'members': ('field_1E2', 'field_29C'),
    'field_mapped': True,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'gro_orig': EXE_GETRES,
        'gro_ours': ('map', '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'cancel_orig': EXE_CANCEL,
        'cancel_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'request_orig': EXE_REQUEST,
        'request_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'gch_orig': EXE_GCHITIN,
        'gch_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        # orig-only: the exe tail destructs its by-value CString copy;
        # 0x7FCC1A frees through the CRT heap on any non-static header
        'dtor_orig': 0x7FCC1A,
        # ours-only plumbing, inline_ok
        'memset_ours': ('import', 'memset'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
}

SETS = {
    # empty name: the pre-check eats everything incl. the tail stores
    's01-empty': dict(res=b'', pres_ref=b'', pres_res=0, pres_load=0,
                      obj_ret=0),
    # fresh load: success arm end to end
    's02-load': dict(res=b'STTRAVL1', pres_ref=b'', pres_res=0, pres_load=0,
                     obj_ret='obj'),
    # GetResObject returns NULL: pRes/cResRef cleared, tail stores still run
    's03-missing': dict(res=b'STTRAVL1', pres_ref=b'', pres_res=0,
                        pres_load=0, obj_ret=0),
    # pRes/cResRef/bLoading preseeded: CancelRequest fires, then success arm
    's04-replace': dict(res=b'STTRAVL1', pres_ref=b'OLDRES00',
                        pres_res='obj2', pres_load=1, obj_ret='obj'),
    # same-resref early-out: helper body skipped, ONLY the tail stores run
    's05-same': dict(res=b'STTRAVL1', pres_ref=b'STTRAVL1',
                     pres_res='obj2', pres_load=1, obj_ret='obj'),
    # pRes live and cResRef non-empty but bLoading 0: the guard's third
    # term (0x5296DF) skips CancelRequest, then the success arm
    's06-live-noloading': dict(res=b'STTRAVL1', pres_ref=b'OLDRES00',
                               pres_res='obj2', pres_load=0, obj_ret='obj'),
    # the same with GetResObject refusing: pRes/cResRef cleared arm
    's07-live-noloading-missing': dict(res=b'STTRAVL1', pres_ref=b'OLDRES00',
                                       pres_res='obj2', pres_load=0,
                                       obj_ret=0),
    # lower case and past eight chars: the resref ASKED FOR (recorded at
    # GetResObject) is STTRAVEL: folded and cut, zero filled
    's08-long-lower': dict(res=b'sttravel123', pres_ref=b'', pres_res=0,
                           pres_load=0, obj_ret='obj'),
    # same eight bytes, longer name: the raw compare at 0x5296AA early-outs
    's09-same-past8': dict(res=b'STTRAVL1X', pres_ref=b'STTRAVL1',
                           pres_res='obj2', pres_load=1, obj_ret='obj'),
    # a lower-case cResRef kept: the early-out compares raw (it misses),
    # so the whole body runs -- CancelRequest, GetResObject, Request
    's10-case-raw': dict(res=b'STTRAVL1', pres_ref=b'sttravel1',
                         pres_res='obj2', pres_load=1, obj_ret='obj'),
    # one char: seven zero bytes behind it
    's11-short': dict(res=b'a', pres_ref=b'', pres_res=0, pres_load=0,
                      obj_ret='obj'),
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)                 # zero-filled
    sbuf = blk_alloc(0x20)                 # CString payload, header at sbuf
    T = sbuf + 12
    gch = blk_alloc(0x600)                 # fake CChitin
    obj = blk_alloc(0x40)                  # fake CRes: GetResObject result
    obj2 = blk_alloc(0x40)                 # fake CRes: preseeded pRes
    cell = blk_alloc(4)                    # holds the pushed data pointer

    blocks = [('sName', cell, 4, 'val')]   # pushes the CString data pointer
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, blocks)

    # locked header + the name chars: exe reads nDataLength at [T-8] in the
    # pre-check and its tail destruct is a no-op on the locked header
    n = len(inp['res'])
    m.uc.mem_write(sbuf, struct.pack('<iii', -1, n, 0x40)
                   + inp['res'] + b'\0' + bytes(0x10))
    m.uc.mem_write(cell, struct.pack('<I', T))
    # g_pChitin: exe [0x8CF6D8] / ours' map-named global -> the same fake block
    m.uc.mem_write(addrs['gch_' + side], struct.pack('<I', gch))

    # --- helper-subobject offsets: exe frozen comments / ours live PDB ---
    if side == 'orig':
        h_bload, h_pres, h_ref, h_dbl = 0x282, 0x286, 0x28A, 0x298
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        h_bload = layout.nested_offset(pdb, 'CProjectileBAM',
                                       ['field_1E2', 'bLoading'])
        h_pres = layout.nested_offset(pdb, 'CProjectileBAM',
                                      ['field_1E2', 'pRes'])
        h_ref = layout.nested_offset(pdb, 'CProjectileBAM',
                                     ['field_1E2', 'cResRef'])
        h_dbl = layout.nested_offset(pdb, 'CProjectileBAM',
                                     ['field_1E2', 'm_bDoubleSize'])
    off = ctx['off'][side]
    pres_res = obj2 if inp['pres_res'] == 'obj2' else inp['pres_res']
    # preseed the helper state + tail-store sentinels (identical both sides;
    # a store one side skips shows against the exe's unconditional ones)
    m.uc.mem_write(this + h_pres, struct.pack('<I', pres_res))
    m.uc.mem_write(this + h_bload, struct.pack('<I', inp['pres_load']))
    m.uc.mem_write(this + h_ref, b'%-8s' % inp['pres_ref'])
    m.uc.mem_write(this + h_dbl, struct.pack('<I', 0x11223344))
    m.uc.mem_write(this + off['field_29C'], b'\x99')

    # --- resource-manager seam, both sides ---
    m.add_stub({'name': 'CDimm::GetResObject', 'kind': 'code',
                'addr': addrs['gro_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [0, 0, 0xFF, 0xFF],
                # the CResRef ASKED FOR: the eight bytes behind &resref
                'arg_dwords': {1: [0, 4]},
                'default': {'ret': obj if inp['obj_ret'] == 'obj' else 0}})
    m.add_stub({'name': 'CRes::CancelRequest', 'kind': 'code',
                'addr': addrs['cancel_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CRes::Request', 'kind': 'code',
                'addr': addrs['request_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 0, 'default': {'ret': 0}})
    if side == 'orig':
        m.add_stub({'name': '~CString', 'kind': 'code',
                    'addr': addrs['dtor_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
    if side == 'ours':
        # ours' `cResRef = ""` zeroes through the CRT memset import (the
        # exe's VC6 static CRT stores inline)
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['memset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill', 'inline_ok': True})
        m.add_stub({'name': '@__security_check_cookie@4', 'kind': 'code',
                    'addr': addrs['secchk_ours'], 'conv': 'cdecl',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
    return m
