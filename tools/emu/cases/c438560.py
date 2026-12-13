"""0x438560 CBaldurMessage::OnLeaveAreaLuaPanicToServer(nMsgFrom,
pByteMessage, dwSize) -- the HOST-side leave-area-lua-panic handler
(exe 0x438560, ours src/CMessage.cpp, evidence docs/evidence/438560.md;
sibling of 0x437FD0 OnLeaveAreaLuaAnnounce, case c437fd0).  Requires
the session open and this side HOSTING -- a client's panic request is
processed by the host only, and both guards precede every call, so
every bail set makes zero recorded calls on both sides (observed:
calls 6/6 on the host=1 set, 0/0 on every host=0 set);
constructs
    sPlayerName,
    calls CNetwork::GetPlayerName(nMsgFrom, &sPlayerName), parses the wire payload(x dword @+3, y dword @+7, dir word @+0xB, len - prefixed parchment @+0xD and area strings), then drives CScreenWorld : writes m_bLeaveAreaLuaPanicPending = TRUE and m_ulLeaveAreaLuaPanicTimer = CInfGame::m_worldTime + [0x85A240](image static, 90) INLINE, and calls CScreenWorld::SetLeaveAreaLuaPanicData(CPoint, dir, CString, CString) through CBaldurChitin::GetScreenWorld-- the two CStrings passed BY VALUE(copy - constructed into outgoing arg slots, exe 0x43866A / 0x438690 via 0x7FC98F).FALSE on every guard failure(with the exe dtoring sPlayerName on the bail arm; ours declares it after the guards).

                                                                                                                                                                                                                                                                                                                                                      Shape,
                                                                                                                                                                                                                 verified instruction - by - instruction on the exe listing(world arm byte - walked at 0x438632 - 0x43866A : world = [g_pBaldurChitin] + 0x1c88; byte[world + 0x119f] = 1; game = [baldur] + 0x1c54 read INLINE; ecx = [game + 0x1b78](CInfGame::m_worldTime); edx = [0x85a240]; ecx += edx;[world + 0x11a0] = ecx; then push ecx reserves the first by - value CString arg slot)
    : guards[g_pChitin] + 0x1032
    != 0 and[chitin] + 0x1033 != 0; SetLeaveAreaLuaPanicData 0x4384b0 pops 0x14 --
(x, y, dir, &CString, &CString), identical ABI to ours.

KEPT DIVERGENCE (Bart lane, CScreenWorld -- never relayout ours): the
exe's pending/timer members sit at world+0x119f/+0x11a0 while ours'
m_bLeaveAreaLuaPanicPending/m_ulLeaveAreaLuaPanicTimer sit at
world+0x1183/+0x1184 -- a uniform 0x1c shift shared by every
LeaveAreaLuaPanic member (exe 0x11a4 vs ours 0x1188 for the location
point; see the pinned offsets below).  The two world writes here are
THE observable of this row and machine.py compares heap writes by
absolute address, so the case plants OURS' m_pEngineWorld pointer
0x1c HIGHER than the exe's (drift computed LIVE from the PDB, never a
literal).  Both sides' writes then land at the same absolute
addresses and compare by value (1, m_worldTime+90); the csdw receiver
arg is masked for the same per-side pointer difference (c437fd0's
Find receiver mask precedent for the CInfGame embed drift).  Live
asserts pin ours' offsets so any CScreenWorld relayout surfaces HERE.

Stub plan -- identical stub NAME per side so the recorded call streams
compare:
  GetScreenWorld (exe 0x438550, real body `mov eax,[ecx+0x1c88]; ret`;
  ours' one-liner): inline_ok both sides, ret = the per-side world
  pointer -- the value is pinned by the drift reconciliation above,
  scripting it measures nothing extra.
  CBaldurChitin::GetObjectGame: ours-only inline_ok, ret = game -- the
  exe loads [baldur+0x1c54] inline (0x438649); if ours inlines the
  member read too the stub is never hit.
  CString default ctor: ours-only inline_ok (exe inlines it as the
  image empty-string load [0x8c1758] before the guards).
  CNetwork::GetPlayerName (exe 0x7a7240): RECORDED both sides,
  receiver = the shared chitin blob's cNetwork fold (compared);
  &sPlayerName masked (per-side frame slot, never read afterwards).
  CString(char*, int) 0x7fa7f5 / CString(const CString&) 0x7fc98f:
  RECORDED both sides, all args compared -- in c437fd0 the per-side
  frame slots matched with BLK_PTR reset, and the (wire ptr, len)
  pairs are the payload-parse evidence: a wrong read offset or length
  would DIFF here.  ~CString 0x7fcc1a: this masked + inline_ok (bail
  arm dtor asymmetry: exe dtors sPlayerName, ours does not).
  CScreenWorld::SetLeaveAreaLuaPanicData (exe 0x4384b0 / ours map):
  RECORDED, 5 stack args, pop 0x14 -- THE call observable.  this
  masked (per-side adjusted world pointer); x and y COMPARED (each
  side really loaded them from the planted wire); dir low 16 bits
  compared (the exe's saved word slot carries a stale high half,
  0x4380b0 precedent); the two &CString copies masked (per-side frame
  slots).  Bodies out of scope both sides by symmetry (the exe body
  stores the same values into CScreenWorld members ours stores into
  its own -- the divergence documented above; the pending/timer writes
  that ARE in scope happen inline before the call on both sides).

Plants (c437fd0 pattern): g_pChitin AND g_pBaldurChitin -> the same
chitin blob (0x1100, spans the 0x1032/0x1033 guard bytes and the
cNetwork 0x952 fold); baldur blob (0x1d00) holds m_pObjectGame ->
game blob and m_pEngineWorld -> world blob (ours' value raised by
the live drift); game blob holds m_worldTime at +0x1b78 (asserted
live -- no drift, CInfGame reads match the exe); world blob 0x1200
spans both write targets.  Wire blob: 3-byte header (ignored), x, y,
dir, len-prefixed parchment and area at the offsets above.  The exe
image static [0x85a240] is ASSERTED == 90, never planted.

No CList node-pool traffic (all CString machinery stubbed; the parked
mfc_list rewrite is out of scope).

Expected verdict EQUAL on every set: the only mapped writes are the
two reconciled world writes (byte 1, dword m_worldTime+90) on the
pass sets, none on the bail sets; the call streams reduce to
[GetPlayerName, SetLeaveAreaLuaPanicData] recorded on the pass sets
(both guards precede every call, so the bail sets make zero recorded
calls) with the mechanical/inline_ok calls hidden, and the u8 return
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
EXE_GPN = 0x7A7240               # CNetwork::GetPlayerName(H, CString&)
EXE_CTORPL = 0x7FA7F5            # CString::CString(char*, int)
EXE_CTORCP = 0x7FC98F            # CString::CString(const CString&)
EXE_CTD = 0x7FCC1A               # CString::~CString
EXE_GSW = 0x438550               # CBaldurChitin::GetScreenWorld
EXE_CSDW = 0x4384B0              # CScreenWorld::SetLeaveAreaLuaPanicData

CASE = {
    'name': 'CBaldurMessage::OnLeaveAreaLuaPanicToServer',
    'short': 'host leave-area-lua-panic handler: session/host guards, '
             'GetPlayerName, wire parse (x/y/dir/parchment/area), '
             'CScreenWorld pending+timer writes, '
             'SetLeaveAreaLuaPanicData(CPoint, dir, CString, CString)',
    'exe': 0x438560,
    'ours': ('map', '?OnLeaveAreaLuaPanicToServer@CBaldurMessage'
                    '@@QAEEHPAEI@Z'),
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
        'gpn_orig': EXE_GPN,
        'gpn_ours': ('map', '?GetPlayerName@CNetwork@@QAEXHAAVCString@@@Z'),
        'ctorpl_orig': EXE_CTORPL,
        'ctorpl_ours': ('map', '??0CString@@QAE@PBDH@Z'),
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
#ours - only mechanical calls(exe runs these inline; see stub plan)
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


W = dict(open=1, host=1, msgfrom=2, x=1024, y=768, dir=5,
         parch=b'PF', area=b'AR2000', gtime=0x12345)

SETS = {
#host + open session->pending write + timer + SetLeaveAreaLuaPanicData
    'transition-normal': dict(W),
#degenerate wire : empty strings, zero point / direction(still a pass)
    'wire-edge':         dict(W, x=0, y=0, dir=0, parch=b'', area=b''),
#session closed->FALSE before anything else(zero calls)
    'closed':            dict(W, open=0),
#we are NOT the host->the panic is not ours to process->FALSE
#(zero calls; a client's request waits for the host)
    'not-host':          dict(W, host=0),
#m_worldTime near the dword edge->timer dword wraps identically
    'timer-max':         dict(W, gtime=0x7FFFFFFF),
#maximum len - prefixed string payload(lengths are bytes)
    'long-names':        dict(W, parch=b'P' * 255, area=b'A' * 255),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n + '_' + side]
    pdb = Path(pe.path).with_suffix('.pdb')

    parch, area = inp['parch'], inp['area']
    la, ln = len(parch), len(area)
    wire_len = 3 + 4 + 4 + 2 + 1 + la + 1 + ln
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x1100)   # spans guards + cNetwork fold
    baldur = blk_alloc(0x1D00)   # spans m_pObjectGame + m_pEngineWorld
    game = blk_alloc(0x2000)     # spans m_worldTime
    world = blk_alloc(0x1200)    # spans both exe write targets
    wire = blk_alloc(wire_len)
    b_nmsg = blk_alloc(4)
    b_pdata = blk_alloc(4)
    b_dws = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nMsgFrom', b_nmsg, 4, 'val'),
                 ('pByteMessage', b_pdata, 4, 'val'),
                 ('dwSize', b_dws, 4, 'val')])
    m.set_arg('nMsgFrom', 0, struct.pack('<I', inp['msgfrom']))
    m.set_arg('pByteMessage', 0, struct.pack('<I', wire))
    m.set_arg('dwSize', 0, struct.pack('<I', wire_len))

#exe offsets above are listing literals; ours' must fold to the same
#guard bytes, game / world / timer fields-- read live, pinned where the
#compiled code reads them.
    drift = 0                     # exe: world pointer as-is
    if side == 'ours':
        import layout
        net_rel = _off(layout.our_offsets(pdb, 'CChitin'), 'cNetwork')
        assert net_rel == EXE_NET_OPEN - EXE_NET_OPEN + 0x952, 'cNetwork'
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + _off(net, 'm_bConnectionEstablished') == EXE_NET_OPEN
        assert net_rel + _off(net, 'm_bIsHost') == EXE_NET_HOST
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        assert _off(bc, 'm_pObjectGame') == EXE_CH_GAME, 'm_pObjectGame'
#both sit BEFORE the exe - only m_pEngineMultiPlayer(0x1c90, ADR
# 0002), so no - 4 shift applies(c42cda0 documents the tail).
        assert _off(bc, 'm_pEngineWorld') == EXE_CH_WORLD, 'm_pEngineWorld'
        ig = layout.our_offsets(pdb, 'CInfGame')
        assert _off(ig, 'm_worldTime') == EXE_IG_TIME, 'm_worldTime'
        sw = layout.our_offsets(pdb, 'CScreenWorld')
        pend = _off(sw, 'm_bLeaveAreaLuaPanicPending')
#KEPT DIVERGENCE pin(see docstring) : ours' pending/timer sit
# 0x1c below the exe's 0x119f/0x11a0 -- uniform across every
#LeaveAreaLuaPanic member.Bart lane : ours' CScreenWorld layout
#must NOT be "fixed".If these fire, a CScreenWorld relayout
#landed-- re - derive the drift below, do not edit the class.
        assert pend == 0x1187, 'm_bLeaveAreaLuaPanicPending (0x18 drift)'
        assert _off(sw, 'm_ulLeaveAreaLuaPanicTimer') == pend + 1, 'timer'
        drift = EXE_SW_PENDING - pend      # the reconciliation constant
        assert drift == 0x18, 'CScreenWorld drift (Bart lane, kept)'

#-- image constant(exe side) : the timer addend static is 90 -- -- -- -
    if side == 'orig':
        got = struct.unpack('<I', m.uc.mem_read(EXE_TIMER_ADDEND, 4))[0]
        assert got == 90, 'timer addend [0x85a240] == 90'

#-- plants -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- --
    m.set_arg('nMsgFrom', 0, struct.pack('<I', inp['msgfrom']))
    m.uc.mem_write(a('chitin'), struct.pack('<I', chitin))
    m.uc.mem_write(a('baldur'), struct.pack('<I', baldur))
    m.uc.mem_write(chitin + EXE_NET_OPEN, struct.pack('<B', inp['open']))
    m.uc.mem_write(chitin + EXE_NET_HOST, struct.pack('<B', inp['host']))
    m.uc.mem_write(baldur + EXE_CH_GAME, struct.pack('<I', game))
#KEPT DIVERGENCE reconciliation : ours' member offsets sit 0x1c
#LOWER, so ours' world pointer is planted `drift` HIGHER and its
#+ 0x1183 / + 0x1184 writes land on the exe's +0x119f/+0x11a0
#addresses and compare by value(see docstring).
    m.uc.mem_write(baldur + EXE_CH_WORLD,
                   struct.pack('<I', world + drift))
    m.uc.mem_write(game + EXE_IG_TIME, struct.pack('<I', inp['gtime']))
#wire : 3 - byte header(ignored), x, y, dir, len - prefixed strings
    w = bytearray(wire_len)
    struct.pack_into('<i', w, 3, inp['x'])
    struct.pack_into('<i', w, 7, inp['y'])
    struct.pack_into('<H', w, 0xB, inp['dir'])
    w[0xD] = la
    w[0xE:0xE + la] = parch
    w[0xE + la] = ln
    w[0xF + la:0xF + la + ln] = area
    m.uc.mem_write(wire, bytes(w))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

#trivial getters, invisible both sides; rets = the per - side world
#pointer(exe world, ours world + drift)-- see KEPT DIVERGENCE above
    stub('CBaldurChitin::GetScreenWorld', a('gsw'), 'thiscall', 0, 0,
         default={'ret': world + drift}, inline_ok=True)
    if side == 'ours':
#exe loads[baldur + 0x1c54] inline(0x438649); ours calls the
#one - liner(or inlines it-- then this stub is never hit)
        stub('CBaldurChitin::GetObjectGame', addrs['getobj_ours'],
             'thiscall', 0, 0, default={'ret': game}, inline_ok=True)
#exe inlines CString() as the image empty - string load[0x8c1758]
        stub('CString::CString()', addrs['ctordef_ours'], 'thiscall',
             0, 0, arg_masks=[0], default={'ret': 0}, inline_ok=True)

#GetPlayerName : recorded; receiver = the shared cNetwork fold
#(compared), & sPlayerName = per - side frame slot(never read after)
    stub('CNetwork::GetPlayerName', a('gpn'), 'thiscall', 2, 8,
         arg_masks=[None, None, 0], default={'ret': 0})
#the payload - parse evidence : (wire ptr, len)pairs compared-- a
#wrong read offset or length DIFFs here(frames matched in c437fd0)
    stub('CString::CString(char*, int)', a('ctorpl'), 'thiscall', 2, 8,
         arg_masks=[None, None, None], default={'ret': 0})
    stub('CString::CString(const CString&)', a('ctorcp'), 'thiscall',
         1, 4, arg_masks=[None, None], default={'ret': 0})
#bail arm dtors sPlayerName on the exe only-- hide the asymmetry
    stub('CString::~CString', a('ctd'), 'thiscall', 0, 0,
         arg_masks=[0], default={'ret': 0}, inline_ok=True)
#THE call observable : this = per - side world pointer(masked), x / y
#compared(both sides really parsed the wire), dir low 16 bits
#(stale high half in the exe's saved word slot), the two &CString
#by - value copies masked(per - side frame slots).Void both sides.
    stub('CScreenWorld::SetLeaveAreaLuaPanicData', a('csdw'), 'thiscall',
         5, 20, arg_masks=[0, None, None, 0xFFFF, 0, 0],
         default={'ret': 0})
    return m
