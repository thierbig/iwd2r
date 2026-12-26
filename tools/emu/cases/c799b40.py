"""0x799B40 CVidMode::RenderPoly vs ours.

exe decode (0x799B40, thiscall ret 0x14; args nSurface, CRect&, POINT*,
cpt, rgbColor -- the CRect& is pushed but never read by either side):
- bounds: nSurface >= [this+0x9C] -> xor eax; ret 0x14 (0x799B52).
- pSurfaces = [this+0xA0]; pSurface = [psarr+nSurface*4]; NULL -> ret 0x14.
- GetDC: vcall [surface_vt+0x44] (0x799B6D) with (surface, &hdc) pushed;
  &hdc = lea eax,[esp+0x18] = the nSurface stack-arg slot, reused as the
  HDC out-cell on BOTH sides (ours: lea edx,[ebp+8] 0x840FDE).  The
  stub-write plants HDCV there; 'stack'-region writes are dropped from
  the compared sequence, and ReleaseDC reads the value back.
- CheckResults(hr) runs as a real member call on both sides (exe
  0x799F40, ours ('map', ?CheckResults@CVidMode@@QAEHH@Z); return
  discarded by both wrappers) -- stubbed with the SAME name so the call
  records compare.
- retry loop: hr == 0x887601C2 (WASSTILLDRAWING) or 0x8876021C
  (SURFACELOST) loops back to the GetDC vcall.  Stub rets are static,
  so a seed inside that set would spin forever; the loop-back arm is
  NOT driven (disclosed).  set4 uses a non-retryable hr (0x88760000)
  which falls through to the failure return 0x799B99, and set5 does the
  same for ReleaseDC (fail return 0x8410B2-side arm).
- GDI: CreatePen(0,1,rgb) [0x847080], CreateSolidBrush(rgb) [0x84707c],
  SelectObject x2 [0x847054], Polygon(hdc,apt,cpt) [0x847078],
  SelectObject x2 restore, DeleteObject x2 [0x84705c] -- exe imports are
  STDCALL (callee pops; a callee-saved ebp push at 0x799BB3 is matched
  by pop ebp 0x799C21, NOT a 4th CreatePen arg).  ours calls the
  project's win32_stubs compat shims (CDECL, caller cleans --
  add esp,0x40 + add esp,4 = all 68 arg bytes) whose bodies are
  CONSTANT returns read from the build: CreatePen 0x89B7C0 xor eax/eax,
  CreateSolidBrush 0x89B7E0 xor eax/eax, SelectObject 0x89BF40 xor
  eax/eax, Polygon 0x89BF20 xor eax/eax, DeleteObject 0x89B7F0 mov
  eax,1.  The exe-side iat stubs are seeded with exactly those values
  (0,0,0,0,1) so both sides see identical GDI results; what is
  differentially measured is the 13-call sequence, every argument
  vector (rgb, width/style literals, hdc, apt pointer, cpt) and the
  wrapper's return code.
- ReleaseDC: vcall [surface_vt+0x68] (0x799C21-side) exe vs
  [surface_vt+0x3C] (0x8410xx) ours -- the compat IDirectDrawSurface
  vtable layout DIFFERS between the sides (frozen ABI note, same
  methods): the fake surface vtable plants BOTH sides' slots at one
  shared hook per method (GetDC STUB_PAGE+0x200, ReleaseDC
  STUB_PAGE+0x210).  exe pushes (surface, arg) COM-style (2 stack
  args); ours is the shim thiscall (this=surface, 1 stack arg) --
  recorded per side as in 798F90's unlock, vectors align to
  (surface, hdc-cell/hdc) with equal length and content.
Sets cover the happy path (ret TRUE, all 13 calls), pSurfaces[0] NULL,
bounds fail, GetDC failure (ret FALSE after GetDC+CheckResults),
ReleaseDC failure (full GDI path, ret FALSE), and an argument variant
(different rgb/apt/rect) proving propagation into the GDI vectors.
"""

from struct import pack

CASE = {
    'name': 'CVidMode::RenderPoly',
    'short': 'c799b40',
    'exe': 0x799B40,
    'ours': '?RenderPoly@CVidMode@@UAEHIAAVCRect@@PAUPOINT@@HI@Z',
    'convention': 'thiscall',
    'this_class': 'CVidMode',
    'this_size': 0xB0,     # covers vtable +0, m_nSurfaces 0x9C,
                           # pSurfaces 0xA0
    'members': ('m_nSurfaces', 'pSurfaces'),
    'field_mapped': False, # exe offsets frozen; ours via layout
    'extra': {
        'chk_orig': 0x799F40,
        'chk_ours': ('map', '?CheckResults@CVidMode@@QAEHH@Z'),
        # exe IAT slots (GDI32.dll DIRECTORY_ENTRY_IMPORT, pefile):
        # CreatePen 0x847080, CreateSolidBrush 0x84707C, SelectObject
        # 0x847054, Polygon 0x847078, DeleteObject 0x84705C.
        'pen_orig': 0x847080,
        'pen_ours': ('map', '?CreatePen@@YAPAUHPEN__@@HHI@Z'),
        'csb_orig': 0x84707C,
        'csb_ours': ('map', '?CreateSolidBrush@@YAPAUHBRUSH__@@I@Z'),
        'sel_orig': 0x847054,
        'sel_ours': ('map', '?SelectObject@@YAPAXPAUHDC__@@PAX@Z'),
        'poly_orig': 0x847078,
        'poly_ours': ('map', '?Polygon@@YAHPAUHDC__@@PBUPOINT@@H@Z'),
        'del_orig': 0x84705C,
        'del_ours': ('map', '?DeleteObject@@YAHPAX@Z'),
    },
    'returns': 'u32',
    'vptr_norm': True,
}

_OFFS = {}

_EXE_OFFS = {
    'nsurf': 0x9C,         # 0x799B4A cmp eax,[ebx+0x27*4]
    'psurf': 0xA0,         # 0x799B55 mov ecx,[ebx+0xA0]
}

HDCV = 0x20000000       # not in any mapped emu region


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        vm = layout.our_offsets(pdb, 'CVidMode')
        off = {'nsurf': vm['m_nSurfaces'][0], 'psurf': vm['pSurfaces'][0]}
    else:
        off = dict(_EXE_OFFS)
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STUB_PAGE
    BLK_PTR[0] = BLK_LO

    off = _build_offsets(side, pe)

    this = blk_alloc(CASE['this_size'])
    apt = blk_alloc(16)     # 4 POINTs
    cns = blk_alloc(4)
    ca3 = blk_alloc(16)
    capt = blk_alloc(4)
    ccpt = blk_alloc(4)
    crgb = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nSurface', cns, 4, 'val'),
                 ('a3', ca3, 16, 'ref'),
                 ('apt', capt, 4, 'val'),
                 ('cpt', ccpt, 4, 'val'),
                 ('rgbColor', crgb, 4, 'val')])
    m.uc.mem_write(cns, pack('<I', inp['nsurface']))
    m.uc.mem_write(ca3, pack('<iiii', *inp['a3']))
    m.uc.mem_write(apt, pack('<8i', *inp['pts']))
    m.uc.mem_write(capt, pack('<I', apt))  # self-referential: the cell
    m.uc.mem_write(ccpt, pack('<I', inp['cpt']))
    m.uc.mem_write(crgb, pack('<I', inp['rgb']))

    # pSurfaces array + one fake surface block (deterministic bump, same
    # value both sides).  s0=0 seeds the NULL-surface arm.
    surf = blk_alloc(0x40)
    psarr = blk_alloc(8)
    m.uc.mem_write(this + off['nsurf'], pack('<I', inp['nsurf']))
    m.uc.mem_write(this + off['psurf'], pack('<I', psarr))
    m.uc.mem_write(psarr, pack('<I', surf if inp['s0'] else 0))

    # Fake vtables.  this's is never dispatched through by RenderPoly
    # but planted anyway (norm parity with 798F90).  The surface vtable
    # carries BOTH sides' slots: exe COM +0x44 GetDC / +0x68 ReleaseDC,
    # ours compat +0x38 / +0x3C, aimed at one shared hook per method.
    fvt = blk_alloc(0x100)
    m.uc.mem_write(this, pack('<I', fvt))
    fvt2 = blk_alloc(0x100)
    m.uc.mem_write(surf, pack('<I', fvt2))
    m.uc.mem_write(fvt2 + 0x44, pack('<I', STUB_PAGE + 0x200))
    m.uc.mem_write(fvt2 + 0x38, pack('<I', STUB_PAGE + 0x200))
    m.uc.mem_write(fvt2 + 0x68, pack('<I', STUB_PAGE + 0x210))
    m.uc.mem_write(fvt2 + 0x3C, pack('<I', STUB_PAGE + 0x210))

    # GetDC: exe pushes (surface, &hdc) COM-style, callee pop 8; ours
    # is the shim thiscall (this=surface, &hdc), callee pop 4.  Same
    # hook literal both sides (the fake vtable routes each side's own
    # slot there), so the call records compare by name + vector.  The
    # write plants HDCV into the &hdc out-cell (the reused nSurface
    # stack-arg slot on both sides; a 'stack'-region write, dropped
    # from the compared sequence but read back by ReleaseDC).
    if side == 'orig':
        m.add_stub({
            'name': 'IDirectDrawSurface::GetDC', 'kind': 'func',
            'addr': STUB_PAGE + 0x200, 'conv': 'cdecl', 'nargs': 2,
            'pop': 8,
            'default': {'ret': inp['gdc'],
                        'writes': [(1, [(HDCV, 4)])]},
        })
        m.add_stub({
            'name': 'IDirectDrawSurface::ReleaseDC', 'kind': 'func',
            'addr': STUB_PAGE + 0x210, 'conv': 'cdecl', 'nargs': 2,
            'pop': 8,
            'default': {'ret': inp['rdc']},
        })
    else:
        m.add_stub({
            'name': 'IDirectDrawSurface::GetDC', 'kind': 'func',
            'addr': STUB_PAGE + 0x200, 'conv': 'thiscall', 'nargs': 1,
            'pop': 4,
            'default': {'ret': inp['gdc'],
                        'writes': [(1, [(HDCV, 4)])]},
        })
        m.add_stub({
            'name': 'IDirectDrawSurface::ReleaseDC', 'kind': 'func',
            'addr': STUB_PAGE + 0x210, 'conv': 'thiscall', 'nargs': 1,
            'pop': 4,
            'default': {'ret': inp['rdc']},
        })
    # CheckResults is a real member fn on both sides (exe 0x799F40,
    # ours 0x839600 via ILT); stubbed under the same name so the two
    # records compare; its return is discarded by both wrappers.
    m.add_stub({
        'name': 'CVidMode::CheckResults', 'kind': 'func',
        'addr': addrs['chk_' + side], 'conv': 'thiscall', 'nargs': 1,
        'pop': 4,
        'default': {'ret': 1},
    })
    # GDI: exe = stdcall imports (iat kind, callee pops); ours = the
    # win32_stubs cdecl compat shims whose constant returns were read
    # from the build (see header) and are mirrored in the exe-side
    # stub rets.  Push order is identical on both sides (both compile
    # the same right-to-left cdecl call sites), so the arg vectors
    # compare exactly.
    gdi = (
        ('CreatePen', 'pen', 3, 12, 0),
        ('CreateSolidBrush', 'csb', 1, 4, 0),
        ('SelectObject', 'sel', 2, 8, 0),
        ('Polygon', 'poly', 3, 12, 0),
        ('DeleteObject', 'del', 1, 4, 1),
    )
    for name, key, n, pop, ret in gdi:
        if side == 'orig':
            m.add_stub({
                'name': name, 'kind': 'iat',
                'addr': addrs[key + '_orig'], 'conv': 'stdcall',
                'nargs': n, 'pop': pop,
                'default': {'ret': ret},
            })
        else:
            m.add_stub({
                'name': name, 'kind': 'func',
                'addr': addrs[key + '_ours'], 'conv': 'cdecl',
                'nargs': n, 'pop': 0,
                'default': {'ret': ret},
            })
    return m


_SETS_BASE = {
    'nsurface': 0,
    'nsurf': 1,             # m_nSurfaces
    's0': 1,                # pSurfaces[0] non-NULL
    'gdc': 0,               # GetDC hr (DD_OK)
    'rdc': 0,               # ReleaseDC hr
    'rgb': 0x11223344,      # not an address literal in either image
    'a3': (10, 10, 100, 100),
    'pts': (30, 30, 60, 30, 60, 60, 30, 60),
    'cpt': 4,
}

SETS = {
    'set1-happy':          dict(_SETS_BASE),
    # pSurfaces[0] NULL -> ret FALSE before GetDC, no calls.
    'set2-surface-null':   dict(_SETS_BASE, s0=0),
    # nSurface(1) >= m_nSurfaces(1) -> ret FALSE, no calls.
    'set3-bounds':         dict(_SETS_BASE, nsurface=1),
    # GetDC hr 0x88760000: not WASSTILLDRAWING/SURFACELOST/OK ->
    # CheckResults then failure return.  (A retryable hr would spin:
    # static stub rets cannot drive the loop-back arm -- disclosed.)
    'set4-getdc-fail':     dict(_SETS_BASE, gdc=0x88760000),
    # ReleaseDC fails after the full GDI path -> ret FALSE.
    'set5-releasedc-fail': dict(_SETS_BASE, rdc=0x88760000),
    # Argument variant: rgb/points/rect propagation into the GDI
    # vectors (CreatePen/CreateSolidBrush rgb, Polygon apt/cpt).
    'set6-arg-variant':    dict(_SETS_BASE, rgb=0x01020304,
                                pts=(5, 9, 77, 12, 40, 99, 3, 64),
                                a3=(1, 2, 3, 4)),
}
