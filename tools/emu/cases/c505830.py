"""0x505830 CMessageSetCommandPause::UnmarshalMessage(BYTE*, DWORD).

    UTIL_ASSERT(pData != NULL);                      (never fires here)
    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;          (image dword 3 both
                                                      sides, own copies)
    remotePlayerID = *(int*)(pData + 3);
    remoteObjectID = *(int*)(pData + 7);
    if (game->remoteObjectArray.Find(playerId, objectId, &localId) != 1)
        return FALSE;                                (0x50589B -- early
                                                      out, m_targetId
                                                      UNTOUCHED on miss,
                                                      unlike the
                                                      SetDialogResRef
                                                      sibling which decodes
                                                      on with -1)
    m_targetId = localId;                            (this +4)
    m_commandPause = *(short*)(pData + 0xB);         (this +0xC, SHORT)
    UTIL_ASSERT(cnt(0xD) == dwSize);                 (never fires: dwSize
                                                      is set to 0xD)
    return TRUE;

Same chitin -> CInfGame -> remote-array plant as c505dc0 (rarray pinned
at game+0x3800 on both sides; game_side = rarray - per-side rarray
offset makes each side's inline mov chain land on the same address), but
the wire is 0xD bytes: header 3, player 4, remote 4, SHORT pause 2 --
and no CStrings/CResRef: Find + the two stores are the whole body, so
the only stubs are Find and UtilAssert.

Find's out-param is a plain stack local on both sides; the hit path
reads the stub-written localId back, the miss path leaves m_targetId's
seed untouched and returns FALSE.

Returns 'u32' -- TRUE(1) on hit, FALSE(0) on miss, both sides.
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # embedded remote array (exe constant)

CASE = {
    'name': 'CMessageSetCommandPause::UnmarshalMessage',
    'short': 'SetCommandPause::Unmarshal',
    'exe': 0x505830,
    'ours': 'CMessageSetCommandPause::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSetCommandPause',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_commandPause'),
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
    wire_len = 0xD                         # header 3 + 4 + 4 + 2
    this = blk_alloc(0x10)
    pdata = blk_alloc(0x40)                # header at +0..2, wire at +3..
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)               # one base, carved per side
    rarray = game + 0x3800                 # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('pData', pdata, 0x40, 'ref'), ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', wire_len))
    off = ctx['off'][side]
    if side == 'orig':
        assert off['m_targetId'] == 4
        assert off['m_commandPause'] == 0xC
    m.set_this(off['m_targetId'], struct.pack('<I', 0xDEADBEEF))
    m.set_this(off['m_commandPause'], struct.pack('<h', 0x5A5A))
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')            # spec header, skipped
    m.uc.mem_write(pdata + 3,
                   struct.pack('<I', inp['playerId'] & 0xFFFFFFFF))
    m.uc.mem_write(pdata + 7,
                   struct.pack('<I', inp['objectId'] & 0xFFFFFFFF))
    m.uc.mem_write(pdata + 0xB, struct.pack('<h', inp['pause']))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': {'writes': [(2, [inp['localId']])],
                            'ret': inp['findRet']}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    return m


SETS = {
    # Find hit: m_targetId = localId, pause decoded from the wire, TRUE
    'set1-hit': dict(playerId=0xAAAA, objectId=0x3333, localId=0x777,
                     findRet=1, pause=0x1234),
    # Find miss: early FALSE, m_targetId keeps its 0xDEADBEEF seed
    'set2-miss': dict(playerId=0x7FFFFFFF, objectId=-0x80000000,
                      localId=0x777, findRet=0, pause=0x1234),
    # all-zero ids, negative pause decodes through the SHORT read
    'set3-zero-ids': dict(playerId=0, objectId=0, localId=-1,
                          findRet=1, pause=-2),
    # negative player id, pause -0x8000 (SHORT floor)
    'set4-negative': dict(playerId=-5, objectId=0x7F001, localId=-2,
                          findRet=1, pause=-0x8000),
    # full-width ids, pause 0x7FFF (SHORT ceiling), hit
    'set5-fullwidth': dict(playerId=-1, objectId=-2, localId=0,
                           findRet=1, pause=0x7FFF),
}
