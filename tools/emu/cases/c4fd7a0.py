"""0x4FD7A0 CMessageDropPath::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    UTIL_ASSERT(pData != NULL && dwSize == dwTargetSize);   (up front!)
    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;                 (.data global 0x85e670 = 3)
    dwTargetSize = cnt + sizeof(PLAYER_ID) + sizeof(LONG);  (11 = 0xB)
    playerId = *(PLAYER_ID*)(pData + cnt);                  (+3)
    objectId = *(LONG*)(pData + cnt + 4);                   (+7)
    if (!game->GetRemoteObjectArray()->Find(playerId, objectId, &localId))
        return FALSE;
    m_targetId = localId;                                   (this +0x4)
    return TRUE;                                            (no trailing control)

Unlike DoorStatus (c4fd530) the exe does NOT walk the cursor into the
assert: it merges the size check into the top assert
(dwTargetSize = SPEC_MSG_HEADER_LENGTH + 8, cmp @0x4fd7b8, string
0x8ABEF8).  Ours asserted only pData != NULL until the 0x4FD7A0 fix.
The size check is exercised directly by the 'assert-size' set
(dwSize=0xD): both sides stop inside noreturn CUtil::UtilAssert before
touching anything, with the four cdecl args masked (the exe pushes line
0x2605 and its own string literals -- never comparable to ours).

Same shape as c4fd530 otherwise: chitin->game and game->remote-array
carve (exe 0x1C54/0x375A frozen, ours live from the build's PDB, array
at gamebase+0x3800 on both sides), Find stub hit writes the scripted
localId through slot 2 and returns TRUE(1), the miss set flips the ret
to 0 (control-flow driver) and members keep their preseeds.

Members are preseeded with distinct sentinels (m_sourceId 0x55667788 is
never written by either side and rides along); DropPath writes only
m_targetId (exe [edi+4] @0x4fd810).  pData is only read, never written;
nothing is inline_ok.
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54   # CBaldurChitin::m_pObjectGame (exe constant)
GAME_RARRAY_ORIG = 0x375A   # CInfGame::m_cRemoteObjectArray (exe constant)

CASE = {
    'name': 'CMessageDropPath::UnmarshalMessage',
    'short': 'DropPath::Unmarshal',
    'exe': 0x4FD7A0, 'ours': 'CMessageDropPath::UnmarshalMessage',
    'convention': 'thiscall', 'this_class': 'CMessageDropPath',
    'this_size': 0xC,
    'members': ('m_targetId', 'm_sourceId'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'find_orig': 0x59B300,
              'find_ours': ('map',
                            '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_rarray = layout.our_offsets(
            pdb, 'CInfGame')['m_cRemoteObjectArray'][0]
    else:
        chitin_game, game_rarray = CHITIN_GAME_ORIG, GAME_RARRAY_ORIG
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0xC)
    pdata = blk_alloc(0x20)               # wire spans +3 .. +0xB
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)              # one base, carved per side
    rarray = game + 0x3800                # fixed both sides, above both offsets
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xC,
                [('pData', pdata, 0x20, 'ref'), ('dwSize', dwsize, 4, 'val')])
    # distinct sentinels; only m_targetId is overwritten on the hit path
    m.set_this(ctx['off'][side]['m_targetId'], struct.pack('<I', 0x11223344))
    m.set_this(ctx['off'][side]['m_sourceId'], struct.pack('<I', 0x55667788))
    m.uc.mem_write(pdata, b'\xaa\xbb\xcc')            # header, never read
    m.uc.mem_write(pdata + 3, struct.pack('<I', inp['pid']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['oid']))
    m.uc.mem_write(dwsize, struct.pack('<I', inp['dwSize']))  # read by assert
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': ({'writes': [(2, [inp['localId']])], 'ret': 1}
                            if inp['hit'] else {'ret': 0})})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0]})
    return m


SETS = {
    'hit': dict(pid=0x51, oid=0x1002, hit=True, localId=0x777, dwSize=0xB),
    'miss': dict(pid=0x51, oid=0x1002, hit=False, localId=0x777, dwSize=0xB),
    'hit-extreme': dict(pid=0xFFFFFFFF, oid=-1, hit=True, localId=-2,
                        dwSize=0xB),
    'assert-size': dict(pid=0x51, oid=0x1002, hit=True, localId=0x777,
                        dwSize=0xD),
}
