"""0x7914D0 CChitin::OnAltTab -- differential emu case.

exe: thiscall, void (HWND hWnd @ [esp+4], BOOL a2 @ [esp+8], `ret 8`).
Shape (all addresses from the exe listing):

  0x7914D6  a2=[esp+8]; a2==1 -> activate 0x7914E0, else deactivate 0x7915B5

activate:
  0x7914E6  [this+0x1C4A]=1 (alt-tab flag)
  0x7914ED  engine=[this+0x3C4] (pActiveEngine); NULL -> ret
  0x7914F2  pVidMode=[engine+4] (CWarp::pVidMode); NULL -> ret
  0x7914F8  [this+0xF8]=1
  0x791500  [this+0x91C] (cVideo.m_bIs3dAccelerated) != 0 ->
              0x791512 [this+0xE1] (m_bFullscreen) != 0 ->
                0x79151A [this+0x948]=pVidMode (cVideo.m_pCurrentVidMode)
                0x79151F lea ecx,[this+0x7EA]; call 0x7BBAF0
                    CVideo::Initialize3d(hWnd,1,1)
              0x791531 (is3d, windowed): NO vcall (fs gate)
            0x791536 (!is3d): call [edx+0x100] on pVidMode
                CVidMode::RestoreSurfaces
  0x79153D  [this+0xF8]=0
  0x791545  [this+0x7D6] (cDimm.m_bCDSwitchActivated) != 0 ->
              0x79154D call [this_vt+0x6C] CChitin::SetCDSwitchActivateEngine(1)
              call 0x790570 CChitin::Resume; [0x8FB950]=0
  0x79157A  elif [this+0x1986] (cProgressBar.m_bProgressBarActivated) ->
              0x791582 call [this_vt+0x60] CChitin::SetProgressBarActivateEngine(1)
              call 0x790570 Resume; [0x8FB950]=0
  0x791593  else: engine=[this+0x3C4] re-read; non-NULL ->
              call [engine_vt+0x14] CWarp::EngineActivated
            call 0x790570 Resume; [0x8FB950]=0
  0x7915B0  ret 8

deactivate (0x7915B5):
  0x7915BB  [0x8FB950]=1 (CChitin::byte_8FB950)
  0x7915C2  [this+0x1C4A]=0
  0x7915C9  [this+0xE0]=1 (m_bReInitializing)
  0x7915D0  engine=[this+0x3C4]; call [engine_vt+0x18]
                CWarp::EngineDeactivated
  0x7915E6  [this+0x91C] && [this+0xE1] ->
              lea ecx,[this+0x7EA]; call 0x795230 CVideo::CleanUp
              call dword ptr [0x847444] CloseWindow(hWnd) (USER32 IAT)
  0x79160A  ret 8

Ours (src/CChitin.cpp:1316-1365) is the same shape arm-for-arm.  The
image-global CChitin::byte_8FB950 (exe 0x8FB950, ours
?byte_8FB950@CChitin@@2EA) is compared through the CASE['image']
final-state watch (zero-planted pre-run so both the activate `=0` and
the deactivate `=1` are real stores); image-region writes are not
state-compared, so the watch is the only check on it.

Everything called is stubbed under one name on both sides: Resume /
Initialize3d / CleanUp as direct code stubs (exe literals vs ours map
symbols), CloseWindow split exe-IAT-stdcall (slot 0x847444) vs
ours-cdecl code (?CloseWindow@@YAHPAUHWND__@@@Z, iwd2r_platform), and
the five virtual dispatches through planted fake vtables (this_vt
slots 0x60/0x6C for the Set*ActivateEngine forwards, engine_vt slots
0x14/0x18 for EngineActivated/EngineDeactivated, vidmode_vt slot 0x100
for RestoreSurfaces -- kind 'iat' at fake_vt+slot, c435040 pattern).
Receivers are identical blk addresses on both sides (CChitin/cVideo
offsets align exe literal vs ours LIVE PDB), so no receiver masks.

Fixtures, per set: a CChitin this (this_size 0x2000, c791150
precedent), a CWarp engine blob, a CVidMode blob, the three fake
vtables, and a zero-planted byte_8FB950.  hWnd travels as the
comparable literal 0x10010.

Sets: activate with 3d+fullscreen (Initialize3d + m_pCurrentVidMode
store), 3d+windowed (fs gate: field_F8 1->0, no vcall at all), 2d
(RestoreSurfaces + EngineActivated fallback), CD-switch priority,
progress-bar priority, CD-over-progressbar ordering, no engine (only
field_1C4A), no pVidMode (the NULL gate around the whole middle),
deactivate 3d+fullscreen (gflag=1 + reinit + EngineDeactivated +
CleanUp + CloseWindow), deactivate 3d windowed and deactivate 2d
(both without the CleanUp/CloseWindow tail).
"""


CASE = {
    'name': 'CChitin::OnAltTab',
    'short': 'CChitin::OnAltTab',
    'exe': 0x7914D0,
    'ours': ('map', '?OnAltTab@CChitin@@UAEXPAUHWND__@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CChitin',
    'this_size': 0x2000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'hid_sleepex_ours': ('map', '?SleepEx@@YAIIH@Z'),
        'resume_orig': 0x790570,
        'resume_ours': ('map', '?Resume@CChitin@@QAEXXZ'),
        'init3d_orig': 0x7BBAF0,
        'init3d_ours': ('map', '?Initialize3d@CVideo@@QAEHPAUHWND__@@EH@Z'),
        'cleanup_orig': 0x795230,
        'cleanup_ours': ('map', '?CleanUp@CVideo@@QAEXXZ'),
        'closew_orig': 0x847444,
        'closew_ours': ('map', '?CloseWindow@@YAHPAUHWND__@@@Z'),
        'gflag_orig': 0x8FB950,
        'gflag_ours': ('map', '?byte_8FB950@CChitin@@2EA'),
    },
    'image': [{'name': 'CChitin::byte_8FB950',
               'orig': 0x8FB950,
               'ours': ('map', '?byte_8FB950@CChitin@@2EA'),
               'size': 1}],
}

HWND = 0x10010


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    engine = blk_alloc(0x10)
    pvidmode = blk_alloc(0x10)
    this_vt = blk_alloc(0x80)      # slots 0x60, 0x6C
    engine_vt = blk_alloc(0x20)    # slots 0x14, 0x18
    vidmode_vt = blk_alloc(0x110)  # slot 0x100
    hwnd_blk = blk_alloc(4)
    a2_blk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('hWnd', hwnd_blk, 4, 'val'), ('a2', a2_blk, 4, 'val')])
    m.set_arg('hWnd', 0, p('<I', HWND))
    m.set_arg('a2', 0, p('<I', inp['a2']))

    # per-side offsets: exe literals vs ours' LIVE PDB layout
    if side == 'orig':
        off_pa, off_f8, off_reinit, off_fs = 0x3C4, 0xF8, 0xE0, 0xE1
        off_1c4a, off_cv, off_cd, off_pb = 0x1C4A, 0x7EA, 0x542, 0x196A
        off_pv, off_is3d, off_pcur = 0x4, 0x132, 0x15E
        off_cdsw, off_pbact = 0x294, 0x1C
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cc = layout.our_offsets(pdb, 'CChitin')
        off_pa = cc['pActiveEngine'][0]
        off_f8 = cc['field_F8'][0]
        off_reinit = cc['m_bReInitializing'][0]
        off_fs = cc['m_bFullscreen'][0]
        off_1c4a = cc['field_1C4A'][0]
        off_cv = cc['cVideo'][0]
        off_cd = cc['cDimm'][0]
        off_pb = cc['cProgressBar'][0]
        off_pv = layout.our_offsets(pdb, 'CWarp')['pVidMode'][0]
        cv = layout.our_offsets(pdb, 'CVideo')
        off_is3d = cv['m_bIs3dAccelerated'][0]
        off_pcur = cv['m_pCurrentVidMode'][0]
        off_cdsw = layout.our_offsets(
            pdb, 'CDimm')['m_bCDSwitchActivated'][0]
        off_pbact = layout.our_offsets(
            pdb, 'CProgressBar')['m_bProgressBarActivated'][0]

    # -- plants -------------------------------------------------------------
    m.uc.mem_write(this, p('<I', this_vt))
    m.uc.mem_write(engine, p('<I', engine_vt))
    if inp['vidmode']:
        m.uc.mem_write(engine + off_pv, p('<I', pvidmode))
    m.uc.mem_write(pvidmode, p('<I', vidmode_vt))
    if inp['engine']:
        m.uc.mem_write(this + off_pa, p('<I', engine))
    m.uc.mem_write(this + off_cv + off_is3d, p('<i', inp['is3d']))
    m.uc.mem_write(this + off_fs, p('<B', inp['fs']))
    m.uc.mem_write(this + off_cd + off_cdsw, p('<B', inp['cdsw']))
    m.uc.mem_write(this + off_pb + off_pbact, p('<B', inp['pb']))
    m.uc.mem_write(this + off_cv + off_pcur, p('<I', 0))
    # zero the watched global so both the activate =0 and the deactivate
    # =1 are real stores the CASE['image'] watch can see
    m.uc.mem_write(addrs['gflag_' + side], b'\x00')

    # -- stubs --------------------------------------------------------------
    m.add_stub({'name': 'CChitin::Resume', 'kind': 'code',
                'addr': addrs['resume_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CVideo::Initialize3d', 'kind': 'code',
                'addr': addrs['init3d_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CVideo::CleanUp', 'kind': 'code',
                'addr': addrs['cleanup_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CloseWindow',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['closew_' + side],
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'default': {'ret': 1}})
    m.add_stub({'name': 'CWarp::EngineActivated', 'kind': 'iat',
                'addr': engine_vt + 0x14, 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CWarp::EngineDeactivated', 'kind': 'iat',
                'addr': engine_vt + 0x18, 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidMode::RestoreSurfaces', 'kind': 'iat',
                'addr': vidmode_vt + 0x100, 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CChitin::SetCDSwitchActivateEngine', 'kind': 'iat',
                'addr': this_vt + 0x6C, 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CChitin::SetProgressBarActivateEngine',
                'kind': 'iat', 'addr': this_vt + 0x60, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    # DEVIATION: ours waits for the AI update to end. Ours only, so the call
    # is stubbed but not compared.
    if side == 'ours':
        m.add_stub({'name': 'SleepEx', 'kind': 'code',
                    'addr': addrs['hid_sleepex_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
    return m


SETS = {
    # activate, 3d + fullscreen: m_pCurrentVidMode=pVidMode +
    # Initialize3d(hWnd,1,1), no RestoreSurfaces
    'A-act-3d-fs': dict(a2=1, engine=True, vidmode=True, is3d=1, fs=1,
                        cdsw=0, pb=0),
    # activate, 3d + windowed: the fs gate skips BOTH vcalls; field_F8
    # still 1 -> 0; EngineActivated fallback fires
    'B-act-3d-win': dict(a2=1, engine=True, vidmode=True, is3d=1, fs=0,
                         cdsw=0, pb=0),
    # activate, 2d: RestoreSurfaces + EngineActivated fallback
    'C-act-2d': dict(a2=1, engine=True, vidmode=True, is3d=0, fs=0,
                     cdsw=0, pb=0),
    # CD switch wins over the EngineActivated fallback
    'D-act-cd': dict(a2=1, engine=True, vidmode=True, is3d=0, fs=0,
                     cdsw=1, pb=0),
    # progress bar wins over the EngineActivated fallback
    'E-act-pb': dict(a2=1, engine=True, vidmode=True, is3d=0, fs=0,
                     cdsw=0, pb=1),
    # CD switch outranks progress bar when both are set
    'F-act-cd-over-pb': dict(a2=1, engine=True, vidmode=True, is3d=0,
                             fs=0, cdsw=1, pb=1),
    # no active engine: only field_1C4A=1, no gflag store, no calls
    'G-act-no-engine': dict(a2=1, engine=False, vidmode=True, is3d=1,
                            fs=1, cdsw=0, pb=0),
    # engine but no pVidMode: the NULL gate skips the whole middle
    # (no field_F8 write, no CD/PB arm, no EngineActivated)
    'H-act-no-vidmode': dict(a2=1, engine=True, vidmode=False, is3d=1,
                             fs=1, cdsw=1, pb=1),
    # deactivate, 3d + fullscreen: gflag=1 + reinit + EngineDeactivated
    # + CleanUp + CloseWindow(hWnd)
    'I-deact-3d-fs': dict(a2=0, engine=True, vidmode=True, is3d=1, fs=1,
                          cdsw=0, pb=0),
    # deactivate, 3d + windowed: no CleanUp/CloseWindow tail
    'J-deact-3d-win': dict(a2=0, engine=True, vidmode=True, is3d=1,
                           fs=0, cdsw=0, pb=0),
    # deactivate, 2d: no CleanUp/CloseWindow tail
    'K-deact-2d': dict(a2=0, engine=True, vidmode=True, is3d=0, fs=0,
                       cdsw=0, pb=0),
}
