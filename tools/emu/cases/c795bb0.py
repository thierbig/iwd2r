"""CVidMode::CreateSurface (exe 0x795BB0) vs ours.

exe decode (0x795BB0..0x795C41, thiscall ret 8; args: (out
IDirectDrawSurface**, const CSize&)):
- ddck fill 0x795BB3..BC: both halves of a stack DDCOLORKEY = [this+
  0x1C] (m_dwGBitMask); desc zeroed with `rep stosd` 0x1B dwords
  (0x795BC0..CB) = sizeof(DDSURFACEDESC) 0x6C.
- esi = arg1 (out**), eax = arg2 (CSize*) 0x795BD4/0x795BCD.
- desc fields: dwSize 0x6C (0x795BDB), dwFlags DDSD_CAPS|HEIGHT|WIDTH=7
  (0x795BE3), dwWidth=[arg2] (0x795BFD), dwHeight=[arg2+4] (0x795C01),
  dwCaps DDCAPS_BLT=0x40 at desc+0x68 (0x795BF5).
- ddraw call 0x795BF0..19: eax=[g_pChitin 0x8CF6D8], ddobj=[eax+0x930]
  (0x795C05, CVideo::m_pDirectDraw2), thiscall CreateSurface(&desc,
  out, NULL) -- exe vtable slot 6, `call [ecx+0x18]` @0x795C16.
- HRESULT branch 0x795C1B: nonzero -> *out=NULL (0x795C1D), xor
  eax,eax, ret 8 (FALSE).  Zero -> esi=*out (0x795C2D), thiscall
  SetColorKey(DDCKEY_SRCBLT=8, &ddck) on the surface -- exe vtable slot
  29, `call [eax+0x74]` @0x795C39; HRESULT DISCARDED; mov eax,1, ret 8
  (TRUE) 0x795C3D..41.

ABI note (not a finding): ours' ddraw is the platform shim
(platform/ddraw_shim.h, "plain C++ classes ... not COM objects"),
`typedef IDirectDraw IDirectDraw2` (line 266) with CreateSurface at
SHIM slot 10 (+0x28) and shim IDirectDrawSurface::SetColorKey at shim
slot 8 (+0x20) -- vs the exe's observed slots 6 (+0x18, 0x795C16) and
29 (+0x74, 0x795C39) on the original COM objects.  Same split for the
CALLING convention: the exe's COM calls are stdcall (this pushed as
the first stack arg, 0x795C15/0x795C38; callee pops all), ours' shim
calls are plain thiscall (ecx = this).  Recorded call streams match
either way (raw args = [this, &desc, out, NULL] both sides).  The
shim's own
backend implements its slot order, so the divergence is unreachable in
ours' runtime; the fixture plants each side's stub at the slot THAT
side's compiled code calls and everything else (desc fields, ddck
source member, HRESULT branch, *out handling, DDCKEY_SRCBLT=8, BOOL
return) is compared.  Stack-local desc/ddck CONTENT is outside the
state compare (dropped stack region) and is pinned statically by this
decode + the src read (shim DDSURFACEDESC is the documented 0x6C layout
whose dwCaps lands at +0x68, same as the exe's).

Fixture: `this` = CVidMode blob with m_dwGBitMask seeded (ctx['off']);
chitin block with m_pDirectDraw2 (exe literal +0x930 @0x795C05; ours
layout.nested_offset CChitin cVideo) -> fake DD object with synthetic
vtable (stub at the per-side slot, rest named noreturn tripwires);
fake surface object likewise; CreateSurface stub writes *out = planted
surface block and returns the set's HRESULT (inp['hr']) via the stub
`writes` lane; SetColorKey stub returns DD_OK.
"""

from struct import pack

CASE = {
    'name': 'CVidMode::CreateSurface',
    'short': 'c795bb0',
    'exe': 0x795BB0,
    'ours': ('map', '?CreateSurface@CVidMode@@UAEHPAPAVIDirectDrawSurface@@ABVCSize@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidMode',
    'this_size': 0x100,
    'members': ('m_dwGBitMask',),
    'field_mapped': False,
    'returns': 'u32',
    'vptr_norm': True,
    'extra': {
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        # ours' desc zero-fill compiles to a CRT memset CALL through the
        # import thunk (exe zero-fills inline with rep stosd 0x1B dwords,
        # 0x795BC0..CB -- no orig-side stub needed).  Without the stub the
        # thunk's unbound IAT slot derails the run (observed after an
        # incremental relink moved the call from an inlined rep stosd to
        # `call _memset` @0x839b89 -> `jmp dword ptr [IAT]` @0xbc9229).
        'msetiat_ours': ('import', 'memset'),
    },
}

_OFFS = {}

_EXE_OFFS = {
    'dd2': 0x930,     # mov eax,[eax+0x930] 0x795C05 (CVideo::m_pDirectDraw2)
    'mask': 0x1C,     # mov ecx,[ecx+0x1c] 0x795BB3 (m_dwGBitMask)
}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        off = {
            'dd2': layout.nested_offset(pdb, 'CChitin',
                                        ('cVideo', 'm_pDirectDraw2')),
        }
    else:
        off = {'dd2': _EXE_OFFS['dd2']}
    _OFFS[side] = off
    return off


# Per-side vtable slots (see ABI note): (CreateSurface, SetColorKey).
_VT_SLOT = {
    'orig': {'create': 0x18, 'setck': 0x74},   # exe COM slots
    'ours': {'create': 0x28, 'setck': 0x20},   # platform/ddraw_shim.h slots
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    off = _build_offsets(side, pe)
    toff = ctx['off'][side]
    slot = _VT_SLOT[side]

    this = blk_alloc(CASE['this_size'])
    ddobj = blk_alloc(0x40)     # fake IDirectDraw2 shim object
    ddvt = blk_alloc(0x40)
    surf = blk_alloc(0x40)      # fake surface the stub hands back
    surfvt = blk_alloc(0x80)    # exe slot 29 needs the long table
    outblk = blk_alloc(8)
    sizeblk = blk_alloc(8)      # the CSize&
    cells = blk_alloc(8)
    DDSV, SCKV = STUB_PAGE + 0x500, STUB_PAGE + 0x540

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('outPtr', cells, 4, 'val'),
                 ('sizePtr', cells + 4, 4, 'val')])
    m.uc.mem_write(cells, pack('<II', outblk, sizeblk))
    m.uc.mem_write(sizeblk, pack('<ii', inp['cx'], inp['cy']))

    # g_pChitin -> chitin block; cVideo::m_pDirectDraw2 -> fake DD object.
    chitin = BLK_LO + 0x2000
    m.uc.mem_write(addrs['gpchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + off['dd2'], pack('<I', ddobj))

    # `this`: m_dwGBitMask seed (ddck source member).
    m.uc.mem_write(this + toff['m_dwGBitMask'],
                   pack('<I', inp['mask']))

    # fake DD object: synthetic vtable, CreateSurface stub at THIS side's
    # slot, every other slot the shared noreturn tripwire.
    m.uc.mem_write(ddobj, pack('<I', ddvt))
    for k in range(16):
        m.uc.mem_write(ddvt + 4 * k, pack('<I', TRIPV := STUB_PAGE + 0x580))
    m.uc.mem_write(ddvt + slot['create'], pack('<I', DDSV))

    # fake surface object: SetColorKey stub at this side's slot.
    m.uc.mem_write(surf, pack('<I', surfvt))
    for k in range(32):
        m.uc.mem_write(surfvt + 4 * k, pack('<I', TRIPV))
    m.uc.mem_write(surfvt + slot['setck'], pack('<I', SCKV))

    # CreateSurface stub: record (this, &desc, out, NULL); write *out =
    # planted surface; return the set's HRESULT (the body branches on it).
    # CONVENTION SPLIT: the exe calls the COM object -- stdcall, this is
    # the FIRST STACK arg (0x795C15 `push eax` right before
    # `call [ecx+0x18]` @0x795C16, ecx = vtable; ret 0x10 pops all 4).
    # ours' shim class is a plain C++ thiscall (ecx = this, 3 stack args,
    # callee pops 12).  Recorded raw args land identical either way
    # (ecx-this joins the stream / stack-this is slot 0), and the out
    # param is slot 2 (stdcall) vs slot 1 (thiscall).
    if side == 'orig':
        m.add_stub({'name': 'IDirectDraw2::CreateSurface', 'kind': 'code',
                    'addr': DDSV, 'conv': 'stdcall', 'nargs': 4, 'pop': 16,
                    'default': {'ret': inp['hr'],
                                'writes': [(2, [surf])]}})
        # SetColorKey: stdcall (this, 8 DDCKEY_SRCBLT, &ddck), ret 0xC;
        # HRESULT discarded by the body.
        m.add_stub({'name': 'IDirectDrawSurface::SetColorKey', 'kind': 'code',
                    'addr': SCKV, 'conv': 'stdcall', 'nargs': 3, 'pop': 12,
                    'default': {'ret': 0}})
    else:
        m.add_stub({'name': 'IDirectDraw2::CreateSurface', 'kind': 'code',
                    'addr': DDSV, 'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                    'default': {'ret': inp['hr'],
                                'writes': [(1, [surf])]}})
        m.add_stub({'name': 'IDirectDrawSurface::SetColorKey', 'kind': 'code',
                    'addr': SCKV, 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                    'default': {'ret': 0}})
        # ours' CRT memset through the import thunk (see extra note):
        # emulate the fill, never compare (arity/size are internal).
        m.add_stub({'name': 'memset', 'addr': addrs['msetiat_ours'],
                    'kind': 'iat', 'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'action': 'fill', 'inline_ok': True,
                    'default': {'ret': 0}})
    m.add_stub({'name': 'ddraw-vtable-unhooked-slot', 'kind': 'code',
                'addr': TRIPV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'noreturn': True})
    return m


_BASE = dict(hr=0, cx=640, cy=480, mask=0x07E0)

SETS = {k: dict(_BASE, **v) for k, v in {
    # success: TRUE + *out = surface + SetColorKey(8, &ddck) called.
    's1-success':     dict(),
    # fail: nonzero HRESULT -> FALSE + *out=NULL, SetColorKey NOT reached.
    's2-fail':        dict(hr=1),
    # variant: different size + GDI-style mask; desc width/height and the
    # ddck member seed change together.
    's3-variant':     dict(cx=800, cy=600, mask=0xF800),
}.items()}
