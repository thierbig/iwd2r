"""0x4FE500 CMessageEnterDialogMode::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    UTIL_ASSERT(pData != NULL);                    (never fires here)
    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;        (.data value 3, own copy
                                                    per side)
    player   = *(PLAYER_ID*)(pData + cnt);         (wire +3, 4 bytes)
    remoteId = *(LONG*)(pData + cnt + 4);          (wire +7)
    if (game->remoteObjectArray.Find(player, remoteId, &local) == 1)
        m_targetId = local;                        (this +4)
    else
        m_targetId = -1;                           (image default dword,
                                                    vanilla 0x851878, both
                                                    sides verified -1; NOT
                                                    fatal, continues)
    m_nPartyGold = *(DWORD*)(pData + cnt + 8);     (this +0xC, wire +0xB)
    cnt += 12;                                     (= 0xF)
    UTIL_ASSERT(dwSize == cnt);                    (driven PASSING in every
                                                    set -- dwSize planted 0xF)
    return TRUE;                                   (mov eax,1 always)

The counterpart of c4fe3d0 and the stringless member of the Find-dance
unmarshal family (c502d60/c511f40 shape).  Fixture: g_pBaldurChitin ->
fake chitin -> fake game; exe computes chitin->game (CChitin+0x1C54) and
game+0x375A (embedded CGameRemoteObjectArray) inline, ours calls the real
GetObjectGame/GetRemoteObjectArray over the live PDB offsets, so ours'
game pointer is planted (rarray - ours_rarray_offset) lower and both
chains land on the SAME array address (game+0x3800 both sides).
INVALID_INDEX needs no plant (image default dword verified -1).

Count asymmetry is codegen shape, inline_ok: ours reads the three wire
dwords through imported memcpy (call -> jmp [slot]); the exe loads them
directly.  Find's out-param is a plain stack local on both sides; the hit
path reads the stub-written localId back, the miss path stores -1.

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`
(src/CMessage.h): TRUE on every path, both sides.
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54   # exe CChitin+0x1C54 -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # exe embedded CGameRemoteObjectArray

CASE = {
    'name': 'CMessageEnterDialogMode::UnmarshalMessage',
    'short': 'EnterDialogMode::Unmarshal',
    'exe': 0x4FE500,
    'ours': 'CMessageEnterDialogMode::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageEnterDialogMode',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_nPartyGold'),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'find_orig': 0x59B300,
              'find_ours': ('map',
                            '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
              'memcpyiat_ours': ('import', 'memcpy')},
}


SETS = {
    # Find hit: m_targetId = stub-written localId
    'set1-hit': dict(playerId=0xAAAA, objectId=0x3333, localId=0x777,
                     findRet=1, gold=0x1234),
    # Find miss: m_targetId = -1 image default, still TRUE; full-width ids
    'set2-miss': dict(playerId=0x7FFFFFFF, objectId=-0x80000000, localId=0x777,
                      findRet=0, gold=-1),
    # findRet 2 (non-TRUE, non-1) takes the SAME miss arm on both sides
    'set3-miss-nonone': dict(playerId=0, objectId=-1, localId=99,
                             findRet=2, gold=0x80000000),
    # hit with a negative localId; min/max party gold
    'set4-hit-negative': dict(playerId=0x99, objectId=0x7F001, localId=-2,
                              findRet=1, gold=-0x80000000),
    # zero ids, gold 0: every wire dword edge-flat
    'set5-zeros': dict(playerId=0, objectId=0, localId=0,
                       findRet=1, gold=0),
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
    this = blk_alloc(0x10)
    pdata = blk_alloc(0x40)               # header +3.., wire 0xF bytes
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x3900)              # one base, carved per side
    rarray = game + 0x3800                # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('pData', pdata, 0x40, 'ref'), ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', 0xF))        # 3 + 12, assert passes
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<I', 0xDEADBEEF))
    m.set_this(off['m_nPartyGold'], struct.pack('<I', 0xCAFEBABE))
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')            # spec header, skipped
    m.uc.mem_write(pdata + 3, struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['objectId']))
    m.uc.mem_write(pdata + 0xB, struct.pack('<I', inp['gold'] & 0xFFFFFFFF))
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
    if side == 'ours':
        # the three wire->local reads vanilla loads directly
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m
