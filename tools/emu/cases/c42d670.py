"""0x42D670 CBaldurMessage::OnKickPlayerHoofedOut(nMsgFrom) -- client
kick-self handler (exe 0x42d670, ret 4; ours src/CMessage.cpp:2526).
Guard/gate clone of 0x42D600 (c42d600.py): requires the session open
([chitin+0x1032], exe 0x42d675) and this side NOT hosting
([chitin+0x1033] != 1, exe 0x42d67f); shared bail tail xor eax,eax /
ret 4 (exe 0x42d6cd).  Host gate: INLINED GetHostPlayerID
(esi = m_pPlayerID[m_nHostPlayer], exe 0x42d688-0x42d69e) and
GetPlayerID(nMsgFrom) 0x7a7220 REAL both sides (exe 0x42d6aa);
requires GetPlayerID(nMsgFrom) == esi, else FALSE (exe
0x42d6af/0x42d6b2).  Pass: OnCloseSession() on the cNetwork fold
(ecx = [g_pChitin]+0x952, exe 0x42d6b4-0x42d6c0) and TRUE
(mov eax,1 / ret 4 -- full-dword BOOL, unlike 0x42D600's mov al,1).
pMessage is not an argument here and no payload is read.

Stub plan -- identical stub NAME per side so the recorded call streams
compare:
  ours-only mechanical stubs, inline_ok (invisible in call lists):
  CNetwork::GetSessionOpen / GetSessionHosting / GetHostPlayerID
  (exe runs all three INLINE -- guard bytes 0x42d675/0x42d67f,
  host-id read 0x42d688+0x78e -- while ours calls the real
  one-liners through the ILT; scripted rets come from the SAME
  planted bytes that drive the exe's inline computations).
  GetPlayerID: REAL both sides (exe 0x7a7220, ours' own body).  The
  unknown-sender set indexes the planted tables out of range
  (nMsgFrom=9): both bodies read the same zeroed blob bytes, so the
  body's index handling and return are measured, not scripted.
  CNetwork::OnCloseSession (exe 0x7a5a60 / ours map, src comment
  src/CNetwork.cpp:1505): RECORDED, void, thiscall nargs=0 pop=0 --
  THE state observable.  Bodies out of scope both sides by symmetry
  (network teardown).  arg0 (the cNetwork fold receiver) masked to
  0: same fold offset both sides (asserted live), different chitin
  blob tokens.

Plants (c42d600 pattern): g_pChitin -> one chitin blob (0x2000,
spans 0x1032/0x1033/0x10a0/0x10b8/0x10e0); session/host bytes at
0x1032/0x1033 (same offsets both sides -- asserted live via
CChitin::cNetwork + CNetwork fold); m_nHostPlayer dword at
chitin+0x10e0; m_pPlayerID[0]=2 at chitin+0x10a0 and
m_pbPlayerVisible[0] at chitin+0x10b8 (default 1; the mismatch set
clears it, so the real GetPlayerID body returns 0 on both sides).

No CList node-pool traffic (no CString, no list ops on either side) --
the parked mfc_list rewrite is out of scope.

Expected verdict EQUAL on every set: neither side writes mapped state
(OnCloseSession is stubbed), the call streams reduce to [GetPlayerID,
OnCloseSession] real+recorded (or the GetPlayerID prefix on guard/
gate failures) with the mechanical ours-only calls hidden, and the
BOOL return matches per set.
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
EXE_ONCLOSE = 0x7A5A60           # CNetwork::OnCloseSession (src/CNetwork.cpp:1505)

CASE = {
    'name': 'CBaldurMessage::OnKickPlayerHoofedOut',
    'short': 'client kick-self handler: session/host guards, host-id '
             'check, OnCloseSession()',
    'exe': 0x42D670,
    'ours': ('map', '?OnKickPlayerHoofedOut@CBaldurMessage@@QAEHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x10,           # never dereferenced by either side
    'members': (),
    'field_mapped': False,
    'returns': 'u32',            # BOOL: mov eax,1 / xor eax,eax both sides
    'extra': {
        'chitin_orig': EXE_G_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'onclose_orig': EXE_ONCLOSE,
        'onclose_ours': ('map', '?OnCloseSession@CNetwork@@QAEXXZ'),
        # ours-only mechanical calls (exe does these inline; see stub plan)
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'ghost_ours': ('map', '?GetHostPlayerID@CNetwork@@QAEIXZ'),
    },
}

W = dict(session=1, host=0, hostnum=0, hostid=2, vis0=1, nmsg=0)
SETS = {
    'pass':           dict(W),                    # TRUE, OnCloseSession()
    'unknown-sender': dict(W, nmsg=9),            # GetPlayerID(9) -> 0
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
    b_nmsg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nMsgFrom', b_nmsg, 4, 'val')])
    # set_arg's offset is a BYTE offset inside the named cell (start()
    # pushes cell[0:4] by value), not an arg index: every plant goes at 0.
    m.set_arg('nMsgFrom', 0, pack('<I', inp['nmsg']))

    # ours-side offsets, all read live (never literal): the exe offsets
    # above are listing literals; ours' must fold to the same guard
    # bytes, id tables and OnCloseSession receiver.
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

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    if side == 'ours':
        # ours-only mechanical calls -- the exe runs all of these INLINE
        # (guards 0x42d675/0x42d67f, host-id read 0x42d688+0x78e) while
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
    # (member-offset token) masked to 0; void ret scripted 0.  The real
    # body (network teardown) is out of scope both sides by symmetry.
    # thiscall nargs=0 -> the receiver is never counted: pop=0 (task-216).
    stub('CNetwork::OnCloseSession', addrs['onclose_' + side], 'thiscall',
         0, 0, arg_masks=[0], default={'ret': 0})
    return m
