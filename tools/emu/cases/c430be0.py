"""0x430BE0 CBaldurMessage::OnObjectControlRequest(INT nMsgFrom, BYTE* pData, DWORD dwSize).

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) return FALSE;
                                                       (exe folds the chain to
        two byte reads [chitin+0x1032] and [chitin+0x1033] = cNetwork 0x952
        + open 0x6E0 / host 0x6E1; ours reaches the same bytes through its
        real outlined accessors over the live offsets -- drift-asserted
        net_rel 0x952 / open 0x6E0 / host 0x6E1, the c430720 gate pattern.
        Two arms drive each byte alone so the AND of the guards is proven,
        not just one path.)
    ChangeControl(*(PLAYER_ID*)(pData + SPEC_MSG_HEADER_LENGTH=3),
                  *(LONG*)(pData + 7),
                  *(PLAYER_ID*)(pData + 11),
                  *(LONG*)(pData + 15),
                  FALSE);
                                                       (0x59b350 / ours map
        ?ChangeControl@CGameRemoteObjectArray@@QAEHIHIHE@Z; intercepted
        whole.  The four wire args compare FULLY, so the unaligned +3/+7/+B/+F
        extraction is the compare point itself: the blob's first three bytes
        are junk sentinels so a wrong header length shifts every recorded
        arg, not a silent pass.  The 5th arg bLocalControl is FALSE on both
        sides and compares too.)
    return TRUE;                                       (the function answers
        TRUE even when ChangeControl returns FALSE -- apply-alt drives the
        stub ret to 0 and both sides still answer 1 through the compared
        outer return: the discard is proven.)

Receiver seam identical to c430910 / c4f80b0: exe inlines
`[g_pBaldurChitin]+0x1C54` -> `lea ecx,[edx+0x375A]` while ours outlines
CBaldurChitin::GetObjectGame (inline_ok stub ret game_side, unused if ours'
codegen inlined it).  game_side = rarray - live m_cRemoteObjectArray so BOTH
receivers land on rarray = game+0x3800 and ChangeControl's recorded `this`
compares equal; the live PDB offsets are drift-asserted against the frozen
exe literals 0x1C54/0x375A (today they coincide; if layout work moves ours
the assert fails loudly instead of silently desyncing the receivers).

this is never read on either side (0x10 vtable-only shell, members ());
nMsgFrom/dwSize are (void)-cast dead on both sides but their raw arg values
are compared anyway.  Returns BOOLEAN (u8): ours' MSVC sets only al and
leaves upper eax dirty, exe returns a clean BOOL (c430910 finding).
"""

import struct
from pathlib import Path

EXE_CHITIN_GAME = 0x1C54   # CBaldurChitin m_pObjectGame (exe frozen)
EXE_RARRAY = 0x375A        # CInfGame m_cRemoteObjectArray (exe frozen)
EXE_NET = 0x952            # CChitin cNetwork (exe frozen)
EXE_NET_OPEN = 0x6E0       # CNetwork m_bConnectionEstablished (exe frozen)
EXE_NET_HOST = 0x6E1       # CNetwork m_bIsHost (exe frozen)
WIRE_LEN = 19              # header(3) + old pair(8) + new pair(8)
THIS_SIZE = 0x10

CASE = {
    'name': 'CBaldurMessage::OnObjectControlRequest',
    'short': 'CBaldurMessage::OnObjCtrlRequest',
    'exe': 0x430BE0,
    'ours': ('map', '?OnObjectControlRequest@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': THIS_SIZE,
    'members': (),
    'field_mapped': False,   # this object is never read or written
    'extra': {'chitin_orig': 0x8CF6D8,
              'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
              'chitinb_orig': 0x8CF6DC,
              'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'cc_orig': 0x59B350,
              'cc_ours': ('map',
                          '?ChangeControl@CGameRemoteObjectArray@@'
                          'QAEHIHIHE@Z'),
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
        ch_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        rarr = layout.our_offsets(
            pdb, 'CInfGame')['m_cRemoteObjectArray'][0]
        assert net_rel == EXE_NET, hex(net_rel)
        assert net_open == EXE_NET_OPEN, hex(net_open)
        assert net_host == EXE_NET_HOST, hex(net_host)
        assert ch_game == EXE_CHITIN_GAME, hex(ch_game)
        assert rarr == EXE_RARRAY, hex(rarr)
    else:
        net_rel, net_open, net_host = EXE_NET, EXE_NET_OPEN, EXE_NET_HOST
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

    m.add_stub({'name': 'CGameRemoteObjectArray::ChangeControl',
                'kind': 'code',
                'addr': addrs['cc_' + side], 'conv': 'thiscall',
                'nargs': 5, 'pop': 20,
                'default': {'ret': inp['cc']},
                'arg_masks': [None, None, None, None, None]})
    if side == 'ours':
        # exe inlines the chitin->game getter; ours outlines it (c4f80b0).
        # inline_ok: unused when ours' codegen inlined it instead.
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['getgame_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': game_side},
                    'inline_ok': True})
    return m


SETS = {
    # session closed: first guard bails to FALSE, no ChangeControl call
    'session-closed': dict(mfrom=0x33, pid_old=0x2002, oid_old=0x3001,
                           pid_new=0x2003, oid_new=0x4001,
                           cc=1, open=0, hosting=1),
    # open but not hosting: second guard bails, still no ChangeControl
    'not-hosting': dict(mfrom=0x33, pid_old=0x2002, oid_old=0x3001,
                        pid_new=0x2003, oid_new=0x4001,
                        cc=1, open=1, hosting=0),
    # host applies: ChangeControl sees the unaligned wire pair (both compare)
    'host-applies': dict(mfrom=0x33, pid_old=0x2002, oid_old=0x3001,
                         pid_new=0x2003, oid_new=0x4001,
                         cc=1, open=1, hosting=1),
    # ChangeControl's ret is discarded: stub answers 0, outer still TRUE
    'host-applies-zero': dict(mfrom=0x77, pid_old=0x0DEAD1E5, oid_old=-2,
                              pid_new=0x0DEAD2E5, oid_new=-3,
                              cc=0, open=1, hosting=1),
}
