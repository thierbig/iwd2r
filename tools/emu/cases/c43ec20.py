"""0x43EC20 CBaldurProjector::EngineActivated -- differential case.

exe body (probe /tmp/t154/proj-probe4.txt, 0x43ECE0..0x43EECE):
  pause guard (byte_8FB950 + 3 cNetwork reads) -> CScreenWorld::TogglePauseGame(0,1,0)
  pre-close arm: m_hBink -> BinkClose, m_hBink = NULL
  overlay reset: pProjectorSubtitles->field_4/field_C = 0, m_sText = ""
  3d-accelerated early exit: vt+0x2C SelectEngine(pLastEngine) + LeaveCS(g+0x3AC)
  StartSong(-1, 5) on the CBaldurChitin-embedded cSoundMixer (exe +0x3C8)
  Bink open chain: SetSoundSystem(ods, [pSoundMixer+4]), BinkOpen(name, 0x4000);
    fail -> BinkGetError + SelectEngine + LeaveCS + ret;
    ok -> SetSoundOnOff(hb,1), SetVolume(hb,0,32767*vol/100),
    GetThreadPriority(GetCurrentThread()), SetThreadPriority(cur,15);
    optional subtitles: operator_new(0x24) + LoadLines(resref,&color,width)
    + CProjectorSubtitles ctor + pProjectorSubtitles store + m_rgbColor
  tail: CDimm::Suspend, this->pVidMode->m_bPointerEnabled = FALSE,
    field_65A = 4, EraseScreen(0,0) via g_pChitin->pActiveEngine->pVidMode
    vt+0xB4, LeaveCriticalSection(g+0x3AC)

Ours-side layout is never pinned: cells ours reads through its own offsets
(cVideo::m_bIs3dAccelerated, cNetwork getters, m_cOptions members, the
cSoundMixer receiver, m_pObjectGame/m_pEngineWorld/field_4A28/pVidMode) are
planted via layout.nested_offset/our_offsets from the build PDB; dispatch
slot contents are planted at the exe-confirmed indices (vt+0x2C, vt+0xB4) so
any ours slot drift fails loudly on the dispatch itself.  this-blk fields
are planted at the exe offsets ours' header static_asserts pin.

Bink fn-pointer fields are planted per side at stub hook addresses (exe:
the nop pad 0x43EEC5..0x43EECD right after EngineActivated's ret at
0x43EEC4, plus never-called real fns 0x799E60/0x78E6E0; ours: never-called
map symbols), so the indirect calls reach the paired stubs on both sides.
m_pfnBinkOpenDirectSound (0x67E) is passed as data only -> equal constant.
The pProjectorSubtitles store (exe 0x8CFF30) is a runtime image-static
write -> the open-ok/subtitles/pre-close sets land EQUAL(state); the other
sets never store the static and stay plain EQUAL.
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
        'lcs': 0x8472C8,
        'lcs_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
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
        'byte': 0x8FB950, 'byte_ours': ('map', '?byte_8FB950@CChitin@@2EA'),
        'pdim': 0x906900, 'pdim_ours': ('map', '?pDimm@CWarp@@2PAVCDimm@@A'),
        'pmixg': 0x9068FC,
        'pmixg_ours': ('map', '?pSoundMixer@CWarp@@2PAVCSoundMixer@@A'),
        'psub': 0x8CFF30,
        'psub_ours': ('map', '?pProjectorSubtitles@CBaldurProjector@@'
                             '2PAVCProjectorSubtitles@@A'),
    },
}

# exe offsets ours' headers pin via static_assert (drift fails loudly:
# ours reads its own offsets and would miss these planted cells)
H_BINK, P_NAME, RESREF = 0x64A, 0x64E, 0x652   # m_hBink / filename / resref
FADE, P_ODS = 0x65A, 0x67E                     # field_65A / OpenDirectSound
P_BOPEN, P_BCLOSE, P_BSS = 0x65E, 0x672, 0x682
P_BSON, P_BWAIT, P_BGERR, P_BVOL = 0x686, 0x68A, 0x68E, 0x692
PRIO_CHG, PRIO_PREV = 0x69A, 0x69E
G_CS, G_PAE = 0x3AC, 0x3C4                     # CChitin pins (static_assert)
G_3D, G_PROV, G_OPEN, G_HOST = 0x91C, 0x96E, 0x1032, 0x1033  # exe flats
B_PG, B_EW, B_A428, B_MIX = 0x1C54, 0x1C88, 0x4A28, 0x3C8    # exe flats
G_VOL, G_SUB = 0x4412, 0x447A                  # m_cOptions+m_nVolumeMovie/+0x90
DS = 0x430000                                  # DirectSound ptr constant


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
    if side == 'orig':
        m.uc.mem_write(0x906900, pack('<I', dimm))   # CWarp::pDimm
        m.uc.mem_write(0x9068FC, pack('<I', pmix))   # CWarp::pSoundMixer
        m.uc.mem_write(0x8FB950, pack('<B', inp['net']))
    else:
        m.uc.mem_write(addrs['pdim'], pack('<I', dimm))
        m.uc.mem_write(addrs['pmixg'], pack('<I', pmix))
        m.uc.mem_write(addrs['byte'], pack('<B', inp['net']))
    if inp['stat']:
        if side == 'orig':
            m.uc.mem_write(0x8CFF30, pack('<I', sub))
        else:
            m.uc.mem_write(addrs['psub'], pack('<I', sub))

    # -- stubs -------------------------------------------------------------
    kern = (lambda spec: dict(spec,
                              kind='iat' if side == 'orig' else 'code',
                              conv='stdcall' if side == 'orig' else 'cdecl'))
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
                'addr': a('bss'), 'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                'arg_masks': [None, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'BinkOpen (this+0x65E)', 'kind': 'code',
                'addr': a('bopen'), 'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                'arg_masks': [None, None],
                'rets': [hbin] if inp['open'] else [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'BinkGetError (this+0x68E)', 'kind': 'code',
                'addr': a('bgerr'), 'conv': 'cdecl', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    m.add_stub({'name': 'BinkSetSoundOnOff (this+0x686)', 'kind': 'code',
                'addr': a('bson'), 'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                'arg_masks': [None, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'BinkSetVolume (this+0x692)', 'kind': 'code',
                'addr': a('bvol'), 'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                'arg_masks': [None, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'BinkClose (this+0x672)', 'kind': 'code',
                'addr': a('bclose'), 'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None], 'default': {'ret': 0}})
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': a('opnew'), 'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None], 'default': {'ret': sub}})
    m.add_stub({'name': 'CProjectorSubtitles::LoadLines', 'kind': 'code',
                'addr': a('ll'), 'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [None, None, 0, None],
                'default': {'ret': lines}})
    m.add_stub({'name': 'CProjectorSubtitles::ctor', 'kind': 'code',
                'addr': a('ctor'), 'conv': 'thiscall', 'nargs': 2,
                'pop': 8, 'arg_masks': [None, None, None],
                'default': {'ret': 'ecx'}})
    m.add_stub({'name': 'CString::operator=(LPCSTR)', 'kind': 'code',
                'addr': a('eqs'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None], 'arg_cstr': [False, True],
                'default': {'ret': 'ecx'}})
    return m


W = {'net': 0, 'is3d': 0, 'hbink': 0, 'sub': 0, 'stat': 0, 'a428': 0,
     'open': 1, 'vol': 100}
SETS = {
    'open-ok': dict(W),
    'open-fail': dict(W, open=0),
    'subtitles': dict(W, sub=1, a428=1),
    '3d-exit': dict(W, is3d=1, stat=1),
    'net-pause': dict(W, net=1, is3d=1),
    'pre-close': dict(W, hbink=1),
}
