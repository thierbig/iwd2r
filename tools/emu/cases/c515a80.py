"""0x515A80 CMessage107::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    UTIL_ASSERT(pData != NULL);                    (never fires here)
    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;        (3)
    remotePlayerID = *(PLAYER_ID*)(pData + 3);
    remoteObjectID = *(LONG*)(pData + 7);
    field_C     = *(BYTE*)(pData + 0xB);           (this +0xC, written
                                                    BEFORE the Find)
    if (game->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID,
        &local) != TRUE)
        return FALSE;                              (field_C stays written)
    m_targetId = local;                            (this +0x4)
    return TRUE;                                   (no trailing guard: ours
                                                    carries the exe's
                                                    NOTE: Missing trailing
                                                    guard comment)

Clone of c514e70 (Find family): the stack-slot quirk -- vanilla passes
the out-param as the CALLER'S pData argument slot -- is modeled by the
stub's slot-2 write, both sides; the chitin->game->remote-array walk is
carved per side so the embedded remote array sits at one fixed address
(rarray = gamebase+0x3800); exe constants 0x1C54/0x375A pinned exe-side,
ours' identical-since-pack(2) m_pObjectGame and live m_cRemoteObjectArray
resolve from the build's PDB.  dwSize is never read (no cnt==dwSize
assert) -- set5 pins the guard's absence with dwSize = 0.  Stub Find
thiscall nargs=3 pop 12 (hit writes localId to slot 2, ret 1; miss
ret 0); UtilAssert cdecl noreturn.

Returns 'u32' -- TRUE on hit, FALSE on miss (virtual BOOL).

MEASURED (build e3eaa558e, 2026-12-22): 5/5 EQUAL(layout).
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame* (exe constant, ours identical)
GAME_RARRAY_ORIG = 0x375A   # embedded remote array (exe constant)

CASE = {
    'name': 'CMessage107::UnmarshalMessage',
    'short': 'CMessage107::Unmarshal',
    'exe': 0x515A80,
    'ours': 'CMessage107::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessage107',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_sourceId', 'field_C'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'find_orig': 0x59B300,
              'find_ours': ('map', '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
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
    this = blk_alloc(0x10)
    pdata = blk_alloc(0x20)               # payload at +3..+12
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)              # one base, carved per side
    rarray = game + 0x3800                # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('pData', pdata, 0x20, 'ref'), ('dwSize', dwsize, 4, 'val')])
    m.set_this(0, b'\x66' * 0x10)
    m.set_this(ctx['off'][side]['m_targetId'],
               struct.pack('<I', 0xDEADBEEF))    # hit must overwrite, miss keep
    m.set_this(ctx['off'][side]['m_sourceId'],
               struct.pack('<I', 0xFEEDFACE))    # never touched, must keep
    m.set_this(ctx['off'][side]['field_C'], b'\x5A')  # hit must overwrite
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')    # header bytes, skipped
    m.uc.mem_write(pdata + 3, struct.pack('<I', inp['remotePlayer']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['remoteObject']))
    m.uc.mem_write(pdata + 11, struct.pack('<B', inp['flag']))
    m.uc.mem_write(dwsize, struct.pack('<I', inp['dwsize']))  # never read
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
    'set1-hit': dict(remotePlayer=0xAAAA, remoteObject=0x3333, hit=True,
                     localId=0x777, flag=1, dwsize=12),
    'set2-miss': dict(remotePlayer=0xAAAA, remoteObject=0x3333, hit=False,
                      localId=0x777, flag=1, dwsize=12),
    'set3-hit-negative': dict(remotePlayer=1, remoteObject=-700, hit=True,
                              localId=-2, flag=0xEE, dwsize=12),
    'set4-hit-zero': dict(remotePlayer=0, remoteObject=0, hit=True,
                          localId=0, flag=0, dwsize=12),
    # dwSize = 0 must not gate anything: the guard's absence, pinned
    'set5-no-dwsize-guard': dict(remotePlayer=0xAAAA, remoteObject=0x3333,
                                 hit=True, localId=0x777, flag=0x42, dwsize=0),
}
