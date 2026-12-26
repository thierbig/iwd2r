"""0x42CFF0 CBaldurMessage::OnSettingsArbitrationLockAllowInput(nMsgFrom,
pMessage, dwSize) -- the client-side input-arbitration-lock handler
(exe 0x42CFF0, ret 0xc; ours src/CMessage.cpp:2333).  Sibling of
0x42CDA0 (c42cda0.py) with ONE payload byte and no size guard and no
temp-cursor arm.  Requires the session open ([chitin+0x1032], exe
0x42cff5) and this side NOT hosting ([chitin+0x1033] != 1, exe
0x42cfff); shared bail tail xor al,al / ret 0xc (exe 0x42d066).  Then
bStatus = pMessage[[0x85E670]] (SPEC_MSG_HEADER_LENGTH == 3, exe
0x42d00c/0x42d012 -- exe loads the index from its image static, ours
uses the CNetwork::SPEC_MSG_HEADER_LENGTH constant; both index byte 3
of the same planted payload).  Host-id gate: exe runs it INLINE
(m_nHostPlayer dword [chitin+0x952+0x78e]; -1 -> esi=0 else
esi=m_pPlayerID[hostnum] at chitin+eax*4+0x74e, exe 0x42d019-0x42d02f)
and CALLS GetPlayerID 0x7a7220 (real body both sides, exe 0x42d03b)
-- requires GetHostPlayerID() == GetPlayerID(nMsgFrom), else FALSE
(exe 0x42d040/0x42d043).  Pass: game = [g_pBaldurChitin]+0x1c54 (exe
0x42d04f), receiver = game+0x1bb2 (&CInfGame::m_multiplayerSettings,
exe 0x42d056), call SetArbitrationLockAllowInput 0x519170 with
bStatus, return TRUE (mov al,1 / ret 0xc, exe 0x42d061).  dwSize is
never read by either side (no [esp+0xc] load in the exe body).

DEAD HIGH-BITS EXCLUSION (Task 216 CONCAT22 precedent): the exe spills
bStatus into the LOW BYTE of its pMessage arg slot (mov byte
[esp+8],cl @0x42d015) and re-loads the FULL dword to push (@0x42d04b),
so the exe's pushed dword carries the dead high bytes of the pdata
pointer; ours keeps bStatus in a fresh local and pushes a clean byte.
The parameter is BOOLEAN, so the stub masks arg1 at its declared
width (arg_masks 0xFF): the payload byte each side really loaded from
pMessage still compares, the dead high bits do not.  arg0 (this) is
masked to 0 like c42cda0: the receiver folds game+0x1bb2 on both
sides, but the game pointer itself is a per-image token.

Stub plan -- identical stub NAME per side so the recorded call streams
compare:
  ours-only mechanical stubs, inline_ok (invisible in call lists,
  c42cda0 precedent): CNetwork::GetSessionOpen / GetSessionHosting /
  CBaldurChitin::GetObjectGame / CInfGame::GetMultiplayerSettings /
  CNetwork::GetHostPlayerID.  The exe runs all of these INLINE (guard
  bytes 0x42cff5/0x42cfff, game load 0x42d04f+0x1c54, mps receiver
  0x42d056 add ecx,0x1bb2, host-id read 0x42d01f+0x78e) while ours
  calls the real one-liners through the ILT.  The scripted rets come
  from the SAME planted bytes that drive the exe's inline
  computations, so each outcome is measured identically by the branch
  taken.
  GetPlayerID: REAL both sides (exe 0x7a7220, ours' own body) -- the
  receiver is the same planted cNetwork fold and the (visible, id)
  tables are planted at asserted-equal offsets, so the body's reads
  and return are measured, not scripted.
  CMultiplayerSettings::SetArbitrationLockAllowInput (exe 0x519170 /
  ours map): RECORDED, 1 byte arg -- THE state observable.  Bodies out
  of scope both sides by symmetry (the exe body re-reads the session
  guards and sends the broadcast).

Plants (c42cda0 pattern): g_pChitin AND g_pBaldurChitin -> the same
chitin blob (0x2000, spans 0x1032/0x1033/0x10a0/0x10b8/0x10e0/0x1c54);
session/host bytes at 0x1032/0x1033 (SAME offsets both sides --
asserted live via the CChitin::cNetwork + CNetwork fold); m_nHostPlayer
dword at chitin+0x10e0; m_pPlayerID[0]=2 at chitin+0x10a0 and
m_pbPlayerVisible[0] at chitin+0x10b8 (default 1; the mismatch set
clears it, so the real GetPlayerID body returns 0 on both sides);
game pointer at chitin+0x1c54.  Payload blob 8 bytes at identical
addresses both sides: pMessage[3] = bStatus.

No CList node-pool traffic (no CString, no list ops on either side) --
the parked mfc_list rewrite is out of scope.

Expected verdict EQUAL on every set: neither side writes mapped state
(SetArbitrationLockAllowInput is stubbed), the call streams reduce to
[GetPlayerID, SetArbitrationLockAllowInput] real+recorded (or the
GetPlayerID prefix on guard failures) with the mechanical ours-only
calls hidden, and the u8 return matches per set.
"""

import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8          # g_pChitin
EXE_G_BALDUR = 0x8CF6DC          # g_pBaldurChitin
EXE_NET_OPEN = 0x1032            # [chitin] cNetwork.m_bConnectionEstablished
EXE_NET_HOST = 0x1033            # [chitin] cNetwork.m_bIsHost
EXE_CH_GAME = 0x1C54             # CBaldurChitin::m_pObjectGame
EXE_PIDS = 0x10A0                # cNetwork fold: m_pPlayerID[0] (0x952+0x74e)
EXE_VIS = 0x10B8                 # cNetwork fold: m_pbPlayerVisible[0] (0x952+0x766)
EXE_HOSTNUM = 0x10E0             # cNetwork fold: m_nHostPlayer (0x952+0x78e)
EXE_GETPID = 0x7A7220            # CNetwork::GetPlayerID(H) -- real both sides
EXE_SETARB = 0x519170            # CMultiplayerSettings::SetArbitrationLockAllowInput
EXE_MPS = 0x1BB2                 # CInfGame::m_multiplayerSettings (masked arg0)

CASE = {
    'name': 'CBaldurMessage::OnSettingsArbitrationLockAllowInput',
    'short': 'client input-arbitration-lock handler: session/host guards, '
             'host-id check, SetArbitrationLockAllowInput(bStatus)',
    'exe': 0x42CFF0,
    'ours': ('map', '?OnSettingsArbitrationLockAllowInput@CBaldurMessage'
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
        'setarb_ours': ('map', '?SetArbitrationLockAllowInput'
                              '@CMultiplayerSettings@@QAEXE@Z'),
        # ours-only mechanical calls (exe does these inline; see stub plan)
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'getobj_ours': ('map',
                        '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'getmps_ours': ('map', '?GetMultiplayerSettings@CInfGame'
                               '@@QAEPAVCMultiplayerSettings@@XZ'),
        'ghost_ours': ('map', '?GetHostPlayerID@CNetwork@@QAEIXZ'),
    },
}

W = dict(session=1, host=0, hostnum=0, hostid=2, vis0=1, dsize=5,
         bstatus=0)
SETS = {
    'pass-b0':         dict(W),                 # TRUE, SetArb(0)
    'pass-b1':         dict(W, bstatus=1),      # TRUE, SetArb(1)
    'pass-bff':        dict(W, bstatus=0xFF),   # TRUE, SetArb(byte 0xFF)
    'dsize-0':         dict(W, dsize=0, bstatus=1),   # dwSize unread
    'session-closed':  dict(W, session=0),      # first guard -> FALSE
    'is-host':         dict(W, host=1),         # second guard -> FALSE
    'no-host':         dict(W, hostnum=-1, hostid=0),  # m_nHostPlayer == -1
    'host-mismatch':   dict(W, vis0=0),         # GetPlayerID -> 0 != 2
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x2000)   # spans guards, id/visible tables, game ptr
    game = blk_alloc(0x2000)     # pointer only -- receivers are stub-masked
    pdata = blk_alloc(8)         # pMessage: header + bStatus
    b_nmsg = blk_alloc(4)
    b_pdata = blk_alloc(4)
    b_dws = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nMsgFrom', b_nmsg, 4, 'val'),
                 ('pMessage', b_pdata, 4, 'val'),
                 ('dwSize', b_dws, 4, 'val')])
    # set_arg's offset is a BYTE offset inside the named cell (start()
    # pushes cell[0:4] by value), not an arg index: every plant goes at 0.
    m.set_arg('nMsgFrom', 0, pack('<I', 0))
    m.set_arg('pMessage', 0, pack('<I', pdata))
    m.set_arg('dwSize', 0, pack('<I', inp['dsize']))

    # ours-side offsets, all read live (never literal): the exe offsets
    # above are listing literals; ours' must fold to the same guard
    # bytes, id tables and receiver -- pinned where the compiled code
    # reads them.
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
        mps = layout.our_offsets(pdb, 'CInfGame')['m_multiplayerSettings'][0]
        assert mps == EXE_MPS, 'm_multiplayerSettings (masked SetArb rcvr)'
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
    # payload blob: both sides read pMessage[3]
    m.uc.mem_write(pdata, bytes([0, 0, 0, inp['bstatus'], 0, 0, 0, 0]))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    if side == 'ours':
        # ours-only mechanical calls -- the exe runs all of these INLINE
        # (guards 0x42cff5/0x42cfff, game load 0x42d04f+0x1c54, mps
        # receiver 0x42d056, host-id read 0x42d01f+0x78e) while ours
        # calls the real one-liners through the ILT.  Mechanism
        # divergence, not a port diff; inline_ok keeps them out of the
        # call streams and the scripted rets come from the same planted
        # bytes that drive the exe's inline computations, so each
        # outcome is measured identically by the branch taken.
        stub('CNetwork::GetSessionOpen', addrs['gso_ours'], 'thiscall',
             0, 0, default={'ret': inp['session']}, inline_ok=True)
        stub('CNetwork::GetSessionHosting', addrs['gsh_ours'], 'thiscall',
             0, 0, default={'ret': inp['host']}, inline_ok=True)
        stub('CBaldurChitin::GetObjectGame', addrs['getobj_ours'],
             'thiscall', 0, 0, default={'ret': game}, inline_ok=True)
        stub('CInfGame::GetMultiplayerSettings', addrs['getmps_ours'],
             'thiscall', 0, 0, default={'ret': mps_ret}, inline_ok=True)
        stub('CNetwork::GetHostPlayerID', addrs['ghost_ours'], 'thiscall',
             0, 0, default={'ret': inp['hostid']}, inline_ok=True)

    # THE state observable, recorded: receiver = &game->m_multiplayerSettings
    # (member-offset pointer) masked to 0; arg1 masked at the BOOLEAN's
    # declared width -- the exe re-pushes its dead-pointer high bits
    # (0x42d015 byte store / 0x42d04b dword reload), ours pushes a clean
    # byte, and the payload byte each side loaded from pMessage is what
    # compares.  Ret scripted; the real bodies (guard re-reads +
    # broadcast send) are out of scope both sides by symmetry.
    stub('CMultiplayerSettings::SetArbitrationLockAllowInput',
         addrs['setarb_' + side], 'thiscall', 1, 4,
         arg_masks=[0, 0xFF], default={'ret': 0})
    return m
