"""0x7926B0 CChitin::WinMain(hInstance, hPrevInstance, lpCmdLine, nCmdShow)
-- the process entry (evidence docs/evidence/7926B0.md; ours
src/CChitin.cpp WinMain under `// 0x7926B0`).  Shape, verified
instruction-by-instruction on the exe listing (/tmp/t110/7926b0.asm):

  SEH frame (handler 0x844a98); RegisterWindowMessageA("QueryCancelAutoPlay")
  via IAT [0x847464] -> [this+0x17C] (0x7926d1/0x7926d7); `call 0x799CA0`
  (0x7926dd and again 0x79287c) -- 0x799CA0 is a BARE RET followed by nop
  padding to 0x799CB0 (listing /tmp/t110/799ca0.asm), so both calls are
  no-ops and ours omitting them is behaviourally identical (the exe image
  folds several empty void functions there; the tree's six `// 0x799CA0`
  markers are the same folding); m_sCommandLine = lpCmdLine via CString
  op= 0x7FCD57 (receiver this+0xDC, 0x7926ed); ParseCommandLine 0x7917F0
  (0x7926f4); m_bFullscreen byte [this+0xE1] gate (0x7926f9-0x792703);
  CUtil::GetCurrentBitsPerPixels 0x780CB0 (0x792705) with the 16/24/32
  (0x10/0x18/0x20) accept gate; bad-bpp arm (0x792719-0x79276e): copies
  the global CString at 0x8C1758 into a stack slot, GetIDSInvalidVideoMode
  VCALL [vt+8], s.LoadStringA(id) 0x800599, MessageBoxA(NULL, s,
  m_sGameName global [0x8FB944], 0) via IAT [0x8474E8], CString dtor
  0x7FCC1A, return 0; InitApplication VCALL [vt+4] (hInstance, nCmdShow,
  0x79277f) -- FALSE arm (0x792786-0x7927aa): [this+0x1932]=1,
  cWnd(this+0x78).Detach 0x7FE59B, return 0; happy path: CoInitialize(NULL)
  [0x847594] (arg ebx=0), GetCurrentThread [0x8472F4] / GetCurrentProcess
  [0x8470F8], DuplicateHandle [0x8470F4](proc, thread, proc, &hCopy, 0,
  FALSE, 2) storing the BOOL RETURN in [this+0xB4] (0x7927dc; the out
  param hCopy is never consumed), InitInstance
  0x790080; message loop (0x7927e7-0x792829): PeekMessageA &msg via the
  IAT slot LOADED INTO EBP ONCE (`mov ebp,[0x847434]`, 0x7927e7) -- the
  kind='iat' stub writes the hook magic into the slot so `call ebp` lands
  on the stub too; nonzero -> GetMessageA [0x847438]: 0 -> exit loop,
  else TranslateMessage [0x84743C] + DispatchMessageA [0x847440];
  Peek==0 block (0x79282b-0x792859): [this+0x1932]==0 AND
  [this+0x193A]==1 -> [0x193A]=0, [0x193E]=1, SynchronousUpdate VCALL
  [vt+0], [0x193E]=0, [0x1936]=1; exit tail (0x79285b-0x792895):
  CoUninitialize [0x847598]; if [0x8FB94C] != 0 ->
  SystemParametersInfoA(0x11 SPI_SETSCREENSAVEACTIVE, [0x8FB948], NULL, 0)
  [0x84746C]; return msg.wParam ([esp+0x10] over the MSG {hwnd, message,
  wParam+8, ...}).

Virtuals go through a PLANTED fake vtable in scratch (one blob both
sides -- identical BLK addresses), kind='iat' stubs at vt+0/+4/+8 (the
c435040 fake-vt pattern); ours' CChitin virtual order matches the exe's
(src/CChitin.h:66-68 slot comments vs exe vtable 0x85dc28), so the same
slots serve both sides.  msg.wParam is uninitialized stack on both
sides -- the GetMessageA stub materializes it (rets_writes to
stack_args[0] = &msg, dword index 2) so both sides return the same
planted 0x5A5A5A5A;
stack writes are outside the diff by default.  m_sCommandLine rides the
strings lane (exe VC6 TString at this+0xDC vs ours CString, ours offset
resolved live from the build PDB -- c52fc20 precedent); the op= stub is
action 'assign_ecx' inline_ok (lane content is the observable, including
the empty-cmdline set).  MessageBoxA's two string args are masked: the
exe pushes a copy of the 0x8C1758 global's m_pData (0 under emulation)
and the [0x8FB944] global dword, while ours converts its own stack
CString and static m_sGameName -- pointer-identity drift, not a
behaviour difference (the strings themselves are stubbed-empty on both
sides).  The CString dtor at the bad-bpp arm exit is inline_ok: ours'
std::string-backed CString may dtor to nothing while the exe calls
0x7FCC1A (mechanism, not behaviour -- the arm is pinned by GetIDS/
LoadStringA/MessageBoxA/return-0 and the ABSENT InitApplication/
CoInitialize calls in the recorded stream).

Member offsets: exe offsets are the frozen listing literals
(0x78/0xB4/0xDC/0xE1/0x17C/0x1932/0x193A/0x193E); ours' planted reads
(m_bFullscreen 0xE1, field_1932, m_bDisplayStale 0x193A) resolve live
via layout.our_offsets -- the header static_asserts pin field_1932 ==
0x1932 and m_bDisplayStale == 0x193A, so the field_1932=1 (InitApp
fail) and 0x193A toggles (Peek==0 arm) write lanes compare directly.
InitApplication FALSE arm: cWnd(this+0x78).Detach runs REAL on both
sides (no hook) -- with m_hWnd==0 the exe's body (0x7fe59b) is the
plain +0x38 clear / ret tail (0x7fe5a4 jumps past the afxMapHWND call,
0x7fe5c0), and ours' faithful Detach (compat/mfc_wnd.h) inlines to the
same cWnd+0x38 store.
The SCREEN_SAVE_ACTIVE / SCREEN_SAVE_ACTIVE_LOADED statics resolve on
ours through the map ('?SCREEN_SAVE_ACTIVE@CChitin@@2HA' /
'?SCREEN_SAVE_ACTIVE_LOADED@CChitin@@2HA').

SETS: happy loop exit with return 0x5A5A5A5A; fullscreen-skip (no
GetCurrentBitsPerPixels in the stream); the Peek==0 SynchronousUpdate
arm (Peek rets [0, 1] -- the scripted two-call sequence enters AND
leaves the inner loop, so the arm is NOT emu-unreachable); the
Peek==0-quiet variant (field_1932 != 0 -> no update call); InitApp
FALSE (field_1932=1 + Detach + ret 0, no CoInitialize); bad bpp (GetIDS
0x2F -> LoadStringA -> MessageBoxA -> ret 0, no InitApplication); the
screensave-restore tail (loaded=1, value=1 -> SystemParametersInfoA
(0x11, 1, 0, 0)); empty cmdline (lane content pin).
"""

import struct
from pathlib import Path

# exe-side frozen listing literals (0x7926b0 listing /tmp/t110/7926b0.asm)
EXE_SS_LOADED = 0x8FB94C         # SCREEN_SAVE_ACTIVE_LOADED (read 0x792861)
EXE_SS_VALUE = 0x8FB948          # SCREEN_SAVE_ACTIVE (read 0x79286c)
EXE_FS_OFF = 0xE1                # m_bFullscreen byte (0x7926f9)
EXE_F1932_OFF = 0x1932           # quit flag (0x792789 store / 0x79282b test)
EXE_DISP_OFF = 0x193A            # m_bDisplayStale (0x792833 test / 0x79283f)

CASE = {
    'name': 'CChitin::WinMain',
    'short': 'WinMain: cmdline assign, bpp gate, InitApplication vcall, '
             'handle dup, message loop, screensave restore',
    'exe': 0x7926B0,
    'ours': ('map', '?WinMain@CChitin@@QAEHPAUHINSTANCE__@@0PADH@Z'),
    'convention': 'thiscall',
    'this_class': 'CChitin',
    'this_size': 0x2000,         # covers the 0x193E field writes with margin
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    # string lane: exe VC6 CString m_sCommandLine (this+0xDC, frozen
    # listing); ours offset resolved live in build() from the build PDB
    # ours entry is patched in build() to the m_pData slot (member base+4,
    # same as c571930); ours CString is a TString (16-byte shape) like the
    # exe VC6 CString, so 'ours_shape': 'tstring'
    'strings': [{'orig': 0xDC, 'ours': 0xDC, 'ours_shape': 'tstring'}],
    'extra': {
        'parse_orig': 0x7917F0,
        'parse_ours': ('map', '?ParseCommandLine@CChitin@@QAEXXZ'),
        'curbpp_orig': 0x780CB0,
        'curbpp_ours': ('map', '?GetCurrentBitsPerPixels@CUtil@@SAHXZ'),
        'loadstr_orig': 0x800599,
        'loadstr_ours': ('map', '?LoadStringA@CString@@QAEHI@Z'),
        'initinst_orig': 0x790080,
        'initinst_ours': ('map', '?InitInstance@CChitin@@QAEHXZ'),
        'cop_orig': 0x7FCD57,
        'cop_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'cdtor_orig': 0x7FCC1A,
        'cdtor_ours': ('map', '??1CString@@QAE@XZ'),
        # the screensave statics: exe .data literals, ours map symbols
        'ssload_orig': EXE_SS_LOADED,
        'ssload_ours': ('map', '?SCREEN_SAVE_ACTIVE_LOADED@CChitin@@2HA'),
        'ssval_orig': EXE_SS_VALUE,
        'ssval_ours': ('map', '?SCREEN_SAVE_ACTIVE@CChitin@@2HA'),
        # IAT slots (exe listing) and ours' call targets.  Ours calls its
        # OWN iwd2r_platform wrappers for the whole surface -- window.obj
        # PeekMessageA/GetMessageA/TranslateMessage/DispatchMessageA/
        # MessageBoxA/RegisterWindowMessageA and win32_stubs.obj
        # Co*/GetCurrent*/DuplicateHandle/SystemParametersInfo (thunks
        # 0x414510/0x41a78f/... -> 0x8b4a70/0x89e990/... in the build
        # map) -- so every ours-side stub hooks the wrapper's own address
        # (kind 'code'), NOT an import slot; hooking a slot ours never
        # reads leaves the wrapper body to run and die on its TLS
        # static-init guard (fs:[0x2c] deref at 0x8b55bf).  Pops per
        # side: exe stdcall import callees pop their own args; ours'
        # wrappers are cdecl (caller cleans: e.g. add esp,0x14 at
        # 0x4a18e9) -- hence the side-conditional pops.  exe's
        # PeekMessageA is called through ebp (slot loaded once at
        # 0x7927e7) and still lands on the kind='iat' hook magic.
        'regmsg_orig': 0x847464,
        # ours does NOT import RegisterWindowMessageA: src's free function
        # compiles to the iwd2r_platform window.obj wrapper
        # ?RegisterWindowMessageA@@YAIPBD@Z (thunk 0x411ac7 -> 0x8b5300),
        # whose static State accessor (?S@?A0xf470367a@@YAAAUState@1@XZ,
        # 0x8b5590) reads implicit TLS via fs:[0x2c] -> [eax+ecx*4]
        # (0x8b55bf) -- unmapped under Unicorn.  Stub the wrapper itself.
        'regmsg_ours': ('map', '?RegisterWindowMessageA@@YAIPBD@Z'),
        'msgbox_orig': 0x8474E8,
        'msgbox_ours': ('map', '?MessageBoxA@@YAHPAUHWND__@@PBD1I@Z'),
        'coinitialize_orig': 0x847594,
        'coinitialize_ours': ('map', '?CoInitialize@@YAHPAX@Z'),
        'curthread_orig': 0x8472F4,
        'curthread_ours': ('map', '?GetCurrentThread@@YAPAXXZ'),
        'curproc_orig': 0x8470F8,
        'curproc_ours': ('map', '?GetCurrentProcess@@YAPAXXZ'),
        'duphandle_orig': 0x8470F4,
        'duphandle_ours': ('map', '?DuplicateHandle@@YAHPAX00PAPAXIHI@Z'),
        'peekmsg_orig': 0x847434,
        'peekmsg_ours': ('map', '?PeekMessageA@@YAHPAUtagMSG@@PAUHWND__@@III@Z'),
        'getmsg_orig': 0x847438,
        'getmsg_ours': ('map', '?GetMessageA@@YAHPAUtagMSG@@PAUHWND__@@II@Z'),
        'translate_orig': 0x84743C,
        'translate_ours': ('map', '?TranslateMessage@@YAHPBUtagMSG@@@Z'),
        'dispatch_orig': 0x847440,
        'dispatch_ours': ('map', '?DispatchMessageA@@YAHPBUtagMSG@@@Z'),
        'couninitialize_orig': 0x847598,
        'couninitialize_ours': ('map', '?CoUninitialize@@YAXXZ'),
        'sysparam_orig': 0x84746C,
        # WinMain's tail calls 0x412ec2 (ILT) -> 0x8b5d90, the iwd2r_platform
        # window.obj wrapper SystemParametersInfoA -- NOT the CChitin.obj
        # clone '?SystemParametersInfo@@YAHIIPAXI@Z' (0x4a14a0) that other
        # CChitin functions use; hook the wrapper the call actually reaches.
        'sysparam_ours': ('map', '?SystemParametersInfoA@@YAHIIPAXI@Z'),
        # ours-only freeze-watchdog hooks (platform/hang_watch.h): Beat on
        # every loop pass, Stop after the loop. No exe counterpart.
        'hwbeat_ours': ('map', '?Beat@hang_watch@platform@@YAXXZ'),
        'hwstop_ours': ('map', '?Stop@hang_watch@platform@@YAXXZ'),
        'fgbegin_ours': ('map', '?Begin@frame_gate@platform@@YA_NXZ'),
        'fgend_ours': ('map', '?End@frame_gate@platform@@YAXXZ'),
    },
    'returns': 'u32',            # msg.wParam (materialized by GetMessageA)
}

W = dict(cmdline=b'AR1000 -w', bpp=32, fs=0, initapp=1, ids=0x2F,
         f1932=0, disp=1, peeks=(1,), getmsgs=(0,), ss=(0, 0))
SETS = {
    's1-happy':          dict(W),
    's2-fs-skip':        dict(W, fs=1),
    's3-peek0-update':   dict(W, peeks=(0, 1)),      # SynchronousUpdate arm
    's4-peek0-quiet':    dict(W, peeks=(0, 1), f1932=1),
    's5-initapp-fail':   dict(W, initapp=0),
    's6-bpp-fail':       dict(W, bpp=8),             # 0x8 -> MessageBoxA arm
    's7-ss-restore':     dict(W, ss=(1, 1)),
    's8-empty-cmd':      dict(W, cmdline=b''),
    # task 263: a DELIVERED message.  s1-s8 all had GetMessageA return 0
    # on its first call, so TranslateMessage/DispatchMessageA and the
    # outer-loop re-entry (back to Peek) never ran on either side --
    # "the loop only ran once is not tested".  s9: msg 1 delivered,
    # translated + dispatched, loop re-enters, second Peek, then
    # GetMessageA 0 breaks; tail still returns the planted wParam.
    's9-message-dispatched': dict(W, peeks=(1, 1), getmsgs=(1, 0)),
}

MSG_WPARAM = 0x5A5A5A5A        # GetMessageA materializes msg.wParam (slot +2)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    # WinMain stack args: hInstance / lpCmdLine / nCmdShow as named arg
    # blocks so recorded pointers normalize to 'arg:NAME' on both sides.
    hinst = blk_alloc(4)
    prev = blk_alloc(4)
    cmdblk = blk_alloc(64)
    show = blk_alloc(4)
    this = blk_alloc(CASE['this_size'])
    # WinMain is __stdcall with FOUR stack params (exe `ret 0x10`):
    # [ebp+8]=hInstance [ebp+0xc]=hPrevInstance [ebp+0x10]=lpCmdLine
    # [ebp+0x14]=nCmdShow — all four blocks must be present or the exe
    # reads lpCmdLine from the show block.
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('hinst', hinst, 4, 'val'), ('prev', prev, 4, 'val'),
                 ('cmd', cmdblk, 4, 'val'), ('show', show, 4, 'val')])
    m.uc.mem_write(hinst, pack('<I', 0x400000))
    m.uc.mem_write(show, pack('<I', 1))  # nCmdShow scalar, stays on the stack
    # lpCmdLine points straight at the chars: the op=(const char*) stub
    # stores that pointer as-is (deref=False) and the string lane decodes
    # content AT the stored pointer.
    m.uc.mem_write(cmdblk + 4, inp['cmdline'] + b'\0')
    m.set_arg('cmd', 0, pack('<I', cmdblk + 4))
    m.set_arg('hinst', 0, pack('<I', hinst))

    # planted reads: the fullscreen gate, the quit flag and the display
    # staleness the Peek==0 block tests.  exe offsets are the frozen
    # listing literals; ours resolve live from the build PDB (header
    # static_asserts pin field_1932/m_bDisplayStale, so the write lanes
    # compare without a field_map).
    if side == 'orig':
        fs_off, f32_off, disp_off = EXE_FS_OFF, EXE_F1932_OFF, EXE_DISP_OFF
        ssload, ssval = addrs['ssload_orig'], addrs['ssval_orig']
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CChitin')
        fs_off = ch['m_bFullscreen'][0]
        f32_off = ch['field_1932'][0]
        disp_off = ch['m_bDisplayStale'][0]
        ssload = addrs['ssload_ours']
        ssval = addrs['ssval_ours']
        # string lane ours offset lives too (c52fc20 precedent: machine.py
        # validates the lane before build() and consumes it after both
        # builds, so patching CASE here is seen by the comparison)
        # the assign_ecx stub stores the char* at [ECX] = CString member
        # base (ours' real op= would write the m_pData slot at base+4, but
        # the stub replaces it), so the lane reads the base on ours
        CASE['strings'][0]['ours'] = ch['m_sCommandLine'][0]
    m.uc.mem_write(this + fs_off, bytes([inp['fs'] & 0xFF]))
    m.uc.mem_write(this + f32_off, pack('<I', inp['f1932']))
    m.uc.mem_write(this + disp_off, pack('<I', inp['disp']))
    m.uc.mem_write(ssload, pack('<I', inp['ss'][0]))
    m.uc.mem_write(ssval, pack('<I', inp['ss'][1]))

    # fake CChitin vtable in scratch, identical address both sides; the
    # kind='iat' stubs write the hook magic into the slots, so both the
    # exe's `call [edx+slot]` and ours' identical-shape vcall land on the
    # same-named stubs.  Slots: 0 SynchronousUpdate, 4 InitApplication,
    # 8 GetIDSInvalidVideoMode (same order both images).
    vt = blk_alloc(0x10)
    m.uc.mem_write(this, pack('<I', vt))
    m.add_stub({'name': 'CChitin::SynchronousUpdate', 'kind': 'iat',
                'addr': vt + 0, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CChitin::InitApplication', 'kind': 'iat',
                'addr': vt + 4, 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'default': {'ret': inp['initapp']}})
    m.add_stub({'name': 'CChitin::GetIDSInvalidVideoMode', 'kind': 'iat',
                'addr': vt + 8, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': inp['ids']}})

    # ---- exe/ours paired stubs, identical NAME per side ----
    # cmdline observable: the lane content (incl. the empty-cmdline set);
    # c52fc20's assign_ecx shape, inline_ok keeps the record out of the
    # call streams on both sides alike
    m.add_stub({'name': 'CString::operator=(const char*)', 'kind': 'code',
                'addr': addrs['cop_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                'deref': False, 'inline_ok': True})
    m.add_stub({'name': 'CChitin::ParseCommandLine', 'kind': 'code',
                'addr': addrs['parse_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    # static CUtil::GetCurrentBitsPerPixels -- cdecl, ret drives the gate
    m.add_stub({'name': 'CUtil::GetCurrentBitsPerPixels', 'kind': 'code',
                'addr': addrs['curbpp_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['bpp']}})
    # bad-bpp arm: LoadStringA(receiver STACK*, id = the GetIDS ret)
    m.add_stub({'name': 'CString::LoadStringA', 'kind': 'code',
                'addr': addrs['loadstr_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 1}})
    # the two string pointers MessageBoxA receives are masked (global-vs-
    # member pointer drift; see docstring); NULL / 0 args compare raw
    m.add_stub({'name': 'MessageBoxA',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['msgbox_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16 if side == 'orig' else 0,
                'arg_masks': [0, 0, None, None],
                'default': {'ret': 0}})
    # ours' std::string-backed CString dtor may inline to nothing; the
    # exe calls 0x7FCC1A -- mechanism divergence, inline_ok (docstring)
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True})
    # InitApplication FALSE arm: field_1932=1 + cWnd.Detach + return 0.
    # Detach is NOT stubbed: the exe runs its real body (0x7fe59b) -- with
    # cWnd.m_hWnd == 0 (the zeroed block), 0x7fe5a4 jumps past the
    # afxMapHWND call to the plain `and [esi+0x38],0 / ret` tail -- and
    # ours' faithful Detach (compat/mfc_wnd.h: m_hWnd at +0x1c, field_038
    # at +0x38) inlines to the same single cWnd+0x38 store.  Both write
    # lanes see one ('this', 0xB0, 4, 0) and neither call stream records a
    # Detach; icount is informational so the body-shape gap is fine.
    m.add_stub({'name': 'CChitin::InitInstance', 'kind': 'code',
                'addr': addrs['initinst_' + side], 'conv': 'thiscall',
                # exe 0x7927e2 calls 0x790080 with NO stack args -- pop 4
                # here stole the return address and control landed on an
                # arg block (orig run-2 ERROR at eip=0x12000000)
                'nargs': 0, 'pop': 0, 'default': {'ret': 1}})

    # ---- WinAPI surface, recorded (the call stream IS the observable) --
    # pops are per side: exe stdcall callees pop their share, ours'
    # win32_stubs/cdecl wrappers leave the cleanup to the caller
    m.add_stub({'name': 'RegisterWindowMessageA',
                # exe: import slot; ours: hook the window.obj wrapper itself
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['regmsg_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'arg_cstr': [True],
                'default': {'ret': 0xC0DE}})
    m.add_stub({'name': 'CoInitialize',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['coinitialize_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'default': {'ret': 0}})
    m.add_stub({'name': 'GetCurrentThread',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['curthread_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0xFFFFFFFE}})
    m.add_stub({'name': 'GetCurrentProcess',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['curproc_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0xFFFFFFFF}})
    # (proc, thread, proc, &hCopy, 0, FALSE, DUPLICATE_SAME_ACCESS); both
    # sides store the BOOL RETURN in [this+0xB4] (exe 0x7927dc) and never
    # read *phCopy, so the stub writes nothing -- an out-param write would
    # land at per-side stack slots and only add lane noise
    m.add_stub({'name': 'DuplicateHandle',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['duphandle_' + side], 'conv': 'cdecl',
                'nargs': 7, 'pop': 28 if side == 'orig' else 0,
                'default': {'ret': 1}})
    # the loop: scripted peek sequence enters/leaves the inner loop;
    # GetMessageA returns 0 (scripted) -> break, and materializes
    # msg.wParam so both tails return the same dword (writes land at
    # stack_args[0] = &msg, MSG dword indices: hwnd / message / wParam)
    m.add_stub({'name': 'PeekMessageA',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['peekmsg_' + side], 'conv': 'cdecl',
                'nargs': 5, 'pop': 20 if side == 'orig' else 0,
                'rets': list(inp['peeks'])})
    # rets_writes (NOT spec-level 'writes', which nothing reads) fill
    # stack_args[0] = &msg: hwnd=0, message=0x77, wParam=MSG_WPARAM -- the
    # planted dword both tails return.  rets_writes is lockstep with rets:
    # one write entry per call so a delivered message (s9) materializes
    # msg.wParam too (same dword every call, so extra fills are no-ops).
    m.add_stub({'name': 'GetMessageA',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['getmsg_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16 if side == 'orig' else 0,
                'rets': list(inp['getmsgs']),
                'rets_writes': [[(0, [(0, 4), (0x77, 4), (MSG_WPARAM, 4)])]
                                for _ in inp['getmsgs']]})
    m.add_stub({'name': 'TranslateMessage',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['translate_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'default': {'ret': 1}})
    m.add_stub({'name': 'DispatchMessageA',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['dispatch_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CoUninitialize',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['couninitialize_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'SystemParametersInfoA',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['sysparam_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16 if side == 'orig' else 0,
                'default': {'ret': 1}})
    if side == 'ours':
        # ours-only watchdog hooks: inline_ok no-ops (c425fb0 replay-hook
        # precedent) -- a heartbeat store and a disarm, no game state.
        m.add_stub({'name': 'platform::hang_watch::Beat', 'kind': 'code',
                    'addr': addrs['hwbeat_ours'], 'conv': 'cdecl',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        # The frame gate (platform/frame_gate.h): open, no save is under way.
        m.add_stub({'name': 'platform::frame_gate::Begin', 'kind': 'code',
                    'addr': addrs['fgbegin_ours'], 'conv': 'cdecl',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 1}})
        m.add_stub({'name': 'platform::frame_gate::End', 'kind': 'code',
                    'addr': addrs['fgend_ours'], 'conv': 'cdecl',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'platform::hang_watch::Stop', 'kind': 'code',
                    'addr': addrs['hwstop_ours'], 'conv': 'cdecl',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
    return m
