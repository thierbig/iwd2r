"""0x79B100 CVidInf::ActivateVideoMode.

Differential check for the mode-activation body (thiscall, 3 stack args:
pPrevVidMode / hWnd / bFullscreen, ret 0xC).  exe shape (0x79b100-0x79b415):

  * 3d accelerator early-out: dword [gch+0x91c] tested @0x79b109 ->
    vtable 0x12c ActivateVideoMode3d(prev, hwnd, fs) @0x79b127, its eax
    returned (ret 0xC).
  * prev gate: prev != NULL && vtable 0xe0 GetType() == 0 @0x79b13d ->
    eax = 1, ret @0x79b40a.
  * surface arrays: [this+0x9c] = 9 @0x79b151; free [this+0xa0]
    @0x79b160 (CRT free 0x7e9689); malloc 0x24 @0x79b16a (0x7e9772) +
    rep stosd 9 dwords; free [this+0x678] @0x79b18e; malloc 0xc30
    @0x79b19b + rep stosd 0x30c dwords.
  * windowed: depth from CUtil::GetCurrentBitsPerPixels 0x780cb0
    @0x79b38c; words [gch+0x7ea]/[gch+0x7ec] = 16/24/32 kept or 16
    @0x79b39f; rgbTempPal (image 0x9064f8, 256 dwords of -1)
    @0x79b3d0; CVidMode::SetWindowedMode 0x79ac20(hWnd) @0x79b3d7
    (direct call, add esp,4 @0x79b3dc).
  * fullscreen: depth from the SAVED setting -- vtable 0xb4
    GetSavedBitsPerPixel @0x79b1c8 (CChitin slot 00b4); words as
    above @0x79b1df.  Support test bytes [gch+0x7ee/ef/f0] @0x79b216:
    fail -> words = 0x10, SaveBitsPerPixel(0x10) via vtable 0xb0
    @0x79b250 (gch NULL-guarded); still failing -> [gch+0xe0] = 1
    @0x79b34b (m_bReInitializing), GetWnd 0x78fde0 @0x79b355,
    PostMessageA([wnd+0x1c], WM_DESTROY, 0, 0) via IAT 0x8474dc
    @0x79b36f-0x79b377, eax = 0 @0x79b37f, ret (FALSE).
  * SetDisplayMode: dd2 = [gch+0x930], mip [gch+0x8f2/f6/fa] per
    depth, COM stdcall vtable 0x54 @0x79b334 (this=dd2, 800, 600,
    bpp, mip, 0 -- w/h read from image words 0x8ba31c/0x8ba31e).
  * tail: vtable 0x64 CreateSurfaces(fs) @0x79b3e4; windowed also
    vtable 0x60 SetClipper([gch+0x934]) @0x79b3fc; [gch+0x948] = this
    @0x79b404; eax = 1, ret 0xC @0x79b415.

ours (src/CVidInf.cpp:63, marker // 0x79B100): same statements in the
same order.  THE FIX this row lands: ours read the WINDOWED depth
source (CUtil::GetCurrentBitsPerPixels) in the FULLSCREEN branch too
(a NOTE marked it as a deliberate divergence); the exe reads the saved
depth through CChitin::GetSavedBitsPerPixel (vtable 0xb4, call
0x79b1c8).  Fixed to the exe's call -- with the shim's 32-only mode
list the support-test fallback then behaves exactly like the exe's on
real hardware (a saved 16/24 fails the test and quits through
WM_DESTROY).  After the fix the branches differ only in the depth
SOURCE stub itself.

Stub plan:
  * malloc / free -- COMPARED, action bump_new / free, exe 'code' on
    the CRT bodies 0x7e9772/0x7e9689, ours 'iat' on the CRT imports;
    cdecl pop 0.  The deterministic-allocator reset keeps the returned
    block addresses identical, so the frees compare arg-for-arg.
  * GetCurrentBitsPerPixels -- COMPARED at the real bodies (exe
    0x780cb0, ours map), cdecl, rets = inp['cbpp'].
  * SetWindowedMode -- COMPARED at the real bodies (exe 0x79ac20, ours
    CVidMode static via map); static cdecl, 1 stack arg = hWnd.
  * PostMessageA -- COMPARED through the IAT (exe slot 0x8474dc, ours
    import), stdcall 4 args pop 16; only the quit set reaches it.
  * GetWnd -- COMPARED at the real bodies (exe 0x78fde0, ours map;
    non-virtual on both sides), rets = [wnd or 0].
  * CWnd::GetSafeHwnd -- exe INLINES [wnd+0x1c]; ours calls the real
    one -- ours-only stub rets = [hWnd], inline_ok.
  * fake vtables (STUB_PAGE hooks, tripwire-filled elsewhere):
      - this (CVidInf): 0x64 CreateSurfaces(fs), 0x60
        SetClipper(clipper), 0x12c ActivateVideoMode3d(prev, hwnd, fs)
        -- all COMPARED, args recorded (fs masked to the BOOLEAN byte).
      - prev (CVidMode): 0xe0 GetType -- COMPARED, rets = inp['ptype'].
      - chitin: 0xb4 GetSavedBitsPerPixel rets = inp['saved'];
        0xb0 SaveBitsPerPixel, one stack arg masked 0xffff, void.
      - dd2: 0x54 SetDisplayMode, stdcall 6 stack args pop 24 (this,
        800, 600, bpp, mip, 0 -- exe reads 800/600 from image
        0x8ba31c/0x8ba31e, ours from CVideo::SCREENWIDTH/HEIGHT, both
        static 800/600).

SET COVERAGE (7): 'prev0' (prev GetType == 0 -> TRUE, nothing else
runs); 'win32' / 'win8' (windowed: both frees fire / both skipped;
cbpp 32 kept / 8 -> default 16; SetWindowedMode + CreateSurfaces(0) +
SetClipper + m_pCurrentVidMode); 'fs32' / 'fs24' (fullscreen kept
depths -> SetDisplayMode mip32 / mip24 arm, CreateSurfaces(1), no
SetClipper); 'fs-save16' (saved 16, no 16bpp support -> fallback words
= 16 + SaveBitsPerPixel(16), then the quit path: m_bReInitializing +
PostMessageA(WM_DESTROY) + FALSE -- this set flips the control-flow-
driving GetSavedBitsPerPixel ret 32 -> 16); 'is3d' (3d early-out
through ActivateVideoMode3d only).
CHECK REACH: 'win32' -> CreateSurfaces + SetClipper + both frees;
'fs-save16' -> SaveBitsPerPixel + PostMessageA, no CreateSurfaces;
'is3d' -> ActivateVideoMode3d only.
"""
import struct
from pathlib import Path

import layout

pack = struct.pack

TRIPWIRE = 0x51510010
# Hook offsets live at 0x100+ -- machine assigns 'iat' stubs the magic
# STUB_PAGE + 0x10*(1+len(stubs)) by REGISTRATION ORDER, so the low
# 0x10..0xB0 range belongs to it (this case's PostMessageA is the 6th
# stub -> magic 0x60; hooking a 'func' stub there too overwrote its
# spec and silently changed its pop).
_HK_CSURF = 0x100         # this vtable 0x64 CreateSurfaces
_HK_CLIP = 0x110          # this vtable 0x60 SetClipper
_HK_A3D = 0x120           # this vtable 0x12c ActivateVideoMode3d
_HK_GTYPE = 0x130         # prev vtable 0xe0 GetType
_HK_SDM = 0x140           # dd2 vtable 0x54 SetDisplayMode
_HK_SSBP = 0x150          # chitin vtable 0xb0 SaveBitsPerPixel
_HK_GSBP = 0x160          # chitin vtable 0xb4 GetSavedBitsPerPixel

CASE = {
    'name': 'CVidInf::ActivateVideoMode',
    'short': 'c79b100',
    'exe': 0x79B100,
    'ours': 'CVidInf::ActivateVideoMode',
    'convention': 'thiscall',
    'this_class': 'CVidInf',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'malloc_orig': 0x7E9772,
        'malloc_ours': ('import', 'malloc'),
        'free_orig': 0x7E9689,
        'free_ours': ('import', 'free'),
        'cbpp_orig': 0x780CB0,
        'cbpp_ours': ('map', '?GetCurrentBitsPerPixels@CUtil@@SAHXZ'),
        'swm_orig': 0x79AC20,
        'swm_ours': ('map', '?SetWindowedMode@CVidMode@@SAXPAUHWND__@@@Z'),
        'getwnd_orig': 0x78FDE0,
        'getwnd_ours': ('map', '?GetWnd@CChitin@@QAEPAVCWnd@@XZ'),
        'gshwnd_ours': ('map', '?GetSafeHwnd@CWnd@@QBEPAUHWND__@@XZ'),
        'postmsg_orig': 0x8474DC,
        # ours calls its own iwd2r_platform shim (?PostMessageA@@...) via
        # ILT 0x40c6fd -> 0x8b6520, never the user32 import.
        'postmsg_ours': ('map', '?PostMessageA@@YAHPAUHWND__@@IIH@Z'),
        # ours imports memset from VCRUNTIME140 (thunk jmp [0x1039a2c]);
        # unstubbed slots hold the linker's .text-end 0xCC filler in the
        # emu loader -> int3 at 0xc3df17. Seed it with the 'fill' action.
        'memset_ours': ('import', 'memset'),
    },
    'returns': 'u32',
    # rgbTempPal: both lanes fill the 256-dword static with -1 (exe
    # rep stosd 0x100 dwords at 0x79b2d9/0x79b344/0x79b3d0 onto the
    # literal 0x9064F8; ours compiles the same loop onto its own-image
    # static) -- compared BYTE-WISE by the image lane; the write-seq
    # keeps each side's raw RVA, so these sets land EQUAL(state).
    'image': [{'name': 'rgbTempPal', 'orig': 0x9064F8,
               'ours': ('map', '?rgbTempPal@CVidImage@@2PAIA'),
               'size': 0x400}],
}

SETS = {
    # windowed, desktop 32: frees fire, depth kept, clipper set.
    'win32': dict(prev=1, ptype=5, fs=0, cbpp=32, ps=1, vr=1,
                  saved=32, s16=1, s24=1, s32=1, mip32=0x2A,
                  clip=0x515170, is3d=0),
    # prev gate: GetType() == 0 -> early TRUE.
    'prev0': dict(prev=1, ptype=0, fs=0, cbpp=32, ps=0, vr=0,
                  saved=32, s16=1, s24=1, s32=1, mip32=0x2A,
                  clip=0x515170, is3d=0),
    # windowed, desktop 8: default arm -> depth words = 16, frees skipped.
    'win8': dict(prev=1, ptype=5, fs=0, cbpp=8, ps=0, vr=0,
                 saved=32, s16=1, s24=1, s32=1, mip32=0x2A,
                 clip=0x515170, is3d=0),
    # fullscreen saved 32: SetDisplayMode mip32 arm, no clipper.
    'fs32': dict(prev=1, ptype=5, fs=1, cbpp=32, ps=1, vr=1,
                 saved=32, s16=1, s24=1, s32=1, mip32=0x2A,
                 clip=0x515170, is3d=0),
    # fullscreen saved 24: mip24 arm.
    'fs24': dict(prev=1, ptype=5, fs=1, cbpp=32, ps=1, vr=1,
                 saved=24, s16=1, s24=1, s32=1, mip24=0x33, mip32=0x2A,
                 clip=0x515170, is3d=0),
    # fullscreen saved 16, unsupported: fallback SaveBitsPerPixel(16),
    # still unsupported -> WM_DESTROY quit, FALSE.  Flips 'saved'.
    'fs-save16': dict(prev=1, ptype=5, fs=1, cbpp=32, ps=0, vr=0,
                      saved=16, s16=0, s24=0, s32=0, mip32=0x2A,
                      clip=0x515170, is3d=0),
    # 3d accelerator: ActivateVideoMode3d early-out only.
    'is3d': dict(prev=1, ptype=5, fs=0, cbpp=32, ps=0, vr=0,
                 saved=32, s16=1, s24=1, s32=1, mip32=0x2A,
                 clip=0x515170, is3d=1),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STUB_PAGE

    BLK_PTR[0] = BLK_LO

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    vm = blk_alloc(size)
    chitin = blk_alloc(0x1000)
    wnd = blk_alloc(0x40)
    dd2 = blk_alloc(0x40)
    prev = blk_alloc(0x200) if inp['prev'] else 0
    prevcell = blk_alloc(4)
    hwndcell = blk_alloc(4)
    fscell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', vm, CASE['this_size'],
                [('prev', prevcell, 4, 'val'), ('hwnd', hwndcell, 4, 'val'),
                 ('fs', fscell, 4, 'val')])

    if side == 'orig':
        o = {'nsurf': 0x9C, 'psurf': 0xA0, 'vram': 0x678,
             'is3d': 0x91C, 'bpp': 0x7EA, 'next': 0x7EC,
             's16': 0x7EE, 's24': 0x7EF, 's32': 0x7F0,
             'mip16': 0x8F2, 'mip24': 0x8F6, 'mip32': 0x8FA,
             'dd2': 0x930, 'clip': 0x934, 'cur': 0x948,
             'reinit': 0xE0, 'mhwnd': 0x1C}
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        oo = layout.our_offsets(pdb, 'CVidInf')
        ncv = lambda path: layout.nested_offset(pdb, 'CChitin', path)
        o = {
            'nsurf': oo['m_nSurfaces'][0],
            'psurf': oo['pSurfaces'][0],
            'vram': oo['m_pVRamSurfaces'][0],
            'is3d': ncv(('cVideo', 'm_bIs3dAccelerated')),
            'bpp': ncv(('cVideo', 'm_nBpp')),
            'next': ncv(('cVideo', 'm_nNextBpp')),
            's16': ncv(('cVideo', 'm_bSupports16bpp')),
            's24': ncv(('cVideo', 'm_bSupports24bpp')),
            's32': ncv(('cVideo', 'm_bSupports32bpp')),
            'mip16': ncv(('cVideo', 'm_dwMipMapCount16')),
            'mip24': ncv(('cVideo', 'm_dwMipMapCount24')),
            'mip32': ncv(('cVideo', 'm_dwMipMapCount32')),
            'dd2': ncv(('cVideo', 'm_pDirectDraw2')),
            'clip': ncv(('cVideo', 'm_pDirectDrawClipper')),
            'cur': ncv(('cVideo', 'm_pCurrentVidMode')),
            'reinit': ncv(('m_bReInitializing',)),
            'mhwnd': layout.nested_offset(pdb, 'CWnd', ('m_hWnd',)),
        }

    HWND = 0x22110
    m.uc.mem_write(prevcell, pack('<I', prev))
    m.uc.mem_write(hwndcell, pack('<I', HWND))
    m.uc.mem_write(fscell, pack('<I', inp['fs']))
    m.uc.mem_write(addrs['gpchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + o['is3d'], pack('<I', inp['is3d']))
    m.uc.mem_write(chitin + o['s16'], pack('<B', inp['s16']))
    m.uc.mem_write(chitin + o['s24'], pack('<B', inp['s24']))
    m.uc.mem_write(chitin + o['s32'], pack('<B', inp['s32']))
    m.uc.mem_write(chitin + o['mip16'], pack('<I', inp.get('mip16', 0x19)))
    m.uc.mem_write(chitin + o['mip24'], pack('<I', inp.get('mip24', 0x31)))
    m.uc.mem_write(chitin + o['mip32'], pack('<I', inp['mip32']))
    m.uc.mem_write(chitin + o['clip'], pack('<I', inp['clip']))
    m.uc.mem_write(chitin + o['reinit'], pack('<B', 0))
    m.uc.mem_write(wnd + o['mhwnd'], pack('<I', HWND))
    dd2p = dd2
    m.uc.mem_write(chitin + o['dd2'], pack('<I', dd2p))

    ps = blk_alloc(0x24) if inp['ps'] else 0
    m.uc.mem_write(vm + o['psurf'], pack('<I', ps))
    vr = blk_alloc(0xC30) if inp['vr'] else 0
    m.uc.mem_write(vm + o['vram'], pack('<I', vr))
    m.uc.mem_write(vm + o['nsurf'], pack('<I', 0))

    # fake vtable for `this`: the three overrides the body may dispatch,
    # everything else a tripwire.
    fvt = blk_alloc(0x140)
    for slot in range(0, 0x140, 4):
        m.uc.mem_write(fvt + slot, pack('<I', TRIPWIRE))
    m.uc.mem_write(vm + 0, pack('<I', fvt))
    m.uc.mem_write(fvt + 0x64, pack('<I', STUB_PAGE + _HK_CSURF))
    m.uc.mem_write(fvt + 0x60, pack('<I', STUB_PAGE + _HK_CLIP))
    m.uc.mem_write(fvt + 0x12C, pack('<I', STUB_PAGE + _HK_A3D))

    if prev:
        pvts = blk_alloc(0x100)
        for slot in range(0, 0x100, 4):
            m.uc.mem_write(pvts + slot, pack('<I', TRIPWIRE))
        m.uc.mem_write(prev + 0, pack('<I', pvts))
        m.uc.mem_write(pvts + 0xE0, pack('<I', STUB_PAGE + _HK_GTYPE))

    cvts = blk_alloc(0x100)
    for slot in range(0, 0x100, 4):
        m.uc.mem_write(cvts + slot, pack('<I', TRIPWIRE))
    m.uc.mem_write(chitin + 0, pack('<I', cvts))
    m.uc.mem_write(cvts + 0xB0, pack('<I', STUB_PAGE + _HK_SSBP))
    m.uc.mem_write(cvts + 0xB4, pack('<I', STUB_PAGE + _HK_GSBP))

    dvt = blk_alloc(0x60)
    for slot in range(0, 0x60, 4):
        m.uc.mem_write(dvt + slot, pack('<I', TRIPWIRE))
    m.uc.mem_write(dd2 + 0, pack('<I', dvt))
    # Divergence note: the exe's DD object answers SetDisplayMode at
    # vtable 0x54 with a COM stdcall dispatch (call [edx+0x54] @0x79b334,
    # 6 stack args, callee pops 24; also CreateSurface 0x18 /
    # GetDisplayMode 0x30 in CreateSurfaces 0x79B4A0) while ours'
    # IDirectDraw2* (CVideo.h m_pDirectDraw2) dispatches the same method
    # thiscall at slot 0x10 -- call dword ptr [edx+0x10] @0x831a4d with
    # ecx = dd2, 5 stack args, callee pops 20 (no add esp after the
    # call).  Same method either way, so the fixture seeds each side's
    # own dispatch slot and the stub spec is per-side below.
    m.uc.mem_write(dvt + (0x54 if side == 'orig' else 0x10),
                   pack('<I', STUB_PAGE + _HK_SDM))

    for stub in (
        # the two owned allocations, COMPARED: same args and (via the
        # allocator reset) same returned addresses both sides.
        {'name': 'malloc', 'kind': 'code' if side == 'orig' else 'iat',
         'addr': addrs['malloc_' + side], 'conv': 'cdecl',
         'nargs': 1, 'pop': 0, 'action': 'bump_new'},
        {'name': 'free', 'kind': 'code' if side == 'orig' else 'iat',
         'addr': addrs['free_' + side], 'conv': 'cdecl',
         'nargs': 1, 'pop': 0, 'action': 'free', 'ret': 0},
        {'name': 'CUtil::GetCurrentBitsPerPixels',
         'kind': 'code', 'addr': addrs['cbpp_' + side], 'conv': 'cdecl',
         'nargs': 0, 'pop': 0, 'rets': [inp['cbpp']]},
        # cdecl: exe caller-cleans (add esp,4 @0x79b3dc) -> pop 0.
        {'name': 'CVidMode::SetWindowedMode', 'kind': 'code',
         'addr': addrs['swm_' + side], 'conv': 'cdecl',
         'nargs': 1, 'pop': 0, 'arg_masks': [None], 'ret': 0},
        {'name': 'CChitin::GetWnd', 'kind': 'code',
         'addr': addrs['getwnd_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'rets': [wnd]},
        {'name': 'PostMessageA',
         # orig: hook the user32 import slot; ours: hook the platform
         # shim BODY ('iat' would overwrite its first bytes with magic).
         # Conventions differ: user32 PostMessageA is stdcall (callee
         # pops 16; no add esp in the exe after call @0x79b377), but
         # ours' shim ?PostMessageA@@YA... is CDECL -- the caller
         # cleans with add esp,0x10 @0x831a0d, so the stub pops 0.
         'kind': 'code' if side == 'ours' else 'iat',
         'addr': addrs['postmsg_' + side],
         'conv': 'cdecl' if side == 'ours' else 'stdcall',
         'nargs': 4, 'pop': 0 if side == 'ours' else 16,
         'arg_masks': [None] * 4, 'ret': 0},
    ):
        m.add_stub(stub)
    if side == 'ours':
        # memset is cdecl: the callee pops NOTHING.  Both array-rebuild
        # call sites (0x831829 / 0x831856) clean up with a single
        # add esp,0x10 that also eats the preceding malloc's deferred
        # argument (the malloc arg push @0x831813/0x831841 is never
        # add-esp'ed after the malloc call) -- a stub pop of 12 would
        # double-clean and lift esp 12 bytes per site into the caller
        # frame, where later arg pushes overwrite the retaddr / saved
        # ebp slots (observed: ret 0xc fetched 0).
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['memset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'arg_masks': [None] * 3,
                    'action': 'fill',
                    # exe (VC6) inlines the array-rebuild memsets as
                    # rep stosd, ours calls CRT memset through the
                    # import -- inline_ok keeps the stub's real 'fill'
                    # behavior while dropping its entries from the
                    # calls comparison (the exe list has no matching
                    # entries and its malloc args defer into the next
                    # call site's cleanup, so the raw lists can never
                    # align).
                    'inline_ok': True})
    if side == 'ours':
        # exe inlines [wnd+0x1c] after GetWnd; ours calls the real one.
        m.add_stub({'name': 'CWnd::GetSafeHwnd', 'kind': 'code',
                    'addr': addrs['gshwnd_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'rets': [HWND], 'inline_ok': True})

    # vtable hooks -- same guest addresses on both sides.
    for stub in (
        {'name': 'CVidInf::CreateSurfaces (vtable 0x64)', 'kind': 'func',
         'addr': STUB_PAGE + _HK_CSURF, 'conv': 'thiscall',
         # BOOLEAN bFullscreen: ours pushes it with dead high bytes
         # (0x12000001, reg-recycled garbage) where the exe's ebx is
         # clean -- mask the stack arg at its declared byte width
         # (index 0 is `this`; 0x79b3e1 push ebx / call [edx+0x64]).
         'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFF], 'rets': [1]},
        {'name': 'CVidInf::SetClipper (vtable 0x60)', 'kind': 'func',
         'addr': STUB_PAGE + _HK_CLIP, 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [None], 'rets': [1]},
        {'name': 'CVidInf::ActivateVideoMode3d (vtable 0x12c)',
         'kind': 'func', 'addr': STUB_PAGE + _HK_A3D,
         'conv': 'thiscall', 'nargs': 3, 'pop': 12,
         'arg_masks': [None, None, 0xFF], 'rets': [1]},
        {'name': 'CVidMode::GetType (vtable 0xe0)', 'kind': 'func',
         'addr': STUB_PAGE + _HK_GTYPE, 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'rets': [inp['ptype']]},
        {'name': 'IDirectDraw2::SetDisplayMode',
         'kind': 'func', 'addr': STUB_PAGE + _HK_SDM,
         # orig: COM stdcall at vtable 0x54 -- 6 stack args, callee pops
         # 24 (call [edx+0x54] @0x79b334).  ours: thiscall at slot 0x10
         # -- receiver ecx, 5 stack args, callee pops 20 (call
         # [edx+0x10] @0x831a4d, no caller cleanup after it).
         'conv': 'stdcall' if side == 'orig' else 'thiscall',
         'nargs': 6 if side == 'orig' else 5,
         'pop': 24 if side == 'orig' else 20,
         'arg_masks': [None] * (6 if side == 'orig' else 5),
         'rets': [0]},
        {'name': 'CChitin::SaveBitsPerPixel (vtable 0xb0)',
         'kind': 'func', 'addr': STUB_PAGE + _HK_SSBP,
         'conv': 'thiscall', 'nargs': 1, 'pop': 4,
         'arg_masks': [0xFFFF], 'rets': []},
        {'name': 'CChitin::GetSavedBitsPerPixel (vtable 0xb4)',
         'kind': 'func', 'addr': STUB_PAGE + _HK_GSBP,
         'conv': 'thiscall', 'nargs': 0, 'pop': 0,
         'rets': [inp['saved']]},
        {'name': 'TRIPWIRE (unseeded vtable slot)', 'kind': 'func',
         'addr': TRIPWIRE, 'conv': 'cdecl', 'nargs': 0,
         'pop': 0, 'default': {'ret': 0}},
    ):
        m.add_stub(stub)
    return m
