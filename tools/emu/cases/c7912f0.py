"""0x7912F0 CChitin::OnAltEnter(BOOLEAN bSave) -- the Alt+Enter
fullscreen-toggle reinit flow (ours src/CChitin.cpp OnAltEnter under
`// 0x7912F0`).  Shape, verified on the exe listing (/tmp/t110/exe7912f0.txt)
and ours' compiled body (0x49f270):

  SEH frame (handler 0x844888); m_bFullscreen byte [this+0xE1] gate.
  Windowed (al==0): GetSafeHwnd inline reads cWnd(this+0x78)+0x1C ->
  GetWindowRect IAT [0x8474E0] with the out RECT on the caller's stack;
  rect.left -> m_ptScreen.x [this+0x108], rect.top -> m_ptScreen.y
  [this+0x10C].  Fullscreen (al!=0): `mov eax,[this+0xE4]` -- nonzero
  jumps STRAIGHT to 0x7914b7 `mov al,1` (early TRUE exit: no teardown,
  no reinit, no field_F8 toggle).

  Common: field_F8 [this+0xF8]=1; m_bReInitializing [this+0xE0]=1;
  pActiveEngine [this+0x3C4] null-guarded vcall [+0x18]
  EngineDeactivated; nSong = cSoundMixer.m_nCurrentSong [this+0x4E4];
  CSoundMixer::StopMusic(TRUE) 0x7AC8E0 (0x79137b); saved =
  cVideo.m_pCurrentVidMode [this+0x948] (0x791384); field_142
  [this+0x142]=0 (0x79138c); CSoundMixer::CleanUp 0x7AB1E0 (ecx
  this+0x3C8); CVideo::CleanUp 0x795230 (ecx this+0x7EA); cWnd.Detach
  0x7FE59B; DestroyWindow IAT [0x847480] (0x7913af);
  CUtil::GetCurrentBitsPerPixels 0x780CB0 with the 16/24/32
  (0x10/0x18/0x20) accept gate.

  Bad bpp (0x7913c9..): the VC6 empty-CString global at 0x8C1758 is
  copied into a stack slot (the compiler's default-ctor shape),
  GetIDSInvalidVideoMode VCALL [vt+8] -> id, s.LoadStringA(id)
  0x800599, MessageBoxA(NULL, s, CChitin::m_sGameName [0x8FB944], 0)
  via IAT [0x8474E8], ShutDown VCALL [vt+0x9C](-1, NULL, NULL),
  CString dtor 0x7FCC1A, `xor al,al` -> return FALSE.

  Good bpp (0x791428): pushes the CALLER'S OWN param_1 (the compiler
  forwards its home slot) -> FlipFullScreenMode VCALL [vt+0x94](bSave)
  (0x79142f-ish); cVideo.m_pCurrentVidMode = saved (0x79143b);
  InitGraphics VCALL [vt+0x50] -- zero -> ShutDown VCALL [vt+0x9C] and
  `xor al,al` (field_F8 stays 1); nonzero -> SetSoundVolumes VCALL
  [vt+0xCC], CSoundMixer::StartSong(nSong, 1) 0x7AC4F0, then
  cDimm.m_bCDSwitchActivated [cDimm+0x294 -> this+0x7D6] != 0 ->
  SetCDSwitchActivateEngine VCALL [vt+0x6C](TRUE); else
  cProgressBar.m_bProgressBarActivated [cProgressBar+0x1C ->
  this+0x1986] != 0 -> SetProgressBarActivateEngine VCALL
  [vt+0x60](TRUE); else pActiveEngine non-null VCALL [+0x14]
  EngineActivated.  Tail: Resume 0x790570 (0x7914a9); field_F8=0
  (0x7914b0); 0x7914b7 `mov al,1`; epilogue from 0x7914b9, `ret 4`
  (ONE 4-byte arg) at 0x7914cd.  ours is an EBP-frame /GS body whose
  epilogue pops the frame without an explicit immediate (the ret
  cleanup width is not observable in the harness: only the this /
  arg-block / heap lanes and AL are compared).

Virtuals ride a PLANTED fake vtable in scratch (one blob both sides,
identical BLK addresses, c78eef0 pattern): slots 8/0x50/0x60/0x6C/0x94/
0x9C/0xCC are stubbed 'iat' so both the exe's `call [edx+slot]` and
ours' identical-shape vcalls land on the same-named stubs (ours' virtual
order matches the exe's -- src/CChitin.h slot comments 68/86/90/93/103/
105/117).  FlipFullScreenMode receives the forwarded bSave=1 on both
sides (exe pushes its param home slot, ours pushes bSave).

Direct subobject calls are stubbed on BOTH sides at the real bodies
(exe direct calls / ours ILT-thunked to the same bodies -- c78eef0):
CSoundMixer::StopMusic/CleanUp/StartSong, CVideo::CleanUp,
CChitin::Resume.  GetWindowRect/MessageBoxA/DestroyWindow are exe IAT
slots vs ours' iwd2r_platform window.obj wrappers (c7926b0 pop pattern:
exe stdcall imports pop their share, ours cdecl caller-cleans).  The
GetWindowRect stub writes left/top THROUGH the out pointer
(default 'writes' at stack_args[1]) with distinct constants, so the
m_ptScreen stores in the this lane pin left->x / top->y exactly.
CUtil::GetCurrentBitsPerPixels is a static cdecl (ret drives the bpp
gate).  CString::LoadStringA is stubbed content-free: the MessageBox
lpText pointer is the stack CString's buffer (exe's copy of the
0x8C1758 global vs ours' stack-SSO object -- pointer drift) and
lpCaption is the per-image static's first dword, so both string args
are masked (c7926b0 bad-bpp precedent; hwnd/uStyle compare raw).  The
CString dtor is inline_ok on both sides (locked-header mechanics
diverge, mechanism not behaviour -- c7926b0).

cWnd.m_hWnd stays 0 (the zeroed this): exe GetSafeHwnd's inline
`lea cWnd / test / je / [cWnd+0x1C]` reads 0 and Detach takes the plain
`and [cWnd+0x38],0 / ret` tail (0x7fe5a4, c7926b0) -- a NONZERO m_hWnd
would drive the exe's afxMapHWND TLS lookup, unmapped under emu.  hwnd=0
reaches GetWindowRect/DestroyWindow identically on both sides.

Member offsets: exe literals are the frozen listing ones (0xE1/0xE4/
0xF8/0x108/0x142/0x3C4/0x4E4/0x948/0x7D6/0x1986); ours resolve live via
layout.our_offsets / layout.nested_offset -- the header static_asserts
pin pActiveEngine==0x3C4, so the m_ptScreen / field_F8 / field_142 /
field_E4 write lanes compare directly (any offset drift is a REAL
layout finding, not fixture noise).

bSave rides a named 4-byte arg block pushed with value 1: the exe pops
it with `ret 4` and forwards it to FlipFullScreenMode; the recorded
stub arg compares raw.

SETS: windowed success (bpp 32, no engine -- GetWindowRect stores +
full teardown/reinit + StartSong + Resume + field_F8=0); windowed with
a live engine at bpp 24 (+ EngineDeactivated at entry and
EngineActivated in the reinit tail); the CD-switch arm (bpp 16, [vt+
0x6C], engine absent); the progress-bar arm ([vt+0x60]); the bad-bpp
arm (bpp 8: GetIDS -> LoadStringA -> MessageBoxA -> ShutDown -> ret 0,
no InitGraphics/StartSong); fullscreen success (fs=1, field_E4=0: NO
GetWindowRect and no m_ptScreen stores, rest identical); the fullscreen
field_E4 early exit (empty call stream, no writes, ret 1 -- field_F8
never toggles); the InitGraphics-fail arm (Flip runs, InitGraphics 0 ->
ShutDown, ret 0, field_F8 stays 1).
"""

import struct
from pathlib import Path

# exe-side frozen listing literals (0x7912f0 listing /tmp/t110/exe7912f0.txt)
EXE_FS_OFF = 0xE1        # m_bFullscreen gate byte
EXE_E4_OFF = 0xE4        # reentry guard int (0x7914b7 early exit)
EXE_F8_OFF = 0xF8        # field_F8 (set common / cleared at 0x7914b0)
EXE_PT_OFF = 0x108       # m_ptScreen (x +0 / y +4; 0x791322-ish stores)
EXE_F142_OFF = 0x142     # field_142
EXE_ENGINE_OFF = 0x3C4   # pActiveEngine
EXE_SONG_OFF = 0x4E4     # cSoundMixer.m_nCurrentSong
EXE_VID_OFF = 0x948      # cVideo.m_pCurrentVidMode (save 0x791384 / restore 0x79143b)
EXE_CD_OFF = 0x7D6       # cDimm.m_bCDSwitchActivated
EXE_PB_OFF = 0x1986      # cProgressBar.m_bProgressBarActivated

CASE = {
    'name': 'CChitin::OnAltEnter',
    'short': 'OnAltEnter: fullscreen gate + field_E4 early exit, '
             'GetWindowRect/m_ptScreen, music+video teardown, bpp gate, '
             'FlipFullScreenMode/InitGraphics, engine reactivation arms',
    'exe': 0x7912F0,
    'ours': ('map', '?OnAltEnter@CChitin@@UAEEE@Z'),
    'convention': 'thiscall',
    'this_class': 'CChitin',
    'this_size': 0x2000,         # covers the 0x1986 progress-bar byte
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'u8',             # BOOLEAN ABI: only AL is meaningful (exe
                                 # `mov al,1` / `xor al,al` leave upper EAX)
    'extra': {
        'hid_sleepex_ours': ('map', '?SleepEx@@YAIIH@Z'),
        'getrect_orig': 0x8474E0,
        'getrect_ours': ('map', '?GetWindowRect@@YAHPAUHWND__@@PAURECT@@@Z'),
        'msgbox_orig': 0x8474E8,
        'msgbox_ours': ('map', '?MessageBoxA@@YAHPAUHWND__@@PBD1I@Z'),
        'destroy_orig': 0x847480,
        'destroy_ours': ('map', '?DestroyWindow@@YAHPAUHWND__@@@Z'),
        'stopmusic_orig': 0x7AC8E0,
        'stopmusic_ours': ('map', '?StopMusic@CSoundMixer@@QAEXH@Z'),
        'scleanup_orig': 0x7AB1E0,
        'scleanup_ours': ('map', '?CleanUp@CSoundMixer@@QAEXXZ'),
        'vcleanup_orig': 0x795230,
        'vcleanup_ours': ('map', '?CleanUp@CVideo@@QAEXXZ'),
        'startsong_orig': 0x7AC4F0,
        'startsong_ours': ('map', '?StartSong@CSoundMixer@@QAEXHI@Z'),
        'resume_orig': 0x790570,
        'resume_ours': ('map', '?Resume@CChitin@@QAEXXZ'),
        'getbpp_orig': 0x780CB0,
        'getbpp_ours': ('map', '?GetCurrentBitsPerPixels@CUtil@@SAHXZ'),
        'loadstr_orig': 0x800599,
        'loadstr_ours': ('map', '?LoadStringA@CString@@QAEHI@Z'),
        'cdtor_orig': 0x7FCC1A,
        'cdtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
}

W = dict(fs=0, e4=0, bpp=32, initgfx=1, cd=0, pb=0, eng=0,
         rl=0x30, rt=0x58)     # RECT left/top: distinct pins left->x / top->y
SETS = {
    's1-win-success':    dict(W),
    's2-win-engine':     dict(W, bpp=24, eng=1),
    's3-win-cd':         dict(W, bpp=16, cd=1),
    's4-win-pb':         dict(W, pb=1),
    's5-win-badbpp':     dict(W, bpp=8),
    's6-fs-success':     dict(W, fs=1),
    's7-fs-e4-early':    dict(W, fs=1, e4=1),
    's8-initgfx-fail':   dict(W, initgfx=0),
}

SONG = 0x77          # planted m_nCurrentSong -> StartSong arg
VIDMODE = 0x99       # planted m_pCurrentVidMode -> saved/restored write
IDS_ID = 0x2F        # GetIDSInvalidVideoMode ret -> LoadStringA arg


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    # bSave: one 4-byte arg block, stack slot = literal TRUE (the exe
    # pops it with `ret 4` and forwards the value to FlipFullScreenMode)
    bsv = blk_alloc(4)
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('bsave', bsv, 4, 'val')])
    m.set_arg('bsave', 0, pack('<I', 1))

    # planted reads: the fullscreen gate, the reentry guard, the current
    # song, the current vidmode, the CD/progress-bar flags.  exe offsets
    # are frozen listing literals; ours resolve live from the build PDB
    # (the static_assert pins pActiveEngine==0x3C4, so the m_ptScreen /
    # field_F8 / field_142 / field_E4 write lanes compare directly).
    if side == 'orig':
        fs_off, e4_off, f8_off, f142_off = EXE_FS_OFF, EXE_E4_OFF, EXE_F8_OFF, EXE_F142_OFF
        pt_off, eng_off = EXE_PT_OFF, EXE_ENGINE_OFF
        song_off, vid_off = EXE_SONG_OFF, EXE_VID_OFF
        cd_off, pb_off = EXE_CD_OFF, EXE_PB_OFF
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CChitin')
        fs_off = ch['m_bFullscreen'][0]
        e4_off = ch['field_E4'][0]
        f8_off = ch['field_F8'][0]
        f142_off = ch['field_142'][0]
        pt_off = ch['m_ptScreen'][0]
        eng_off = ch['pActiveEngine'][0]
        song_off = layout.nested_offset(pdb, 'CChitin',
                                        ('cSoundMixer', 'm_nCurrentSong'))
        vid_off = layout.nested_offset(pdb, 'CChitin',
                                       ('cVideo', 'm_pCurrentVidMode'))
        cd_off = layout.nested_offset(pdb, 'CChitin',
                                      ('cDimm', 'm_bCDSwitchActivated'))
        pb_off = layout.nested_offset(pdb, 'CChitin',
                                      ('cProgressBar',
                                       'm_bProgressBarActivated'))
    m.uc.mem_write(this + fs_off, bytes([inp['fs'] & 0xFF]))
    m.uc.mem_write(this + e4_off, pack('<I', inp['e4']))
    m.uc.mem_write(this + song_off, pack('<I', SONG))
    m.uc.mem_write(this + vid_off, pack('<I', VIDMODE))
    m.uc.mem_write(this + cd_off, bytes([inp['cd'] & 0xFF]))
    m.uc.mem_write(this + pb_off, bytes([inp['pb'] & 0xFF]))

    # fake CChitin vtable + fake CWarp engine object in scratch, identical
    # addresses both sides; kind='iat' stubs write hook magic into the
    # slots so `call [edx+slot]` lands on them (c78eef0 pattern)
    vt = blk_alloc(0x100)
    m.uc.mem_write(this, pack('<I', vt))
    m.add_stub({'name': 'CChitin::GetIDSInvalidVideoMode', 'kind': 'iat',
                'addr': vt + 8, 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'default': {'ret': IDS_ID}})
    m.add_stub({'name': 'CChitin::InitGraphics', 'kind': 'iat',
                'addr': vt + 0x50, 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'default': {'ret': inp['initgfx']}})
    m.add_stub({'name': 'CChitin::SetProgressBarActivateEngine', 'kind': 'iat',
                'addr': vt + 0x60, 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CChitin::SetCDSwitchActivateEngine', 'kind': 'iat',
                'addr': vt + 0x6C, 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CChitin::FlipFullScreenMode', 'kind': 'iat',
                'addr': vt + 0x94, 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'default': {'ret': 1}})
    m.add_stub({'name': 'CChitin::ShutDown', 'kind': 'iat',
                'addr': vt + 0x9C, 'conv': 'thiscall', 'nargs': 3,
                'pop': 12, 'default': {'ret': 0}})
    m.add_stub({'name': 'CChitin::SetSoundVolumes', 'kind': 'iat',
                'addr': vt + 0xCC, 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'default': {'ret': 0}})

    eng = 0
    if inp['eng']:
        evt = blk_alloc(0x20)
        eng = blk_alloc(0x20)
        m.uc.mem_write(eng, pack('<I', evt))
        m.add_stub({'name': 'CWarp::EngineActivated', 'kind': 'iat',
                    'addr': evt + 0x14, 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'default': {'ret': 0}})
        m.add_stub({'name': 'CWarp::EngineDeactivated', 'kind': 'iat',
                    'addr': evt + 0x18, 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'default': {'ret': 0}})
        m.uc.mem_write(this + eng_off, pack('<I', eng))

    # ---- exe/ours paired stubs, identical NAME per side ----
    # the stack-CString dtor: stubbed inline_ok on both sides (locked-
    # header mechanics diverge; c7926b0 precedent)
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True})
    # subobject bodies, reached direct (exe) or via ILT thunk (ours):
    # stubs sit at the real bodies so both call streams record them
    m.add_stub({'name': 'CSoundMixer::StopMusic', 'kind': 'code',
                'addr': addrs['stopmusic_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CSoundMixer::CleanUp', 'kind': 'code',
                'addr': addrs['scleanup_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CVideo::CleanUp', 'kind': 'code',
                'addr': addrs['vcleanup_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CSoundMixer::StartSong', 'kind': 'code',
                'addr': addrs['startsong_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    m.add_stub({'name': 'CChitin::Resume', 'kind': 'code',
                'addr': addrs['resume_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    # static CUtil::GetCurrentBitsPerPixels -- cdecl, ret drives the gate
    m.add_stub({'name': 'CUtil::GetCurrentBitsPerPixels', 'kind': 'code',
                'addr': addrs['getbpp_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['bpp']}})
    # bad-bpp arm: LoadStringA(receiver STACK CString, id); content-free
    # (the MessageBox string args are masked -- docstring)
    m.add_stub({'name': 'CString::LoadStringA', 'kind': 'code',
                'addr': addrs['loadstr_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 1}})
    # WinAPI surface (the call stream IS the observable); pops are per
    # side: exe stdcall imports pop their share, ours' window.obj cdecl
    # wrappers leave the cleanup to the caller (c7926b0 pattern).
    # GetWindowRect writes left/top THROUGH the out pointer (slot 1):
    # the m_ptScreen stores in the this lane pin left->x / top->y.
    m.add_stub({'name': 'GetWindowRect',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['getrect_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 8 if side == 'orig' else 0,
                'default': {'ret': 1,
                            'writes': [(1, [(inp['rl'], 4),
                                            (inp['rt'], 4)])]}})
    m.add_stub({'name': 'MessageBoxA',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['msgbox_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16 if side == 'orig' else 0,
                'arg_masks': [None, 0, 0, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'DestroyWindow',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['destroy_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'default': {'ret': 1}})
    # DEVIATION: ours waits for the AI update to end. Ours only, so the call
    # is stubbed but not compared.
    if side == 'ours':
        m.add_stub({'name': 'SleepEx', 'kind': 'code',
                    'addr': addrs['hid_sleepex_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
    return m
