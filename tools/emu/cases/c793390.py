"""emu case 0x793390 CVidFont::SetTextFontEx
(ours ?SetTextFontEx@CVidFont@@QAEHHPAPAUHDC__@@@Z).

BOOL CVidFont::SetTextFontEx(INT nSurface, HDC* phDC) -- thiscall,
ret 8 (exe `ret 8` 0x79353C; ours CVidFont.cpp).  (Re)creates the
font's HFONT from g_pChitin->GetFontName() and either uses the
caller's DC (*phDC) or acquires/releases its own DC from
pVidMode->pSurfaces[nSurface], then records tmHeight /
tmHeight-tmDescent into m_nFontHeight / m_nBaseLineHeight.

exe listing 0x793390..0x79353E: (1) assert arm [g_pChitin+0x91C]
(cVideo.Is3dAccelerated) -> UtilAssert, never driven; (2) height:
[this+0x4E6] == -1 (0xFFFF) -> CVidCell::GetFrameSize(0,0,&size,0)
0x7ADD80, esi = size.cy (0x7933BF..0x7933E2); else `movsx esi, ax`
0x7933E4 -- nHeight = field_4E6 sign-extended (85b15fa1f); (3)
`neg esi` 0x7933ED; (4) m_hFont != 0 -> DeleteObject 0x7933EF..FA;
(5) temp CString = g_pChitin->GetFontName() via helper 0x793540
(this = g_pChitin, stack arg = &temp, returns &temp; caller reads
temp.m_pchData 0x793414); (6) CreateFontA(nHeight, 0, 0, 0
/*Orientation*/, FW_NORMAL, FALSE, FALSE, FALSE, DEFAULT_CHARSET,
OUT_DEFAULT_PRECIS, CLIP_DEFAULT_PRECIS, DEFAULT_QUALITY,
DEFAULT_PITCH | FF_DONTCARE, name) via IAT 0x847068, 14 pushes
0x793416..0x793433 (85b15fa1f); (7) temp dtor 0x7fcc1a;
(8) m_hFont = eax 0x79343D, m_bFontSet = 1 0x793448; (9)
[pActiveEngine] / [pVidMode] NULL -> early return TRUE (0x793452..78)
with esi = 0 (0x793457); (10) ebx = phDC (0x79347C): non-NULL -> the
shared SelectObject/GetTextMetricsA block; NULL -> pSurface =
pSurfaces[nSurface], ebx = &hDC local, COM-style [vt+0x44]
GetDC(&hDC) + CheckResults 0x799F40 retry while SURFACELOST
(0x887601C2) / WASSTILLDRAWING (0x8876021C), hr != DD_OK -> epilogue
TRUE (0x7934BD..); (11) SelectObject(hDC, m_hFont) 0x847054,
GetTextMetricsA(hDC, &tm) 0x847064, SelectObject(hDC, prev);
(12) esi != 0 (acquired path) -> [vt+0x68] ReleaseDC(hDC) +
CheckResults retry 0x7934F3..16, esi == 0 (caller-DC path) skips it;
(13) tail 0x793518..29: m_nFontHeight (WORD, +0x4EA) = tmHeight,
m_nBaseLineHeight (WORD, +0x4E8) = tmHeight - tmDescent; eax = 1,
ret 8.

ours (src/CVidFont.cpp) is arm-for-arm the same shape; the ours
disassembly (RelWithDebInfo 0x82C190..) confirms the same call
sequence: GetFontName (hidden &temp stack slot, caller reads
[temp] inline -- no GetString call), 14-arg CreateFontA
(cdecl caller-pops 0x38), CString dtor out-of-line, out-of-line
GetCurrentVideoMode, compat-surface GetDC/ReleaseDC at vtable slots
0x38/0x3C (thiscall), cdecl GDI wrappers.  Seams follow the row-4
(c792e60) fixtures.

Fixture:
- this = zero-filled 0x500 block; [this+field_4E6] = inp['f4e6']
  (SHORT), [this+m_hFont] = inp['hfont'] ? HFONT : 0;
  m_bFontSet / m_nFontHeight / m_nBaseLineHeight start 0 on both
  sides and are compared in the final state.
- [g_pChitin] -> 0x1000 block (zero-filled: the 0x91C assert arm and
  ours' cVideo offset both read 0); [chitin+pActiveEngine] -> warp ->
  [warp+pVidMode] = vidmode (NULL for novm); [vidmode+pSurfaces] ->
  sarr, [sarr + 4*nSurface] = surf, [surf] = synthetic vtable with
  per-side GetDC/ReleaseDC stubs (exe ddraw slots 0x44/0x68 declared
  cdecl nargs 2 pop 8 dropping the vtable-ECX lane; ours compat
  slots 0x38/0x3C thiscall pop 4 -- identical recorded vectors,
  c799b40/c792e60 precedent).  GetDC writes HDC through the &hDC
  out-cell on every scripted call.
- GetFontName stub (exe helper 0x793540 / ours map) rets a planted
  blk cell containing NAME -- both callers do `mov eax,[eax]` /
  `push [eax]` on the return value, so the CreateFontA name arg is
  the same blk lane on both sides; the real stack temps are never
  dereferenced (the dtor is stubbed no-op on both sides).
- gdi32 seams hooked per side (row-3/row-4 pattern): exe at its
  vanilla IAT slot literals (kind 'iat'), ours at the cdecl
  iwd2r_platform:win32_stubs wrappers (kind 'code', map-resolved);
  per-side conv/pop keeps ESP in sync.  &tm (GetTextMetricsA) and
  &size (GetFrameSize) are per-side stack cells -> arg_masks 0;
  rets_writes push the same values through the real pointers.
- Waivers: the 0x91C assert arm is not driven (zero-filled chitin).
  CVidMode::CheckResults 0x799F40 (own row) is stubbed both sides,
  BOOL discarded; the retry loops are driven by the scripted
  GetDC/ReleaseDC rets.  CVidCell::GetFrameSize (exe 0x7ADD80 /
  ours map) is stubbed: only the fs-path set drives it and only
  size.cy feeds the height.

SETS (stub-driven control flow under test):
- base       caller's DC (phDC = HDC): DeleteObject + font create
             (arg0 = -18 via neg), SelectObject/GTEM/SelectObject,
             no GetDC/ReleaseDC; tail writes 0x10/0x0C.
- height-neg field_4E6 = -4: movsx sign-extends, neg -> CreateFontA
             arg0 = 4 (FLIP on 85b15fa1f; a -1 placeholder would
             give 1).
- fs-path    field_4E6 = -1: GetFrameSize fires, size.cy = 0x20 ->
             CreateFontA arg0 = 0xFFFFFFE0 (FLIP).
- hfont0     m_hFont = 0 -> no DeleteObject call (FLIP).
- phdc-null  phDC = 0: acquired-DC path -- GetDC + CheckResults +
             SelectObject/GTEM + ReleaseDC + CheckResults (FLIP);
             nSurface 1 -> pSurfaces[1].
- phdc-lost  phDC = 0, GetDC rets [SURFACELOST, DD_OK] -> 2x GetDC
             + 2x CheckResults, then proceeds (FLIP).
- phdc-fail  phDC = 0, GetDC rets DDERR_INVALIDOBJECT -> early
             TRUE, no GDI seams, members keep their initials (FLIP).
- novm       pVidMode = NULL -> font still created (DeleteObject +
             CreateFontA), then early TRUE; no DC seams (FLIP).
"""

import struct

EXE_G_CHITIN = 0x8CF6D8            # g_pChitin
EXE_GETFRAMESIZE = 0x7ADD80        # CVidCell::GetFrameSize
EXE_GETFONTNAME = 0x793540         # CChitin::GetFontName temp helper
EXE_CSTRING_DTOR = 0x7FCC1A        # CString::~CString (temp)
EXE_CHECKRESULTS = 0x799F40        # CVidMode::CheckResults
EXE_SELECTOBJECT_IAT = 0x847054    # vanilla exe GDI32 IAT slot
EXE_GTEM_IAT = 0x847064            # ... GetTextMetricsA
EXE_DELETEOBJECT_IAT = 0x84705C    # ... DeleteObject
EXE_CREATEFONTA_IAT = 0x847068     # ... CreateFontA

DD_OK = 0
DDERR_SURFACELOST = 0x887601C2
DDERR_INVALIDOBJECT = 0x88760141

HDC = 0x62F00000                   # phDC value / GetDC's OUT hDC
HFONT = 0x62F00030                 # planted old m_hFont
HFONT2 = 0x62F00050                # CreateFontA's scripted return
PREV = 0x62F00040                  # SelectObject's scripted prev
TM_HEIGHT, TM_ASCENT, TM_DESCENT = 0x10, 0x0C, 0x04
FS_CY = 0x20                       # GetFrameSize's scripted size.cy
FONT_NAME = b'Arial'

CASE = {
    'name': 'CVidFont::SetTextFontEx',
    'short': 'CVidFont::SetTextFontEx',
    'exe': 0x793390,
    'ours': ('map', '?SetTextFontEx@CVidFont@@QAEHHPAPAUHDC__@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidFont',
    'this_size': 0x500,            # exe sizeof (packed(2)); our_end enlarges
    'members': ('m_hFont', 'm_bFontSet', 'm_nBaseLineHeight',
                'm_nFontHeight', 'field_4E6'),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'gchitin': EXE_G_CHITIN,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'getframesize': EXE_GETFRAMESIZE,
        'getframesize_ours': ('map',
                              '?GetFrameSize@CVidCell@@QAEHFFAAVCSize@@E@Z'),
        'getfontname': EXE_GETFONTNAME,
        'getfontname_ours': ('map', '?GetFontName@CChitin@@QAE?AVCString@@XZ'),
        'csdtor': EXE_CSTRING_DTOR,
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'checkresults': EXE_CHECKRESULTS,
        'checkresults_ours': ('map', '?CheckResults@CVidMode@@QAEHH@Z'),
        'getvm_ours': ('map',
                       '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
        'selectobject': EXE_SELECTOBJECT_IAT,
        'selectobject_ours': ('map', '?SelectObject@@YAPAXPAUHDC__@@PAX@Z'),
        'gtem': EXE_GTEM_IAT,
        'gtem_ours': ('map', '?GetTextMetricsA@@YAHPAUHDC__@@PAUTEXTMETRICA@@@Z'),
        'deleteobject': EXE_DELETEOBJECT_IAT,
        'deleteobject_ours': ('map', '?DeleteObject@@YAHPAX@Z'),
        'createfonta': EXE_CREATEFONTA_IAT,
        'createfonta_ours': ('map',
                             '?CreateFontA@@YAPAUHFONT__@@HHHHHIIIIIIIIPBD@Z'),
    },
}

SETS = {
    'base':      dict(nsurface=0, f4e6=18, hfont=1, phdc=HDC,
                      gdc=[DD_OK], rdc=[DD_OK]),
    'height-neg': dict(nsurface=0, f4e6=-4, hfont=1, phdc=HDC,
                       gdc=[DD_OK], rdc=[DD_OK]),
    'fs-path':   dict(nsurface=0, f4e6=-1, hfont=1, phdc=HDC,
                      gdc=[DD_OK], rdc=[DD_OK]),
    'hfont0':    dict(nsurface=0, f4e6=18, hfont=0, phdc=HDC,
                      gdc=[DD_OK], rdc=[DD_OK]),
    'phdc-null': dict(nsurface=1, f4e6=18, hfont=1, phdc=0,
                      gdc=[DD_OK], rdc=[DD_OK]),
    'phdc-lost': dict(nsurface=1, f4e6=18, hfont=1, phdc=0,
                      gdc=[DDERR_SURFACELOST, DD_OK], rdc=[DD_OK]),
    'phdc-fail': dict(nsurface=1, f4e6=18, hfont=1, phdc=0,
                      gdc=[DDERR_INVALIDOBJECT], rdc=[DD_OK]),
    'novm':      dict(nsurface=0, f4e6=18, hfont=1, phdc=HDC,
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
    nm = blk_alloc(0x20)                # font name bytes
    tmp2 = blk_alloc(4)                 # GetFontName ret: [tmp2] = nm
    na = blk_alloc(4)                   # nSurface cell ('val' = pushed dword)
    ph = blk_alloc(4)                   # phDC cell
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                'thiscall', this, CASE['this_size'],
                [('nSurface', na, 4, 'val'),
                 # non-null: 'ref' pushes the cell address and the body
                 # derefs *phDC (0x793483 mov eax,[ebx]) -> HDC; null:
                 # 'val' pushes the 0 dword so the 0x793480 test fires
                 ('phDC', ph, 4, 'ref' if inp['phdc'] else 'val')])
    m.set_arg('nSurface', 0, pack('<I', inp['nsurface']))
    m.set_arg('phDC', 0, pack('<I', HDC if inp['phdc'] else 0))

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

    # this fields (ctx-resolved offsets both sides)
    m.uc.mem_write(this + off['field_4E6'], pack('<h', inp['f4e6']))
    m.uc.mem_write(this + off['m_hFont'],
                   pack('<I', HFONT if inp['hfont'] else 0))

    # GetFontName return chain: [tmp2] = nm, nm = name bytes; the stub
    # rets tmp2 so both callers' `mov eax,[eax]` reads the same blk lane
    m.uc.mem_write(tmp2, pack('<I', nm))
    m.uc.mem_write(nm, FONT_NAME + b'\0')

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
    # Both record [surface, &hDC]; GetDC writes the same HDC through the
    # &hDC out-cell on every scripted call.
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

    # CChitin::GetFontName (exe temp helper 0x793540 / ours map): this =
    # g_pChitin, one stack slot = the hidden/TEMP CString address; rets
    # tmp2 so the caller's [eax] deref yields the same NAME lane
    stub('CChitin::GetFontName', a('getfontname'), 'thiscall', 1, 4,
         rets=[tmp2])

    # CString temp dtor (out-of-line on both sides): no-op
    stub('CString::~CString', a('csdtor'), 'thiscall', 0, 0,
         default={'ret': 0})

    # CVidCell::GetFrameSize (fs-path set): (0, 0, &size, 0) thiscall;
    # &size is a per-side stack cell -> mask that arg, rets_writes put
    # {0, FS_CY} through the real pointer on both sides
    stub('CVidCell::GetFrameSize', a('getframesize'), 'thiscall', 4, 16,
         arg_masks=[None, None, 0, None],
         default={'ret': 1,
                  'writes': [[2, [(0, 4), (FS_CY, 4)]]]})

    # GetCurrentVideoMode: the exe inlines [pActiveEngine+4]; ours calls
    # -- ours-only stub, rets the planted vidmode (0 = novm)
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

    seam('SelectObject', a('selectobject'), 2, default={'ret': PREV})
    # &tm is a per-side stack cell -> mask that arg; the writes still put
    # the same TEXTMETRICA head through the real pointer on both sides
    seam('GetTextMetricsA', a('gtem'), 2,
         arg_masks=[None, 0],
         default={'ret': 1,
                  'writes': [[1, [(TM_HEIGHT, 4), (TM_ASCENT, 4),
                                  (TM_DESCENT, 4)]]]})
    seam('DeleteObject', a('deleteobject'), 1, default={'ret': 1})
    # the 14-arg list is the point of the case (85b15fa1f: Orientation in
    # slot 4, FW_NORMAL in slot 5, merged pitch/family in slot 13)
    seam('CreateFontA', a('createfonta'), 14, default={'ret': HFONT2})

    return m
