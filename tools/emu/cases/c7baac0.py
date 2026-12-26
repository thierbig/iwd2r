"""0x7BAAC0 GLSetupResetDriver.

Static, no args, void. The post-probe teardown: frees the three loaded
GL driver modules, restores the FX_GLIDE_NO_SPLASH env var and the
OverrideDispatch registry value to their cached pre-probe states, then
clears all 408 resolved entry-point cells (387 CVideo3d::gl* class
statics + 21 CChitin3d file-scope g_pfnGLSetup* statics), zeroes both
driver path buffers and resets g_nSelectedGLSetupDriver to -1.

The 408 PFN cells are watched through the image lane: exe stores
0x9074C4..0x907504 (17) + 0x8BBCD8..0x8BBCE4 (4) individually and
0x907514..0x907B1C (387 gl cells, alphabetical) as a run; ours assigns
the same 21 named statics (PDB S_LDATA32) and the same 387 gl* class
statics (contiguous in the build map, one 0x60C span from glAccum).
Every cell is pre-seeded with garbage 0x77777777 so the NULL store is
observable (garbage -> 0, or garbage -> 0x7BB5C0 under control bit
0x40) through the lane -- without the preset a 0 -> 0 store would only
catch a WRONG value, not a missing store.  g_dwGLSetupControl, the
splash cache pointer and the OverrideDispatch cache pointer are also
watched as READ-ONLY invariants: neither side may write them.

FreeLibrary runs compared on both sides with the seed handles 0 in
'min' (no calls) and three fake modules in 'h3' (three compared calls,
Driver/Mini/Gdi32 order).  Hook sites differ (waiver 4): exe calls the
kernel32 IAT cell 0x8472C0 (mov edi,[cell]; call edi); ours' call goes
to the local platform shim ?FreeLibrary@@YAHPAUHINSTANCE__@@@Z in
iwd2r_platform:win32_stubs.obj (never leaves our text), so the ours
side is hooked at that address.  Both stubs return 1 (BOOL success).

Waivers (disclosed per the c427ea0 pattern):
1. Format seam: exe sprintf 0x7E8317 (4 args, cdecl) vs ours' inline
   sprintf expanding to the __stdio_common_vsprintf IAT call (7 args,
   c427ea0 waiver 2 precedent) -- both inline_ok, per-argument bytes
   not compared; the composed "FX_GLIDE_NO_SPLASH=<value>" lives in a
   stack buffer on both sides (dropped by keep) and the emulated
   environment block itself is not mapped on either side.
2. Registry seam: exe issues three real API calls (RegCreateKeyExA
   0x847010 / RegSetValueExA 0x847014 / RegCloseKey 0x847008, all
   inline_ok) whose kernel32/advapi32 back ends are not mapped; ours'
   TU-local shims in CChitin3d.cpp return ERROR_FILE_NOT_FOUND
   unconditionally (documented platform adaptation -- the registry
   write path can never execute on this platform), so ours records no
   compared call for this block.  The compared observable is the
   g_bGLSetupDispatchChecked 1 -> 0 clear through the image lane,
   which both sides perform on both the create-success and the
   create-failure path (exe: unconditional store @0x7BABF3; ours:
   store after the if).
3. _putenv pointer arg: exe 0x7EA143 (direct call to the CRT thunk)
   vs ours' UCRT import through __imp___putenv -- hook kind is
   'code' on orig, 'iat' on ours; the single arg points at each
   side's own stack buffer, so it is masked (arg_masks [0],
   c427ea0 waiver 4 precedent); the call itself (presence and order
   in the compared stream) and the return are compared.  exe strlen
   and ours' CRT strlen run native on the heap-seeded cache strings,
   so the overflow branch decision (18 + strlen(value) < 0x100) is
   exercised for real on both sides.
4. FreeLibrary hook seam: exe IAT cell (stdcall) vs ours' local
   win32_stubs.obj shim (cdecl) -- same compared name, args and
   return; only the hook site and per-side conv/pop differ
   (Task 165 per-side pop precedent).

OverrideDispatch value semantics: exe caches the 0x9074C0 pointer into
a stack slot @0x7BABB8 and passes that slot's ADDRESS as lpData
(REG_DWORD, 4) -- i.e. it writes the cached pointer's 4 BYTES; ours
passes (const BYTE*)&pValue, the same semantics.  Neither buffer is
dereferenced by a stubbed callee, and exe's cached-value copy runs on
the seed the sets control.

Set coverage: min (nothing cached: 0 frees, both caches skipped, 408
cells -> 0, paths -> NUL, index -> -1), h3 (three compared frees),
env (splash flag 1, cache NULL -> "" path), env2 (cache -> heap
"opengl32"), envovf (cache -> 0x100 chars: the length test fails but
the flag STILL clears 1 -> 0 -- ours' unconditional store), envblk
(control bit 0x10 suppresses the block, flag STAYS 1), reg (dispatch
flag 1 + heap DWORD cache -> block runs, flag 1 -> 0), regblk (bit
0x20 suppresses, flag stays 1), all40 (control bit 0x40: all 408
cells -> 0x7BB5C0 instead of NULL, plus frees/env/reg paths together).
"""

import struct
from pathlib import Path

pack = struct.pack

# exe VAs for the 21 function-pointer cells (comment-verified against
# ours' CChitin3d.cpp declarations); ours' side is resolved by build-map
# decorated name (all 32 CChitin3d statics are in segment 0003 of the
# map) -- no ours-side literals.
PFN_CELLS = [
    # (image name, exe VA, ours decorated static)
    ('pfn_getpf',    0x9074C4, '?g_pfnGLSetupGetPixelFormat@@3P6GHPAUHDC__@@@ZA'),
    ('pfn_swap',     0x9074C8, '?g_pfnGLSetupSwapBuffers@@3P6GHPAUHDC__@@@ZA'),
    ('pfn_wglcopy',  0x9074CC, '?g_pfnGLSetupWglCopyContext@@3P6GHPAUHGLRC__@@0I@ZA'),
    ('pfn_wglcc',    0x9074D0, '?g_pfnGLSetupWglCreateContext@@3P6GPAUHGLRC__@@PAUHDC__@@@ZA'),
    ('pfn_wglclc',   0x9074D4, '?g_pfnGLSetupWglCreateLayerContext@@3P6GPAUHGLRC__@@PAUHDC__@@H@ZA'),
    ('pfn_wgldc',    0x9074D8, '?g_pfnGLSetupWglDeleteContext@@3P6GHPAUHGLRC__@@@ZA'),
    ('pfn_wglgcd',   0x9074DC, '?g_pfnGLSetupWglGetCurrentDC@@3P6GPAUHDC__@@XZA'),
    ('pfn_wglgpa',   0x9074E0, '?g_pfnGLSetupWglGetProcAddress@@3P6GP6GHXZPBD@ZA'),
    ('pfn_wglmc',    0x9074E4, '?g_pfnGLSetupWglMakeCurrent@@3P6GHPAUHDC__@@PAUHGLRC__@@@ZA'),
    ('pfn_wglsl',    0x9074E8, '?g_pfnGLSetupWglShareLists@@3P6GHPAUHGLRC__@@0@ZA'),
    ('pfn_wglufb',   0x9074EC, '?g_pfnGLSetupWglUseFontBitmapsA@@3P6GHPAUHDC__@@III@ZA'),
    ('pfn_wglufo',   0x9074F0, '?g_pfnGLSetupWglUseFontOutlinesA@@3P6GHPAUHDC__@@IIIMMHPAUGLYPHMETRICSFLOAT@@@ZA'),
    ('pfn_wgldlp',   0x9074F4, '?g_pfnGLSetupWglDescribeLayerPlane@@3P6GHPAUHDC__@@HHIPAULAYERPLANEDESCRIPTOR@@@ZA'),
    ('pfn_wglslpe',  0x9074F8, '?g_pfnGLSetupWglSetLayerPaletteEntries@@3P6GHPAUHDC__@@HHHPBI@ZA'),
    ('pfn_wglglpe',  0x9074FC, '?g_pfnGLSetupWglGetLayerPaletteEntries@@3P6GHPAUHDC__@@HHHPAI@ZA'),
    ('pfn_wglrlp',   0x907500, '?g_pfnGLSetupWglRealizeLayerPalette@@3P6GHPAUHDC__@@HH@ZA'),
    ('pfn_wglslb',   0x907504, '?g_pfnGLSetupWglSwapLayerBuffers@@3P6GHPAUHDC__@@I@ZA'),
    ('pfn_choose',   0x8BBCD8, '?g_pfnGLSetupChoosePixelFormat@@3P6GHPAUHDC__@@PBUPIXELFORMATDESCRIPTOR@@@ZA'),
    ('pfn_describe', 0x8BBCDC, '?g_pfnGLSetupDescribePixelFormat@@3P6GHPAUHDC__@@HIPAUPIXELFORMATDESCRIPTOR@@@ZA'),
    ('pfn_setpf',    0x8BBCE0, '?g_pfnGLSetupSetPixelFormat@@3P6GHPAUHDC__@@HPBUPIXELFORMATDESCRIPTOR@@@ZA'),
    ('pfn_wglgcc',   0x8BBCE4, '?g_pfnGLSetupWglGetCurrentContext@@3P6GPAUHGLRC__@@XZA'),
]

# (name, exe VA, ours spec, size) -- exe VA literal side is legal;
# ours' specs are ('map', decorated) build-map statics.  gltab is ONE
# span covering all 387 CVideo3d::gl* cells.
IMG = (
    [('ctrl', 0x9074AC, ('map', '?g_dwGLSetupControl@@3IA'), 4),
     ('h_driver', 0x906914, ('map', '?g_hGLSetupDriver@@3PAUHINSTANCE__@@A'), 4),
     ('h_mini', 0x906918, ('map', '?g_hGLSetupMini@@3PAUHINSTANCE__@@A'), 4),
     ('h_gdi32', 0x906910, ('map', '?g_hGLSetupGdi32@@3PAUHINSTANCE__@@A'), 4),
     ('splashflag', 0x9074B4, ('map', '?g_bGLSetupSplashEnvChecked@@3HA'), 4),
     ('splashenv', 0x9074B8, ('map', '?g_pszGLSetupSplashEnv@@3PADA'), 4),
     ('dispflag', 0x9074BC, ('map', '?g_bGLSetupDispatchChecked@@3HA'), 4),
     ('dispval', 0x9074C0, ('map', '?g_pGLSetupOverrideDispatch@@3PADA'), 4)]
    + [(n, va, ('map', s), 4) for n, va, s in PFN_CELLS]
    + [('pathp', 0x9072A4, ('map', '?g_szGLSetupPrimaryPath@@3PADA'), 4),
       ('pathm', 0x9073A8, ('map', '?g_szGLSetupMiniPath@@3PADA'), 4),
       ('index', 0x8BB0A0, ('map', '?g_nSelectedGLSetupDriver@@3HA'), 4),
       ('gltab', 0x907514, ('map', '?glAccum@CVideo3d@@2P6GXIM@ZA'), 0x60C)]
)

EXE = {
    'fl': 0x8472C0,   # IAT FreeLibrary (edi @0x7BAAD2, calls @D8/EF/01)
    'sp': 0x7E8317,   # exe sprintf
    'pu': 0x7EA143,   # exe _putenv
    'rck': 0x847010,  # IAT RegCreateKeyExA @0x7BABC4
    'rsv': 0x847014,  # IAT RegSetValueExA @0x7BABE2
    'rcl': 0x847008,  # IAT RegCloseKey @0x7BABED
}

OURS = {
    # ours' FreeLibrary is the local platform shim (win32_stubs.obj),
    # a cdecl int(HINSTANCE*) function in our own text -- see waiver 4.
    'fl': ('map', '?FreeLibrary@@YAHPAUHINSTANCE__@@@Z'),
    'sp': ('import', 'api-ms-win-crt-stdio-l1-1-0.dll'
                     '!__stdio_common_vsprintf'),
    'pu': ('import', 'api-ms-win-crt-environment-l1-1-0.dll!_putenv'),
    # ours' Reg* are TU-local static shims inside CChitin3d.cpp that
    # fail unconditionally (waiver 2) -- they run native, no stubs.
}

CASE = {
    'name': 'GLSetupResetDriver',
    'short': 'teardown: 3 frees, env/registry restore, 408 PFN cells '
             'cleared (0 or 0x7BB5C0 under bit 0x40), paths NULled, '
             'index -1',
    'exe': 0x7BAAC0,
    'ours': ('map', '?GLSetupResetDriver@@YAXXZ'),
    'convention': 'cdecl',        # plain C function, no args
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'extra': {
        **{k + '_orig': v for k, v in EXE.items()},
        **{k + '_ours': v for k, v in OURS.items()},
        **{e[0] + '_orig': e[1] for e in IMG},
        **{e[0] + '_ours': e[2] for e in IMG},
    },
    'returns': 'void',
    'vptr_norm': False,
    'image': [
        {'name': n, 'orig': orig, 'ours': spec, 'size': size}
        for n, orig, spec, size in IMG
    ],
}

# fixture keys: control (byte OR'd into g_dwGLSetupControl),
# h1/h2/h3 (fake module handles), splash (g_bGLSetupSplashEnvChecked),
# envval (None | str for the splash cache), disp (dispatch flag),
# regval (truthy: point the dispatch cache at a heap DWORD).
SETS = {
    'min':    {},
    'h3':     dict(h1=0x10000001, h2=0x10000002, h3=0x10000003),
    'env':    dict(splash=1),
    'env2':   dict(splash=1, envval='opengl32'),
    'envovf': dict(splash=1, envval='A' * 0x100),
    'envblk': dict(control=0x10, splash=1),
    'reg':    dict(disp=1, regval=True),
    'regblk': dict(control=0x20, disp=1),
    'all40':  dict(control=0x40, splash=1, disp=1, regval=True,
                   envval='opengl32',
                   h1=0x10000001, h2=0x10000002, h3=0x10000003),
}

GL_COUNT = 387


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    suffix = '_orig' if side == 'orig' else '_ours'

    def A(key):
        return addrs[key + suffix]

    # Machine unconditionally snapshots a `this` block; the function is
    # static so this 4-byte scratch cell is never read or written.
    this = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'cdecl', this, 4, [])

    # --- caches (SAME allocation order both sides -> same tokens) ----
    env_ptr = 0
    if inp.get('envval') is not None:
        cell = blk_alloc(0x120)
        s = inp['envval']
        m.uc.mem_write(cell, s.encode() + b'\0')
        env_ptr = cell
    reg_ptr = 0
    if inp.get('regval'):
        cell = blk_alloc(4)
        m.uc.mem_write(cell, pack('<I', 0x2A))
        reg_ptr = cell

    # --- watched-cell seeds ------------------------------------------
    # invariants / caches
    m.uc.mem_write(A('ctrl'), pack('<I', inp.get('control', 0)))
    m.uc.mem_write(A('splashenv'), pack('<I', env_ptr))
    m.uc.mem_write(A('dispval'), pack('<I', reg_ptr))
    # module handles
    m.uc.mem_write(A('h_driver'), pack('<I', inp.get('h1', 0)))
    m.uc.mem_write(A('h_mini'), pack('<I', inp.get('h2', 0)))
    m.uc.mem_write(A('h_gdi32'), pack('<I', inp.get('h3', 0)))
    # cache flags
    m.uc.mem_write(A('splashflag'), pack('<I', inp.get('splash', 0)))
    m.uc.mem_write(A('dispflag'), pack('<I', inp.get('disp', 0)))
    # path buffers + selected index: garbage so the NUL store / -1
    # store is observable through the lane
    m.uc.mem_write(A('pathp'), pack('<I', 0x11223344))
    m.uc.mem_write(A('pathm'), pack('<I', 0x11223344))
    m.uc.mem_write(A('index'), pack('<I', 0x0BADF00D))
    # 408 PFN cells: garbage so the reset store is observable
    for _n, _va, _s in PFN_CELLS:
        m.uc.mem_write(A(_n), pack('<I', 0x77777777))
    m.uc.mem_write(A('gltab'), pack('<I', 0x77777777) * GL_COUNT)

    # --- stubs --------------------------------------------------------
    def iat(name, key, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'iat', 'addr': A(key),
                'conv': 'stdcall', 'nargs': nargs, 'pop': pop}
        spec.update(kw)
        m.add_stub(spec)

    def code(name, key, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': A(key),
                'conv': 'cdecl', 'nargs': nargs, 'pop': pop}
        spec.update(kw)
        m.add_stub(spec)

    # FreeLibrary: compared on both sides, same fake ret (waiver 4).
    # orig: IAT cell (mov edi,[cell]; call edi, stdcall).  ours: the
    # call targets the local win32_stubs.obj shim (cdecl) -> code hook.
    if side == 'orig':
        iat('FreeLibrary', 'fl', 1, 4, default={'ret': 1})
        # format seam (waiver 1): args point at per-side stack/.rdata
        code('sprintf', 'sp', 4, 0, default={'ret': 0}, inline_ok=True)
        # registry back ends (waiver 2): single-side, inline_ok
        iat('RegCreateKeyExA', 'rck', 9, 36,
            default={'ret': 0}, inline_ok=True)
        iat('RegSetValueExA', 'rsv', 6, 24,
            default={'ret': 2}, inline_ok=True)
        iat('RegCloseKey', 'rcl', 1, 4,
            default={'ret': 0}, inline_ok=True)
        # _putenv: direct call to the CRT thunk at 0x7EA143 ->
        # code hook.  Call compared, stack-buffer pointer masked
        # (waiver 3).
        code('_putenv', 'pu', 1, 0,
             default={'ret': 0}, inline_ok=False, arg_masks=[0])
    else:
        code('FreeLibrary', 'fl', 1, 0, default={'ret': 1})
        # ours' MSVC sprintf inlines into the __stdio_common_vsprintf
        # import (waiver 1, c427ea0 waiver 2 spec): single-side,
        # inline_ok, 7-arg cdecl.
        iat('sprintf', 'sp', 7, 0, conv='cdecl',
            arg_masks=[0, 0, 0, None, None, 0, None],
            default={'ret': 0}, inline_ok=True)
        # ours: UCRT import through __imp___putenv -> IAT-cell hook
        # (waiver 3)
        iat('_putenv', 'pu', 1, 0,
            conv='cdecl', default={'ret': 0}, inline_ok=False,
            arg_masks=[0])

    return m
