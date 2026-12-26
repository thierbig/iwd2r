"""0x4FE230 CMessageEnterDialog::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    UTIL_ASSERT(pData != NULL);                    (never fires here)
    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;        (exe .rdata VA 0x85e670, statically 3)
    playerId = *(PLAYER_ID*)(pData + cnt);         (+3)
    objectId = *(LONG*)  (pData + cnt + 4);        (+7)
    localObjectID;
    if (!game->GetRemoteObjectArray()->Find(playerId, objectId, localObjectID))
        localObjectID = CGameObjectArray::INVALID_INDEX;
    m_targetId = localObjectID;                    (this +0x4)
    m_entryNum = *(DWORD*) (pData + cnt);          (+0xB -> this +0xC)
    field_10   = *(BOOLEAN*)(pData + cnt + 4);     (+0xF -> this +0x10)
    UTIL_ASSERT(cnt == dwSize);                    (cnt ends 0x10; dwSize=0x10)
    return TRUE;

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`; the exe
sets EAX=1 on BOTH paths (0x4fe2d3, reached from hit and miss alike --
unlike CMessageDoorStatus::UnmarshalMessage in c4fd530 there is no
early FALSE return on Find miss).  Find targets CGameRemoteObjectArray
(exe lea game+0x375a @0x4fe279, call 0x4fe282 -> 0x59b300, cmp eax,1
@0x4fe287); the hit path stores the stub-written localId ([esp+0x10] @
0x4fe28d/0x4fe294), the miss path stores exe global CGameObjectArray::
INVALID_INDEX [0x851878] @0x4fe296.  That global is a static const in
each binary's .rdata holding 0xFFFFFFFF (vanilla exe VA 0x851878 and
ours VA 0xc5eb30 both read ffffffff in their files), so neither side
is planted: the miss set proves both sides really load their own image
global, and the stored values agree natively.  m_sourceId is never
written (sentinel rides along).  Both sides walk a running cursor (exe
ESI, ours cnt) and compare it to dwSize at the end (exe 0x4fe2b4), so
dwSize is a REAL read: every set pins dwSize=0x10.

The chitin->game and game->remote-array carve is c513100/c4fd530's
verbatim: one game block per side with the embedded CGameRemoteObject-
Array at gamebase+0x3800 on BOTH sides, exe offsets 0x1C54/0x375A
frozen, ours resolved live from the build's PDB.

Stubs (same spec both sides):
  Find       thiscall nargs=3 (playerId, objectId, LONG* pOut); hit
             sets write the scripted localId through slot 2 and return
             TRUE(1); the miss set flips the ret to 0 (control-flow
             driver) and m_targetId keeps nothing -- it becomes the
             INVALID_INDEX image read.
  UtilAssert cdecl nargs=4, noreturn: only pData==NULL or cnt!=dwSize
             reach it; neither happens in these sets (dwSize pinned).
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54   # CBaldurChitin::m_pObjectGame (exe constant)
GAME_RARRAY_ORIG = 0x375A   # CInfGame::m_cRemoteObjectArray (exe constant)

CASE = {
    'name': 'CMessageEnterDialog::UnmarshalMessage',
    'short': 'EnterDialog::Unmarshal',
    'exe': 0x4FE230, 'ours': 'CMessageEnterDialog::UnmarshalMessage',
    'convention': 'thiscall', 'this_class': 'CMessageEnterDialog',
    'this_size': 0x14,
    'members': ('m_targetId', 'm_sourceId', 'm_entryNum', 'field_10'),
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
    this = blk_alloc(0x14)
    pdata = blk_alloc(0x20)               # wire spans +3 .. +0x10
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)              # one base, carved per side
    rarray = game + 0x3800                # fixed both sides, above both offsets
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14,
                [('pData', pdata, 0x20, 'ref'), ('dwSize', dwsize, 4, 'val')])
    # distinct sentinels; the hit sets overwrite three of these four
    m.set_this(ctx['off'][side]['m_targetId'], struct.pack('<I', 0x11223344))
    m.set_this(ctx['off'][side]['m_sourceId'], struct.pack('<I', 0x55667788))
    m.set_this(ctx['off'][side]['m_entryNum'], struct.pack('<I', 0xAABBCCDD))
    m.set_this(ctx['off'][side]['field_10'], struct.pack('<B', 0x9A))
    m.uc.mem_write(pdata, b'\xaa\xbb\xcc')            # header, never read
    m.uc.mem_write(pdata + 3, struct.pack('<I', inp['pid']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['oid']))
    m.uc.mem_write(pdata + 0xB, struct.pack('<I', inp['entry']))
    m.uc.mem_write(pdata + 0xF, struct.pack('<B', inp['f10']))
    m.uc.mem_write(dwsize, struct.pack('<I', 0x10))   # read by cnt assert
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
                entry=0x51, f10=1),
    'miss': dict(pid=0x51, oid=0x1002, hit=False, localId=0x777,
                 entry=0x2A, f10=0),
    'hit-extreme': dict(pid=0xFFFFFFFF, oid=-1, hit=True, localId=-2,
                        entry=0xFFFFFFFF, f10=0xFF),
    'hit-zero': dict(pid=0, oid=0, hit=True, localId=0,
                     entry=0, f10=0),
}
