"""0x4FD530 CMessageDoorStatus::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    UTIL_ASSERT(pData != NULL);                    (never fires here)
    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;        (a .data constant: 3)
    playerId = *(PLAYER_ID*)(pData + cnt);         (+3)
    objectId = *(LONG*)(pData + cnt + 4);          (+7)
    if (!game->GetRemoteObjectArray()->Find(playerId, objectId, &localId))
        return FALSE;
    m_targetId      = localId;                     (this +0x4)
    m_bOpen         = *(BOOLEAN*)(pData + 0xB);    (this +0x14)
    m_dwFlags       = *(DWORD*)  (pData + 0xC);    (this +0xC)
    m_trapActivated = *(WORD*)   (pData + 0x10);   (this +0x12)
    m_trapDetected  = *(WORD*)   (pData + 0x12);   (this +0x10)
    UTIL_ASSERT(cnt == dwSize);                    (cnt ends 0x14; dwSize=0x14)
    return TRUE;

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`; the exe
loads EAX=1 on hit / 0 on miss (0x4fd5dd / 0x4fd5e8).  Same shape as
CMessageRemoveSummonLink::UnmarshalMessage (case c513100): the Find
target is CGameRemoteObjectArray (exe lea game+0x375A @0x4fd579, call
0x4fd582 -> 0x59b300) and the two wire-read traps cross over -- the
word stored to this+0x12 is read at +0x10 and the word stored to
this+0x10 is read at +0x12.  Both sides walk a running cursor (exe ESI,
ours cnt) and compare it to dwSize at the end (exe 0x4fd5ba), so dwSize
is a REAL read here (unlike c513100): every set pins dwSize=0x14.

The chitin->game and game->remote-array carve is c513100's verbatim:
one game block per side with the embedded CGameRemoteObjectArray at
gamebase+0x3800 on BOTH sides, exe offsets 0x1C54/0x375A frozen, ours
resolved live from the build's PDB.

Stubs (same spec both sides):
  Find       thiscall nargs=3 (playerId, objectId, LONG* pOut); hit set
             writes the scripted localId through slot 2 and returns
             TRUE(1); the miss set flips the ret to 0 (control-flow
             driver) and members keep their preseeds.
  UtilAssert cdecl nargs=4, noreturn: only pData==NULL or cnt!=dwSize
             reach it; neither happens in these sets (dwSize pinned).

Members are preseeded with distinct sentinels (m_sourceId 0x55667788 is
never written by either side and rides along); the hit sets overwrite
all five written members, so both the store path and the early-return
path are exercised.  pData is only read, never written; nothing is
inline_ok.
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54   # CBaldurChitin::m_pObjectGame (exe constant)
GAME_RARRAY_ORIG = 0x375A   # CInfGame::m_cRemoteObjectArray (exe constant)

CASE = {
    'name': 'CMessageDoorStatus::UnmarshalMessage',
    'short': 'DoorStatus::Unmarshal',
    'exe': 0x4FD530, 'ours': 'CMessageDoorStatus::UnmarshalMessage',
    'convention': 'thiscall', 'this_class': 'CMessageDoorStatus',
    'this_size': 0x18,
    'members': ('m_targetId', 'm_sourceId', 'm_dwFlags',
                'm_trapDetected', 'm_trapActivated', 'm_bOpen'),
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
    this = blk_alloc(0x18)
    pdata = blk_alloc(0x20)               # wire spans +3 .. +0x14
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)              # one base, carved per side
    rarray = game + 0x3800                # fixed both sides, above both offsets
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x18,
                [('pData', pdata, 0x20, 'ref'), ('dwSize', dwsize, 4, 'val')])
    # distinct sentinels; the hit sets overwrite five of these six
    m.set_this(ctx['off'][side]['m_targetId'], struct.pack('<I', 0x11223344))
    m.set_this(ctx['off'][side]['m_sourceId'], struct.pack('<I', 0x55667788))
    m.set_this(ctx['off'][side]['m_dwFlags'], struct.pack('<I', 0xAABBCCDD))
    m.set_this(ctx['off'][side]['m_trapDetected'], struct.pack('<H', 0x1122))
    m.set_this(ctx['off'][side]['m_trapActivated'], struct.pack('<H', 0x3344))
    m.set_this(ctx['off'][side]['m_bOpen'], struct.pack('<B', 0x9A))
    m.uc.mem_write(pdata, b'\xaa\xbb\xcc')            # header, never read
    m.uc.mem_write(pdata + 3, struct.pack('<I', inp['pid']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['oid']))
    m.uc.mem_write(pdata + 0xB, struct.pack('<B', inp['bopen']))
    m.uc.mem_write(pdata + 0xC, struct.pack('<I', inp['flags']))
    m.uc.mem_write(pdata + 0x10, struct.pack('<H', inp['tact']))
    m.uc.mem_write(pdata + 0x12, struct.pack('<H', inp['tdet']))
    m.uc.mem_write(dwsize, struct.pack('<I', 0x14))   # read by cnt assert
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': ({'writes': [(2, [inp['localId']])], 'ret': 1}
                            if inp['hit'] else {'ret': 0})})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    return m


SETS = {
    'hit': dict(pid=0x51, oid=0x1002, hit=True, localId=0x777,
                bopen=1, flags=0x1F35, tact=0x99, tdet=0x10),
    'miss': dict(pid=0x51, oid=0x1002, hit=False, localId=0x777,
                 bopen=0, flags=0, tact=0, tdet=0),
    'hit-extreme': dict(pid=0xFFFFFFFF, oid=-1, hit=True, localId=-2,
                        bopen=0xFF, flags=0xFFFFFFFF, tact=0xFFFF,
                        tdet=0xFFFF),
}
