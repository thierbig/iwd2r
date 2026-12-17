"""0x42CDA0 CBaldurMessage::OnSettingsArbitrationLockStatus(nMsgFrom,
pMessage, dwSize) -- the client-side arbitration-lock handler (exe
0x42CDA0, ret 0xc; ours src/CMessage.cpp:2252, evidence
docs/evidence/42CDA0.md).  Requires the session open, this side NOT
hosting, dwSize == SPEC_MSG_HEADER_LENGTH+2 (exe loads the length from
image static [0x85E670]==3, ours from its own image global -- both
compare against 5), then reads bStatus=pMessage[3] / v1=pMessage[4],
requires GetHostPlayerID() == GetPlayerID(nMsgFrom), calls
CMultiplayerSettings::SetArbitrationLockStatus(bStatus, v1), and on
bStatus==TRUE skips the temp-cursor arm when the active engine is one
of the load/create/connection screens.  FALSE on every guard failure,
TRUE otherwise.

Shape, verified instruction-by-instruction on the exe listing
(/tmp/nsb10w/42cda0.txt + 42cda0_tail.txt): guards [g_pChitin]+0x1032
!= 0 and [chitin]+0x1033 != 1 (shared bail tail xor al,al / ret 0xc);
size compare edx == [0x85E670]+2; the exe then runs the host-id logic
INLINE (m_nHostPlayer at chitin+0x10e0, -1 -> esi=0 else
m_pPlayerID[hostnum] at chitin+eax*4+0x10a0) and CALLS GetPlayerID
0x7a7220 (real body both sides: visible byte at cNetwork+0x766, id at
cNetwork+eax*4+0x74e -- ours' offsets asserted equal through the live
PDB, the tables are planted in the shared chitin blob).  game =
[g_pBaldurChitin]+0x1c54 read INLINE by the exe; SetArbitrationLockStatus
0x519120 receiver exe game+0x1bb2 vs ours game+0x1bb4 (member-offset
drift, arg0 masked).  bStatus==1 arm: exe compares the active engine
[g_pBaldurChitin]+0x3c4 against +0x1c70/+0x1c64/+0x1c90/+0x1c98 (FOUR
engines) while ours compares GetActiveEngine() against m_pEngineLoad /
m_pEngineCreateChar / m_pEngineConnection (THREE -- the +0x1c90
multiplayer lobby engine does not exist in this tree, ADR 0002).

EXCLUDED ARMS (the ADR-0002-removed multiplayer lobby path; the
exemption in docs/evidence/42CDA0.md covers exactly this):
  * bStatus==1 with the active engine matching NONE of the screens:
    the exe writes the temp-cursor byte game+0x1ba1 inline, then walks
    the lobby engine [chitin]+0x1c90 ([engine+0x45c]=1, call 0x64ddb0,
    then DEREFERENCES the active engine's vtable for call [edx+0x2c])
    while ours writes the cursor byte through CInfGame::SetTempCursor
    -- the call streams cannot match by design.
  * bStatus==1 with active == [chitin]+0x1c90: the exe's skip path
    still re-checks [engine+0x45c] and calls 0x64ddb0 -- same lobby
    path, same reason.
The driven bStatus==1 set plants active == m_pEngineLoad, which both
sides skip cleanly (exe 0x42ce52 je; ours' && chain false), so the
branch outcome and the SetArbitrationLockStatus observable are
measured without the lobby walk.

Stub plan -- identical stub NAME per side so the recorded call streams
compare:
  ours-only mechanical stubs, inline_ok (invisible in call lists,
  c436d40 precedent): CNetwork::GetSessionOpen / GetSessionHosting /
  CBaldurChitin::GetObjectGame / CInfGame::GetMultiplayerSettings /
  CBaldurChitin::GetActiveEngine / CNetwork::GetHostPlayerID.  The exe
  runs all of these INLINE (guard bytes 0x42cda8/0x42cdb6, game load
  0x42ce26+0x1c54, mps receiver 0x42ce2d add ecx,0x1bb2, engine
  compares 0x42ce46+, host-id read 0x42cde2+0x10e0) while ours calls
  the real one-liners through the ILT.  The scripted rets come from the
  SAME planted bytes that drive the exe's inline computations, so each
  outcome is measured identically by the branch taken.
  GetPlayerID: REAL both sides (exe 0x7a7220, ours' own body) -- the
  receiver is the same planted cNetwork fold and the (visible, id)
  tables are planted at asserted-equal offsets, so the body's reads and
  return are measured, not scripted.
  CMultiplayerSettings::SetArbitrationLockStatus (exe 0x519120 / ours
  map): RECORDED, 2 byte args -- THE state observable.  arg0 masked
  (the member-offset receiver drifts game+0x1bb2 vs game+0x1bb4 and
  call streams compare RAW); bStatus and v1 still compare -- they are
  the payload bytes each side really loaded from pMessage, so a wrong
  read offsets or size would DIFF here.  Bodies out of scope both sides
  (the exe body re-reads the session guards and sends the broadcast).

Plants (c436d40 pattern): g_pChitin AND g_pBaldurChitin -> the same
chitin blob (0x2000, spans 0x1032/0x1033/0x10a0/0x10b8/0x10e0/0x1c54/
0x1c64/0x1c70/0x1c90/0x1c98/0x3c4); session/host bytes at 0x1032/0x1033
(SAME offsets both sides -- asserted live via the CChitin::cNetwork +
CNetwork fold); m_nHostPlayer dword at chitin+0x10e0; m_pPlayerID[0]=2
at chitin+0x10a0 and m_pbPlayerVisible[0] at chitin+0x10b8 (default 1;
the mismatch set clears it, so the real GetPlayerID body returns 0 on
both sides); game pointer at chitin+0x1c54; fake engine pointer at
chitin+0x1c70 (m_pEngineLoad, asserted equal both sides) and active at
blob+0x3c4 for the bStatus==1 set; +0x1c64/+0x1c90/+0x1c98 stay zero.
Payload blob 8 bytes at identical addresses both sides: pMessage[3]
bStatus, pMessage[4] v1 (dwSize==5 lets both sides read them; the
4/6-size sets still plant them but neither side may read).

No CList node-pool traffic (no CString, no list ops on either side) --
the parked mfc_list rewrite is out of scope.

Expected verdict EQUAL on every set: neither side writes mapped state
(SetArbitrationLockStatus is stubbed, the temp-cursor arm is skipped),
the call streams reduce to [GetPlayerID, SetArbitrationLockStatus]
real+recorded (or the GetPlayerID prefix on guard failures) with the
mechanical ours-only calls hidden, and the u8 return matches per set.
"""

import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8          # g_pChitin
EXE_G_BALDUR = 0x8CF6DC          # g_pBaldurChitin
EXE_NET_OPEN = 0x1032            # [chitin] cNetwork.m_bConnectionEstablished
EXE_NET_HOST = 0x1033            # [chitin] cNetwork.m_bIsHost
EXE_CH_GAME = 0x1C54             # CBaldurChitin::m_pObjectGame
EXE_CH_CREATE = 0x1C64           # CBaldurChitin::m_pEngineCreateChar
EXE_CH_LOAD = 0x1C70             # CBaldurChitin::m_pEngineLoad
EXE_CH_MP = 0x1C90               # exe-only m_pEngineMultiPlayer (ADR 0002)
EXE_CH_CONN = 0x1C98             # CBaldurChitin::m_pEngineConnection
EXE_CH_ACTIVE = 0x3C4            # CBaldurChitin::pActiveEngine
EXE_PIDS = 0x10A0                # cNetwork fold: m_pPlayerID[0] (0x952+0x74e)
EXE_VIS = 0x10B8                 # cNetwork fold: m_pbPlayerVisible[0] (0x952+0x766)
EXE_HOSTNUM = 0x10E0             # cNetwork fold: m_nHostPlayer (0x952+0x78e)
EXE_GETPID = 0x7A7220            # CNetwork::GetPlayerID(H) -- real both sides
EXE_SETARB = 0x519120            # CMultiplayerSettings::SetArbitrationLockStatus
EXE_MPS = 0x1BB2                 # CInfGame::m_multiplayerSettings (masked arg0)

CASE = {
    'name': 'CBaldurMessage::OnSettingsArbitrationLockStatus',
    'short': 'client arbitration-lock handler: session/host/size guards, '
             'host-id check, SetArbitrationLockStatus(bStatus, v1), '
             'temp-cursor arm skipped on the screen engines',
    'exe': 0x42CDA0,
    'ours': ('map', '?OnSettingsArbitrationLockStatus@CBaldurMessage'
                    '@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x10,           # never dereferenced by either side
    'members': (),
    'field_mapped': False,
    'returns': 'u8',             # BOOLEAN: mov al,1 / xor al,al both sides
    'extra': {
        'chitin_orig': EXE_G_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'chitinb_orig': EXE_G_BALDUR,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'setarb_orig': EXE_SETARB,
        'setarb_ours': ('map', '?SetArbitrationLockStatus'
                              '@CMultiplayerSettings@@QAEXEE@Z'),
        # ours-only mechanical calls (exe does these inline; see stub plan)
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'getobj_ours': ('map',
                        '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'getmps_ours': ('map', '?GetMultiplayerSettings@CInfGame'
                               '@@QAEPAVCMultiplayerSettings@@XZ'),
        'getact_ours': ('map', '?GetActiveEngine@CBaldurChitin'
                               '@@QAEPAVCBaldurEngine@@XZ'),
        'ghost_ours': ('map', '?GetHostPlayerID@CNetwork@@QAEIXZ'),
    },
}

W = dict(session=1, host=0, hostnum=0, hostid=2, vis0=1, dsize=5,
         bstatus=0, v1=0xA5)
SETS = {
    'pass-b0':         dict(W),                 # TRUE, SetArb(0, 0xA5)
    'pass-b1-load':    dict(W, bstatus=1, v1=0x5A),   # + engine skip arm
    'session-closed':  dict(W, session=0),      # first guard -> FALSE
    'is-host':         dict(W, host=1),         # second guard -> FALSE
    'size-4':          dict(W, dsize=4),        # SPEC+2 guard -> FALSE
    'size-6':          dict(W, dsize=6),        # SPEC+2 guard -> FALSE
    'no-host':         dict(W, hostnum=-1, hostid=0),  # m_nHostPlayer == -1
    'host-mismatch':   dict(W, vis0=0),         # GetPlayerID -> 0 != 2
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x2000)   # spans guards, id/visible tables, engines
    game = blk_alloc(0x2000)     # pointer only -- receivers are stub-masked
    engine = blk_alloc(0x40)     # fake engine pointer, compared never read
    pdata = blk_alloc(8)         # pMessage: header + bStatus + v1
    b_nmsg = blk_alloc(4)
    b_pdata = blk_alloc(4)
    b_dws = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nMsgFrom', b_nmsg, 4, 'val'),
                 ('pMessage', b_pdata, 4, 'val'),
                 ('dwSize', b_dws, 4, 'val')])
    m.set_arg('nMsgFrom', 0, pack('<I', 0))
    m.set_arg('pMessage', 1, pack('<I', pdata))
    m.set_arg('dwSize', 2, pack('<I', inp['dsize']))

    # ours-side offsets, all read live (never literal): the exe offsets
    # above are listing literals; ours' must fold to the same guard
    # bytes, id tables, engine fields and receiver -- pinned where the
    # compiled code reads them.
    mps_ret = 0
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == EXE_NET_OPEN
        assert net_rel + net['m_bIsHost'][0] == EXE_NET_HOST
        assert net_rel + net['m_pPlayerID'][0] == EXE_PIDS
        assert net_rel + net['m_pbPlayerVisible'][0] == EXE_VIS
        assert net_rel + net['m_nHostPlayer'][0] == EXE_HOSTNUM
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        assert bc['m_pObjectGame'][0] == EXE_CH_GAME, 'm_pObjectGame'
        assert bc['pActiveEngine'][0] == EXE_CH_ACTIVE, 'pActiveEngine'
        assert bc['m_pEngineCreateChar'][0] == EXE_CH_CREATE, 'createchar'
        assert bc['m_pEngineLoad'][0] == EXE_CH_LOAD, 'engineload'
        # ADR 0002: ours has no m_pEngineMultiPlayer (exe 0x1c90), so
        # m_pEngineConnection sits 4 lower than the exe's 0x1c98.  The
        # member is never planted here -- both sides compare the active
        # engine against a zero dword at their own offset -- but pin the
        # known shift so a future layout change surfaces HERE.
        assert bc['m_pEngineConnection'][0] == EXE_CH_CONN - 4, \
            'engineconnection (ADR-0002 -4 shift)'
        mps = layout.our_offsets(pdb, 'CInfGame')['m_multiplayerSettings'][0]
        assert mps == 0x1BB2, 'm_multiplayerSettings (masked SetArb rcvr)'
        mps_ret = game + mps          # GetMultiplayerSettings stub ret

    # plants
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + EXE_NET_OPEN, bytes([inp['session']]))
    m.uc.mem_write(chitin + EXE_NET_HOST, bytes([inp['host']]))
    m.uc.mem_write(chitin + EXE_PIDS, pack('<I', 2))       # m_pPlayerID[0]
    m.uc.mem_write(chitin + EXE_VIS, bytes([inp['vis0']]))
    m.uc.mem_write(chitin + EXE_HOSTNUM, pack('<i', inp['hostnum']))
    m.uc.mem_write(chitin + EXE_CH_GAME, pack('<I', game))
    m.uc.mem_write(chitin + EXE_CH_LOAD, pack('<I', engine))
    m.uc.mem_write(chitin + EXE_CH_ACTIVE, pack('<I', engine))
    # payload blob: both sides read pMessage[3] / pMessage[4]
    m.uc.mem_write(pdata, bytes([0, 0, 0, inp['bstatus'], inp['v1'], 0, 0, 0]))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    if side == 'ours':
        # ours-only mechanical calls -- the exe runs all of these INLINE
        # (guards 0x42cda8/0x42cdb6, game load 0x42ce26+0x1c54, mps
        # receiver 0x42ce2d, engine compares 0x42ce46+, host-id read
        # 0x42cde2+0x10e0) while ours calls the real one-liners through
        # the ILT.  Mechanism divergence, not a port diff; inline_ok
        # keeps them out of the call streams and the scripted rets come
        # from the same planted bytes that drive the exe's inline
        # computations, so each outcome is measured identically by the
        # branch taken.
        stub('CNetwork::GetSessionOpen', addrs['gso_ours'], 'thiscall',
             0, 0, default={'ret': inp['session']}, inline_ok=True)
        stub('CNetwork::GetSessionHosting', addrs['gsh_ours'], 'thiscall',
             0, 0, default={'ret': inp['host']}, inline_ok=True)
        stub('CBaldurChitin::GetObjectGame', addrs['getobj_ours'],
             'thiscall', 0, 0, default={'ret': game}, inline_ok=True)
        stub('CInfGame::GetMultiplayerSettings', addrs['getmps_ours'],
             'thiscall', 0, 0, default={'ret': mps_ret}, inline_ok=True)
        stub('CBaldurChitin::GetActiveEngine', addrs['getact_ours'],
             'thiscall', 0, 0, default={'ret': engine}, inline_ok=True)
        stub('CNetwork::GetHostPlayerID', addrs['ghost_ours'], 'thiscall',
             0, 0, default={'ret': inp['hostid']}, inline_ok=True)

    # THE state observable, recorded: receiver = &game->m_multiplayerSettings
    # (member-offset pointer, game+0x1bb2 vs game+0x1bb4) masked; the
    # (bStatus, v1) payload bytes still compare -- each side really
    # loaded them from the planted pMessage blob.  Ret scripted; the
    # real bodies (guard re-reads + broadcast send) are out of scope
    # both sides by symmetry.
    stub('CMultiplayerSettings::SetArbitrationLockStatus',
         addrs['setarb_' + side], 'thiscall', 2, 8,
         arg_masks=[0, None, None], default={'ret': 0})
    return m
