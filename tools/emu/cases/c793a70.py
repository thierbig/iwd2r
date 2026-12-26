"""emu case 0x793A70 CVidFont::TextOutEx
(ours ?TextOutEx@CVidFont@@QAEHHABVCString@@HHVCRect@@IH@Z).

BOOL CVidFont::TextOutEx(INT nSurface, const CString& sString, int x,
int y, CRect rClip, DWORD dwFlags, BOOL bDemanded) -- thiscall, ret
0x28 (CRect by value = 4 stack slots).  GDI text path: assert guard,
walk CChitin -> video manager -> CVidMode, fetch the surface out of
pSurfaces[nSurface], GetDC (retry loop), SelectObject/SetBkMode,
ApplyBrightnessContrast + optional tint blend, SetTextColor, baseline,
ExtTextOutA(ETO_CLIPPED), restore, ReleaseDC (retry loop), TRUE.

exe listing 0x793A70..0x793DB0: [g_pChitin 0x8CF6D8] -> chit; guard
`cmp [chit+0x91C],0; je cont` else UtilAssert(0x328, 0x8ba234,
0x8ba264, 0) cdecl 0x793a90; mgr = [chit+0x3C4] NULL -> `or eax,-1`;
vm = [mgr+4] NULL -> -1 (the exe inlines CChitin::GetCurrentVideoMode);
pSurfaces = [vm+0xA0]; pSurface = [sarr + 4*nSurface] 0x793ad3.
GetDC = `call [pSurface vtable+0x44]` 0x793ae3 -- stdcall-style slot
method: 2 stack args (pSurface, &hDC; pushes &hDC then pSurface),
ret 8.  CheckResults 0x799f40 (real; ours 0x839e50 identical): hr 0
-> 1, DDERR_SURFACELOST -> `call [[vm]+0x100]` 0x799f4f (vtable slot
+0x100 BOTH sides), anything else -> 0; the caller cmps esi directly,
CheckResults' return is ignored.  Retry loop re-reads [ebp] 0x793ada
on SURFACELOST/WASSTILL; other nonzero hr -> FALSE.  m_bFontSet [edi+0x4DE] == 0 -> SetTextFontEx
0x793390(nSurface, 0) 0x793b6x.  SelectObject (IAT 0x847054, hDC,
m_hFont [edi+0x4DA]); SetBkMode (IAT 0x847074, hDC, 1).  fg
[edi+0x4EC] == bg [edi+0x4F0] -> resource special-color lane (fixtures
keep fg != bg).  ApplyBrightnessContrast(ecx=vm, fg) 0x795e00 (real,
identity when [vm+0xA8] byte == 0); dwFlags & 0x20000 -> tint blend
via [this+0x2C] m_paletteAffects (inline movzx/shr both sides);
SetTextColor (IAT 0x847070).  Baseline seam 0x793c97: gate
`call 0x7e7a54` (cdecl, `add esp,8` 0x793c9c; args [chit+0x2E8],
0x8C5CF8) -- on nonzero && m_nBaseLineHeight [edi+0x4E8] != 0xFFFF the
field IS the baseline 0x793cbf; else pRes [edi+0xA8] NULL ->
UtilAssert(0x14d, 0x8ba234, 0x8a636c, 0) -> -1; else GetBaseLineHeight
0x7add80 (stdcall pop 16; pushes bDemanded, &local, 0, 0; caller reads
the result back from its local).  ExtTextOutA (IAT 0x84706C) 0x793d2x:
(hDC, x, y - baseline, ETO_CLIPPED, &rClip copy, sdata = [sString],
len = [sString-8], NULL), stdcall 8/32.  SelectObject restore
0x793d35; ReleaseDC = `call [vtable+0x68]` 0x793d44 -- same stdcall
2-arg slot shape as GetDC (pushes hDC then pSurface) + CheckResults
retry loop 0x793d3b; eax = 1, ret 0x28.

ours (src/CVidFont.cpp, 0x82D1D0) is the same shape.  Divergences
absorbed per-side (behavior parity, not semantic):
- vtable slots: GetDC exe +0x44 vs ours +0x38 0x82d1f5; ReleaseDC exe
  +0x68 vs ours +0x3C 0x82d4xx (CVidSurface vftable order, same
  BLOCKED-LAYOUT family as row 0x793820) -- synthetic vtable, per-side
  entries, same stub names, receivers recorded EQUAL.
- baseline: the exe inlines the gate + m_nBaseLineHeight field read and
  falls back to CVidFont::GetBaseLineHeight 0x7add80 (4-arg C-ABI);
  ours folds all of it into SHORT GetBaseLineHeight(BOOLEAN) 0x82a900
  called directly 0x416a81 -> 0x82a900.  Stubbed to the same SHORT 12
  on both sides; all three baseline seam stubs are inline_ok (the
  exe's gate + optional fallback and ours' single folded method never
  align as call tuples -- one-sided on both sides, absorbed).  The
  gate0 set drives the exe through its fallback while ours always
  takes the method (raw call lists differ per set -- that is the
  recorded flip, visible under --verbose).
- GDI seams: exe IAT imports (stdcall), ours iwd2r_platform wrappers
  (cdecl -- caller cleans).

Fixture:
- this = zero-filled 0x500 CVidFont: [this] unused here, m_hFont
  0x12340001, m_bFontSet = 1 (SetTextFontEx dead), m_nBaseLineHeight
  = inp['blh'] (12, or 0xFFFF in gate0), fg = 0x00FF8000 != bg =
  0x00800040, m_paletteAffects[0] = 0x11223344, [this+0xA8] = pRes
  block (nonzero: the gate0 fallback asserts on NULL).
- [g_pChitin] -> 0x800 chitin (guard [chit+0x91C] zero -> assert dead),
  mgr = [chit+0x3C4] (exe literal / ours pActiveEngine), [mgr+4] = vm
  (exe/ours both read +4 -- ours 0x49da80), sarr = [vm+0xA0]
  (exe literal / ours pSurfaces), surf0/surf1 blocks planted at
  [sarr+0] / [sarr+4*nsurface]; [vm+0xA8] brightness byte stays 0 ->
  ApplyBrightnessContrast is the identity on both sides (real code).
- CString cell: [cso] = sdata, [sdata-8] = len, sdata = text.
- GetDC/ReleaseDC via the synthetic surface vtable (kind 'iat',
  per-side slot).  exe slots are stdcall 2-arg slot methods (arg0 =
  pSurface, full-compared -- surface1's EQUAL receiver is the indexing
  proof; arg1 = &hDC / hDC); ours are thiscall (receiver pSurface in
  ECX, one stack arg).  GetDC writes hDC 0x0BEEF000 through &hDC via
  rets_writes on every scripted call (rets-scripted calls skip the
  default's writes): exe slot 1 = &hDC, ours slot 0 = first stack
  arg.  ReleaseDC rets scripted per set.
- [vm] vptr = vtvm block + stub at vtvm+0x100 -- CheckResults'
  SURFACELOST vcall target, same slot both sides.
- GDI: SelectObject (ret 0x12340002 = the restore arg), SetBkMode,
  SetTextColor, ExtTextOutA -- exe IAT stdcall, ours map wrappers
  cdecl; COMPARED on both sides (same name/args; the compared
  SelectObject ret is the restore arg, SetTextColor carries the FG
  literal).  ExtTextOutA &rClip is a per-side stack cell
  (exe copies the by-value CRect, ours passes &args) -> mask index 4.
- Baseline seams per side (see above); ours bDemanded is a BOOLEAN
  param with dead high word -> mask 0xFF; exe 0x7add80 &local is a
  per-side stack cell -> mask, rets_writes push SHORT 12 through it.

SETS (stub-driven control flow under test):
- base         gdc=[0], rdc=[0], gate=[1], blh=12, flags=0, nsurface=0:
               straight TRUE path, field baseline.
- getdclost    GetDC rets [DDERR_WASSTILLDRAWING, 0]: CheckResults
               vcalls [vm]+0x100 (stub ret 0) and the retry loop takes
               the second GetDC call.
- getdcfail    GetDC rets [0x8000FFFF]: non-retryable hr -> FALSE
               (FLIP: exit before any GDI call).
- releasedclost ReleaseDC rets [DDERR_WASSTILLDRAWING, 0]: exit-path
               retry loop.
- flags        dwFlags = 0x20000: tint blend lane runs (SetTextColor
               arg differs from fg -- real arithmetic both sides).
- surface1     nsurface = 1: pSurfaces[1] indexing, surf1 receiver
               proves the array stride on both sides.
- gate0        gate rets [0], m_nBaseLineHeight = 0xFFFF: exe drops to
               the pRes/GetBaseLineHeight-0x7add80 fallback (FLIP: new
               call in the exe list), ours unchanged -> same baseline.
- psurnull     [mgr+4] = 0: video-mode NULL -> -1 (FLIP).
- mgrnull      [chit+0x3C4] = 0: manager NULL -> -1 (FLIP).
"""

import struct

EXE_G_CHITIN = 0x8CF6D8            # g_pChitin
EXE_UTILASSERT = 0x780C00          # CUtil::UtilAssert (cdecl 4/0)
EXE_SELECTOBJ_IAT = 0x847054       # SelectObject IAT slot
EXE_SETBKMODE_IAT = 0x847074       # SetBkMode IAT slot
EXE_SETTEXTCOLOR_IAT = 0x847070    # SetTextColor IAT slot
EXE_EXTTEXTOUTA_IAT = 0x84706C     # ExtTextOutA IAT slot
EXE_GATE = 0x7E7A54                # baseline gate (cdecl 2/0)
EXE_GETBASELINE = 0x7ADD80         # GetBaseLineHeight (stdcall 4/16)

HDC = 0x0BEEF000                   # scripted device context
HFONT = 0x12340001                 # planted m_hFont
FG = 0x003F8000                    # m_rgbForegroundColor (!= bg)
BG = 0x00800040                    # m_rgbBackgroundColor
TINT = 0x11223344                  # m_paletteAffects[0]
RC = (0, 0, 200, 50)               # by-value CRect (l, t, r, b)
WASSTILL = 0x8876021C              # DDERR_WASSTILLDRAWING (retryable)

CASE = {
    'name': 'CVidFont::TextOutEx',
    'short': 'CVidFont::TextOutEx',
    'exe': 0x793A70,
    'ours': ('map', '?TextOutEx@CVidFont@@QAEHHABVCString@@HHVCRect@@IH@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidFont',
    'this_size': 0x500,            # exe sizeof (packed(2)); our_end enlarges
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'gchitin': EXE_G_CHITIN,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'utilassert': EXE_UTILASSERT,
        'utilassert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'selectobj': EXE_SELECTOBJ_IAT,
        'selectobj_ours': ('map', '?SelectObject@@YAPAXPAUHDC__@@PAX@Z'),
        'setbkmode': EXE_SETBKMODE_IAT,
        'setbkmode_ours': ('map', '?SetBkMode@@YAHPAUHDC__@@H@Z'),
        'settextcolor': EXE_SETTEXTCOLOR_IAT,
        'settextcolor_ours': ('map', '?SetTextColor@@YAIPAUHDC__@@I@Z'),
        'exttextouta': EXE_EXTTEXTOUTA_IAT,
        'exttextouta_ours': ('map',
                             '?ExtTextOutA@@YAHPAUHDC__@@HHIPBURECT@@'
                             'PBDIPBH@Z'),
        'gate': EXE_GATE,
        'blh': EXE_GETBASELINE,
        'blh_ours': ('map', '?GetBaseLineHeight@CVidFont@@QAEFE@Z'),
    },
}

SETS = {
    'base':         dict(gdc=[0], rdc=[0], gate=[1], blh=12,
                         flags=0, nsurface=0),
    'getdclost':    dict(gdc=[WASSTILL, 0], rdc=[0], gate=[1], blh=12,
                         flags=0, nsurface=0),
    'getdcfail':    dict(gdc=[0x8000FFFF], rdc=[0], gate=[1], blh=12,
                         flags=0, nsurface=0),
    'releasedclost': dict(gdc=[0], rdc=[WASSTILL, 0], gate=[1], blh=12,
                          flags=0, nsurface=0),
    'flags':        dict(gdc=[0], rdc=[0], gate=[1], blh=12,
                         flags=0x20000, nsurface=0),
    'surface1':     dict(gdc=[0], rdc=[0], gate=[1], blh=12,
                         flags=0, nsurface=1),
    'gate0':        dict(gdc=[0], rdc=[0], gate=[0], blh=0xFFFF,
                         flags=0, nsurface=0),
    'psurnull':     dict(gdc=[0], rdc=[0], gate=[1], blh=12,
                         flags=0, nsurface=0, mgr4=0),
    'mgrnull':      dict(gdc=[0], rdc=[0], gate=[1], blh=12,
                         flags=0, nsurface=0, mgrnull=1),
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
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)              # CVidFont pointee
    chit = blk_alloc(0x800)             # CChitin pointee (fields to +0x91C)
    mgr = blk_alloc(0x10)               # video-manager pointee ([mgr+4])
    vm = blk_alloc(0x100)               # CVidMode pointee (fields to +0xA8)
    sarr = blk_alloc(0x20)              # pSurfaces array (2 entries)
    surf0 = blk_alloc(0x40)             # pSurfaces[0] pointee
    surf1 = blk_alloc(0x40)             # pSurfaces[1] pointee
    psvt = blk_alloc(0x100)             # synthetic CVidSurface vtable
    vtvm = blk_alloc(0x100)             # [vm] vptr target: CheckResults
                                        # SURFACELOST vcall -> +0x100
    pres = blk_alloc(0x40)              # pRes pointee (gate0 fallback)
    cso = blk_alloc(8)                  # CString object: [cso] = m_pchData
    sdata = blk_alloc(0x20)             # string bytes; [sdata-8] = length
    sa = blk_alloc(4)
    ns = blk_alloc(4)
    xa = blk_alloc(4)
    ya = blk_alloc(4)
    r0 = blk_alloc(4)
    r1 = blk_alloc(4)
    r2 = blk_alloc(4)
    r3 = blk_alloc(4)
    fa = blk_alloc(4)
    ba = blk_alloc(4)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                'thiscall', this, CASE['this_size'],
                [('nSurface', ns, 4, 'val'),
                 ('sString', sa, 4, 'val'),
                 ('x', xa, 4, 'val'),
                 ('y', ya, 4, 'val'),
                 ('rcLeft', r0, 4, 'val'),
                 ('rcTop', r1, 4, 'val'),
                 ('rcRight', r2, 4, 'val'),
                 ('rcBottom', r3, 4, 'val'),
                 ('dwFlags', fa, 4, 'val'),
                 ('bDemanded', ba, 4, 'val')])
    m.set_arg('nSurface', 0, pack('<I', inp['nsurface']))
    m.set_arg('sString', 0, pack('<I', cso))
    m.set_arg('x', 0, pack('<I', 100))
    m.set_arg('y', 0, pack('<I', 50))
    m.set_arg('rcLeft', 0, pack('<i', RC[0]))
    m.set_arg('rcTop', 0, pack('<i', RC[1]))
    m.set_arg('rcRight', 0, pack('<i', RC[2]))
    m.set_arg('rcBottom', 0, pack('<i', RC[3]))
    m.set_arg('dwFlags', 0, pack('<I', inp['flags']))
    m.set_arg('bDemanded', 0, pack('<I', 0))

    # --- planted graph ---
    text = b'IWD2'
    m.uc.mem_write(cso, pack('<I', sdata))
    m.uc.mem_write(sdata - 8, pack('<i', len(text)))
    m.uc.mem_write(sdata, text + b'\0')
    m.uc.mem_write(a('gchitin'), pack('<I', chit))
    m_mgr = 0 if inp.get('mgrnull') else mgr
    m.uc.mem_write(
        chit + (0x3C4 if side == 'orig' else layout.our_offsets(
            ctx['pdb'], 'CChitin')['pActiveEngine'][0]),
        pack('<I', m_mgr))
    m.uc.mem_write(mgr + 4, pack('<I', inp.get('mgr4', vm)))
    m.uc.mem_write(
        vm + (0xA0 if side == 'orig' else layout.our_offsets(
            ctx['pdb'], 'CVidMode')['pSurfaces'][0]),
        pack('<I', sarr))
    m.uc.mem_write(vm, pack('<I', vtvm))
    m.uc.mem_write(sarr, pack('<I', surf0))
    m.uc.mem_write(sarr + 4 * inp['nsurface'], pack('<I',
                  surf1 if inp['nsurface'] else surf0))
    m.uc.mem_write(surf0, pack('<I', psvt))
    m.uc.mem_write(surf1, pack('<I', psvt))
    m.uc.mem_write(
        this + (0xA8 if side == 'orig' else layout.our_offsets(
            ctx['pdb'], 'CVidFont')['pRes'][0]),
        pack('<I', pres))
    f = layout.our_offsets(ctx['pdb'], 'CVidFont') if side != 'orig' \
        else None

    def fo(name, exe_off):
        return exe_off if side == 'orig' else f[name][0]

    m.uc.mem_write(this + fo('m_hFont', 0x4DA), pack('<I', HFONT))
    m.uc.mem_write(this + fo('m_bFontSet', 0x4DE), pack('<I', 1))
    m.uc.mem_write(this + fo('m_nBaseLineHeight', 0x4E8),
                   pack('<H', inp['blh']))
    m.uc.mem_write(this + fo('m_rgbForegroundColor', 0x4EC), pack('<I', FG))
    m.uc.mem_write(this + fo('m_rgbBackgroundColor', 0x4F0), pack('<I', BG))
    m.uc.mem_write(this + fo('m_paletteAffects', 0x2C), pack('<I', TINT))

    # --- stubs ---
    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # UtilAssert (assert guard is dead in every set: [chit+0x91C] = 0
    # and pRes is planted nonzero; registered so a fixture bug surfaces
    # as a call trace, not a crash).  NOT inline_ok on either side: a
    # firing assert is a fixture bug and must show up as a DIFF.
    if side == 'orig':
        stub('CUtil::UtilAssert', a('utilassert'), 'cdecl', 4, 0,
             kind='iat', default={'ret': 0})
    else:
        stub('CUtil::UtilAssert', a('utilassert'), 'cdecl', 4, 0,
             default={'ret': 0})

    # CVidSurface::GetDC / ::ReleaseDC via the synthetic surface vtable
    # (kind 'iat').  DIVERGENT SLOTS (vftable order): GetDC exe +0x44 /
    # ours +0x38; ReleaseDC exe +0x68 / ours +0x3C -- per-side entries,
    # same stub names.  GetDC writes hDC through the &hDC out-pointer
    # (stack arg 0) and rets scripted per set; &hDC is a per-side stack
    # cell -> mask (index 1; index 0 is `this` = pSurface, recorded --
    # surface1's EQUAL receiver is the indexing proof)
    # exe slots are stdcall slot methods: 2 stack args, ret 8 --
    # arg0 = pSurface (full-compared), arg1 = &hDC / hDC (per-side
    # stack cell -> mask 0 on GetDC).  ours: thiscall, receiver
    # pSurface in ECX, one stack arg.  rets-scripted calls skip the
    # default's writes -> rets_writes covers every scripted call
    if side == 'orig':
        stub('CVidSurface::GetDC', psvt + 0x44, 'stdcall', 2, 8,
             kind='iat', rets=inp['gdc'], arg_masks=[None, 0],
             rets_writes=[[(1, [HDC])] for _ in inp['gdc']],
             default={'ret': 0, 'writes': [[1, [(HDC, 4)]]]})
        stub('CVidSurface::ReleaseDC', psvt + 0x68, 'stdcall', 2, 8,
             kind='iat', rets=inp['rdc'], arg_masks=[None, None],
             default={'ret': 0})
    else:
        stub('CVidSurface::GetDC', psvt + 0x38, 'thiscall', 1, 4,
             kind='iat', rets=inp['gdc'], arg_masks=[None, 0],
             rets_writes=[[(0, [HDC])] for _ in inp['gdc']],
             default={'ret': 0, 'writes': [[0, [(HDC, 4)]]]})
        stub('CVidSurface::ReleaseDC', psvt + 0x3C, 'thiscall', 1, 4,
             kind='iat', rets=inp['rdc'], arg_masks=[None, None],
             default={'ret': 0})

    # CheckResults' SURFACELOST vcall lands here on BOTH sides (vtable
    # slot +0x100; real code 0x799f4f exe / 0x839e61 ours): thiscall,
    # receiver vm, no stack args
    stub('CVidMode::CheckResultsVt', vtvm + 0x100, 'thiscall', 0, 0,
         kind='iat', default={'ret': 0})

    # GDI seams: exe IAT imports (stdcall), ours iwd2r_platform wrappers
    # (cdecl -- caller cleans).  COMPARED on both sides (same name, same
    # args; not inline_ok): SelectObject returns the handle that the
    # restore call pushes back (recorded EQUAL both sides), and the
    # SetTextColor arg carries the FG literal.  Only &rClip is a per-side
    # pointer (exe stack copy vs ours arg area) -> mask index 4.
    so_args = [None, None]
    if side == 'orig':
        stub('SelectObject', a('selectobj'), 'stdcall', 2, 8,
             kind='iat', arg_masks=so_args,
             default={'ret': 0x12340002})
        stub('SetBkMode', a('setbkmode'), 'stdcall', 2, 8,
             kind='iat', arg_masks=[None, None],
             default={'ret': 1})
        stub('SetTextColor', a('settextcolor'), 'stdcall', 2, 8,
             kind='iat', arg_masks=[None, None],
             default={'ret': 0})
        # &rClip: exe passes its stack copy of the by-value CRect, ours
        # passes the arg area -> per-side pointer, mask index 4
        stub('ExtTextOutA', a('exttextouta'), 'stdcall', 8, 32,
             kind='iat',
             arg_masks=[None, None, None, None, 0, None, None, None],
             default={'ret': 1})
    else:
        stub('SelectObject', a('selectobj'), 'cdecl', 2, 0,
             arg_masks=so_args, default={'ret': 0x12340002})
        stub('SetBkMode', a('setbkmode'), 'cdecl', 2, 0,
             arg_masks=[None, None], default={'ret': 1})
        stub('SetTextColor', a('settextcolor'), 'cdecl', 2, 0,
             arg_masks=[None, None], default={'ret': 0})
        stub('ExtTextOutA', a('exttextouta'), 'cdecl', 8, 0,
             arg_masks=[None, None, None, None, 0, None, None, None],
             default={'ret': 1})

    if side == 'orig':
        # Baseline gate (exe-only seam): cdecl (`add esp,8` 0x793c9c),
        # args ([chit+0x2E8] = 0, 0x8C5CF8); rets scripted per set --
        # gate0 flips it to 0.  inline_ok: the exe's gate(+fallback)
        # and ours' folded method never align as call tuples, so the
        # whole baseline lane is absorbed (the flip is recorded in the
        # raw call lists under --verbose, not in the verdict).
        stub('CVidFont::BaseLineGate', a('gate'), 'cdecl', 2, 0,
             rets=inp['gate'], default={'ret': 1}, inline_ok=True)
        # exe fallback GetBaseLineHeight 0x7add80 (only reached in
        # gate0): pushes bDemanded, &local, 0, 0 -> stack args
        # (0, 0, &local, bDemanded); write SHORT 12 through &local
        # (per-side stack cell -> mask index 2); inline_ok as above
        stub('CVidFont::GetBaseLineHeight', a('blh'), 'stdcall', 4, 16,
             arg_masks=[None, None, 0, None], inline_ok=True,
             default={'ret': 12, 'writes': [[2, [(12, 4), (12, 2)]]]})
    else:
        # ours folds gate + field into SHORT GetBaseLineHeight(BOOLEAN)
        # (direct call 0x416a81 -> 0x82a900); BOOLEAN param = dead high
        # word -> mask 0xFF; same scripted baseline 12; inline_ok as
        # above (baseline lane absorbed)
        stub('CVidFont::GetBaseLineHeight', a('blh'), 'thiscall', 1, 4,
             arg_masks=[None, 0xFF], default={'ret': 12}, inline_ok=True)

    return m
