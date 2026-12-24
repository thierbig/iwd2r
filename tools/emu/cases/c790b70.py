"""Differential emu case: CChitin::SynchronousUpdate.

Vanilla 0x790B70 (thiscall, void; src/CChitin.cpp:2401, "0x790B70"):
three dispatch lanes behind the engine-activity gate.

Video lane (inline member reads on embedded cVideo@0x7EA): not-3d arm
compares m_nNextFullscreen/m_bFullscreen (0xE2/0xE1) and
m_nNextBpp/m_nBpp (0x7EC/0x7EA, USHORT): fullscreen differ ->
SaveBitsPerPixel(nextBpp) vcall [vt+0xB0] then OnAltEnter(TRUE) vcall
[vt+0xE4]; bpp differ alone -> ChangeBppValue() direct call 0x795700;
both equal -> cVidBlitter.field_E6 (0x8D8) gates CVidBlitter::Reset()
0x7B6A40 on &cVideo+8 (0x7F2).  3d arm: fullscreen differ ->
OnAltEnter(TRUE) only.

Engine gate: m_bEngineActive 0x48, pActiveEngine 0x3C4 (non-NULL),
!m_bReInitializing 0xE0.  CD arm: cDimm.m_bCDSwitchActivated
(cDimm@0x542 + 0x294) -> GetCDSwitchDriveLetter() 0x790DE0 (sret
copy of the CString at cDimm+0x298 via MFC copy ctor 0x7FC98F) into a
stack temp, then SetCDSwitchStatus vcall [vt+0x68] with (TRUE, TRUE,
field_297, &temp, field_296, field_295, field_2A4) and ~CString
0x7FCC1A.  Progress arm: cProgressBar.m_bProgressBarActivated
(cProgressBar@0x196A + 0x1C); minibars condition (session open ==
cNetwork byte 0x1032 inline, !m_bDisableMinibars 0x1984,
GetServiceProvider != SERV_PROV_NULL); the progress/target != 0 gate
(exe `test eax,eax`/`test ecx,ecx`) decides the 11-arg SetProgressBar
vcall [vt+0x5C] (args land in source order: TRUE, caption 0x196E,
progress 0x1976, target 0x197A, travel 0x197E, parchment 0x1972,
waiting 0x197F, waitingReason 0x1980 (LONG), minibars, timeoutVisible
0x1985, secondsToTimeout 0x196A).  Render arm: m_nRenderElasped++
0x198, GetTickCount() (exe kernel32 IAT 0x847300), delta >
0x3E8 rolls m_nRenderPerSec/m_nRenderElasped/m_nRenderTickCount
(0x194/0x198/0x190), then pActiveEngine->TimerSynchronousUpdate()
vcall [vt+0xC4].

Ours 0x4A1490 (?SynchronousUpdate@CChitin@@UAEXXZ) is byte-lane
identical in offsets and vtable slots (0xB0/0xE4/0x68/0x5C/0xC4); all
planted ours offsets are composed live from the PDB and asserted
against the exe pins as a drift tripwire (no ours literals).

Absorbed asymmetries (named): the exe INLINES GetSessionOpen as a byte
read at this+0x1032 and GetServiceProvider as a global-pointer deref
([0x8CF6D8] -> +0x96E = cNetwork.m_nServiceProvider, compared against
[0x85E65C] SERV_PROV_NULL) while ours makes real out-of-line calls
(?GetSessionOpen@CNetwork@@QAEEXZ / ?GetServiceProvider@CNetwork@@QAEHXZ)
that compare against the linked static (SERV_PROV_NULL = 0,
src/CNetwork.cpp:62).  Those two ours-side call records are absorbed
(rec=None -- stack/this lanes differ per side); the outcome is still
compared end-to-end through the SetProgressBar minibars argument and
the planted member bytes.  GetCDSwitchDriveLetter is stubbed on both
sides (sret stack temp differs per side) with the action writing the
planted pool pointer into the sret CString and returning that pointer
(the real callee's `mov eax, esi`; ours' site reuses EAX as the
SetCDSwitchStatus a4 arg); the SetCDSwitchStatus record derefs the
a4 slot (arg_cstr, BOOLEAN args masked at declared width) so the
drive-string lane is compared.
GetTickCount is stubbed exe-side at its IAT slot and ours-side at the
?GetTickCount@@YAIXZ shim (its body would hit the real __imp__ thunk);
the stub ret drives the 0x3E8 rollover -- render-rollover vs
render-no-rollover is the control-flow-flip pair (same planted state,
different stub ret, different write stream).
"""

import struct

CASE = {
    'name': 'CChitin::SynchronousUpdate',
    'short': 'SynchronousUpdate: video-mode lane, CD/progress/render dispatch',
    'exe': 0x790B70,
    'ours': ('map', '?SynchronousUpdate@CChitin@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CChitin',
    'this_size': 0x2600,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'void',
    'extra': {
        'changebpp_orig': 0x795700,
        'changebpp_ours': ('map', '?ChangeBppValue@CVideo@@QAEXXZ'),
        'reset_orig': 0x7B6A40,
        'reset_ours': ('map', '?Reset@CVidBlitter@@QAEXXZ'),
        'gcdl_orig': 0x790DE0,
        'gcdl_ours': ('map', '?GetCDSwitchDriveLetter@CDimm@@QAE?AVCString@@XZ'),
        'dtor_orig': 0x7FCC1A,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'gtick_orig': 0x847300,  # exe kernel32 GetTickCount IAT slot
        'gtick_ours': ('map', '?GetTickCount@@YAIXZ'),
        'sess_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'prov_ours': ('map', '?GetServiceProvider@CNetwork@@QAEHXZ'),
    },
}

# exe disasm pins (0x790B70-0x790DE0; header-annotated offsets).
EXE = {
    'is3d': 0x91C, 'fullscr': 0xE1, 'nfullscr': 0xE2,
    'bpp': 0x7EA, 'nbpp': 0x7EC, 'blit': 0x7F2, 'blit_e6': 0x8D8,
    'eng_active': 0x48, 'active_eng': 0x3C4, 'reinit': 0xE0,
    'cd_act': 0x7D6, 'f295': 0x7D7, 'f296': 0x7D8, 'f297': 0x7D9,
    'f2a4': 0x7E6,
    'sess': 0x1032, 'prov': 0x96E,
    'seconds': 0x196A, 'caption': 0x196E, 'parch': 0x1972,
    'prog': 0x1976, 'target': 0x197A, 'travel': 0x197E,
    'waiting': 0x197F, 'reason': 0x1980, 'dis_mb': 0x1984,
    'tov': 0x1985, 'pb_act': 0x1986,
    'tick': 0x190, 'persec': 0x194, 'elapsed': 0x198,
    'g_net_ptr': 0x8CF6D8, 'g_serv_null': 0x85E65C,
}

# Fake-vtable vstubs (c7912b0 family): chitin slots + engine 0xC4.
V_SAVE = 0x61000B00   # SaveBitsPerPixel      [vt+0xB0]
V_ALT = 0x61000E40    # OnAltEnter            [vt+0xE4]
V_CD = 0x61000680     # SetCDSwitchStatus     [vt+0x68]
V_PB = 0x610005C0     # SetProgressBar        [vt+0x5C]
V_TS = 0x61000C40     # TimerSynchronousUpdate [engine vt+0xC4]


def ours_offsets(ctx):
    """Compose ours' offsets from the live PDB (no ours literals)."""
    from layout import our_offsets

    def o(cls):
        return our_offsets(ctx['pdb'], cls)

    ch, cv, vb = o('CChitin'), o('CVideo'), o('CVidBlitter')
    cd, pb, nw = o('CDimm'), o('CProgressBar'), o('CNetwork')
    return {
        'is3d': ch['cVideo'][0] + cv['m_bIs3dAccelerated'][0],
        'fullscr': ch['m_bFullscreen'][0],
        'nfullscr': ch['m_nNextFullscreen'][0],
        'bpp': ch['cVideo'][0] + cv['m_nBpp'][0],
        'nbpp': ch['cVideo'][0] + cv['m_nNextBpp'][0],
        'blit': ch['cVideo'][0] + cv['cVidBlitter'][0],
        'blit_e6': ch['cVideo'][0] + cv['cVidBlitter'][0] + vb['field_E6'][0],
        'eng_active': ch['m_bEngineActive'][0],
        'active_eng': ch['pActiveEngine'][0],
        'reinit': ch['m_bReInitializing'][0],
        'cd_act': ch['cDimm'][0] + cd['m_bCDSwitchActivated'][0],
        'f295': ch['cDimm'][0] + cd['field_295'][0],
        'f296': ch['cDimm'][0] + cd['field_296'][0],
        'f297': ch['cDimm'][0] + cd['field_297'][0],
        'f2a4': ch['cDimm'][0] + cd['field_2A4'][0],
        'prov': ch['cNetwork'][0] + nw['m_nServiceProvider'][0],
        'seconds': ch['cProgressBar'][0] + pb['m_nSecondsToTimeout'][0],
        'caption': ch['cProgressBar'][0] + pb['m_nProgressBarCaption'][0],
        'parch': ch['cProgressBar'][0] + pb['m_nParchmentCaption'][0],
        'prog': ch['cProgressBar'][0] + pb['m_nActionProgress'][0],
        'target': ch['cProgressBar'][0] + pb['m_nActionTarget'][0],
        'travel': ch['cProgressBar'][0] + pb['m_bTravelActive'][0],
        'waiting': ch['cProgressBar'][0] + pb['m_bWaiting'][0],
        'reason': ch['cProgressBar'][0] + pb['m_nWaitingReason'][0],
        'dis_mb': ch['cProgressBar'][0] + pb['m_bDisableMinibars'][0],
        'tov': ch['cProgressBar'][0] + pb['m_bTimeoutVisible'][0],
        'pb_act': ch['cProgressBar'][0] + pb['m_bProgressBarActivated'][0],
        'tick': ch['m_nRenderTickCount'][0],
        'persec': ch['m_nRenderPerSec'][0],
        'elapsed': ch['m_nRenderElasped'][0],
    }


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    vt = blk_alloc(0x100)    # fake CChitin vtable
    vte = blk_alloc(0x100)   # fake engine vtable
    eng = blk_alloc(0x40)    # fake pActiveEngine object
    pool = blk_alloc(8)      # "C:" drive-letter content
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    # Offsets: exe pins vs PDB-composed, asserted equal on shared lanes.
    if side == 'ours':
        off = ours_offsets(ctx)
        for k, v in EXE.items():
            if k in off and off[k] != v:
                raise AssertionError('offset drift %s: ours %s vs exe %s'
                                     % (k, off[k], v))
    else:
        off = EXE

    # this[0] = fake vtable; engine object behind its own fake vtable.
    m.uc.mem_write(this, struct.pack('<I', vt))
    for slot, val in ((0x5C, V_PB), (0x68, V_CD), (0xB0, V_SAVE),
                      (0xE4, V_ALT)):
        m.uc.mem_write(vt + slot, struct.pack('<I', val))
    m.uc.mem_write(vte + 0xC4, struct.pack('<I', V_TS))
    m.uc.mem_write(eng, struct.pack('<I', vte))
    m.uc.mem_write(pool, b'C:\x00')

    g = lambda k: inp.get(k, 0)
    plan = [
        ('is3d', '<I'), ('fullscr', '<B'), ('nfullscr', '<B'),
        ('bpp', '<H'), ('nbpp', '<H'), ('blit_e6', '<B'),
        ('eng_active', '<I'), ('reinit', '<B'),
        ('cd_act', '<B'), ('f295', '<B'), ('f296', '<B'),
        ('f297', '<B'), ('f2a4', '<B'),
        ('seconds', '<I'), ('caption', '<I'), ('parch', '<I'),
        ('prog', '<I'), ('target', '<I'), ('travel', '<B'),
        ('waiting', '<B'), ('reason', '<I'), ('dis_mb', '<B'),
        ('tov', '<B'), ('pb_act', '<B'),
        ('tick', '<I'), ('persec', '<I'), ('elapsed', '<I'),
    ]
    for key, fmt in plan:
        m.uc.mem_write(this + off[key], struct.pack(fmt, g(key)))
    m.uc.mem_write(this + off['prov'], struct.pack('<I', g('prov')))
    if g('eng'):
        m.uc.mem_write(this + off['active_eng'], struct.pack('<I', eng))
    # Session-open byte: planted on BOTH sides (exe reads it inline,
    # ours via the GetSessionOpen stub, but the final-state compare sees
    # the plant on either path).
    m.uc.mem_write(this + EXE['sess'], bytes([g('sess')]))
    if side == 'orig':
        # exe-only inline lanes: global-pointer deref + SERV_PROV_NULL
        # compare cell (ours' linked static is already 0).
        m.uc.mem_write(EXE['g_net_ptr'], struct.pack('<I', this))
        m.uc.mem_write(EXE['g_serv_null'], struct.pack('<I', 0))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    def _gcdl(mach, raw):
        # sret-thiscall (raw[0]=this, raw[1]=sret temp): write the pool
        # pointer into the temp CString, then return the temp like the
        # real callee's closing `mov eax, esi` -- ours' call site reuses
        # EAX as the SetCDSwitchStatus a4 argument (0x4A1592 `push eax`),
        # so a zero-EAX stub hands it a NULL CString ref.  rec=None
        # absorbs the record -- the temp's stack address differs per side.
        mach.uc.mem_write(raw[1], struct.pack('<I', pool))
        return raw[1], None

    def _sess(mach, raw):
        # exe inlines this read (byte at this+0x1032); ours calls.
        return g('sess'), None

    def _prov(mach, raw):
        # exe inlines the provider read (global ptr deref); ours calls.
        return g('prov'), None

    for tag, addr_key in (('orig', 'changebpp_orig'),
                          ('ours', 'changebpp_ours')):
        m.add_stub({'name': 'CVideo::ChangeBppValue', 'kind': 'code',
                    'addr': addrs[addr_key], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    for addr_key in ('reset_orig', 'reset_ours'):
        m.add_stub({'name': 'CVidBlitter::Reset', 'kind': 'code',
                    'addr': addrs[addr_key], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    for addr_key in ('gcdl_orig', 'gcdl_ours'):
        m.add_stub({'name': 'CDimm::GetCDSwitchDriveLetter', 'kind': 'code',
                    'addr': addrs[addr_key], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'action': _gcdl})
    for addr_key in ('dtor_orig', 'dtor_ours'):
        m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                    'addr': addrs[addr_key], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CChitin::SaveBitsPerPixel', 'kind': 'code',
                'addr': V_SAVE, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CChitin::OnAltEnter', 'kind': 'code',
                'addr': V_ALT, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CChitin::SetCDSwitchStatus', 'kind': 'code',
                'addr': V_CD, 'conv': 'thiscall', 'nargs': 7, 'pop': 28,
                'arg_cstr': [False, False, False, False, True, False,
                             False, False],
                # BOOLEAN params: mask at declared width -- ours loads
                # f295/f296 with `mov al` into an EAX still holding the
                # vtable pointer (0x4A1564/0x4A1567) and pushes the full
                # dword; both vtables share a blk address so the raw
                # tokens would also match, but the declared width is the
                # honest lane (and a7 travels in EBX with free high bits).
                'arg_masks': [None, 0xFF, 0xFF, 0xFF, None, 0xFF, 0xFF,
                              0xFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CChitin::SetProgressBar', 'kind': 'code',
                'addr': V_PB, 'conv': 'thiscall', 'nargs': 11, 'pop': 44,
                'default': {'ret': 0}})
    m.add_stub({'name': 'Engine::TimerSynchronousUpdate', 'kind': 'code',
                'addr': V_TS, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    m.add_stub({'name': 'GetTickCount', 'kind': 'iat',
                'addr': addrs['gtick_orig'], 'conv': 'cdecl', 'nargs': 0,
                'pop': 0, 'default': {'ret': g('ticks')}})
    m.add_stub({'name': 'GetTickCount', 'kind': 'code',
                'addr': addrs['gtick_ours'], 'conv': 'cdecl', 'nargs': 0,
                'pop': 0, 'default': {'ret': g('ticks')}})
    m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                'addr': addrs['sess_ours'], 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'action': _sess})
    m.add_stub({'name': 'CNetwork::GetServiceProvider', 'kind': 'code',
                'addr': addrs['prov_ours'], 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'action': _prov})
    return m


SETS = {
    # Video lane, not-3d, fullscreen+bpp equal, field_E6=1 -> Reset.
    'blitter-reset': dict(e6=1),
    # Fullscreen differs AND bpp differs -> SaveBitsPerPixel(32) +
    # OnAltEnter(1) (two vcalls in order).
    'bpp-save-altenter': dict(nfullscr=1, nbpp=32),
    # Fullscreen differs, bpp equal -> OnAltEnter(1) only.
    'bpp-eq-altenter': dict(nfullscr=1),
    # Fullscreen equal, bpp differs, field_E6=0 -> ChangeBppValue only.
    'bpp-change': dict(nbpp=32),
    # 3d arm: fullscreen differs -> OnAltEnter(1) only.
    'altenter-3d': dict(is3d=1, nfullscr=1),
    # 3d arm, fullscreen equal -> 0 calls (3d-skip negative lane).
    'altenter-3d-eq': dict(is3d=1),
    # CD arm: sret temp + SetCDSwitchStatus(TRUE,TRUE,5,"C:",4,3,6).
    'cd-switch': dict(eng_active=1, eng=1, cd_act=1, f295=3, f296=4,
                      f297=5, f2a4=6),
    # Progress arm: minibars chain short-circuits (session closed);
    # SetProgressBar(TRUE,7,3,10,...,minibars=0,...,99).
    'progressbar': dict(eng_active=1, eng=1, pb_act=1, prog=3, target=10,
                        seconds=99, caption=7, parch=8, waiting=1,
                        reason=2, tov=1),
    # Progress gate: progress==target==0 -> SetProgressBar skipped.
    'progressbar-skip': dict(eng_active=1, eng=1, pb_act=1, prog=0,
                             target=0),
    # Minibars chain fully true -> minibars arg byte flips to 1.
    'progressbar-minibars': dict(eng_active=1, eng=1, pb_act=1, prog=5,
                                 target=5, sess=1, prov=7, seconds=99,
                                 caption=7, parch=8, waiting=1, reason=2,
                                 tov=1),
    # Render arm: delta 3500-1000 > 0x3E8 -> rollover writes + vcall.
    'render-rollover': dict(eng_active=1, eng=1, elapsed=5, tick=1000,
                            ticks=3500),
    # Same state, stub ret 1500: delta <= 0x3E8 -> no rollover writes
    # (the control-flow-flip twin; prove with --verbose write stream).
    'render-no-rollover': dict(eng_active=1, eng=1, elapsed=5, tick=1000,
                               ticks=1500),
}
