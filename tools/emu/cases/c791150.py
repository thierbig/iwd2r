"""Differential emu case: CChitin::InitGraphics (exe 0x791150).

Window creation: clamp m_ptScreen.x/.y into [0, SM_CXFULLSCREEN-w] /
[0, SM_CYFULLSCREEN-h] (recentering (SM-w)/2 via cdq/sub/sar), then
CreateWindowExA(WS_EX_TOPMOST, "ChitinClass", m_sGameName, WS_POPUP|
WS_VISIBLE|WS_CLIPSIBLINGS|WS_CLIPCHILDREN|WS_SYSMENU, x, y,
SM_CXSCREEN, SM_CYSCREEN, NULL, NULL, m_hInstance, NULL).  On
dwPlatformId == 2 (NT): GetModuleHandleA("Kernel32") ->
GetProcAddress("SetProcessAffinityMask") -> GetCurrentProcessId ->
OpenProcess(0x1F0FFF, FALSE, pid) -> call(pfn, hProcess, 1) ->
CloseHandle -- each step skipped when the previous returns NULL.
hwnd NULL -> ret 0; otherwise cWnd.Attach(hwnd), virtual
InitializeServices (vtable slot 0x58) NULL -> ret 0, else
UpdateWindow(hwnd), SetCursor(NULL), ret 1.

Sets: happy path (both clamps keep, NT chain runs, svc ok -> 1);
x above bound -> recentered; y above bound -> recentered; both
negative -> recentered; x exactly AT the bound (jl fails ->
recentered) with y kept; platform != 2 (NT chain absent);
GetProcAddress fails (OpenProcess/CloseHandle/affinity absent);
hwnd NULL (ret 0, no Attach store / no vcall / no Update+SetCursor);
InitializeServices fails (ret 0 AFTER the Attach store, no
Update+SetCursor).

Disclosed deviations, none stepped around:
- FINDING (fixed in src, commit 09249780e): ours passed modern-SDK
  PROCESS_ALL_ACCESS 0x1FFFFF where the exe pushes the old-SDK value
  0x1F0FFF (exe 0x79124a vs ours 49e95b).  The OpenProcess access-mask
  arg is compared UNMASKED, so this case pins the fix.
- CWnd::Attach: the exe calls out-of-line MFC 0x7FE562 (module
  thread-state lookup 0x7FE4AB, 0x48-byte node alloc, CMap insert
  0x7FC7A0, final Afx-register hook 0x800C5C -- MFC's hwnd->CWnd
  registration map), while ours models CWnd as the m_hWnd store
  only, inlined at this+0x94 (ours dump `mov [ebx+0x94], edi`).
  The exe side is WATCHED so its real body runs and the member
  store `mov [esi+0x1c], ebx` lands in the exe write log matching
  ours' inline store; the MFC-internal helpers are stubbed (the
  state/map lookups return dead-stack addresses so their registry
  writes fall in the dropped 'stack' region; all carry inline_ok:
  ours has no call records to match).  The registration machinery
  itself is
  below ours' porting line (MFC internals, like the CRT); the
  comparable observable -- Attach called with (cWnd, hwnd), the
  m_hWnd store value/timing, and its ABSENCE on the hwnd-NULL arm --
  is compared for real.
- GetSystemMetrics: one shared ret (1024) for all four queries -- the
  stub 'ret' is a plain value, no per-query callable.  The ARGUMENTS
  are compared unmasked, so the query order (SM_CXFULLSCREEN,
  SM_CYFULLSCREEN, SM_CXSCREEN, SM_CYSCREEN) is pinned, and every
  clamp branch is driven against the 1024 bounds (x bound 224,
  y bound 424) by set inputs.
- CreateWindowExA args 1/2 (lpClassName literal, lpWindowName =
  m_sGameName class-static) are MASKED: exe [0x8fb944] is pre-init
  BSS zero, ours [0xed3d00] holds its static-init CString pointer --
  side-specific image addresses whose values are initialization
  order, not ported semantics.  Arg count (12), order, and the
  remaining args (style masks, x/y AFTER clamping -- the recenter
  observables -- SM 0/1 width/height, NULLs, m_hInstance) are
  compared raw; ret = the fixture hwnd, so the NULL-hwnd arm
  propagates for real.
- GetModuleHandleA/GetProcAddress string args masked (image
  literals); GetProcAddress ret = a fixture fn-pointer, at which a
  SetProcessAffinityMask stub sits on BOTH sides (exe `call ebp`,
  ours `call [ebp-4]` -- stdcall, callee pops 8), args raw, so a
  wrong hProcess or flag would surface.
- GetCurrentProcessId: exe impl 0x7E9F80 stubbed ('code'), ours'
  wrapper via the map; shared ret -- the pid value only flows into
  OpenProcess's 3rd arg, compared raw on both sides.
- InitializeServices: synthetic vtable stub at vt+0x58, identical
  address both sides; ret = inp svc, so the NULL arm propagates.
- image_watch: the exe's compiled-in CVideo::SCREENWIDTH/HEIGHT words
  (0x8ba31c/0x8ba31e) vs ours' statics resolved live through the
  build link map (class statics are map-only, no S_LDATA32) -- pins
  that ours' compiled resolution constants match the exe's (800x600).
"""

import struct
from pathlib import Path

# exe-side frozen listing literals (0x791150 listing /tmp/t110/exe791150.txt)
EXE_PTSCREEN_OFF = 0x108       # m_ptScreen (CPoint x,y)
EXE_PLATFORM_OFF = 0xFA        # dwPlatformId
EXE_HINSTANCE_OFF = 0xB8       # m_hInstance
EXE_HWND_OFF = 0x94            # cWnd.m_hWnd (cWnd at 0x78 + 0x1C)
# IAT thunks (pefile import map of the exe)
SMRET = 1024                   # shared GetSystemMetrics ret (see docstring)
HWND_F = 0x5E10001             # CreateWindowExA ret fixture (non-NULL arm)
HINST_F = 0x5E20000            # m_hInstance seed
HMOD_F = 0x5E30000             # GetModuleHandleA ret
HPROC_F = 0x5E40000            # OpenProcess ret
PID_F = 0x2C0                  # GetCurrentProcessId ret
FPTR = 0x61000200              # GetProcAddress ret; affinity stub sits here
STACKSCR = 0x10080000          # dead stack: MFC-internal registry writes
STACKSCR2 = 0x10080010         #   land here and are dropped by keep()

CASE = {
    'name': 'CChitin::InitGraphics',
    'short': 'InitGraphics: clamp m_ptScreen to the SM_CxFULLSCREEN '
             'bounds (recenter arms), CreateWindowExA, NT affinity '
             'chain (GetModuleHandleA/GetProcAddress/OpenProcess '
             '0x1F0FFF/affinity call/CloseHandle, each NULL-skipped), '
             'hwnd-NULL ret 0, cWnd.Attach, InitializeServices '
             'vcall, UpdateWindow + SetCursor',
    'exe': 0x791150,
    'ours': ('map', '?InitGraphics@CChitin@@UAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CChitin',
    'this_size': 0x2000,
    'members': ('m_ptScreen', 'dwPlatformId', 'm_hInstance', 'cWnd'),
    'field_mapped': True,
    'vptr_norm': True,
    'returns': 'u32',
    # class statics are S_GDATA32 (map-only, no S_LDATA32), so ours-side
    # resolution goes through the build link map, not the PDB data stream
    'image': [
        {'name': 'CVideo::SCREENWIDTH', 'orig': 0x8BA31C, 'size': 2,
         'ours': ('map', '?SCREENWIDTH@CVideo@@2GA')},
        {'name': 'CVideo::SCREENHEIGHT', 'orig': 0x8BA31E, 'size': 2,
         'ours': ('map', '?SCREENHEIGHT@CVideo@@2GA')},
    ],
    'extra': {
        'sm_orig': 0x8474E4,
        'sm_ours': ('map', '?GetSystemMetrics@@YAHH@Z'),
        'cwe_orig': 0x847448,
        'cwe_ours': ('map', '?CreateWindowExA@@YAPAUHWND__@@IPBD0IHHHH'
                           'PAU1@PAUHMENU__@@PAUHINSTANCE__@@PAX@Z'),
        'gmh_orig': 0x84710C,
        'gmh_ours': ('map', '?GetModuleHandleA@@YAPAUHINSTANCE__@@PBD@Z'),
        'gpa_orig': 0x8472BC,
        'gpa_ours': ('map', '?GetProcAddress@@YAP6GHXZPAUHINSTANCE__@@'
                            'PBD@Z'),
        'op_orig': 0x847108,
        'op_ours': ('map', '?OpenProcess@@YAPAXIHI@Z'),
        'ch_orig': 0x847320,
        'ch_ours': ('map', '?CloseHandle@@YAHPAX@Z'),
        'gpid_orig': 0x7E9F80,               # exe GetCurrentProcessId impl
        'gpid_ours': ('map', '?GetCurrentProcessId@@YAIXZ'),
        'uw_orig': 0x84744C,
        'uw_ours': ('map', '?UpdateWindow@@YAHPAUHWND__@@@Z'),
        'sc_orig': 0x847494,
        'sc_ours': ('map', '?SetCursor@@YAPAUHCURSOR__@@PAU1@@Z'),
        'attach_orig': 0x7FE562,             # exe MFC CWnd::Attach (watched)
        'mfc_state_orig': 0x7FE4AB,          # MFC thread-state lookup (stub)
        'mfc_map_orig': 0x7FC7A0,            # MFC CMap insert (stub)
        'mfc_hook_orig': 0x800C5C,           # Attach's last MFC-internal (stub)
    },
}

W = dict(x=100, y=50, plat=2, gpa=1, hwnd=HWND_F, svc=1)
SETS = {
    's1-happy':          dict(W),
    's2-recenter-x':     dict(W, x=1024),        # >= 224 -> 112
    's3-recenter-y':     dict(W, y=900),         # >= 424 -> 212
    's4-negative-both':  dict(W, x=-4, y=-4),    # -> 112 / 212
    's5-bound-equal-x':  dict(W, x=224, y=0),    # jl fails at == -> 112
    's6-platform-not-nt': dict(W, plat=1),       # NT chain absent
    's7-gpa-fails':      dict(W, gpa=0),         # no OpenProcess chain
    's8-hwnd-null':      dict(W, hwnd=0),        # ret 0, no Attach/vcall
    's9-svc-fails':      dict(W, svc=0),         # ret 0 AFTER Attach store
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    this = blk_alloc(CASE['this_size'])
    vt = blk_alloc(0x100)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    # planted reads: exe offsets are frozen listing literals; ours resolve
    # live from the build PDB (names per src/CChitin.h)
    if side == 'orig':
        ptscreen, plat = EXE_PTSCREEN_OFF, EXE_PLATFORM_OFF
        hinst = EXE_HINSTANCE_OFF
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CChitin')
        ptscreen = ch['m_ptScreen'][0]
        plat = ch['dwPlatformId'][0]
        hinst = ch['m_hInstance'][0]

    m.uc.mem_write(this, pack('<I', vt))     # vptr: InitializeServices slot
    m.uc.mem_write(this + ptscreen, pack('<ii', inp['x'], inp['y']))
    m.uc.mem_write(this + plat, pack('<I', inp['plat']))
    m.uc.mem_write(this + hinst, pack('<I', HINST_F))

    # synthetic vtable: InitializeServices at slot 0x58 (both sides' vcalls
    # read [vptr+0x58]; identical address)
    m.add_stub({'name': 'CChitin::InitializeServices', 'kind': 'iat',
                'addr': vt + 0x58, 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'default': {'ret': inp['svc']}})

    # ---- exe/ours paired stubs, identical NAME per side ----
    m.add_stub({'name': 'GetSystemMetrics',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['sm_' + side], 'conv': 'stdcall',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'default': {'ret': SMRET}})
    m.add_stub({'name': 'CreateWindowExA',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['cwe_' + side], 'conv': 'stdcall',
                'nargs': 12, 'pop': 48 if side == 'orig' else 0,
                'arg_masks': [None, 0, 0] + [None] * 9,
                'default': {'ret': inp['hwnd']}})
    m.add_stub({'name': 'GetModuleHandleA',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['gmh_' + side], 'conv': 'stdcall',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'arg_masks': [0], 'default': {'ret': HMOD_F}})
    m.add_stub({'name': 'GetProcAddress',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['gpa_' + side], 'conv': 'stdcall',
                'nargs': 2, 'pop': 8 if side == 'orig' else 0,
                'arg_masks': [None, 0],
                'default': {'ret': FPTR if inp['gpa'] else 0}})
    m.add_stub({'name': 'GetCurrentProcessId',
                'kind': 'code', 'addr': addrs['gpid_' + side],
                'conv': 'stdcall', 'nargs': 0, 'pop': 0,
                'default': {'ret': PID_F}})
    m.add_stub({'name': 'OpenProcess',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['op_' + side], 'conv': 'stdcall',
                'nargs': 3, 'pop': 12 if side == 'orig' else 0,
                'default': {'ret': HPROC_F}})
    # DIRECT call target on BOTH sides (exe `call ebp` / ours `call
    # [ebp-4]` both jump INTO FPTR): kind 'code', stdcall, callee pops
    # its 8 stack bytes
    m.add_stub({'name': 'SetProcessAffinityMask', 'kind': 'code',
                'addr': FPTR, 'conv': 'stdcall', 'nargs': 2, 'pop': 8,
                'default': {'ret': 1}})
    m.add_stub({'name': 'CloseHandle',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['ch_' + side], 'conv': 'stdcall',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'default': {'ret': 1}})
    m.add_stub({'name': 'UpdateWindow',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['uw_' + side], 'conv': 'stdcall',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'default': {'ret': 1}})
    m.add_stub({'name': 'SetCursor',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['sc_' + side], 'conv': 'stdcall',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'default': {'ret': 0}})

    if side == 'orig':
        # ours inlines CWnd::Attach as the m_hWnd store, so there is no
        # ours-side call to record -- WATCH the exe's real 0x7FE562: its
        # `mov [esi+0x1c], ebx` lands in the exe write log matching ours'
        # inline store, while the one-sided call record is waived via
        # inline_ok.  Its MFC-internal helpers are stubbed to dead-stack
        # rets so the registry writes drop out of the comparison
        # (c790860 RemoveAll watch pattern).
        m.add_watch({'name': 'CWnd::Attach', 'addr': addrs['attach_orig'],
                     'conv': 'thiscall', 'nargs': 1, 'inline_ok': True})
        m.add_stub({'name': 'MFC state lookup', 'kind': 'code',
                    'addr': addrs['mfc_state_orig'], 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': STACKSCR}})
        # real CMap insert 0x7fc7a0 is callee-cleans (`ret 4` at 0x7fc7ed):
        # pop must be 4 or the leftover hwnd arg shifts every later Attach
        # pop by one slot and Attach's final `ret 4` jumps into the saved
        # ebx (= the hwnd fixture) -- observed as FETCH at 0x05e10001
        m.add_stub({'name': 'MFC hwnd-map insert', 'kind': 'code',
                    'addr': addrs['mfc_map_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': STACKSCR2}})
        # 7fe58d: Attach's last MFC-internal call (AfxRegister-like
        # window-chain bookkeeping, `ret 4`, result discarded -- Attach
        # does `push 1; pop eax` right after).  Unstubbed it walks into
        # SEH bookkeeping that writes fs:[0] (crashed at eip 0x4a42de).
        m.add_stub({'name': 'MFC attach hook', 'kind': 'code',
                    'addr': addrs['mfc_hook_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 0}})
    return m
