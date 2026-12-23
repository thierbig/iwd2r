"""0x430C50 CBaldurMessage::ObjectControl(void) -- the host's control-change pump.

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) return FALSE;
                                                       (exe folds each guard
        to one byte read [chitin+0x1032]/[+0x1033] = cNetwork 0x952 + open
        0x6E0 / host 0x6E1; ours reaches the same bytes through its real
        outlined accessors over live offsets -- drift-asserted, c430720/
        c430be0 gate pattern)
    if (game->remoteArray->m_nControlsChanged == 0) return FALSE;
                                                       (exe: *(short*)(
        [chitinb+0x1C54] + 0x3760); ours reads the SHORT member through its
        real outlined GetRemoteObjectArray over the live offsets.  With the
        c4f80b0 receiver seam -- [chitin+ch_game] = game_side = rarray -
        live m_cRemoteObjectArray -- the exe's literal 0x3760 lands on
        rarray+6 exactly like ours' lea rarray+m_nControlsChanged, drift-
        asserted 0x6.  One arm plants 0 there: the count gate is proven,
        not assumed.)
    MarshalControlChanges(&pData, &dwSize);            (0x59b4d0 / ours map
        ?...QAEHPAPAEPAI@Z -- intercepted whole: stub rets [mcc] and, when
        1, writes the planted blob and its size through the two out-slots.
        The out-slot ADDRESSES are caller frame locals, compiler-private
        per side, so they are arg-masked; the delivered VALUES are verified
        downstream in SendSpecificMessage's compared args.)
    if (mcc != 1) return FALSE;
    SendSpecificMessage(CString(""), SEND_ALL_PLAYERS|SEND_GUARANTEED
                        =0x300, MSG_TYPE_OBJECT=0x4f,
                        MSG_SUBTYPE_OBJECT_CONTROL=0x43, pData, dwSize);
                                                       (0x7a84f0 / ours map
        ?...QAEEABVCString@@IEEPAXI@Z, c430dc0 stub.  arg 4 pData is NOT
        masked here -- both sides receive the same planted blob through the
        MCC writes, so the recorded pointer compares equal, stronger than
        c430dc0's per-side static-buffer mask; dwSize compares too.  flags/
        type/subtype compare for real, proving ours passes 0x300/0x4f/0x43
        in the right slots.  The &CString temp is a frame local, per side,
        masked 0.)
    delete pData;                                      (exe operator_delete
        0x7fc984, ours sized ??3@YAXPAXI@Z -- per-image allocators, stubbed
        to a no-op ret inline_ok on both sides; freeing is mechanical, not
        the compare point, and the emu heap must not be mutated asymmetric)
    CString temp: exe CString_Construct 0x7fcc88 from the empty-literal
        global / ours ??0CString@@QAE@PBD@Z, both dtors -- the temp address
        and per-image literal are compiler-private; all inline_ok
        (c430dc0 waiver 7: same 1-arg push shape, verified in listings).

    return FALSE;                                      (the exe has ONE
        epilogue that zeroes EAX (0x430d31): it answers FALSE on every
        path, including after a successful broadcast.  ours mirrors that
        with a NOTE.  host-sends drives the SSM stub ret to 0x77 and both
        sides still answer 0 through the compared outer return: the
        always-FALSE quirk is proven, not documented.)

this takes no stack args (QAEHXZ, members ()); returns BOOL u32 -- clean
eax on both sides here (exe xor eax,eax; ours returns FALSE literal).
"""

import struct
from pathlib import Path

EXE_CHITIN_GAME = 0x1C54   # CBaldurChitin m_pObjectGame (exe frozen)
EXE_RARRAY = 0x375A        # CInfGame m_cRemoteObjectArray (exe frozen)
EXE_NET = 0x952            # CChitin cNetwork (exe frozen)
EXE_NET_OPEN = 0x6E0       # CNetwork m_bConnectionEstablished (exe frozen)
EXE_NET_HOST = 0x6E1       # CNetwork m_bIsHost (exe frozen)
WIRE_SIZE = 21             # 2 SHORT counts + one 17-byte change record
THIS_SIZE = 0x10

CASE = {
    'name': 'CBaldurMessage::ObjectControl',
    'short': 'CBaldurMessage::ObjectControl',
    'exe': 0x430C50,
    'ours': ('map', '?ObjectControl@CBaldurMessage@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': THIS_SIZE,
    'members': (),
    'field_mapped': False,   # no stack args, object never read
    'extra': {'chitin_orig': 0x8CF6D8,
              'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
              'chitinb_orig': 0x8CF6DC,
              'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'mcc_orig': 0x59B4D0,
              'mcc_ours': ('map',
                           '?MarshalControlChanges@CGameRemoteObjectArray@@'
                           'QAEHPAPAEPAI@Z'),
              'ssm_orig': 0x7A84F0,
              'ssm_ours': ('map',
                           '?SendSpecificMessage@CNetwork@@'
                           'QAEEABVCString@@IEEPAXI@Z'),
              'csx_orig': 0x7FCC88,
              'csx_ours': ('map', '??0CString@@QAE@PBD@Z'),
              'ctd_orig': 0x7FCC1A,
              'ctd_ours': ('map', '??1CString@@QAE@XZ'),
              'del_orig': 0x7FC984,
              'del_ours': ('map', '??_V@YAXPAX@Z'),
              'getgame_ours': ('map',
                               '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ')},
    'returns': 'u32',   # BOOL: the exe's single epilogue answers 0 always
}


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
        cc_rel = layout.our_offsets(
            pdb, 'CGameRemoteObjectArray')['m_nControlsChanged'][0]
        assert net_rel == EXE_NET, hex(net_rel)
        assert net_open == EXE_NET_OPEN, hex(net_open)
        assert net_host == EXE_NET_HOST, hex(net_host)
        assert ch_game == EXE_CHITIN_GAME, hex(ch_game)
        assert rarr == EXE_RARRAY, hex(rarr)
        assert cc_rel == 0x6, hex(cc_rel)
    else:
        net_rel, net_open, net_host = EXE_NET, EXE_NET_OPEN, EXE_NET_HOST
        ch_game, rarr, cc_rel = EXE_CHITIN_GAME, EXE_RARRAY, 0x6
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(THIS_SIZE)              # no stack args (QAEHXZ)
    chitin = blk_alloc(0x2000)               # spans open 0x1032, game 0x1C54
    game = blk_alloc(0x3900)
    rarray = game + 0x3800
    game_side = rarray - rarr
    buf = blk_alloc(0x20)                    # MCC's delivered buffer
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE, [])

    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['chitinb_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + ch_game, struct.pack('<I', game_side))
    m.uc.mem_write(chitin + net_rel + net_open, bytes([inp['open']]))
    m.uc.mem_write(chitin + net_rel + net_host, bytes([inp['hosting']]))
    # pending-change count: exe [game_side+0x3760], ours [rarray+cc_rel]
    # -- both land on rarray+6 through the receiver seam
    m.uc.mem_write(rarray + cc_rel, struct.pack('<h', inp['count']))
    # the marshaled record MCC "built": 1 area, 1 change, one 17-byte entry
    m.uc.mem_write(buf, b'\x01\x00\x01\x00'
                   + struct.pack('<I', 0x2002) + struct.pack('<i', 0x3001)
                   + struct.pack('<I', 0x2003) + struct.pack('<i', 0x4001)
                   + b'\x00\x02\x03')

    m.add_stub({'name': 'CGameRemoteObjectArray::MarshalControlChanges',
                'kind': 'code',
                'addr': addrs['mcc_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'rets': [inp['mcc']],
                # &pData/&dwSize are caller frame locals, per side: mask
                # their addresses; the delivered VALUES flow to SSM's args
                'rets_writes': [[(0, [buf]), (1, [WIRE_SIZE])]
                                if inp['mcc'] == 1 else []],
                'arg_masks': [None, 0, 0]})
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': addrs['ssm_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                # &CString temp: frame local per side (mask); flags/type/
                # subtype/pData/dwSize compare for real -- pData is the
                # same planted blob on both sides via the MCC writes
                'arg_masks': [None, 0, None, None, None, None, None],
                'default': {'ret': inp['ssmret']}})
    # CString temp + buffer release: per-image primitives, not compare
    # points; inline_ok both sides (c430dc0 waiver 7 / allocator note)
    m.add_stub({'name': 'CString::CString(char*)', 'kind': 'code',
                'addr': addrs['csx_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'default': {'ret': 0}, 'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['ctd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}, 'inline_ok': True})
    # per-side arity: exe operator_delete(void*) takes 1 arg, ours' sized
    # operator delete is cdecl on both sides: the callee pops nothing and the
    # caller cleans up (exe: add esp,4 at 0x430D2A; ours: add esp,8). A nonzero
    # pop double-frees 4/8 bytes and, because 0x430C50 is an esp-frame (no ebp)
    # function, its add esp,0x18 epilogue then rets through the saved fs:[0]
    # slot -> UC_ERR_FETCH_UNMAPPED at eip=0. Ours survives the same error via
    # its ebp frames, so the desync only ever shows on the exe side.
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'cdecl',
                'nargs': 2 if side == 'ours' else 1,
                'pop': 0,
                'arg_masks': [0, 0],
                'default': {'ret': 0}, 'inline_ok': True})
    if side == 'ours':
        # exe inlines the chitin->game getter; ours outlines it (c4f80b0)
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['getgame_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': game_side},
                    'inline_ok': True})
    return m


W = dict(count=1, mcc=1, ssmret=0x77, open=1, hosting=1)

SETS = {
    # session closed: first guard bails, no count read, no marshal
    'session-closed': dict(W, open=0, hosting=1),
    # open but not hosting: second guard bails
    'not-hosting': dict(W, open=1, hosting=0),
    # queue empty: the count gate bails before MarshalControlChanges
    'count-clear': dict(W, count=0),
    # marshal fails: one MCC event, no send
    'marshal-fails': dict(W, mcc=0),
    # full broadcast: SSM records (0x300, 0x4f, 0x43, buf, 21); its ret
    # 0x77 is discarded and the outer answer is still FALSE both sides
    'host-sends': dict(W),
}
