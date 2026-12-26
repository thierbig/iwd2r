"""emu case 0x792E60 CVidFont::GetStringLengthEx
(ours ?GetStringLengthEx@CVidFont@@QAEHHABVCString@@E@Z).

LONG CVidFont::GetStringLengthEx(INT nSurface, const CString& sString,
BOOLEAN bDemanded) -- thiscall, ret 0xC (exe caller 0x792D6E..0x792D79
pushes ecx=bDemanded, edx=&sString, 0=nSurface then cleans 0xC; ours
CVidFont.cpp:83).  Measures sString's width on the nSurface backbuffer
via GDI.

exe listing 0x792E60..: (1) assert guard [g_pChitin+0x91C]
(cVideo.Is3dAccelerated, inlined load) -> CUtil::UtilAssert(0xE3,...)
falls through 0x792E6C..; (2) [this+0xA8] pRes NULL ->
UtilAssert(0xF2,...) -> return -1; (3) [g_pChitin+0x3C4] pActiveEngine
/ [pActiveEngine+4] pVidMode (inlined GetCurrentVideoMode) NULL ->
return -1; (4) pSurface = [pVidMode+0xA0] pSurfaces[nSurface]
(0x792E8E-ish); (5) retry loop virtual [vt+0x44] GetDC(&hDC) +
CVidMode::CheckResults(hr) 0x799F40 while hr is SURFACELOST
(0x887601C2) / WASSTILLDRAWING (0x8876021C); hr != DD_OK -> return 0;
(6) [this+0x4DE] m_bFontSet == 0 -> CVidFont::SetTextFontEx(nSurface,
hDC) 0x793390; (7) SelectObject(hDC, [this+0x4DA] m_hFont);
(8) GetTextExtentPoint32A(hDC, data, len = data[-8] (CString
length prefix), &SIZE); (9) SelectObject(hDC, saved); (10) retry loop
virtual [vt+0x68] ReleaseDC(hDC) + CheckResults; return SIZE.cx.

ours (src/CVidFont.cpp:83) is arm-for-arm the same shape; ours'
disassembly (RelWithDebInfo 0x82AC10..0x82AD10) confirms the literal
offsets 0x91C/0xA8/0x4DE/0x4DA/0xA0 and retry codes 0x887601C2 /
0x8876021C match the exe.  Two per-side seams: (a) ours calls
CChitin::GetCurrentVideoMode (out-of-line 0x82AC3C) where the exe
inlines the [pActiveEngine+4] load -- ours-only stub (inline_ok),
exe reads the planted warp cell; (b) ours' IDirectDrawSurface compat
vtable puts GetDC/ReleaseDC at slots 0x38/0x3C where the exe's real
ddraw vtable uses 0x44/0x68 -- the synthetic surface vtable plants
per-side slots at the same object.

Fixture:
- this = a zero-filled max(0x500, our_end) block; [this+pRes] planted
  0x62F00020 (never dereferenced here, only NULL-checked);
  [this+m_bFontSet] = inp['fontset']; [this+m_hFont] = 0x62F00030
  (passed straight to SelectObject).  [g_pChitin] points at a fresh
  0x1000 block: [chitin+0x91C] reads 0 (Is3dAccelerated false) on both
  sides, [chitin+pActiveEngine] = warp, [warp+pVidMode] = vidmode (or
  NULL for the novm set); [vidmode+pSurfaces] = sarr and
  [sarr + 4*nSurface] = surf (the body indexes pSurfaces[n], not [0]).
- surface vtable: [surf] = vt; kind-'iat' stubs at vt+0x44/vt+0x68
  (exe) / vt+0x38/vt+0x3C (ours), thiscall pop 8.  GetDC's scripted
  rets go through rets_writes so the OUT &hDC stack cell receives the
  same HDC (0x62F00000) on every call on both sides.
- gdi32 seams hooked where each side calls them (the row-3 pattern):
  exe at its vanilla GDI32 IAT slot literals (kind 'iat' -- load-time
  extra resolution runs every spec against OURS' PE, so exe import
  slots must be literals), ours at the cdecl iwd2r_platform:win32_stubs
  wrappers the engine calls (kind 'code', map-resolved).  Per-side
  conv/pop (exe stdcall callee-pops, ours cdecl caller-pops) keeps ESP
  in sync; the same arg lists make the streams compare, except
  GetTextExtentPoint32A's &SIZE (per-side stack cell, masked 0; the
  rets_writes still put the same SIZE {0x2A,0x10} through the real
  pointer on both sides).
- CString: VC6 object = {char* m_pchData} at offset 0, passed by ref;
  the data buffer carries the length prefix (len at data-8, alloc 0x40
  at data-4) so GetLength() == inp len on both sides (exe reads
  data[-8] at 0x7931xx; ours 0x82ACC6).
- Waivers: CUtil::UtilAssert 0x780C00 is __declspec(noreturn) on ours
  and dies as a termination while the exe's arms fall through (0xE3)
  or return -1 (0xF2) (c4022e0 precedent) -- the assert arms are NOT
  driven: every set keeps [chitin+0x91C] == 0 (fresh block) and pRes
  non-NULL.  CVidFont::SetTextFontEx 0x793390 (its own row) is stubbed
  both sides, default ret 1.  CVidMode::CheckResults 0x799F40 (its own
  row) is stubbed both sides -- its BOOL is discarded by both callers;
  the retry is driven by GetDC/ReleaseDC's scripted rets instead.

SETS (stub-driven control flow under test):
- base       nSurface 0, 'Hello', font set -> GetDC/SelectObject/
             GetTextExtentPoint32A/SelectObject/ReleaseDC -> 0x2A.
- nsurface1  nSurface 1 -> the body indexes pSurfaces[1].
- fontset0   m_bFontSet = 0 -> SetTextFontEx fires between GetDC and
             SelectObject (FLIP).
- gdc-lost   GetDC rets [SURFACELOST, DD_OK] -> the retry loop runs 2x
             GetDC + 2x CheckResults, then proceeds (FLIP).
- gdc-fail   GetDC rets DDERR_INVALIDOBJECT (nonzero, non-retry) ->
             return 0, no GDI/ReleaseDC calls (FLIP).
- rdc-lost   ReleaseDC rets [SURFACELOST, DD_OK] -> release-side retry
             loop, then return 0x2A (FLIP).
- empty      '' -> GetTextExtentPoint32A len 0, SIZE {0,0} -> 0.
- bd1        bDemanded 1 -- unused by both bodies, arg parity only.
- novm       [warp+pVidMode] = 0 (exe inline load) / GetCurrentVideoMode
             rets 0 (ours stub) -> return -1, no seams called.
"""

import struct

EXE_G_CHITIN = 0x8CF6D8          # g_pChitin
EXE_STFE = 0x793390              # CVidFont::SetTextFontEx
EXE_CHECKRESULTS = 0x799F40      # CVidMode::CheckResults
EXE_SELECTOBJECT_IAT = 0x847054  # vanilla exe GDI32 IAT slot SelectObject
EXE_GTEP_IAT = 0x847050          # vanilla exe GDI32 IAT slot
                                 # GetTextExtentPoint32A

DD_OK = 0
DDERR_SURFACELOST = 0x887601C2
DDERR_INVALIDOBJECT = 0x88760141

PRES_OFF_EXE = 0xA8             # frozen: decompile [this+0xa8] pRes

HDC = 0x62F00000                 # GetDC's scripted OUT hDC
HFONT = 0x62F00030               # planted m_hFont
PRES = 0x62F00020                # planted pRes (NULL-check only)
CX, CY = 0x2A, 0x10              # scripted SIZE from GetTextExtentPoint32A

CASE = {
    'name': 'CVidFont::GetStringLengthEx',
    'short': 'CVidFont::GetStringLengthEx',
    'exe': 0x792E60,
    'ours': ('map', '?GetStringLengthEx@CVidFont@@QAEHHABVCString@@E@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidFont',
    'this_size': 0x500,          # exe sizeof (packed(2)); our_end enlarges
    'members': ('m_bFontSet', 'm_hFont'),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'gchitin': EXE_G_CHITIN,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'stfe': EXE_STFE,
        'stfe_ours': ('map', '?SetTextFontEx@CVidFont@@QAEHHPAPAUHDC__@@@Z'),
        'checkresults': EXE_CHECKRESULTS,
        'checkresults_ours': ('map', '?CheckResults@CVidMode@@QAEHH@Z'),
        'getvm_ours': ('map',
                       '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
        # gdi32 seams: exe side = vanilla IAT slot VAs (load-time resolve
        # runs every extra spec against OURS' PE, so exe import slots must
        # be literals); ours side = the cdecl iwd2r_platform win32_stubs
        # wrappers the engine actually calls.
        'selectobject': EXE_SELECTOBJECT_IAT,
        'selectobject_ours': ('map', '?SelectObject@@YAPAXPAUHDC__@@PAX@Z'),
        'gtep': EXE_GTEP_IAT,
        'gtep_ours': ('map',
                      '?GetTextExtentPoint32A@@YAHPAUHDC__@@PBDHPAUSIZE@@@Z'),
    },
}

SETS = {
    'base':      dict(nsurface=0, str='Hello', bd=0, fontset=1,
                      gdc=[DD_OK], rdc=[DD_OK]),
    'nsurface1': dict(nsurface=1, str='Hello', bd=0, fontset=1,
                      gdc=[DD_OK], rdc=[DD_OK]),
    'fontset0':  dict(nsurface=0, str='Ab', bd=0, fontset=0,
                      gdc=[DD_OK], rdc=[DD_OK]),
    'gdc-lost':  dict(nsurface=0, str='Hi', bd=0, fontset=1,
                      gdc=[DDERR_SURFACELOST, DD_OK], rdc=[DD_OK]),
    'gdc-fail':  dict(nsurface=0, str='Hi', bd=0, fontset=1,
                      gdc=[DDERR_INVALIDOBJECT], rdc=[DD_OK]),
    'rdc-lost':  dict(nsurface=0, str='Hi', bd=0, fontset=1,
                      gdc=[DD_OK], rdc=[DDERR_SURFACELOST, DD_OK]),
    'empty':     dict(nsurface=0, str='', bd=0, fontset=1,
                      gdc=[DD_OK], rdc=[DD_OK]),
    'bd1':       dict(nsurface=0, str='Hello', bd=1, fontset=1,
                      gdc=[DD_OK], rdc=[DD_OK]),
    'novm':      dict(nsurface=0, str='Hello', bd=0, fontset=1,
                      gdc=[DD_OK], rdc=[DD_OK], novm=True),
}


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    def a(n):
        if side == 'orig' or n + '_ours' not in addrs:
            return addrs[n]
        return addrs[n + '_ours']

    pack = struct.pack
    BLK_PTR[0] = BLK_LO                 # same block addresses both sides
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)              # CVidFont pointee
    chit = blk_alloc(0x1000)            # CChitin pointee (fields to +0x91C)
    warp = blk_alloc(0x40)              # CWarp pointee (pActiveEngine)
    vm = 0
    sarr = blk_alloc(8)                 # pSurfaces[2]
    surf = blk_alloc(0x40)              # surface object; [surf] = vtable
    vt = surf + 0x100                   # synthetic IDirectDrawSurface vt
    cs_cell = blk_alloc(4)              # CString object {m_pchData}
    sdata = blk_alloc(0x20)             # chars; len prefix at data-8
    na = blk_alloc(4)                   # nSurface cell ('val' = pushed dword)
    bd = blk_alloc(4)                   # bDemanded cell
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                'thiscall', this, CASE['this_size'],
                [('nSurface', na, 4, 'val'),
                 ('sString', cs_cell, 4, 'ref'),
                 ('bDemanded', bd, 4, 'val')])
    m.set_arg('nSurface', 0, pack('<I', inp['nsurface']))
    m.set_arg('bDemanded', 0, pack('<I', inp['bd']))

    # --- planted graph ---
    if not inp.get('novm'):
        vm = blk_alloc(0x100)           # CVidMode pointee
    m.uc.mem_write(a('gchitin'), pack('<I', chit))
    # pActiveEngine: exe frozen offset / ours live nested offset
    m.uc.mem_write(
        chit + (0x3C4 if side == 'orig' else layout.nested_offset(
            ctx['pdb'], 'CChitin', ('pActiveEngine',))),
        pack('<I', warp))
    # CWarp::pVidMode: exe +4 / ours nested
    m.uc.mem_write(
        warp + (4 if side == 'orig' else layout.nested_offset(
            ctx['pdb'], 'CWarp', ('pVidMode',))),
        pack('<I', vm))
    if vm:
        # pSurfaces: exe +0xA0 / ours nested; body indexes pSurfaces[n]
        m.uc.mem_write(
            vm + (0xA0 if side == 'orig' else layout.nested_offset(
                ctx['pdb'], 'CVidMode', ('pSurfaces',))),
            pack('<I', sarr))
        m.uc.mem_write(sarr + 4 * inp['nsurface'], pack('<I', surf))
        m.uc.mem_write(surf, pack('<I', vt))

    # pRes union plant (template base CResHelper<CResCell,1000>: NOT in
    # CASE['members'] -- exe_offsets_dir cannot walk the template base;
    # raw exe frozen offset, c793050 precedent)
    m.uc.mem_write(this + PRES_OFF_EXE, pack('<I', PRES))
    # this fields (ctx-resolved offsets both sides)
    m.uc.mem_write(this + off['m_bFontSet'], pack('<I', inp['fontset']))
    m.uc.mem_write(this + off['m_hFont'], pack('<I', HFONT))

    # CString: VC6 header len at data-8, alloc at data-4; object -> data
    sb = inp['str'].encode()
    m.uc.mem_write(sdata - 8, pack('<II', len(sb), 0x40))
    m.uc.mem_write(sdata, sb)
    m.uc.mem_write(cs_cell, pack('<I', sdata))

    # --- stubs ---
    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # surface vtable seams (synthetic table, kind 'iat'): exe ddraw slots
    # 0x44/0x68, ours compat IDirectDrawSurface slots 0x38/0x3C.  ABI
    # differs (c799b40 precedent): exe pushes (surface, &hDC) COM-style
    # with ECX = vtable -> declared cdecl nargs 2 (drops the vtable lane)
    # pop 8; ours is the shim thiscall (this=surface in ECX, &hDC) pop 4.
    # Both record [surface, &hDC], so the call streams compare; GetDC
    # writes the same HDC through the &hDC out-cell every call
    gdc_slot = 0x44 if side == 'orig' else 0x38
    rdc_slot = 0x68 if side == 'orig' else 0x3C
    if side == 'orig':
        stub('IDirectDrawSurface::GetDC', vt + gdc_slot, 'cdecl', 2, 8,
             kind='iat', rets=inp['gdc'],
             rets_writes=[[(1, [(HDC, 4)])] for _ in inp['gdc']])
        stub('IDirectDrawSurface::ReleaseDC', vt + rdc_slot, 'cdecl', 2, 8,
             kind='iat', rets=inp['rdc'])
    else:
        stub('IDirectDrawSurface::GetDC', vt + gdc_slot, 'thiscall', 1, 4,
             kind='iat', rets=inp['gdc'],
             rets_writes=[[(0, [(HDC, 4)])] for _ in inp['gdc']])
        stub('IDirectDrawSurface::ReleaseDC', vt + rdc_slot, 'thiscall', 1, 4,
             kind='iat', rets=inp['rdc'])

    # CVidMode::CheckResults (own row): BOOL discarded by both callers;
    # `this` rides in ECX, one pushed dword (hr) -> pop 4; the retry is
    # driven by the scripted GetDC/ReleaseDC rets
    stub('CVidMode::CheckResults', a('checkresults'), 'thiscall', 1, 4,
         default={'ret': 0})

    # CVidFont::SetTextFontEx (own row): fontset0 set flips m_bFontSet to
    # drive it; both arms ignore the BOOL
    stub('CVidFont::SetTextFontEx', a('stfe'), 'thiscall', 2, 8,
         default={'ret': 1})

    # GetCurrentVideoMode: the exe inlines [pActiveEngine+4]; ours calls
    # (0x82AC3C) -- ours-only stub, rets the planted vidmode (0 = novm)
    if side != 'orig':
        stub('CChitin::GetCurrentVideoMode', a('getvm'), 'thiscall', 0, 0,
             rets=[vm], inline_ok=True)

    # gdi32 seams: exe = stdcall GDI32 imports at their IAT slot literals
    # (kind 'iat'); ours = cdecl win32_stubs wrappers at map bodies
    # (kind 'code'); same arg lists keep the streams comparable
    def seam(name, addr, nargs, **kw):
        if side == 'orig':
            stub(name, addr, 'stdcall', nargs, 4 * nargs, kind='iat', **kw)
        else:
            stub(name, addr, 'cdecl', nargs, 0, **kw)

    seam('SelectObject', a('selectobject'), 2, default={'ret': 0x62F00040})
    # &SIZE is a per-side stack cell -> mask that arg; the writes still
    # put the same SIZE through the real pointer on both sides
    seam('GetTextExtentPoint32A', a('gtep'), 4,
         arg_masks=[None, None, None, 0],
         default={'ret': 1, 'writes': [[3, [(CX, 4), (CY, 4)]]]})

    return m
