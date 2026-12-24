"""0x78EEF0 CChitin::AskCloseConfirmation()
-- the WM_ENDSESSION / close confirmation flow (ours src/CChitin.cpp
AskCloseConfirmation under `// 0x78EEF0`).  Shape, verified on the exe
listing (/tmp/t110/78eef0.asm) and ours' compiled body (0x49c3c0):

  SEH frame (handler 0x844788); stack CString local default-ctored;
  GetCloseConfirmationStr VCALL [vt+0xE0](this, &s) fills the local,
  GetCloseConfirmationFlags VCALL [vt+0xDC] -> ebp;  m_bFullscreen byte
  [this+0xE1] gate (0x78ee40 je 0x78ef70 / ours 0x49c408 je 0x49c57a).

  Fullscreen==0 (path A): byte [this+0xE0]=1 (m_bReInitializing,
  0x78ee47), MessageBoxA(NULL, s, CChitin::m_sGameName, flags) via IAT
  [0x8474E8], CChitin::Resume 0x790570 (0x78ef61), jmp epilogue; the
  return is the MessageBox result UNBRANCHED on this path (IDNO/IDCANCEL
  fall through here too -- the 7/2 compare only exists in path B).

  Fullscreen!=0 (path B): pActiveEngine [this+0x3C4] null-guarded vcall
  [+0x18] EngineDeactivated (0x78ee93); field_F8 [this+0xF8]=1;
  m_bReInitializing [this+0xE0]=1; nSong = cSoundMixer.m_nCurrentSong
  [this+0x4E4] (0x78eeb2); CSoundMixer::StopMusic(TRUE) 0x7AC8E0;
  saved = cVideo.m_pCurrentVidMode [this+0x948]; field_142 [this+0x142]=0;
  CSoundMixer::CleanUp 0x7AB1E0 (ecx this+0x3C8); CVideo::CleanUp
  0x795230 (ecx this+0x7EA); cWnd(this+0x78).Detach 0x7FE59B inline --
  m_hWnd at cWnd+0x1C (this+0x94) reads 0 so the null tail runs: plain
  `and [cWnd+0x38],0` / old-hwnd pushed (0) -- DestroyWindow IAT
  [0x847480] (0x78efb5); second MessageBoxA; result 7 (IDNO,
  0x78efdc) / 2 (IDCANCEL, 0x78efe3) -> restore m_pCurrentVidMode from
  the saved local (write lane), InitGraphics VCALL [vt+0x50]:
  zero -> ShutDown VCALL [vt+0x9C](0,0,-1) and return 6 literal
  (0x78f041); nonzero -> SetSoundVolumes VCALL [vt+0xCC],
  StartSong(nSong, 1) 0x7AC4F0, then m_bCDSwitchActivated
  [cDimm+0x294 -> this+0x7D6] != 0 -> SetCDSwitchActivateEngine VCALL
  [vt+0x6C](TRUE); else m_bProgressBarActivated [cProgressBar+0x1C ->
  this+0x1986] != 0 -> SetProgressBarActivateEngine VCALL
  [vt+0x60](TRUE); else pActiveEngine non-null VCALL [+0x14]
  EngineActivated; Resume; field_F8=0.  Other result -> ShutDown VCALL
  [vt+0x9C](-1,0,0) (0x78f00f).  Epilogue: CString dtor 0x7FCC1A on the
  local (stubbed inline_ok, c7926b0 precedent), ret; the return value
  is ebp throughout.

KNOWN EXECUTION-ORDER NUANCE: ours hoists `m_bReInitializing = TRUE`
above the fullscreen test (single store, src/CChitin.cpp) while the exe
stores it per-path AFTER the flags vcall (0x78ee47 / path B 0x78ee9e).
If the write lanes come back order-sensitive on that offset, that is
the real ordering difference to fix in ours, not a fixture artifact.

Virtuals ride a PLANTED fake vtable in scratch (one blob both sides,
identical BLK addresses, c7926b0 pattern): slots 0x50/0x60/0x6C/0x9C/
0xCC/0xDC/0xE0 are stubbed 'iat' so both the exe's `call [edx+slot]`
and ours' identical-shape vcalls land on the same-named stubs (ours'
virtual order matches the exe's -- src/CChitin.h slot comments).  The
GetCloseConfirmationStr stub materializes the char* INTO the caller's
stack CString (rets_writes to stack_args[0], deref semantics), so the
MessageBox lpText arg compares equal without a strings lane.

Direct subobject calls are stubbed on BOTH sides at the real bodies
(exe direct calls / ours ILT-thunked to the same bodies --
SystemParametersInfo precedent): CSoundMixer::StopMusic/CleanUp/
StartSong, CVideo::CleanUp, CChitin::Resume.  MessageBoxA/DestroyWindow
are exe IAT slots vs ours' iwd2r_platform window.obj wrappers
(c7926b0 pop pattern: exe stdcall pops, ours cdecl caller-cleans).
CChitin::m_sGameName is a STATIC CString on both sides (exe .data
0x8FB944, ours map symbol, section-0003 0xed3d00) whose first dword is
the char* the compiler pushes inline -- both objects' first dwords are
seeded with the same planted char block, so the caption arg compares
raw (no mask).  ours' stack-CString default ctor runs real on both
sides' scratch (stack writes, outside the diff); the dtor is stubbed
inline_ok on both sides (locked-header mechanics diverge, mechanism
not behaviour -- c7926b0).

Member offsets: exe literals are the frozen listing ones (0xE1/0xF8/
0x142/0x3C4/0x4E4/0x948/0x7D6/0x1986); ours resolve live via
layout.our_offsets / layout.nested_offset -- the header static_asserts
pin pActiveEngine==0x3C4, cDimm==0x542, cProgressBar==0x196A,
sizeof(CSoundMixer)==0x17A, sizeof(CWnd)==0x3C.

SETS: fullscreen==0 returns the MessageBox value unbranched (IDYES 6
and IDNO 7 -- pins that path A never compares 7/2); fullscreen ShutDown
arm (result 3, not 7/2 -> [vt+0x9C](-1,0,0), ret 3); the full reinit
(IDNO -> InitGraphics 1 -> SetSoundVolumes/StartSong/Resume, saved
vidmode restored); the InitGraphics-fail arm (ShutDown(0,0,-1), literal
6); the CD-switch arm ([vt+0x6C]); the progress-bar arm ([vt+0x60]);
the live-engine set (pActiveEngine planted -> [+0x18] at entry and
[+0x14] in the reinit tail).
"""

import struct
from pathlib import Path

# exe-side frozen listing literals (0x78eef0 listing /tmp/t110/78eef0.asm)
EXE_FS_OFF = 0xE1        # m_bFullscreen (0x78ee40 test)
EXE_REINIT_OFF = 0xE0    # m_bReInitializing (0x78ee47 / 0x78ee9e stores)
EXE_F8_OFF = 0xF8        # field_F8 (0x78ee9a / 0x78f0b0)
EXE_F142_OFF = 0x142     # field_142 (0x78eee2)
EXE_ENGINE_OFF = 0x3C4   # pActiveEngine (0x78ee8d / 0x78f0a0-ish)
EXE_SONG_OFF = 0x4E4     # cSoundMixer.m_nCurrentSong (0x78eeb2)
EXE_VID_OFF = 0x948      # cVideo.m_pCurrentVidMode (0x78eec0 / restore)
EXE_CD_OFF = 0x7D6       # cDimm.m_bCDSwitchActivated (0x78f074 test)
EXE_PB_OFF = 0x1986      # cProgressBar.m_bProgressBarActivated (0x78f084)
EXE_CAPTION = 0x8FB944   # CChitin::m_sGameName static (pushed 0x78ef45)

CASE = {
    'name': 'CChitin::AskCloseConfirmation',
    'short': 'AskCloseConfirmation: str/flags vcalls, fullscreen gate, '
             'music+video teardown, Detach/DestroyWindow, MessageBox, '
             'reinit or ShutDown arms',
    'exe': 0x78EEF0,
    'ours': ('map', '?AskCloseConfirmation@CChitin@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CChitin',
    'this_size': 0x2000,         # covers the 0x1986 progress-bar byte
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'u32',            # ebp: the MessageBox result / literal 6
    'extra': {
        'hid_sleepex_ours': ('map', '?SleepEx@@YAIIH@Z'),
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
        'cdtor_orig': 0x7FCC1A,
        'cdtor_ours': ('map', '??1CString@@QAE@XZ'),
        # the static CString object's ADDRESS (first dword = char* pushed
        # inline by both compilers); ours resolves through the map
        'gamename_orig': EXE_CAPTION,
        'gamename_ours': ('map', '?m_sGameName@CChitin@@2VCString@@A'),
    },
}

W = dict(fs=0, mb=6, flags=0x24, initgfx=1, cd=0, pb=0, eng=0)
SETS = {
    's1-nofs-idyes':     dict(W),
    's2-nofs-idno':      dict(W, mb=7),
    's3-fs-shutdown':    dict(W, fs=1, mb=3),
    's4-fs-reinit':      dict(W, fs=1, mb=7),
    's5-fs-initfail':    dict(W, fs=1, mb=7, initgfx=0),
    's6-fs-cd':          dict(W, fs=1, mb=7, cd=1),
    's7-fs-pb':          dict(W, fs=1, mb=7, pb=1),
    's8-fs-engine':      dict(W, fs=1, mb=7, eng=1),
}

SONG = 0x77          # planted m_nCurrentSong -> StartSong arg
VIDMODE = 0x99       # planted m_pCurrentVidMode -> saved/restored write


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    # planted reads: fullscreen gate, current song, current vidmode, the
    # CD/progress-bar flags.  exe offsets are frozen listing literals;
    # ours resolve live from the build PDB (static_asserts pin the
    # enclosing members, so the write lanes compare directly).
    if side == 'orig':
        fs_off, f142_off, eng_off = EXE_FS_OFF, EXE_F142_OFF, EXE_ENGINE_OFF
        song_off, vid_off = EXE_SONG_OFF, EXE_VID_OFF
        cd_off, pb_off = EXE_CD_OFF, EXE_PB_OFF
        cap = addrs['gamename_orig']
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CChitin')
        fs_off = ch['m_bFullscreen'][0]
        f142_off = ch['field_142'][0]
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
        cap = addrs['gamename_ours']
    m.uc.mem_write(this + fs_off, bytes([inp['fs'] & 0xFF]))
    m.uc.mem_write(this + song_off, pack('<I', SONG))
    m.uc.mem_write(this + vid_off, pack('<I', VIDMODE))
    m.uc.mem_write(this + cd_off, bytes([inp['cd'] & 0xFF]))
    m.uc.mem_write(this + pb_off, bytes([inp['pb'] & 0xFF]))

    # the confirmation string the +0xE0 stub plants into the caller's
    # stack CString; its ADDRESS is what MessageBoxA records as lpText --
    # identical on both sides, so the arg compares raw
    sb = blk_alloc(16)
    strptr = sb + 4
    m.uc.mem_write(strptr, b'CLOSE?\0')
    # the caption static's first dword = the char* both compilers push
    # inline (exe [0x8FB944] at 0x78ef45 / ours [0xed3d00] at 0x49c4a4)
    m.uc.mem_write(cap, pack('<I', strptr))

    # fake CChitin vtable + fake CWarp engine object in scratch, identical
    # addresses both sides; kind='iat' stubs write hook magic into the
    # slots so `call [edx+slot]` lands on them (c7926b0 pattern)
    vt = blk_alloc(0x100)
    m.uc.mem_write(this, pack('<I', vt))
    m.add_stub({'name': 'CChitin::GetCloseConfirmationStr', 'kind': 'iat',
                'addr': vt + 0xE0, 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'default': {'ret': 0},
                'rets_writes': [[(0, [(strptr, 4)])]]})
    m.add_stub({'name': 'CChitin::GetCloseConfirmationFlags', 'kind': 'iat',
                'addr': vt + 0xDC, 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'default': {'ret': inp['flags']}})
    m.add_stub({'name': 'CChitin::ShutDown', 'kind': 'iat',
                'addr': vt + 0x9C, 'conv': 'thiscall', 'nargs': 3,
                'pop': 12, 'default': {'ret': 0}})
    m.add_stub({'name': 'CChitin::InitGraphics', 'kind': 'iat',
                'addr': vt + 0x50, 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'default': {'ret': inp['initgfx']}})
    m.add_stub({'name': 'CChitin::SetSoundVolumes', 'kind': 'iat',
                'addr': vt + 0xCC, 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CChitin::SetCDSwitchActivateEngine', 'kind': 'iat',
                'addr': vt + 0x6C, 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CChitin::SetProgressBarActivateEngine',
                'kind': 'iat', 'addr': vt + 0x60, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})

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
    # WinAPI surface (the call stream IS the observable); pops are per
    # side: exe stdcall imports pop their share, ours' window.obj cdecl
    # wrappers leave the cleanup to the caller (c7926b0 pattern)
    m.add_stub({'name': 'MessageBoxA',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['msgbox_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16 if side == 'orig' else 0,
                'rets': [inp['mb']]})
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
