"""0x791610 CChitin::OnDisplayChange(void) -- the WM_DISPLAYCHANGE
teardown/reinit flow (ours src/CChitin.cpp OnDisplayChange under
`// 0x791610`).  Shape, verified on the exe listing
(/tmp/t110/exe791610.txt):

  SEH frame (handler 0x8448A8); the fullscreen gate reads the GLOBAL
  chitin: 0x79161E `mov eax,[0x8cf6d8]`, 0x79162D `mov al,[eax+0xE1]`,
  `test/jne 0x7917D8` -- fs!=0 jumps STRAIGHT to the epilogue (no
  GetWindowRect, no teardown, no field_F8 toggle; plain `ret`, void).

  Windowed: GetSafeHwnd inline `lea eax,[esi+0x78] / test / je /
  [eax+0x1C]` (0x791641-0x79164B) -> GetWindowRect IAT [0x8474E0]
  (0x791651) with the out RECT on the caller's stack; rect.left ->
  m_ptScreen.x [this+0x108] (0x791665), rect.top -> m_ptScreen.y
  [this+0x10C] (0x79166D).  field_F8 [this+0xF8]=1 (0x791673);
  m_bReInitializing [this+0xE0]=1 (0x79167A); pActiveEngine
  [this+0x3C4] null-guarded VCALL [+0x18] EngineDeactivated (0x791685);
  nSong = cSoundMixer.m_nCurrentSong [this+0x4E4]; CSoundMixer::
  StopMusic(TRUE) 0x7AC8E0 (0x791698); saved = cVideo.m_pCurrentVidMode
  [this+0x948]; field_142 [this+0x142]=0 (0x7916A5);
  CSoundMixer::CleanUp 0x7AB1E0 (0x7916AF, ecx this+0x3C8);
  CVideo::CleanUp 0x795230 (0x7916BA, ecx this+0x7EA);
  CUtil::GetCurrentBitsPerPixels 0x780CB0 (0x7916BF) with the 16/24/32
  (0x10/0x18/0x20) accept gate.

  Bad bpp (0x7916E8..): the VC6 empty-CString global at 0x8C1758 is
  copied into a stack slot (default-ctor shape), GetIDSInvalidVideoMode
  VCALL [vt+8] -> id, s.LoadStringA(id) 0x800599 (0x7916F0),
  MessageBoxA(NULL, s, CChitin::m_sGameName [0x8FB944], 0) via IAT
  [0x8474E8] (0x791704), ShutDown VCALL [vt+0x9C](-1, NULL, NULL)
  (0x791714), CString dtor 0x7FCC1A (0x791726), epilogue at 0x79172B..
  plain `ret` (0x79173D) -- field_F8 STAYS 1.

  Good bpp (0x79173E): cVideo.m_pCurrentVidMode = saved (0x791741);
  hWnd = cWnd.m_hWnd again (0x79173E-0x79174B) -> InitializeServices
  VCALL [vt+0x58](hWnd) (0x791753) -- zero -> ShutDown VCALL
  [vt+0x9C](-1,0,0) (0x791764) and ret (0x79177C), field_F8 stays 1;
  nonzero -> SetSoundVolumes VCALL [vt+0xCC] (0x791781),
  CSoundMixer::StartSong(nSong, 1) 0x7AC4F0 (0x79178C), then
  cDimm.m_bCDSwitchActivated [cDimm+0x294 -> this+0x7D6] != 0 ->
  SetCDSwitchActivateEngine VCALL [vt+0x6C](TRUE) (0x7917A1); else
  cProgressBar.m_bProgressBarActivated [cProgressBar+0x1C ->
  this+0x1986] != 0 -> SetProgressBarActivateEngine VCALL
  [vt+0x60](TRUE) (0x7917B6); else pActiveEngine non-null VCALL [+0x14]
  EngineActivated (0x7917C7).  Tail: Resume 0x790570 (0x7917CC);
  field_F8=0 (0x7917D1); epilogue 0x7917D8.. plain `ret` -- NO stack
  args (QAEXXZ), void return.

  Differences vs the sibling OnAltEnter (0x7912F0, c7912f0.py): no
  bSave param, no field_E4 reentry guard, no cWnd.Detach/DestroyWindow
  (the window survives), and FlipFullScreenMode/InitGraphics are
  replaced by the single InitializeServices(hWnd) vcall.

Virtuals ride a PLANTED fake vtable in scratch (one blob both sides,
identical BLK addresses, c78eef0 pattern): slots 8/0x58/0x60/0x6C/
0x9C/0xCC are stubbed 'iat' so both the exe's `call [edx+slot]` and
ours' vcalls land on the same-named stubs (ours' virtual order matches
the exe's -- src/CChitin.h slot comments 2/22/26/27/105/117).
InitializeServices receives hWnd=0 on both sides (cWnd.m_hWnd stays 0:
the zeroed this -- see c7912f0 for why a nonzero m_hWnd would drive the
exe's afxMapHWND TLS lookup, unmapped under emu).

The fullscreen gate reads g_pChitin (global), not this -- so the global
is host-planted with the THIS pointer (c7928e0 pattern: pre-run image
writes are outside the write log), making the gate byte this+0xE1 on
both sides; ours reads g_pChitin->m_bFullscreen identically.

Direct subobject calls are stubbed on BOTH sides at the real bodies
(exe direct calls / ours ILT-thunked to the same bodies): CSoundMixer::
StopMusic/CleanUp/StartSong, CVideo::CleanUp, CChitin::Resume.
GetWindowRect/MessageBoxA are exe IAT slots vs ours' iwd2r_platform
window.obj wrappers (c7926b0 pop pattern: exe stdcall imports pop their
share, ours cdecl caller-cleans).  The GetWindowRect stub writes
left/top THROUGH the out pointer (default 'writes' at stack_args[1])
with distinct constants, so the m_ptScreen stores in the this lane pin
left->x / top->y exactly.  CUtil::GetCurrentBitsPerPixels is a static
cdecl (ret drives the bpp gate).  CString::LoadStringA is stubbed
content-free: the MessageBox lpText pointer is the stack CString's
buffer (exe's copy of the 0x8C1758 global vs ours' stack-SSO object --
pointer drift) and lpCaption is the per-image static's first dword, so
both string args are masked (c7926b0 bad-bpp precedent; hwnd/uStyle
compare raw).  The CString dtor is inline_ok on both sides
(locked-header mechanics diverge, mechanism not behaviour -- c7926b0).

Member offsets: exe literals are the frozen listing ones (0xE1/0xF8/
0x108/0x142/0x3C4/0x4E4/0x948/0x7D6/0x1986); ours resolve live via
layout.our_offsets / layout.nested_offset -- the header static_asserts
pin pActiveEngine==0x3C4, so the m_ptScreen / field_F8 / field_142
write lanes compare directly (any offset drift is a REAL layout
finding, not fixture noise).

SETS: windowed success (bpp 32, no engine -- GetWindowRect stores +
full teardown/reinit + StartSong + Resume + field_F8=0); windowed with
a live engine at bpp 24 (+ EngineDeactivated at entry and
EngineActivated in the reinit tail); the CD-switch arm (bpp 16, [vt+
0x6C], engine absent); the progress-bar arm ([vt+0x60]); the bad-bpp
arm (bpp 8: GetIDS -> LoadStringA -> MessageBoxA -> ShutDown -> plain
ret, no InitializeServices/StartSong, field_F8 stays 1); the
fullscreen gate (fs=1: EMPTY call stream, no writes, field_F8 stays 0);
the InitializeServices-fail arm (vidmode restored, ShutDown, field_F8
stays 1).
"""

import struct
from pathlib import Path

# exe-side frozen listing literals (0x791610 listing /tmp/t110/exe791610.txt)
EXE_FS_OFF = 0xE1        # m_bFullscreen gate byte (read via GLOBAL g_pChitin)
EXE_F8_OFF = 0xF8        # field_F8 (set common 0x791673 / cleared 0x7917D1)
EXE_PT_OFF = 0x108       # m_ptScreen (x +0 / y +4; 0x791665 / 0x79166D)
EXE_F142_OFF = 0x142     # field_142
EXE_ENGINE_OFF = 0x3C4   # pActiveEngine
EXE_SONG_OFF = 0x4E4     # cSoundMixer.m_nCurrentSong
EXE_VID_OFF = 0x948      # cVideo.m_pCurrentVidMode (save / restore 0x791741)
EXE_CD_OFF = 0x7D6       # cDimm.m_bCDSwitchActivated
EXE_PB_OFF = 0x1986      # cProgressBar.m_bProgressBarActivated

CASE = {
    'name': 'CChitin::OnDisplayChange',
    'short': 'WM_DISPLAYCHANGE: global fullscreen gate, GetWindowRect/'
             'm_ptScreen, music+video teardown, bpp gate, '
             'InitializeServices, engine reactivation arms',
    'exe': 0x791610,
    'ours': ('map', '?OnDisplayChange@CChitin@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CChitin',
    'this_size': 0x2000,         # covers the 0x1986 progress-bar byte
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'void',           # QAEXXZ: plain ret, no AL semantics
    'extra': {
        'hid_sleepex_ours': ('map', '?SleepEx@@YAIIH@Z'),
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'getrect_orig': 0x8474E0,
        'getrect_ours': ('map', '?GetWindowRect@@YAHPAUHWND__@@PAURECT@@@Z'),
        'msgbox_orig': 0x8474E8,
        'msgbox_ours': ('map', '?MessageBoxA@@YAHPAUHWND__@@PBD1I@Z'),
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

W = dict(fs=0, bpp=32, initsvc=1, cd=0, pb=0, eng=0,
         rl=0x30, rt=0x58)     # RECT left/top: distinct pins left->x / top->y
SETS = {
    's1-win-success':   dict(W),
    's2-win-engine':    dict(W, bpp=24, eng=1),
    's3-win-cd':        dict(W, bpp=16, cd=1),
    's4-win-pb':        dict(W, pb=1),
    's5-win-badbpp':    dict(W, bpp=8),
    's6-fs-gate':       dict(W, fs=1),
    's7-initsvc-fail':  dict(W, initsvc=0),
}

SONG = 0x77          # planted m_nCurrentSong -> StartSong arg
VIDMODE = 0x99       # planted m_pCurrentVidMode -> saved/restored write
IDS_ID = 0x2F        # GetIDSInvalidVideoMode ret -> LoadStringA arg


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])                        # no stack args (plain ret)

    # the fullscreen gate reads the GLOBAL chitin (0x79161E/0x79162D), so
    # host-plant g_pChitin with THIS (c7928e0 pattern: the pre-run image
    # write is outside the write log); the gate byte is then this+0xE1 on
    # both sides.
    gaddr = addrs['gchitin_' + side]
    m.uc.mem_write(gaddr, pack('<I', this))

    # ours offsets resolve live from the build PDB; exe offsets are the
    # frozen listing literals.
    if side == 'orig':
        fs_off, f8_off, f142_off = EXE_FS_OFF, EXE_F8_OFF, EXE_F142_OFF
        pt_off, eng_off = EXE_PT_OFF, EXE_ENGINE_OFF
        song_off, vid_off = EXE_SONG_OFF, EXE_VID_OFF
        cd_off, pb_off = EXE_CD_OFF, EXE_PB_OFF
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CChitin')
        fs_off = ch['m_bFullscreen'][0]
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
    m.add_stub({'name': 'CChitin::InitializeServices', 'kind': 'iat',
                'addr': vt + 0x58, 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'default': {'ret': inp['initsvc']}})
    m.add_stub({'name': 'CChitin::SetProgressBarActivateEngine', 'kind': 'iat',
                'addr': vt + 0x60, 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CChitin::SetCDSwitchActivateEngine', 'kind': 'iat',
                'addr': vt + 0x6C, 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'default': {'ret': 0}})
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
    # DEVIATION: ours waits for the AI update to end. Ours only, so the call
    # is stubbed but not compared.
    if side == 'ours':
        m.add_stub({'name': 'SleepEx', 'kind': 'code',
                    'addr': addrs['hid_sleepex_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
    return m
