"""0x4381C0 CBaldurMessage::SendLeaveAreaLuaPanic(CPoint, SHORT, CString,
CString) -- the HOST-side twin of OnLeaveAreaLuaPanicToServer (0x438560):
when the session is open and we are the host, mark the CScreenWorld
leave-area-lua-panic pending byte, schedule the panic timer
(m_worldTime + 90), and stage CScreenWorld::SetLeaveAreaLuaPanicData
(ptLocation, nDirection, sAreaName, sParchment) on the world screen.

exe 0x4381C0 (verbatim decode, MSVC/SEH prolog, ret 0x14):
  guards 0x4381DC-0x438204: [0x8CF6D8] g_pChitin -> [+0x1032]
  m_bConnectionEstablished / [+0x1033] m_bIsHost.  Closed arm
  0x438204-0x438231: destructs the empty-string local [esp+0x10]
  (initialized from the image empty-string singleton [0x8c1758]) and
  the two by-value CString args via CString::~CString 0x7FCC1A, then
  xor al,al.  Host arm 0x438232-0x4382D0:
    [world+0x119F] = 1        (m_bLeaveAreaLuaPanicPending; world via
                               [0x8CF6DC] g_pBaldurChitin + 0x1C88)
    [world+0x11A0] = [game+0x1B78] + [0x85a240]   (timer = m_worldTime
                               + 90; game via g_pBaldurChitin + 0x1C54;
                               [0x85a240] asserted == 90 below)
    CString::CString(const CString&) 0x7FC98F x2 stages sParchment and
    sAreaName by value into the outgoing SDL slots,
    call 0x438550 CBaldurChitin::GetScreenWorld -> mov ecx,eax;
    call 0x4384B0 CScreenWorld::SetLeaveAreaLuaPanicData (ret 0x14),
    jmp 0x438463 (epilogue destructs, mov al,1).
  Client arm 0x4382D0-0x438452: UNDRIVEN here -- ADR 0002 kept
  divergence (docs/adr/0002-single-player-only.md): ours omits the
  client send (CNetwork::SendSpecificMessage + the exe's 0x8D8FE4
  staging buffer) and returns FALSE; see the source comment in
  src/CMessage.cpp and the c432050 "Kept divergence, undriven"
  precedent.  Every set therefore has open==0 (closed arm) or
  open==1 && host==1 (host arm); an (open=1, host=0) set would drive
  the exe's client arm against ours' immediate FALSE.

Known lowering asymmetry (hidden, c438560 precedent): the exe's closed
arm destructs the empty-string local in addition to the two by-value
CString args; ours destructs only its two args.  The CString::~CString
stub is inline_ok + receiver-masked so the count asymmetry is invisible;
the behavioral content (no frees, no state) is identical either way.

Ours (src/CMessage.cpp SendLeaveAreaLuaPanic, map
?SendLeaveAreaLuaPanic@CBaldurMessage@@QAEEVCPoint@@FVCString@@1@Z):
identical host arm -- guards, pending byte, timer, and
GetScreenWorld()->SetLeaveAreaLuaPanicData -- with every offset
resolved live: cNetwork fold 0x952 (+0x1032/+0x1033), CBaldurChitin
m_pObjectGame 0x1C54 / m_pEngineWorld 0x1C88 (both BEFORE the ADR-0002
hole at 0x1C90, so no -4 shift), CInfGame m_worldTime 0x1B78,
CScreenWorld pending 0x119F / timer +1 -- all asserted against the exe
literals below.

Machine args: 5 dword vals -- ptX, ptY, nDirection, sAreaName ptr,
sParchment ptr.  The CString args are never dereferenced (both sides
only pass them to the stubbed copy ctor), so they carry opaque sentinel
values; the copy-ctor stream (2 calls per side on host sets) proves the
staging happened.

Expected verdict EQUAL on every set: the only mapped writes are the
pending byte and the timer dword on host sets (timer-max/timer-wrap
prove the dword arithmetic), none on the closed sets; the recorded
stream reduces to the two CString copies + SetLeaveAreaLuaPanicData
(x/y compared, dir low 16 bits, receiver and the two &CString slots
masked) with the mechanical/inline_ok calls hidden; the u8 return
matches per set.
"""

import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8          # g_pChitin
EXE_G_BALDUR = 0x8CF6DC          # g_pBaldurChitin
EXE_NET_OPEN = 0x1032            # [chitin] cNetwork.m_bConnectionEstablished
EXE_NET_HOST = 0x1033            # [chitin] cNetwork.m_bIsHost
EXE_CH_GAME = 0x1C54             # CBaldurChitin::m_pObjectGame
EXE_CH_WORLD = 0x1C88            # CBaldurChitin::m_pEngineWorld
EXE_IG_TIME = 0x1B78             # CInfGame::m_worldTime
EXE_SW_PENDING = 0x119F          # CScreenWorld::m_bLeaveAreaLuaPanicPending
EXE_SW_TIMER = 0x11A0            # CScreenWorld::m_ulLeaveAreaLuaPanicTimer
EXE_TIMER_ADDEND = 0x85A240      # image static, asserted == 90
EXE_CTORCP = 0x7FC98F            # CString::CString(const CString&)
EXE_CTD = 0x7FCC1A               # CString::~CString
EXE_GSW = 0x438550               # CBaldurChitin::GetScreenWorld
EXE_CSDW = 0x4384B0              # CScreenWorld::SetLeaveAreaLuaPanicData

CASE = {
    'name': 'CBaldurMessage::SendLeaveAreaLuaPanic',
    'short': 'host leave-area-lua-panic sender: session/host guards, '
             'CScreenWorld pending+timer writes, CString staging, '
             'SetLeaveAreaLuaPanicData(CPoint, dir, CString, CString)',
    'exe': 0x4381C0,
    'ours': ('map', '?SendLeaveAreaLuaPanic@CBaldurMessage'
                    '@@QAEEVCPoint@@FVCString@@1@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x10,           # never dereferenced by either side
    'members': (),
    'field_mapped': False,
    'returns': 'u8',             # BOOLEAN: mov al,1 / xor al,al
    'extra': {
        'chitin_orig': EXE_G_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'baldur_orig': EXE_G_BALDUR,
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'ctorcp_orig': EXE_CTORCP,
        'ctorcp_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'ctd_orig': EXE_CTD,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        'gsw_orig': EXE_GSW,
        'gsw_ours': ('map', '?GetScreenWorld@CBaldurChitin'
                            '@@QAEPAVCScreenWorld@@XZ'),
        'csdw_orig': EXE_CSDW,
        'csdw_ours': ('map', '?SetLeaveAreaLuaPanicData@CScreenWorld'
                             '@@QAEXVCPoint@@FVCString@@1@Z'),
        # ours-only mechanical calls (exe runs these inline; see stub plan)
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        'getobj_ours': ('map',
                        '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
    },
}


def _off(d, k):
    v = d[k]
    while isinstance(v, (list, tuple)):
        v = v[0]
    return v


W = dict(open=1, host=1, x=1024, y=768, dir=5,
         sarea=0x00900010, sparch=0x00900020, gtime=0x12345)

SETS = {
    # open + host -> pending write + timer + SetLeaveAreaLuaPanicData
    'host-normal':     dict(W),
    # degenerate point / direction (still a pass arm)
    'host-zero-pt':    dict(W, x=0, y=0, dir=0),
    # SHORT upper edge (mask covers the exe's stale high half)
    'host-dir-max':    dict(W, dir=0x7FFF),
    # m_worldTime near the dword edge -> timer arithmetic holds
    'host-timer-max':  dict(W, gtime=0x7FFFFFFF),
    # m_worldTime + 90 wraps past 2**32 identically
    'host-timer-wrap': dict(W, gtime=0xFFFFFFB0),
    # session closed -> FALSE before anything else (zero calls)
    'closed':          dict(W, open=0),
    # closed with the host byte cleared too (same FALSE arm)
    'closed-hostflag': dict(W, open=0, host=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n + '_' + side]
    pdb = Path(pe.path).with_suffix('.pdb')

    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x1100)   # spans guards + cNetwork fold
    baldur = blk_alloc(0x1D00)   # spans m_pObjectGame + m_pEngineWorld
    game = blk_alloc(0x2000)     # spans m_worldTime
    world = blk_alloc(0x1200)    # spans both exe write targets
    b_px = blk_alloc(4)
    b_py = blk_alloc(4)
    b_dir = blk_alloc(4)
    b_sarea = blk_alloc(4)
    b_sparch = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('ptX', b_px, 4, 'val'),
                 ('ptY', b_py, 4, 'val'),
                 ('nDirection', b_dir, 4, 'val'),
                 ('sAreaName', b_sarea, 4, 'val'),
                 ('sParchment', b_sparch, 4, 'val')])
    m.set_arg('ptX', 0, struct.pack('<i', inp['x']))
    m.set_arg('ptY', 0, struct.pack('<i', inp['y']))
    m.set_arg('nDirection', 0, struct.pack('<i', inp['dir']))
    m.set_arg('sAreaName', 0, struct.pack('<I', inp['sarea']))
    m.set_arg('sParchment', 0, struct.pack('<I', inp['sparch']))

    # exe offsets above are listing literals; ours' must fold to the same
    # guard bytes, game / world / timer fields -- read live, pinned where
    # the compiled code reads them.
    drift = 0                     # exe: world pointer as-is
    if side == 'ours':
        import layout
        net_rel = _off(layout.our_offsets(pdb, 'CChitin'), 'cNetwork')
        assert net_rel == 0x952, 'cNetwork'
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + _off(net, 'm_bConnectionEstablished') == EXE_NET_OPEN
        assert net_rel + _off(net, 'm_bIsHost') == EXE_NET_HOST
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        assert _off(bc, 'm_pObjectGame') == EXE_CH_GAME, 'm_pObjectGame'
        # both sit BEFORE the exe-only m_pEngineMultiPlayer(0x1c90, ADR
        # 0002), so no -4 shift applies (c42cda0 documents the tail).
        assert _off(bc, 'm_pEngineWorld') == EXE_CH_WORLD, 'm_pEngineWorld'
        ig = layout.our_offsets(pdb, 'CInfGame')
        assert _off(ig, 'm_worldTime') == EXE_IG_TIME, 'm_worldTime'
        sw = layout.our_offsets(pdb, 'CScreenWorld')
        pend = _off(sw, 'm_bLeaveAreaLuaPanicPending')
        # layout pin: ours' pending/timer sit at the exe's 0x119f/0x11a0
        # (c438560 reconciles the same pair).
        assert pend == 0x119F, 'm_bLeaveAreaLuaPanicPending (exe offset)'
        assert _off(sw, 'm_ulLeaveAreaLuaPanicTimer') == pend + 1, 'timer'
        drift = EXE_SW_PENDING - pend      # now 0: layouts match
        assert drift == 0, \
            'CScreenWorld leave-area-lua-panic offsets match the exe'

    # -- image constant (exe side): the timer addend static is 90 --------
    if side == 'orig':
        got = struct.unpack('<I', m.uc.mem_read(EXE_TIMER_ADDEND, 4))[0]
        assert got == 90, 'timer addend [0x85a240] == 90'

    # -- plants -----------------------------------------------------------
    m.uc.mem_write(a('chitin'), struct.pack('<I', chitin))
    m.uc.mem_write(a('baldur'), struct.pack('<I', baldur))
    m.uc.mem_write(chitin + EXE_NET_OPEN, struct.pack('<B', inp['open']))
    m.uc.mem_write(chitin + EXE_NET_HOST, struct.pack('<B', inp['host']))
    m.uc.mem_write(baldur + EXE_CH_GAME, struct.pack('<I', game))
    # drift reconciliation (identity today): ours' world pointer is
    # planted `drift` higher so its writes land on the exe's addresses.
    m.uc.mem_write(baldur + EXE_CH_WORLD,
                   struct.pack('<I', world + drift))
    m.uc.mem_write(game + EXE_IG_TIME, struct.pack('<I', inp['gtime']))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # trivial getter, invisible both sides; ret = the per-side world ptr
    stub('CBaldurChitin::GetScreenWorld', a('gsw'), 'thiscall', 0, 0,
         default={'ret': world + drift}, inline_ok=True)
    if side == 'ours':
        # exe loads [baldur + 0x1c54] inline (0x43825f); ours calls the
        # one-liner (or inlines it -- then this stub is never hit)
        stub('CBaldurChitin::GetObjectGame', addrs['getobj_ours'],
             'thiscall', 0, 0, default={'ret': game}, inline_ok=True)
        # exe inlines CString() as the image empty-string load [0x8c1758]
        stub('CString::CString()', addrs['ctordef_ours'], 'thiscall',
             0, 0, arg_masks=[0], default={'ret': 0}, inline_ok=True)

    # the staging evidence: (dest slot, source ptr) pairs compared -- a
    # wrong copy target or source DIFFs here
    stub('CString::CString(const CString&)', a('ctorcp'), 'thiscall',
         1, 4, arg_masks=[None, None], default={'ret': 0})
    # closed arm dtors: exe also destructs the empty-string local -- hide
    # the count asymmetry (c438560 precedent), never dereferenced
    stub('CString::~CString', a('ctd'), 'thiscall', 0, 0,
         arg_masks=[0], default={'ret': 0}, inline_ok=True)
    # THE call observable: this = per-side world pointer (masked; its
    # identity is proven by the pending/timer writes), x/y compared,
    # dir low 16 bits (stale high half in the exe's saved word slot,
    # c438560 precedent), the two &CString by-value copies masked
    # (per-side frame slots).  Void both sides.
    stub('CScreenWorld::SetLeaveAreaLuaPanicData', a('csdw'), 'thiscall',
         5, 20, arg_masks=[0, None, None, 0xFFFF, 0, 0],
         default={'ret': 0})
    return m
