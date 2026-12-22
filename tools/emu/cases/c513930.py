"""0x513930 CMessage92::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    UTIL_ASSERT(pData != NULL);                    (never fires here)
    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;        (.data value 3, own copy
                                                    per side; the exe loads
                                                    it from [0x85e670] and
                                                    indexes [cnt + pData])
    playerId = *(PLAYER_ID*)(pData + cnt);         (wire +3)
    objectId = *(LONG*)(pData + cnt + 4);          (wire +7)
    localObjectID;
    if (game->remoteObjectArray.Find(playerId, objectId, &localObjectID)
        != TRUE)                                   (chitin 0x8CF6DC ->
                                                    +0x1C54 game ->
                                                    +0x375A rarray;
                                                    Find 0x59B300)
        return FALSE;                              (m_targetId AND field_C
                                                    sentinels KEPT)
    m_targetId = localObjectID;                    (this +4 both sides)
    field_C = *(int*)(pData + cnt);                (wire +11, this +0xC
                                                    both sides)
    return TRUE;                                   (no trailing size guard
                                                    in the exe either)

c514360 shape (CMessageChapterDone::UnmarshalMessage) plus the third
wire dword: field_C is read at +11 only on the Find-hit path, so the
miss set must prove BOTH sentinels survive.  The Find stub is the
single-call form (default ret/writes; one call per side per set), its
compared call args pin the +3/+7 wire offsets, its &out stack-slot
write feeds the hit store.  dwSize is never read and the original has
no trailing size guard -- no halt set; the two exits are TRUE (hit)
and FALSE (miss).

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets.  ours side: resolved live from
# the build's PDB in build().
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # embedded remote array (exe constant)

CASE = {
    'name': 'CMessage92::UnmarshalMessage',
    'short': 'Message92::Unmarshal',
    'exe': 0x513930,
    'ours': 'CMessage92::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessage92',
    'this_size': 0x10,                      # vptr + base ids + field_C
    'members': ('m_targetId', 'field_C'),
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
    this = blk_alloc(0x10)
    pdata = blk_alloc(0x30)               # header at +0..2, wire at +3..
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)              # one base, carved per side
    rarray = game + 0x3800                # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('pData', pdata, 0x30, 'ref'), ('dwSize', dwsize, 4, 'val')])
    off = ctx['off'][side]
    m.set_arg('dwSize', 0, struct.pack('<I', 15))     # never read
    m.set_this(off['m_targetId'], struct.pack('<I', 0xDEADBEEF))
    m.set_this(off['field_C'], struct.pack('<I', inp['sentinelC'] & 0xFFFFFFFF))
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')        # spec header, skipped
    m.uc.mem_write(pdata + 3, struct.pack('<I', inp['p1'] & 0xFFFFFFFF))
    m.uc.mem_write(pdata + 7, struct.pack('<I', inp['o1'] & 0xFFFFFFFF))
    m.uc.mem_write(pdata + 11, struct.pack('<I', inp['wireC'] & 0xFFFFFFFF))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    # single Find call per side per set; &out stack slot feeds the hit store
    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': {'writes': [(2, [inp['localId']])],
                            'ret': inp['findRet']}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})
    return m


SETS = {
    # hit: m_targetId = localObjectID, field_C = wire dword, TRUE
    'hit': dict(p1=0xAAAA, o1=0x1111, wireC=0x51, sentinelC=0xBEEFDEAD,
                findRet=1, localId=0x777),
    # miss: FALSE, m_targetId sentinel 0xDEADBEEF AND field_C sentinel kept
    'miss': dict(p1=0x7FFFFFFF, o1=-0x80000000, wireC=0x51,
                 sentinelC=0x600DF00D, findRet=0, localId=0x999),
    # hit with a negative localObjectID and negative field_C
    'hit-negative-local': dict(p1=0xBBBB, o1=0x2222, wireC=-2,
                               sentinelC=1, findRet=1, localId=-2),
    # hit at wire-value extremes
    'hit-extreme-wire': dict(p1=-1, o1=-1, wireC=-0x80000000,
                             sentinelC=0, findRet=1, localId=0x12345678),
    # miss at wire-value extremes: FALSE, both sentinels kept
    'miss-extreme-wire': dict(p1=0x12345678, o1=-0x65432110, wireC=0x7FFFFFFF,
                              sentinelC=0x13579BDF, findRet=0, localId=1),
}
