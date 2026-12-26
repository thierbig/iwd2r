"""0x430D40 CBaldurMessage::OnObjectControl(INT nMsgFrom, BYTE* pData, DWORD dwSize).

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting()) return FALSE;
                                                       (INVERSE hosting guard
        vs row 12: the broadcast is a client-to-client fan-out, so being the
        host REFUSES.  exe folds the chain to byte reads [chitin+0x1032] and
        [chitin+0x1033] != 1; ours reaches the same bytes through its real
        outlined accessors over the live offsets -- drift-asserted net_rel
        0x952 / open 0x6E0 / host 0x6E1, the c430720 gate pattern.)
    nHostID = m_nHostPlayer == -1 ? 0 : m_pPlayerID[m_nHostPlayer];
                                                       (exe reads [chitin+
        0x10E0] = cNetwork 0x952 + 0x78E and m_pPlayerID[] at +0x10A0 = +0x74E
        directly; ours reads the same members through the live PDB offsets,
        drift-asserted.  The -1 arm is driven alone in one set, the indexed
        arm in another.)
    if (CNetwork::GetPlayerID(nMsgFrom) != nHostID) return FALSE;
                                                       (0x7A7220 / ours map
        ?GetPlayerID@CNetwork@@QAEIH@Z; stubbed whole on both sides with the
        ret COMPARED, and this = chitin+0x952 compared too, so a wrong
        cNetwork receiver desyncs loudly.  The mismatch arm drives gpid off
        nHostID and both sides answer FALSE through the compared outer
        return.)
    GetRemoteObjectArray()->UnmarshalControlChanges(pData, dwSize);
        return TRUE;                                   (0x59B7A0 / ours map
        ?UnmarshalControlChanges@CGameRemoteObjectArray@@QAEHPAEI@Z; stubbed
        whole, this/pData/dwSize all COMPARED: the receiver must land on
        rarray and the whole buffer -- SPEC header included -- passes through
        unextracted with dwSize untouched.)

Receiver seam identical to c430910/c430be0: exe inlines
`[g_pBaldurChitin]+0x1C54` -> `+0x375A` while ours outlines
CBaldurChitin::GetObjectGame (inline_ok stub ret game_side, unused if ours'
codegen inlined it).  game_side = rarray - live m_cRemoteObjectArray so BOTH
receivers land on rarray = game+0x3800 and UnmarshalControlChanges's recorded
`this` compares equal; the live PDB offsets are drift-asserted against the
frozen exe literals 0x1C54/0x375A (today they coincide; if layout work moves
ours the assert fails loudly instead of silently desyncing the receivers).

this is never read on either side (0x10 vtable-only shell, members ());
pData/dwSize are passed through untouched.  Returns BOOLEAN (u8): ours' MSVC
sets only al and leaves upper eax dirty, exe returns a clean BOOL (c430910
finding).
"""

import struct
from pathlib import Path

EXE_CHITIN_GAME = 0x1C54   # CBaldurChitin m_pObjectGame (exe frozen)
EXE_RARRAY = 0x375A        # CInfGame m_cRemoteObjectArray (exe frozen)
EXE_NET = 0x952            # CChitin cNetwork (exe frozen)
EXE_NET_OPEN = 0x6E0       # CNetwork m_bConnectionEstablished (exe frozen)
EXE_NET_HOST = 0x6E1       # CNetwork m_bIsHost (exe frozen)
EXE_NET_PID = 0x74E        # CNetwork m_pPlayerID[] (exe 0x8CF6D8+0x10A0)
EXE_NET_HOSTIDX = 0x78E    # CNetwork m_nHostPlayer (exe 0x8CF6D8+0x10E0)
WIRE_LEN = 19              # header(3) + old pair(8) + new pair(8)
THIS_SIZE = 0x10

CASE = {
    'name': 'CBaldurMessage::OnObjectControl',
    'short': 'CBaldurMessage::OnObjCtrl',
    'exe': 0x430D40,
    'ours': ('map', '?OnObjectControl@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': THIS_SIZE,
    'members': (),
    'field_mapped': False,   # this object is never read or written
    'extra': {'chitin_orig': 0x8CF6D8,
              'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
              'chitinb_orig': 0x8CF6DC,
              'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'gp_orig': 0x7A7220,
              'gp_ours': ('map', '?GetPlayerID@CNetwork@@QAEIH@Z'),
              'um_orig': 0x59B7A0,
              'um_ours': ('map',
                          '?UnmarshalControlChanges@CGameRemoteObjectArray@@'
                          'QAEHPAEI@Z'),
              'getgame_ours': ('map',
                               '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ')},
    'returns': 'u8',   # BOOLEAN: ours' MSVC leaves upper eax dirty (doc)
}


def _wire(inp):
    """SPEC_MSG_HEADER_LENGTH(3) junk + old pair + new pair + unread pad."""
    return (b'\xAA\xBB\xCC'
            + struct.pack('<I', inp['pid_old'] & 0xFFFFFFFF)
            + struct.pack('<i', inp['oid_old'])
            + struct.pack('<I', inp['pid_new'] & 0xFFFFFFFF)
            + struct.pack('<i', inp['oid_new'])
            + b'\x55')


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        net_open = layout.our_offsets(
            pdb, 'CNetwork')['m_bConnectionEstablished'][0]
        net_host = layout.our_offsets(pdb, 'CNetwork')['m_bIsHost'][0]
        pid_rel = layout.our_offsets(pdb, 'CNetwork')['m_pPlayerID'][0]
        hostidx_rel = layout.our_offsets(pdb, 'CNetwork')['m_nHostPlayer'][0]
        ch_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        rarr = layout.our_offsets(
            pdb, 'CInfGame')['m_cRemoteObjectArray'][0]
        assert net_rel == EXE_NET, hex(net_rel)
        assert net_open == EXE_NET_OPEN, hex(net_open)
        assert net_host == EXE_NET_HOST, hex(net_host)
        assert pid_rel == EXE_NET_PID, hex(pid_rel)
        assert hostidx_rel == EXE_NET_HOSTIDX, hex(hostidx_rel)
        assert ch_game == EXE_CHITIN_GAME, hex(ch_game)
        assert rarr == EXE_RARRAY, hex(rarr)
    else:
        net_rel, net_open, net_host = EXE_NET, EXE_NET_OPEN, EXE_NET_HOST
        pid_rel, hostidx_rel = EXE_NET_PID, EXE_NET_HOSTIDX
        ch_game, rarr = EXE_CHITIN_GAME, EXE_RARRAY
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(THIS_SIZE)              # never read (docstring)
    bmsg = blk_alloc(0x20)
    bfrom = blk_alloc(4)
    bsz = blk_alloc(4)
    chitin = blk_alloc(0x2000)               # spans open 0x1032, game 0x1C54
    game = blk_alloc(0x3900)
    rarray = game + 0x3800
    game_side = rarray - rarr
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE,
                [('nFrom', bfrom, 4, 'val'),
                 ('pData', bmsg, 0x20, 'ref'),
                 ('dwSize', bsz, 4, 'val')])
    m.set_arg('nFrom', 0, struct.pack('<i', inp['mfrom']))
    m.set_arg('pData', 0, _wire(inp))
    m.set_arg('dwSize', 0, struct.pack('<I', WIRE_LEN))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['chitinb_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + ch_game, struct.pack('<I', game_side))
    m.uc.mem_write(chitin + net_rel + net_open, bytes([inp['open']]))
    m.uc.mem_write(chitin + net_rel + net_host, bytes([inp['hosting']]))
    m.uc.mem_write(chitin + net_rel + hostidx_rel,
                   struct.pack('<i', inp['hostIdx']))
    m.uc.mem_write(chitin + net_rel + pid_rel + 2 * 4,
                   struct.pack('<I', inp['hostPid'] & 0xFFFFFFFF))

    m.add_stub({'name': 'CNetwork::GetPlayerID', 'kind': 'code',
                'addr': addrs['gp_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': inp['gpid']},
                'arg_masks': [None, None]})
    m.add_stub({'name': 'CGameRemoteObjectArray::UnmarshalControlChanges',
                'kind': 'code',
                'addr': addrs['um_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'default': {'ret': 1},
                'arg_masks': [None, None, None]})
    if side == 'ours':
        # exe inlines the chitin->game getter; ours outlines it (c4f80b0).
        # inline_ok: unused when ours' codegen inlined it instead.
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['getgame_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': game_side},
                    'inline_ok': True})
    return m


SETS = {
    # session closed: first guard bails to FALSE, no stub calls at all
    'session-closed': dict(mfrom=0x33, pid_old=0x2002, oid_old=0x3001,
                           pid_new=0x2003, oid_new=0x4001,
                           gpid=0x99, hostIdx=2, hostPid=0x2B,
                           open=0, hosting=1),
    # open but THIS machine hosts: second guard bails (inverse of row 12)
    'not-hosting': dict(mfrom=0x33, pid_old=0x2002, oid_old=0x3001,
                        pid_new=0x2003, oid_new=0x4001,
                        gpid=0x99, hostIdx=2, hostPid=0x2B,
                        open=1, hosting=0),
    # sender is not the host: GetPlayerID ret mismatches m_pPlayerID[2]
    'non-host-sender': dict(mfrom=0x33, pid_old=0x2002, oid_old=0x3001,
                            pid_new=0x2003, oid_new=0x4001,
                            gpid=0x99, hostIdx=2, hostPid=0x2B,
                            open=1, hosting=0),
    # m_nHostPlayer == -1: nHostID falls back to 0 and the apply path runs
    'host-no-index': dict(mfrom=0x33, pid_old=0x2002, oid_old=0x3001,
                          pid_new=0x2003, oid_new=0x4001,
                          gpid=0, hostIdx=-1, hostPid=0x2B,
                          open=1, hosting=0),
    # host's own broadcast applies: m_pPlayerID[2] == GetPlayerID(nMsgFrom)
    'host-applies': dict(mfrom=0x33, pid_old=0x2002, oid_old=0x3001,
                         pid_new=0x2003, oid_new=0x4001,
                         gpid=0x2B, hostIdx=2, hostPid=0x2B,
                         open=1, hosting=0),
}
