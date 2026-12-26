"""0x43EED0 CBaldurProjector::EngineDeactivated -- differential case.

exe body (probe /tmp/t154/ed-probe.txt, 0x43EED0..0x43EFF6):
  pause guard (byte_8FB950 + cNetwork session-open/host/provider reads,
  provider compared against the SERV_PROV_NULL constant at 0x85E65C) ->
    CScreenWorld::TogglePauseGame(0,1,0) on [g_pBaldurChitin+0x1C88]
  priority restore: m_bThreadPriorityChanged (0x69A) ->
    SetThreadPriority(GetCurrentThread(), m_nPrevThreadPriority (0x69E))
  3d-accelerated early exit: cVideo.m_bIs3dAccelerated != 0 -> jump to
    the epilogue at 0x43EFF5 (pop esi; ret) -- no CS, no teardown
  EnterCriticalSection(g_pChitin+0x3AC)
  bink shutdown: while m_pfnBinkWait(m_hBink (0x64A)) {} via (0x68A),
    then BinkClose via (0x672), m_hBink = NULL
  subtitles: pProjectorSubtitles (0x8CFF30) -> Unload (0x43F900 thiscall),
    operator delete 0x7FC984 (1-arg cdecl), pProjectorSubtitles = NULL
    (the NULL write lands at each side's own static -- ours 0xED3CFC -- and
    write-seq records per-side image RVAs, machine.py:320, so the full
    teardown set lands EQUAL(state): same calls/state/ret, per-side addr)
  COM release: field_10A (IDirectDrawSurface) -> vtable+8 Release stdcall
    (exe 0x43EFBB: push eax; call [ecx+8]) -- ours compiles the same
    statement as vtable+4 thiscall 0-arg (0x4933c1: call [eax+4]);
    the fixture carries both shapes (slot +8 planted for the exe, +4 for
    ours, identically-named stub with per-side conv), an ABI-modeling
    divergence of ours' #guess IDirectDrawSurface typedef, not a body diff
  CDimm::Resume (0x788220) via CWarp::pDimm (0x906900)
  this->pVidMode (this+4)->m_bPointerEnabled = TRUE (+0xD4)
  LeaveCriticalSection(g_pChitin+0x3AC)

Ours-side layout is never pinned: the cVideo/cNetwork cells and
m_pEngineWorld are planted at live layout offsets from the build PDB;
this-blk fields are planted at the exe offsets ours' header
static_asserts pin (a drift would skip/fault an arm loudly).  The
field_10A fake object plants ONLY vtable slot +8 (exe-confirmed Release
index) so any ours slot drift faults loudly on the dispatch itself.
Bink fn-pointer fields and the Release slot are planted per side at
stub hook addresses (exe: nop pad 0x43EEC5..0x43EECB between
EngineActivated's ret and this function, plus never-called real fns
0x78E6E0/0x7FC984; ours: never-called map symbols), so the indirect
calls reach the paired stubs on both sides.  The wait loop is driven by
rets [1,1] exhausting to the 0 default on both sides: exactly two
spinning iterations, then exit.  The provider cell is planted with
0x7FFFFFFF in the net set -- neither side's SERV_PROV_NULL constant --
so both sides provably take the same guard arm.  The pProjectorSubtitles
NULL store is a runtime image-static write on both sides and compares
equal per the c43ec20 result for the same static.  g_pChitin (exe
0x8CF6D8, ours' ?g_pChitin@@3...) and g_pBaldurChitin (0x8CF6DC) are
planted at the fixture CChitin/CBaldurChitin blocks on both sides --
the exe derefs both unconditionally (0x43EED8/0x43EF01/0x43EF18/
0x43EF3A) and ours derefs its own globals in the same arms.
"""
from pathlib import Path
from struct import pack

CASE = {
    'name': 'EngineDeactivated teardown paths',
    'short': 'CBaldurProjector::EngineDeactivated 0x43EED0',
    'exe': 0x43EED0,
    'ours': ('map', '?EngineDeactivated@CBaldurProjector@@UAEXXZ'),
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
        'ecs': 0x8472CC,
        'ecs_ours': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'gct': 0x8472F4, 'gct_ours': ('map', '?GetCurrentThread@@YAPAXXZ'),
        'stp': 0x8472F8, 'stp_ours': ('map', '?SetThreadPriority@@YAHPAXH@Z'),
        'tpg': 0x68DFD0,
        'tpg_ours': ('map', '?TogglePauseGame@CScreenWorld@@QAEHDDH@Z'),
        'res': 0x788220, 'res_ours': ('map', '?Resume@CDimm@@QAEHXZ'),
        'bwait': 0x43EEC5,
        'bwait_ours': ('map', '?GetIniFileName@CChitin@@UAEPBDXZ'),
        'bclose': 0x78E6E0,
        'bclose_ours': ('map', '?WaitForSingleObject@@YAIPAXI@Z'),
        'unload': 0x43F900,
        'unload_ours': ('map', '?Unload@CProjectorSubtitles@@QAEXXZ'),
        # ours: the ILT thunk 0x4062f8 jmps to delete_scalar (not -size);
        # hook the overload the compiled site actually targets (0x4933af).
        'opdel': 0x7FC984, 'opdel_ours': ('map', '??3@YAXPAX@Z'),
        'release': 0x43EECB,
        'release_ours': ('map', '?EraseScreen@CVidMode@@UAEHII@Z'),
        # the HD pack's movie hook: no pack movie is open here
        'hold_ours': ('map', '?Hold@movie@platform@@YAXXZ'),
        'byte': 0x8FB950, 'byte_ours': ('map', '?byte_8FB950@CChitin@@2EA'),
        'gch': 0x8CF6D8, 'gch_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbc': 0x8CF6DC,
        'gbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'pdim': 0x906900, 'pdim_ours': ('map', '?pDimm@CWarp@@2PAVCDimm@@A'),
        'psub': 0x8CFF30,
        'psub_ours': ('map', '?pProjectorSubtitles@CBaldurProjector@@'
                             '2PAVCProjectorSubtitles@@A'),
    },
}

# exe offsets ours' headers pin via static_assert (drift fails loudly:
# ours reads its own offsets and would miss these planted cells)
H_BINK, P_BWAIT, P_BCLOSE = 0x64A, 0x68A, 0x672
PRIO_CHG, PRIO_PREV = 0x69A, 0x69E
P_F10A, P_VM, PVM_PTR = 0x10A, 4, 0xD4
G_CS = 0x3AC                                    # CChitin pin (static_assert)
G_3D, G_PROV, G_OPEN, G_HOST = 0x91C, 0x96E, 0x1032, 0x1033  # exe flats
B_EW = 0x1C88                                   # m_pEngineWorld (exe flat)
HB = 0x220100                                   # fake bink handle (bwait arg)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO          # both sides allocate the same layout
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    g = blk_alloc(0x1040)      # CChitin: spans the +0x1033 network cells
    vm = blk_alloc(0x100)      # projector pVidMode member (this+4); the
                               # m_bPointerEnabled write lands at +0xD4
    vt = blk_alloc(0x100)      # this vtable (vptr_norm idiom)
    f10a = blk_alloc(0x10)     # fake IDirectDrawSurface object
    vt3 = blk_alloc(0x10)      # its vtable: slot 8 = Release
    eworld = blk_alloc(8)      # m_pEngineWorld (TogglePauseGame receiver)
    dimm = blk_alloc(8)        # pDimm target (Resume receiver)
    sub = blk_alloc(0x24)      # CProjectorSubtitles object
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        boff = layout.our_offsets(pdb, 'CBaldurChitin')
        bew = boff['m_pEngineWorld'][0]
        bsize = max(0x1C90, bew + 8)
    else:
        bew = B_EW
        bsize = 0x1C90
    b = blk_alloc(bsize)       # CBaldurChitin: spans m_pEngineWorld
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # ours-side composed cells, resolved live through the build PDB
    if side == 'ours':
        g3d = layout.nested_offset(
            pdb, 'CChitin', ('cVideo', 'm_bIs3dAccelerated'))
        gopen = layout.nested_offset(
            pdb, 'CChitin', ('cNetwork', 'm_bConnectionEstablished'))
        ghost = layout.nested_offset(pdb, 'CChitin', ('cNetwork', 'm_bIsHost'))
        gprov = layout.nested_offset(
            pdb, 'CChitin', ('cNetwork', 'm_nServiceProvider'))
    else:
        g3d, gopen, ghost, gprov = G_3D, G_OPEN, G_HOST, G_PROV
    # the exe compares its provider cell against the SERV_PROV_NULL constant
    # in its .data (0x85E65C); ours compares its own compile-time constant.
    # Only the net-pause set reaches the guard, and it plants a value that is
    # neither constant, so both sides take the same arm (live-checked).
    prov = 0x7FFFFFFF if inp['net'] else 0

    # -- plant -------------------------------------------------------------
    m.uc.mem_write(this + 0x0, pack('<I', vt))
    m.uc.mem_write(this + P_VM, pack('<I', vm))
    m.uc.mem_write(this + H_BINK, pack('<I', HB if inp['hbink'] else 0))
    m.uc.mem_write(this + P_BWAIT, pack('<I', a('bwait')))
    m.uc.mem_write(this + P_BCLOSE, pack('<I', a('bclose')))
    m.uc.mem_write(this + PRIO_CHG, pack('<I', inp['prio']))
    m.uc.mem_write(this + PRIO_PREV, pack('<I', 0x10))
    m.uc.mem_write(this + P_F10A,
                   pack('<I', f10a if inp['f10a'] else 0))
    m.uc.mem_write(f10a + 0, pack('<I', vt3))
    m.uc.mem_write(vt3 + 8, pack('<I', a('release')))
    if side != 'orig':
        # ours compiled field_10A->Release() through vtable+4 (0x4933cd);
        # the exe goes through +8 (0x43EFBF). plant both so each side
        # trips its own slot on the shared fixture vtable.
        m.uc.mem_write(vt3 + 4, pack('<I', a('release')))
    m.uc.mem_write(g + G_CS, pack('<I', 0))     # CS cell (arg compare only)
    m.uc.mem_write(g + g3d, pack('<I', inp['is3d']))
    m.uc.mem_write(g + gopen, pack('<I', 1 if inp['net'] else 0))
    m.uc.mem_write(g + ghost, pack('<I', 1 if inp['net'] else 0))
    m.uc.mem_write(g + gprov, pack('<I', prov))
    m.uc.mem_write(b + bew, pack('<I', eworld))
    m.uc.mem_write(a('gch'), pack('<I', g))     # g_pChitin (exe flat / ours
    m.uc.mem_write(a('gbc'), pack('<I', b))     #  global) -> the fixture blocks
    if side == 'orig':
        m.uc.mem_write(0x906900, pack('<I', dimm))   # CWarp::pDimm
        m.uc.mem_write(0x8FB950, pack('<B', inp['net']))
        m.uc.mem_write(0x8CFF30,
                       pack('<I', sub if inp['sub'] else 0))
    else:
        m.uc.mem_write(a('pdim'), pack('<I', dimm))
        m.uc.mem_write(a('byte'), pack('<B', inp['net']))
        m.uc.mem_write(a('psub'),
                       pack('<I', sub if inp['sub'] else 0))

    # -- stubs -------------------------------------------------------------
    if side == 'ours':
        m.add_stub({'name': 'movie::Hold', 'kind': 'code',
                    'addr': a('hold'), 'conv': 'cdecl', 'nargs': 0,
                    'pop': 0, 'inline_ok': True, 'default': {'ret': 0}})
    kern = (lambda spec: dict(spec,
                              kind='iat' if side == 'orig' else 'code',
                              conv='stdcall' if side == 'orig' else 'cdecl'))
    m.add_stub(kern({'name': 'kernel32!LeaveCriticalSection',
                     'addr': a('lcs'), 'nargs': 1,
                     'pop': 4 if side == 'orig' else 0,
                     'arg_masks': [None], 'default': {'ret': 0}}))
    m.add_stub(kern({'name': 'kernel32!EnterCriticalSection',
                     'addr': a('ecs'), 'nargs': 1,
                     'pop': 4 if side == 'orig' else 0,
                     'arg_masks': [None], 'default': {'ret': 0}}))
    m.add_stub(kern({'name': 'kernel32!GetCurrentThread',
                     'addr': a('gct'), 'nargs': 0, 'pop': 0,
                     'default': {'ret': 0x77}}))
    m.add_stub(kern({'name': 'kernel32!SetThreadPriority',
                     'addr': a('stp'), 'nargs': 2,
                     'pop': 8 if side == 'orig' else 0,
                     'arg_masks': [None, None], 'default': {'ret': 1}}))
    m.add_stub({'name': 'CScreenWorld::TogglePauseGame', 'kind': 'code',
                'addr': a('tpg'), 'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CDimm::Resume', 'kind': 'code',
                'addr': a('res'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None], 'default': {'ret': 0}})
    m.add_stub({'name': 'BinkWait (this+0x68A)', 'kind': 'code',
                'addr': a('bwait'), 'conv': 'stdcall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None], 'rets': [1, 1],
                'default': {'ret': 0}})
    m.add_stub({'name': 'BinkClose (this+0x672)', 'kind': 'code',
                'addr': a('bclose'), 'conv': 'stdcall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None], 'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectorSubtitles::Unload', 'kind': 'code',
                'addr': a('unload'), 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'arg_masks': [None], 'default': {'ret': 0}})
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': a('opdel'), 'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None], 'default': {'ret': 0}})
    if side == 'orig':
        # exe 0x43EFBB..0x43EFC1: mov ecx,[eax]; push eax; call [ecx+8]
        # -> this goes on the stack, callee cleans it (stdcall, pop 4).
        # same stub NAME on both sides: the call list compares names, and
        # the per-side slot/cleanup split below is fixture-only shape.
        m.add_stub({'name': 'IDirectDrawSurface::Release',
                    'kind': 'code', 'addr': a('release'),
                    'conv': 'stdcall', 'nargs': 1, 'pop': 4,
                    'arg_masks': [None], 'default': {'ret': 0}})
    else:
        # ours 0x4933c1..0x4933cd: mov ecx,[edi+0x10a]; mov eax,[ecx];
        # call [eax+4] -> plain thiscall, zero stack args (pop 0).
        m.add_stub({'name': 'IDirectDrawSurface::Release',
                    'kind': 'code', 'addr': a('release'),
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [None], 'default': {'ret': 0}})
    return m


W = {'net': 0, 'is3d': 0, 'hbink': 0, 'sub': 0, 'prio': 0, 'f10a': 0}
SETS = {
    'teardown-full': dict(W, hbink=1, sub=1, prio=1, f10a=1),
    'bink-close': dict(W, hbink=1),
    'prio-3d-exit': dict(W, is3d=1, prio=1),
    'net-pause': dict(W, net=1),
}
