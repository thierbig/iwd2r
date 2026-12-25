"""0x42D600 CBaldurMessage::OnKickPlayerServerSupport(nMsgFrom,
pMessage, dwSize) -- client-side kick-vote handler (exe 0x42D600, ret
0xc; ours src/CMessage.cpp:2508).  Sibling of 0x42CFF0 (c42cff0.py,
same guard/gate shape) with a DWORD payload and KickPlayer as the
tail action.  Requires the session open ([chitin+0x1032], exe
0x42d605) and this side NOT hosting ([chitin+0x1033] != 1, exe
0x42d60f); shared bail tail xor al,al / ret 0xc (exe 0x42d66a).  Host
gate: esi = m_pPlayerID[m_nHostPlayer] inline (dword [chitin+0x952+
0x78e]; -1 -> esi=0 else esi=[chitin+hostnum*4+0x74e], exe
0x42d61e-0x42d62e) and GetPlayerID(nMsgFrom) 0x7a7220 REAL both sides
(exe 0x42d63a); requires GetPlayerID(nMsgFrom) == esi, else FALSE
(exe 0x42d63f/0x42d642).  Pass: playerID = *(DWORD*)(pMessage+
[0x85E670]) (SPEC_MSG_HEADER_LENGTH == 3, exe 0x42d644/0x42d64e --
exe loads the index from its image static, ours uses the
CNetwork::SPEC_MSG_HEADER_LENGTH constant; both index the same
planted dword), then KickPlayer(playerID, TRUE) on the cNetwork fold
(ecx = [g_pChitin]+0x952, exe 0x42d651-0x42d660) and TRUE (mov al,1 /
ret 0xc, exe 0x42d665).  dwSize is never read by either side.

Stub plan -- identical stub NAME per side so the recorded call streams
compare:
  ours-only mechanical stubs, inline_ok (invisible in call lists):
  CNetwork::GetSessionOpen / GetSessionHosting / GetHostPlayerID.
  The exe runs all three INLINE (guard bytes 0x42d605/0x42d60f,
  host-id read 0x42d61e+0x78e) while ours calls the real one-liners
  through the ILT.  The scripted rets come from the SAME planted bytes
  that drive the exe's inline computations, so each outcome is
  measured identically by the branch taken.
  GetPlayerID: REAL both sides (exe 0x7a7220, ours' own body) -- the
  receiver is the same planted cNetwork fold and the (visible, id)
  tables are planted at asserted-equal offsets, so the body's reads
  and return are measured, not scripted.
  CNetwork::KickPlayer (exe 0x7a6d10 / ours map, src comment
  src/CNetwork.cpp:1882): RECORDED, (PLAYER_ID dpID, BOOLEAN
  bAIResponsible) -- THE state observable.  Bodies out of scope both
  sides by symmetry (network send + internal player bookkeeping).
  arg0 (the cNetwork fold receiver) masked to 0: same fold offset
  both sides (asserted live), different chitin blob tokens.

Plants (c42cff0 pattern): g_pChitin -> one chitin blob (0x2000, spans
0x1032/0x1033/0x10a0/0x10b8/0x10e0); session/host bytes at
0x1032/0x1033 (same offsets both sides -- asserted live via
CChitin::cNetwork + CNetwork fold); m_nHostPlayer dword at
chitin+0x10e0; m_pPlayerID[0]=2 at chitin+0x10a0 and
m_pbPlayerVisible[0] at chitin+0x10b8 (default 1; the mismatch set
clears it, so the real GetPlayerID body returns 0 on both sides).
Payload blob 8 bytes at identical addresses both sides: the dword at
pMessage[3..6] = playerID.

No CList node-pool traffic (no CString, no list ops on either side) --
the parked mfc_list rewrite is out of scope.

Expected verdict EQUAL on every set: neither side writes mapped state
(KickPlayer is stubbed), the call streams reduce to [GetPlayerID,
KickPlayer] real+recorded (or the GetPlayerID prefix on guard/gate
failures) with the mechanical ours-only calls hidden, and the u8
return matches per set.
"""

import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8          # g_pChitin
EXE_NET_OPEN = 0x1032            # [chitin] cNetwork.m_bConnectionEstablished
EXE_NET_HOST = 0x1033            # [chitin] cNetwork.m_bIsHost
EXE_PIDS = 0x10A0                # cNetwork fold: m_pPlayerID[0] (0x952+0x74e)
EXE_VIS = 0x10B8                 # cNetwork fold: m_pbPlayerVisible[0] (0x952+0x766)
EXE_HOSTNUM = 0x10E0             # cNetwork fold: m_nHostPlayer (0x952+0x78e)
EXE_GETPID = 0x7A7220            # CNetwork::GetPlayerID(H) -- real both sides
EXE_KICK = 0x7A6D10              # CNetwork::KickPlayer (src/CNetwork.cpp:1882)

CASE = {
    'name': 'CBaldurMessage::OnKickPlayerServerSupport',
    'short': 'client kick-player handler: session/host guards, host-id '
             'check, KickPlayer(payload playerID, TRUE)',
    'exe': 0x42D600,
    'ours': ('map', '?OnKickPlayerServerSupport@CBaldurMessage'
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
        'kick_orig': EXE_KICK,
        'kick_ours': ('map', '?KickPlayer@CNetwork@@QAEEIE@Z'),
        # ours-only mechanical calls (exe does these inline; see stub plan)
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'ghost_ours': ('map', '?GetHostPlayerID@CNetwork@@QAEIXZ'),
    },
}

W = dict(session=1, host=0, hostnum=0, hostid=2, vis0=1, dsize=5,
         pid=0x51A0)
SETS = {
    'pass':           dict(W),                    # TRUE, KickPlayer(pid, 1)
    'pass-pid0':      dict(W, pid=0),             # TRUE, KickPlayer(0, 1)
    'dsize-0':        dict(W, dsize=0),           # dwSize unread
    'session-closed': dict(W, session=0),         # first guard -> FALSE
    'is-host':        dict(W, host=1),            # second guard -> FALSE
    'no-host':        dict(W, hostnum=-1, hostid=0),  # m_nHostPlayer == -1
    'host-mismatch':  dict(W, vis0=0),            # GetPlayerID -> 0 != 2
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x2000)   # spans guards, id/visible tables
    pdata = blk_alloc(8)         # pMessage: 3-byte header + playerID dword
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
    # bytes, id tables and KickPlayer receiver.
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

    # plants
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + EXE_NET_OPEN, bytes([inp['session']]))
    m.uc.mem_write(chitin + EXE_NET_HOST, bytes([inp['host']]))
    m.uc.mem_write(chitin + EXE_PIDS, pack('<I', 2))       # m_pPlayerID[0]
    m.uc.mem_write(chitin + EXE_VIS, bytes([inp['vis0']]))
    m.uc.mem_write(chitin + EXE_HOSTNUM, pack('<i', inp['hostnum']))
    # payload blob: both sides read the dword at pMessage[3..6]
    m.uc.mem_write(pdata, bytes([0, 0, 0]) + pack('<I', inp['pid']))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    if side == 'ours':
        # ours-only mechanical calls -- the exe runs all of these INLINE
        # (guards 0x42d605/0x42d60f, host-id read 0x42d61e+0x78e) while
        # ours calls the real one-liners through the ILT.  Mechanism
        # divergence, not a port diff; inline_ok keeps them out of the
        # call streams and the scripted rets come from the same planted
        # bytes that drive the exe's inline computations, so each
        # outcome is measured identically by the branch taken.
        stub('CNetwork::GetSessionOpen', addrs['gso_ours'], 'thiscall',
             0, 0, default={'ret': inp['session']}, inline_ok=True)
        stub('CNetwork::GetSessionHosting', addrs['gsh_ours'], 'thiscall',
             0, 0, default={'ret': inp['host']}, inline_ok=True)
        stub('CNetwork::GetHostPlayerID', addrs['ghost_ours'], 'thiscall',
             0, 0, default={'ret': inp['hostid']}, inline_ok=True)

    # THE state observable, recorded: receiver = the cNetwork fold
    # (member-offset token) masked to 0; the playerID dword and the TRUE
    # flag compare at full width.  Ret scripted; the real body (network
    # send + internal player bookkeeping) is out of scope both sides by
    # symmetry.
    stub('CNetwork::KickPlayer', addrs['kick_' + side], 'thiscall',
         2, 8, arg_masks=[0, None, None], default={'ret': 0})
    return m
