"""0x505AB0 CMessageSetCurrentActionId::UnmarshalMessage(BYTE*, DWORD).

Byte-for-byte the c505830 shape (SetCommandPause Unmarshal): 0xD-byte
wire (header 3, player 4, remote 4, SHORT actionId 2);

    Find(*(pData+3), *(pData+7), &local) != 1 -> return FALSE
    (0x505AxC early-out, m_targetId UNTOUCHED on miss)
    hit: m_targetId = local (this+4); m_actionId = *(short*)(pData+0xB)
    (this+0xC); UTIL_ASSERT(cnt(0xD) == dwSize); return TRUE.

Same chitin -> CInfGame -> remote-array plant as c505dc0/c505830
(rarray pinned at game+0x3800 both sides; game_side = rarray -
per-side rarray offset).  cnt = CNetwork::SPEC_MSG_HEADER_LENGTH reads
an image dword 3 on the exe side and ours' own copy -- both 3, reads
only, not compared.  Only stubs: Find + UtilAssert.

Returns 'u32' -- TRUE(1) hit, FALSE(0) miss.
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # embedded remote array (exe constant)

CASE = {
    'name': 'CMessageSetCurrentActionId::UnmarshalMessage',
    'short': 'SetCurrentActionId::Unmarshal',
    'exe': 0x505AB0,
    'ours': 'CMessageSetCurrentActionId::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSetCurrentActionId',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_actionId'),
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
        assert off['m_actionId'] == 0xC
    m.set_this(off['m_targetId'], struct.pack('<I', 0xDEADBEEF))
    m.set_this(off['m_actionId'], struct.pack('<h', 0x5A5A))
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')            # spec header, skipped
    m.uc.mem_write(pdata + 3,
                   struct.pack('<I', inp['playerId'] & 0xFFFFFFFF))
    m.uc.mem_write(pdata + 7,
                   struct.pack('<I', inp['objectId'] & 0xFFFFFFFF))
    m.uc.mem_write(pdata + 0xB, struct.pack('<h', inp['action']))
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
    # Find hit: m_targetId = localId, actionId decoded from the wire, TRUE
    'set1-hit': dict(playerId=0xAAAA, objectId=0x3333, localId=0x777,
                     findRet=1, action=0x1234),
    # Find miss: early FALSE, m_targetId keeps its 0xDEADBEEF seed
    'set2-miss': dict(playerId=0x7FFFFFFF, objectId=-0x80000000,
                      localId=0x777, findRet=0, action=0x1234),
    # all-zero ids, negative actionId decodes through the SHORT read
    'set3-zero-ids': dict(playerId=0, objectId=0, localId=-1,
                          findRet=1, action=-2),
    # negative player id, actionId -0x8000 (SHORT floor)
    'set4-negative': dict(playerId=-5, objectId=0x7F001, localId=-2,
                          findRet=1, action=-0x8000),
    # full-width ids, actionId 0x7FFF (SHORT ceiling), hit
    'set5-fullwidth': dict(playerId=-1, objectId=-2, localId=0,
                           findRet=1, action=0x7FFF),
}
