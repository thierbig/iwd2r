"""0x431020 CBaldurMessage::OnObjectControlStatus(INT nMsgFrom, BYTE* pData, DWORD dwSize).

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) return FALSE;
                                                       (HOST-only gate: both
        bytes nonzero, the c430be0 direction.  exe folds to [chitin+0x1032]
        and [chitin+0x1033]; ours reads through the real outlined accessors
        over drift-asserted net_rel 0x952 / open 0x6E0 / host 0x6E1.)
    Find(*(PLAYER_ID*)(pData + 3), *(LONG*)(pData + 7), nObject);
                                                       (0x59B300 / ours map
        ?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z; stubbed whole.  pid/oid
        compare FULLY -- the unaligned +3/+7 extraction is the compare point
        itself, junk sentinels in the header make a wrong shift loud.  The
        out-slot &nObject is a per-frame local (frames differ per side) so
        slot 2 is masked and rets_writes delivers inp['nObject'] through the
        held pointer -- the value then surfaces as GetShare's and
        SendObjectControlStatus's compared arg.  A miss answers FALSE.)
    GetShare(nObject, THREAD_ASYNCH, &pObject, INFINITE) with SHARED/DENIED
        retry; nonzero-but-not-4/5 rc bails FALSE.     (0x599A50 / ours map
        ?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z; stubbed
        whole, ret 0 = SUCCESS.  The retry arms (rc 4/5) loop forever on
        both sides so no set drives them.  &pObject is masked and
        rets_writes plants the same pobj blob address both sides; the blob
        carries m_remotePlayerID at the drift-asserted live 0x62 = exe's
        literal +0x62 read.)
    ReleaseShare(nObject, THREAD_ASYNCH, INFINITE);
                                                       (0x599E70 / ours map
        ?ReleaseShare@CGameObjectArray@@QAEEHEI@Z; stubbed whole, COMPARED:
        fires only on the SUCCESS path, with the Find-delivered nObject.)
    if (m_remotePlayerID == CNetwork::GetPlayerID(nMsgFrom))
        SendObjectControlStatus(nObject);              (0x7A7220 /
        ?GetPlayerID@CNetwork@@QAEIH@Z and 0x431140 /
        ?SendObjectControlStatus@CBaldurMessage@@QAEHH@Z; both stubbed with
        COMPARED rets/args.  other-owner drives the mismatch: the send stub
        never fires and the outer answer is still TRUE -- TRUE even when the
        send is skipped is proven by construction.)
    return TRUE;

Receiver seams identical to c430910/c430be0: exe inlines
`[g_pBaldurChitin]+0x1C54` -> `+0x375A` (Find) and `+0x372C`
(GetShare/ReleaseShare) while ours outlines CBaldurChitin::GetObjectGame
(inline_ok stub ret game_side, unused if ours' codegen inlined it).
game_side = rarray - live m_cRemoteObjectArray so BOTH Find receivers land
on rarray = game+0x3800 and both GetShare receivers land on
game_side+0x372C; the live PDB offsets are drift-asserted against the frozen
exe literals 0x1C54/0x375A/0x372C (the static_assert in CInfGame.h:607 pins
0x372C too).

this is never read on either side (0x10 vtable-only shell, members ());
dwSize is (void)-cast dead on both sides but the raw arg is compared anyway.
Returns BOOLEAN (u8): ours' MSVC sets only al and leaves upper eax dirty,
exe returns a clean BOOL (c430910 finding).
"""

import struct
from pathlib import Path

EXE_CHITIN_GAME = 0x1C54   # CBaldurChitin m_pObjectGame (exe frozen)
EXE_RARRAY = 0x375A        # CInfGame m_cRemoteObjectArray (exe frozen)
EXE_OBJARRAY = 0x372C      # CInfGame m_cObjectArray (exe frozen)
EXE_NET = 0x952            # CChitin cNetwork (exe frozen)
EXE_NET_OPEN = 0x6E0       # CNetwork m_bConnectionEstablished (exe frozen)
EXE_NET_HOST = 0x6E1       # CNetwork m_bIsHost (exe frozen)
EXE_REMOTE_PID = 0x62      # CGameObject m_remotePlayerID (exe frozen)
WIRE_LEN = 19              # header(3) + pid(4) + oid(4) + unread pad(8)
THIS_SIZE = 0x10

CASE = {
    'name': 'CBaldurMessage::OnObjectControlStatus',
    'short': 'CBaldurMessage::OnObjCtrlStatus',
    'exe': 0x431020,
    'ours': ('map', '?OnObjectControlStatus@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': THIS_SIZE,
    'members': (),
    'field_mapped': False,   # this object is never read or written
    'extra': {'chitin_orig': 0x8CF6D8,
              'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
              'chitinb_orig': 0x8CF6DC,
              'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'find_orig': 0x59B300,
              'find_ours': ('map',
                            '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
              'gs_orig': 0x599A50,
              'gs_ours': ('map',
                          '?GetShare@CGameObjectArray@@'
                          'QAEEHEPAPAVCGameObject@@I@Z'),
              'rs_orig': 0x599E70,
              'rs_ours': ('map',
                          '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
              'gp_orig': 0x7A7220,
              'gp_ours': ('map', '?GetPlayerID@CNetwork@@QAEIH@Z'),
              'scs_orig': 0x431140,
              'scs_ours': ('map',
                           '?SendObjectControlStatus@CBaldurMessage@@'
                           'QAEHH@Z'),
              'getgame_ours': ('map',
                               '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ')},
    'returns': 'u8',   # BOOLEAN: ours' MSVC leaves upper eax dirty (doc)
}


def _wire(inp):
    """SPEC_MSG_HEADER_LENGTH(3) junk + pid + oid + unread pad."""
    return (b'\xAA\xBB\xCC'
            + struct.pack('<I', inp['pid'] & 0xFFFFFFFF)
            + struct.pack('<i', inp['oid'])
            + b'\x55\x66\x77\x88\x99\xaa\xbb\xcc')


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        net_open = layout.our_offsets(
            pdb, 'CNetwork')['m_bConnectionEstablished'][0]
        net_host = layout.our_offsets(pdb, 'CNetwork')['m_bIsHost'][0]
        ch_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        rarr = layout.our_offsets(
            pdb, 'CInfGame')['m_cRemoteObjectArray'][0]
        objarr = layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        rempid = layout.our_offsets(pdb, 'CGameObject')['m_remotePlayerID'][0]
        assert net_rel == EXE_NET, hex(net_rel)
        assert net_open == EXE_NET_OPEN, hex(net_open)
        assert net_host == EXE_NET_HOST, hex(net_host)
        assert ch_game == EXE_CHITIN_GAME, hex(ch_game)
        assert rarr == EXE_RARRAY, hex(rarr)
        assert objarr == EXE_OBJARRAY, hex(objarr)
        assert rempid == EXE_REMOTE_PID, hex(rempid)
    else:
        net_rel, net_open, net_host = EXE_NET, EXE_NET_OPEN, EXE_NET_HOST
        ch_game, rarr = EXE_CHITIN_GAME, EXE_RARRAY
        objarr, rempid = EXE_OBJARRAY, EXE_REMOTE_PID
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(THIS_SIZE)              # never read (docstring)
    bmsg = blk_alloc(0x20)
    bfrom = blk_alloc(4)
    bsz = blk_alloc(4)
    chitin = blk_alloc(0x2000)               # spans open 0x1032, game 0x1C54
    game = blk_alloc(0x3900)
    rarray = game + 0x3800
    game_side = rarray - rarr
    pobj = blk_alloc(0x80)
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
    m.uc.mem_write(pobj + rempid, struct.pack('<I', inp['remotePid']))

    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'rets': [inp['found']],
                'rets_writes': [[(2, [inp['nObject']])]]
                if inp['found'] else [],
                'arg_masks': [None, None, None, 0]})
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['gs_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'default': {'ret': inp['rc']},
                'rets_writes': [[(2, [pobj])]],
                'arg_masks': [None, None, 1, 0, None]})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': {'ret': 0},
                'arg_masks': [None, None, None]})
    m.add_stub({'name': 'CNetwork::GetPlayerID', 'kind': 'code',
                'addr': addrs['gp_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': inp['gpid']},
                'arg_masks': [None, None]})
    m.add_stub({'name': 'CBaldurMessage::SendObjectControlStatus',
                'kind': 'code',
                'addr': addrs['scs_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': 1},
                'arg_masks': [None, None]})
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
    'session-closed': dict(mfrom=0x33, pid=0x2002, oid=0x3001,
                           found=1, nObject=0x1234, rc=0,
                           remotePid=0x2B, gpid=0x2B, open=0, hosting=0),
    # open but not host: second guard bails (host-only gate)
    'not-hosting': dict(mfrom=0x33, pid=0x2002, oid=0x3001,
                        found=1, nObject=0x1234, rc=0,
                        remotePid=0x2B, gpid=0x2B, open=1, hosting=0),
    # Find misses the pair: FALSE with zero array/object calls
    'find-miss': dict(mfrom=0x33, pid=0x2002, oid=0x3001,
                      found=0, nObject=0x1234, rc=0,
                      remotePid=0x2B, gpid=0x2B, open=1, hosting=1),
    # share fails (rc not 0/4/5): FALSE, no ReleaseShare, no send
    'share-fails': dict(mfrom=0x33, pid=0x2002, oid=0x3001,
                        found=1, nObject=0x1234, rc=1,
                        remotePid=0x2B, gpid=0x2B, open=1, hosting=1),
    # object owned by somebody else: TRUE, ReleaseShare fires, no send
    'other-owner': dict(mfrom=0x33, pid=0x2002, oid=0x3001,
                        found=1, nObject=0x1234, rc=0,
                        remotePid=0x99, gpid=0x2B, open=1, hosting=1),
    # object owned by the sender: TRUE and the send fires with nObject
    'sender-owner': dict(mfrom=0x33, pid=0x2002, oid=0x3001,
                         found=1, nObject=0x1234, rc=0,
                         remotePid=0x2B, gpid=0x2B, open=1, hosting=1),
}
