"""0x43EC20 CBaldurProjector::EngineActivated -- differential case.

exe body (probes /tmp/t154/ea-prologue.txt + ea-chain.txt, 0x43EC20..0x43EEC4):
  m_hBinkDLL gate (this+0x696): NULL -> SelectEngine(pLastEngine) + ret
  EnterCriticalSection(g_pChitin+0x3AC)  [IAT 0x8472CC]
  byte_8FB950 guard: net triple check -> TogglePauseGame(0,1,0) on
    m_pEngineWorld; pre-close arm m_hBink -> BinkClose, m_hBink = NULL
  overlay reset: pProjectorSubtitles->field_4/field_C = 0, m_sText = ""
  3d-accelerated early exit: vt+0x2C SelectEngine(pLastEngine) + LeaveCS
  StartSong(-1, 5) on the CBaldurChitin-embedded cSoundMixer (exe +0x3C8)
  Bink open chain (all callee-cleaning __stdcall, ours' typedefs too):
    SetSoundSystem(ods, [pSoundMixer+4]) pop8, BinkOpen(name, 0x4000) pop8;
    fail -> BinkGetError pop0 + SelectEngine + LeaveCS + ret;
    ok -> SetSoundOnOff(hb,1) pop8, SetVolume(hb,0,32767*vol/100) pop12,
    GetThreadPriority(GetCurrentThread()), SetThreadPriority(cur,15);
    optional subtitles: operator_new(0x24) + LoadLines(resref,&color,width)
    (cdecl, caller cleans 16 -- exe chains the leftover width dword into the
    ctor call: add esp,0xc leaves it at [esp+8], push eax stacks lines at
    [esp+4] -> ctor sees (lines, width), ret 8, matching ours' 2-arg ctor)
    + CProjectorSubtitles ctor + pProjectorSubtitles store + m_rgbColor
  tail: CDimm::Suspend, pVidMode->m_bPointerEnabled = FALSE (0-write over a
    zeroed block, offset-agnostic), field_65A = 4 (static_assert-pinned),
    EraseScreen(0,0) via g_pChitin->pActiveEngine->pVidMode vt+0xB4, LeaveCS

The 0x696 gate is planted nonzero in every set but 'dll-null': without it
both sides collapse to the trivial early arm (the original hollow pass).
Per-side image statics (g_pChitin, g_pBaldurChitin, byte_8FB950, pDimm,
pSoundMixer, pProjectorSubtitles) are planted via a() at exe addresses and
layout/map-resolved ours addresses -- no ours-side literals; the subtitles
set stores psub per side, so that set lands EQUAL(state).

Ours-side composed cells (cVideo/cNetwork members, m_cOptions, the
cSoundMixer receiver, m_pObjectGame/m_pEngineWorld/field_4A28/pVidMode) are
resolved through layout.nested_offset/our_offsets from the build PDB; the
this-blk fields are planted at the exe offsets ours' header static_asserts
pin (m_hBink 0x64A, resref 0x652, field_65A 0x65A, m_hBinkDLL 0x696,
m_nPrevThreadPriority 0x69E).  Bink fn-pointer fields are planted per side
at stub hook addresses (exe: the nop pad 0x43EEC5..0x43EECD right after
EngineActivated's ret at 0x43EEC4, plus never-called real fns 0x799E60/
0x78E6E0; ours: never-called map symbols).  m_pfnBinkOpenDirectSound (0x67E)
is passed as data only -> equal constant.
"""
from pathlib import Path
from struct import pack

CASE = {
    'name': 'EngineActivated movie-open paths',
    'short': 'CBaldurProjector::EngineActivated 0x43EC20',
    'exe': 0x43EC20,
    'ours': ('map', '?EngineActivated@CBaldurProjector@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CBaldurProjector',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'image': [],
    'extra': {
        'ecs': 0x8472CC,
        'ecs_ours': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'lcs': 0x8472C8,
        'lcs_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'gch': 0x8CF6D8, 'gch_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbc': 0x8CF6DC,
        'gbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gct': 0x8472F4, 'gct_ours': ('map', '?GetCurrentThread@@YAPAXXZ'),
        'gtp': 0x8472B4, 'gtp_ours': ('map', '?GetThreadPriority@@YAHPAX@Z'),
        'stp': 0x8472F8, 'stp_ours': ('map', '?SetThreadPriority@@YAHPAXH@Z'),
        'ss': 0x7AC4F0, 'ss_ours': ('map', '?StartSong@CSoundMixer@@QAEXHI@Z'),
        'tpg': 0x68DFD0,
        'tpg_ours': ('map', '?TogglePauseGame@CScreenWorld@@QAEHDDH@Z'),
        'susp': 0x788CD0, 'susp_ours': ('map', '?Suspend@CDimm@@QAEHXZ'),
        'seleng': 0x427990,
        'seleng_ours': ('map', '?SelectEngine@CBaldurEngine@@UAEXPAVCWarp@@@Z'),
        'erase': 0x799E60,
        'erase_ours': ('map', '?EraseScreen@CVidMode@@UAEHII@Z'),
        'bss': 0x43EEC5, 'bss_ours': ('map', '?GetIniFileName@CChitin@@UAEPBDXZ'),
        'bopen': 0x43EEC7,
        'bopen_ours': ('map', '?AsynchronousUpdate@CChitin@@UAEXIIIII@Z'),
        'bgerr': 0x43EEC9, 'bgerr_ours': ('map', '?ResetEvent@@YAHPAX@Z'),
        'bson': 0x43EECB, 'bson_ours': ('map', '?GetTickCount@@YAIXZ'),
        'bvol': 0x43EECD, 'bvol_ours': ('map', '?SleepEx@@YAIIH@Z'),
        'bclose': 0x78E6E0,
        'bclose_ours': ('map', '?WaitForSingleObject@@YAIPAXI@Z'),
        'opnew': 0x7FC95B, 'opnew_ours': ('map', '??2@YAPAXI@Z'),
        'll': 0x428AD0,
        'll_ours': ('map', '?LoadLines@CProjectorSubtitles@@'
                           'SAPAUCProjectorSubtitlesLine@@VCResRef@@PAHH@Z'),
        'ctor': 0x43F6D0,
        'ctor_ours': ('map', '??0CProjectorSubtitles@@'
                             'QAE@PAUCProjectorSubtitlesLine@@H@Z'),
        'eqs': 0x7FCD57, 'eqs_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        # the HD pack's movie hooks: no pack movie is open here
        'hold_ours': ('map', '?Hold@movie@platform@@YAXXZ'),
        'subframe_ours': ('map', '?SubtitleFrame@movie@platform@@YAHH@Z'),
        'byte': 0x8FB950, 'byte_ours': ('map', '?byte_8FB950@CChitin@@2EA'),
        'pdim': 0x906900, 'pdim_ours': ('map', '?pDimm@CWarp@@2PAVCDimm@@A'),
        'pmixg': 0x9068FC,
        'pmixg_ours': ('map', '?pSoundMixer@CWarp@@2PAVCSoundMixer@@A'),
        'psub': 0x8CFF30,
        'psub_ours': ('map', '?pProjectorSubtitles@CBaldurProjector@@'
                             '2PAVCProjectorSubtitles@@A'),
        # exe inlines the three net-guard queries as direct cell reads
        # ([gch+0x1032]/+0x1033/+0x96E); ours keeps the CNetwork calls, so
        # the stubs below are ours-side only, inline-ok.  The orig values
        # are dead bytes in the nop pad past EngineActivated's ret at
        # 0x43EEC4 (never executed, distinct hook addresses).
        'gso': 0x43EEC6, 'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh': 0x43EEC8,
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'gsp': 0x43EECA,
        'gsp_ours': ('map', '?GetServiceProvider@CNetwork@@QAEHXZ'),
    },
}

# exe offsets ours' headers pin via static_assert (drift fails loudly:
# ours reads its own offsets and would miss these planted cells)
H_BINK, P_NAME, RESREF = 0x64A, 0x64E, 0x652   # m_hBink / filename / resref
FADE, P_ODS = 0x65A, 0x67E                     # field_65A / OpenDirectSound
P_BOPEN, P_BCLOSE, P_BSS = 0x65E, 0x672, 0x682
P_BSON, P_BWAIT, P_BGERR, P_BVOL = 0x686, 0x68A, 0x68E, 0x692
PRIO_CHG, PRIO_PREV = 0x69A, 0x69E
P_DLL = 0x696                                  # m_hBinkDLL gate (pinned)
G_CS, G_PAE = 0x3AC, 0x3C4                     # CChitin pins (static_assert)
G_3D, G_PROV, G_OPEN, G_HOST = 0x91C, 0x96E, 0x1032, 0x1033  # exe flats
B_PG, B_EW, B_A428, B_MIX = 0x1C54, 0x1C88, 0x4A28, 0x3C8    # exe flats
G_VOL, G_SUB = 0x4412, 0x447A                  # m_cOptions+m_nVolumeMovie/+0x90
DS = 0x430000                                  # DirectSound ptr constant
HDLL = 0x220100                                # fake module handle


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO          # both sides allocate the same layout
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    g = blk_alloc(0x1040)      # CChitin: spans the +0x1033 network cells
    b = blk_alloc(0x4A30)      # CBaldurChitin: spans +0x4A28 (exe flats)
    game = b                   # CInfGame cells (0x4412/0x447A) share the
                               # block: g_pObjectGame plants b itself, so
                               # no cell collides and the fixture fits the
                               # 32KB block area
    eng = blk_alloc(0x10)      # pActiveEngine target
    vm2 = blk_alloc(0x100)     # engine pVidMode (erase chain target)
    vt2 = blk_alloc(0x100)     # vm2 vtable: slot 0xB4 = EraseScreen
    vm = blk_alloc(0x100)      # projector pVidMode member (this+4)
    vt = blk_alloc(0x100)      # this vtable: slot 0x2C = SelectEngine
    warp = blk_alloc(8)        # pLastEngine
    eworld = blk_alloc(8)      # m_pEngineWorld (TogglePauseGame receiver)
    name = blk_alloc(8)        # movie filename bytes
    hbin = blk_alloc(0x10)     # BinkOpen handle; [hbin] = width 640
    lines = blk_alloc(0x20)    # LoadLines result
    sub = blk_alloc(0x24)      # CProjectorSubtitles object
    dimm = blk_alloc(8)        # pDimm target
    pmix = blk_alloc(8)        # pSoundMixer target

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # ours-side composed cells, resolved live through the build PDB
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        boff = layout.our_offsets(pdb, 'CBaldurChitin')
        g3d = layout.nested_offset(
            pdb, 'CChitin', ('cVideo', 'm_bIs3dAccelerated'))
        gopen = layout.nested_offset(
            pdb, 'CChitin', ('cNetwork', 'm_bConnectionEstablished'))
        ghost = layout.nested_offset(pdb, 'CChitin', ('cNetwork', 'm_bIsHost'))
        gprov = layout.nested_offset(
            pdb, 'CChitin', ('cNetwork', 'm_nServiceProvider'))
        gvol = layout.nested_offset(
            pdb, 'CInfGame', ('m_cOptions', 'm_nVolumeMovie'))
        gsub = layout.nested_offset(
            pdb, 'CInfGame', ('m_cOptions', 'm_bDisplayMovieSubtitles'))
        bpg, bew = boff['m_pObjectGame'][0], boff['m_pEngineWorld'][0]
        ba428 = boff['field_4A28'][0]
        bmix = boff['cSoundMixer'][0]
        epvm = layout.our_offsets(pdb, 'CWarp')['pVidMode'][0]
    else:
        g3d, gopen, ghost, gprov = G_3D, G_OPEN, G_HOST, G_PROV
        gvol, gsub = G_VOL, G_SUB
        bpg, bew, ba428, bmix = B_PG, B_EW, B_A428, B_MIX
        epvm = 4
    # the exe compares its provider cell against the SERV_PROV_NULL constant
    # in its .data (0x85E65C); ours compares its own compile-time constant.
    # Only the net-pause set reaches the guard, and it plants a value that is
    # neither constant, so both sides take the same arm (live-checked).
    prov = 0x7FFFFFFF if inp['net'] else 0

    # -- plant -------------------------------------------------------------
    m.uc.mem_write(this + 0x0, pack('<I', vt))
    m.uc.mem_write(this + 0x4, pack('<I', vm))
    m.uc.mem_write(this + 0x8, pack('<I', warp))
    m.uc.mem_write(vt + 0x2C, pack('<I', a('seleng')))
    m.uc.mem_write(vt2 + 0xB4, pack('<I', a('erase')))
    m.uc.mem_write(this + H_BINK,
                   pack('<I', hbin if inp['hbink'] else 0))
    m.uc.mem_write(this + P_DLL, pack('<I', HDLL if inp['dll'] else 0))
    m.uc.mem_write(this + P_NAME, pack('<I', name))
    m.uc.mem_write(name, b'movie\0\0\0')
    m.uc.mem_write(this + RESREF, pack('<II', 0x49564F4D, 0x45))
    m.uc.mem_write(this + P_ODS, pack('<I', DS))
    for rel, st in ((P_BOPEN, 'bopen'), (P_BCLOSE, 'bclose'),
                    (P_BSS, 'bss'), (P_BSON, 'bson'),
                    (P_BGERR, 'bgerr'), (P_BVOL, 'bvol')):
        m.uc.mem_write(this + rel, pack('<I', a(st)))
    m.uc.mem_write(g + G_CS, pack('<I', 0))     # CS cell (arg compare only)
    m.uc.mem_write(g + G_PAE, pack('<I', eng))
    m.uc.mem_write(g + g3d, pack('<I', inp['is3d']))
    m.uc.mem_write(g + gopen, pack('<I', 1 if inp['net'] else 0))
    m.uc.mem_write(g + ghost, pack('<I', 1 if inp['net'] else 0))
    m.uc.mem_write(g + gprov, pack('<I', prov))
    m.uc.mem_write(eng + 4, pack('<I', vm2))
    m.uc.mem_write(eng + epvm, pack('<I', vm2))
    m.uc.mem_write(vm2 + 0, pack('<I', vt2))
    m.uc.mem_write(b + bpg, pack('<I', b))
    m.uc.mem_write(b + bew, pack('<I', eworld))
    m.uc.mem_write(b + ba428, pack('<I', inp['a428']))
    m.uc.mem_write(b + gvol, pack('<I', inp['vol']))
    m.uc.mem_write(b + gsub, pack('<I', inp['sub']))
    m.uc.mem_write(hbin + 0, pack('<I', 640))   # BinkOpen width
    m.uc.mem_write(pmix + 4, pack('<I', DS))
    m.uc.mem_write(dimm, pack('<I', 1))         # CDimm::field_E6 nonzero
    # per-side image statics (exe .data address vs ours' map-resolved one)
    m.uc.mem_write(a('gch'), pack('<I', g))
    m.uc.mem_write(a('gbc'), pack('<I', b))
    if side == 'orig':
        m.uc.mem_write(0x906900, pack('<I', dimm))   # CWarp::pDimm
        m.uc.mem_write(0x9068FC, pack('<I', pmix))   # CWarp::pSoundMixer
        m.uc.mem_write(0x8FB950, pack('<B', inp['net']))
    else:
        m.uc.mem_write(a('pdim'), pack('<I', dimm))
        m.uc.mem_write(a('pmixg'), pack('<I', pmix))
        m.uc.mem_write(a('byte'), pack('<B', inp['net']))
    if inp['stat']:
        m.uc.mem_write(a('psub'), pack('<I', sub))

    # -- stubs -------------------------------------------------------------
    if side == 'ours':
        for hook, key, nargs in (('movie::Hold', 'hold', 0), ('movie::SubtitleFrame', 'subframe', 1)):
            m.add_stub({'name': hook, 'kind': 'code', 'addr': a(key),
                        'conv': 'cdecl', 'nargs': nargs, 'pop': 0,
                        'inline_ok': True, 'default': {'ret': 0}})
    # kernel32: exe hooks the IAT cell (stdcall, callee cleans); ours has no
    # IAT -- the import resolves to our own cdecl wrapper (caller cleans).
    kern = (lambda spec: dict(spec,
                              kind='iat' if side == 'orig' else 'code',
                              conv='stdcall' if side == 'orig' else 'cdecl'))
    m.add_stub(kern({'name': 'kernel32!EnterCriticalSection',
                     'addr': a('ecs'), 'nargs': 1,
                     'pop': 4 if side == 'orig' else 0,
                     'arg_masks': [None], 'default': {'ret': 0}}))
    m.add_stub(kern({'name': 'kernel32!LeaveCriticalSection',
                     'addr': a('lcs'), 'nargs': 1,
                     'pop': 4 if side == 'orig' else 0,
                     'arg_masks': [None], 'default': {'ret': 0}}))
    m.add_stub(kern({'name': 'kernel32!GetCurrentThread',
                     'addr': a('gct'), 'nargs': 0, 'pop': 0,
                     'default': {'ret': 0x77}}))
    m.add_stub(kern({'name': 'kernel32!GetThreadPriority',
                     'addr': a('gtp'), 'nargs': 1,
                     'pop': 4 if side == 'orig' else 0,
                     'arg_masks': [None], 'default': {'ret': 0x10}}))
    m.add_stub(kern({'name': 'kernel32!SetThreadPriority',
                     'addr': a('stp'), 'nargs': 2,
                     'pop': 8 if side == 'orig' else 0,
                     'arg_masks': [None, None], 'default': {'ret': 1}}))
    # Bink entry points are __stdcall on BOTH sides (exe call sites carry no
    # caller cleanup; ours' typedefs in src/CBaldurProjector.h are __stdcall)
    # exe inlines the three net-guard queries as direct static-cell reads
    # ([gch+0x1032]/[gch+0x1033]/[gch+0x96E], exe disasm 0x43EC5x-0x43ED0x);
    # ours keeps the CNetwork method calls (ILT 0x40eeb7/0x418b51/0x41d566),
    # so these stubs are ours-side only and inline-ok (no exe call record).
    if side == 'ours':
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': a('gso'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'inline_ok': True,
                    'default': {'ret': inp['net']}})
        m.add_stub({'name': 'CNetwork::GetSessionHosting', 'kind': 'code',
                    'addr': a('gsh'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'inline_ok': True,
                    'default': {'ret': inp['net']}})
        m.add_stub({'name': 'CNetwork::GetServiceProvider', 'kind': 'code',
                    'addr': a('gsp'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'inline_ok': True,
                    'default': {'ret': prov}})
    m.add_stub({'name': 'CSoundMixer::StartSong', 'kind': 'code',
                'addr': a('ss'), 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'CScreenWorld::TogglePauseGame', 'kind': 'code',
                'addr': a('tpg'), 'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CDimm::Suspend', 'kind': 'code',
                'addr': a('susp'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None], 'default': {'ret': 0}})
    m.add_stub({'name': 'CBaldurEngine::SelectEngine (vt+0x2C)',
                'kind': 'code', 'addr': a('seleng'), 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVidMode::EraseScreen (vt+0xB4)', 'kind': 'code',
                'addr': a('erase'), 'conv': 'thiscall', 'nargs': 2,
                'pop': 8, 'arg_masks': [None, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'BinkSetSoundSystem (this+0x682)', 'kind': 'code',
                'addr': a('bss'), 'conv': 'stdcall', 'nargs': 2, 'pop': 8,
                'arg_masks': [None, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'BinkOpen (this+0x65E)', 'kind': 'code',
                'addr': a('bopen'), 'conv': 'stdcall', 'nargs': 2, 'pop': 8,
                'arg_masks': [None, None],
                'rets': [hbin] if inp['open'] else [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'BinkGetError (this+0x68E)', 'kind': 'code',
                'addr': a('bgerr'), 'conv': 'stdcall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    m.add_stub({'name': 'BinkSetSoundOnOff (this+0x686)', 'kind': 'code',
                'addr': a('bson'), 'conv': 'stdcall', 'nargs': 2, 'pop': 8,
                'arg_masks': [None, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'BinkSetVolume (this+0x692)', 'kind': 'code',
                'addr': a('bvol'), 'conv': 'stdcall', 'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'BinkClose (this+0x672)', 'kind': 'code',
                'addr': a('bclose'), 'conv': 'stdcall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None], 'default': {'ret': 0}})
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': a('opnew'), 'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None], 'default': {'ret': sub}})
    m.add_stub({'name': 'CProjectorSubtitles::LoadLines', 'kind': 'code',
                'addr': a('ll'), 'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [None, None, 0, None],
                'default': {'ret': lines}})
    # 'ret': 'ecx' is resolved only as a TOP-LEVEL stub key (machine.py
    # reads spec['ret'] directly); inside 'default' it would flow verbatim
    # into _norm() and crash the run.
    m.add_stub({'name': 'CProjectorSubtitles::ctor', 'kind': 'code',
                'addr': a('ctor'), 'conv': 'thiscall', 'nargs': 2,
                'pop': 8, 'arg_masks': [None, None, None],
                'ret': 'ecx'})
    m.add_stub({'name': 'CString::operator=(LPCSTR)', 'kind': 'code',
                'addr': a('eqs'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None], 'arg_cstr': [False, True],
                'ret': 'ecx'})
    return m


W = {'dll': 1, 'net': 0, 'is3d': 0, 'hbink': 0, 'sub': 0, 'stat': 0,
     'a428': 0, 'open': 1, 'vol': 100}
SETS = {
    'open-ok': dict(W),
    'dll-null': dict(W, dll=0),
    'open-fail': dict(W, open=0),
    'subtitles': dict(W, sub=1, a428=1),
    '3d-exit': dict(W, is3d=1, stat=1),
    'net-pause': dict(W, net=1, is3d=1, hbink=1),
    'pre-close': dict(W, hbink=1),
}
