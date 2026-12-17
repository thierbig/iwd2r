"""0x514360 CMessageChapterDone::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    UTIL_ASSERT(pData != NULL);                        (never fires here)
    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;            (.data value 3, own
                                                        copy per side; the exe
                                                        loads it from
                                                        [0x85e670] and uses it
                                                        as an index register:
                                                        [cnt + pData])
    playerId = *(PLAYER_ID*)(pData + cnt);             (wire +3)
    objectId = *(LONG*)(pData + cnt + 4);              (wire +7)
    localObjectID;
    if (game->remoteObjectArray.Find(playerId, objectId, &localObjectID)
        != TRUE)                                       (chitin 0x8CF6DC ->
                                                        +0x1C54 game ->
                                                        +0x375A rarray;
                                                        Find 0x59B300)
        return FALSE;                                  (m_targetId sentinel
                                                        KEPT -- unlike rows
                                                        11/12/14 there is no
                                                        keep-going INVALID-
                                                        INDEX arm)
    m_targetId = localObjectID;                        (inherited CMessage
                                                        member, this +4 both
                                                        sides)
    return TRUE;

The rows-11/14 shape stripped to its skeleton: no CAIObjectType local at
all this time (exe has none either), no strings, no dtors -- the whole
body is the assert, the two wire reads, one Find call, one conditional
store and the return.  The Find stub is the single-call form (default
ret/writes; one call per side per set), its compared call args pin the
+3/+7 wire offsets, its &out stack-slot write feeds the hit store, and
the miss set proves the sentinel survives.  dwSize is never read and the
original has no trailing size guard -- no halt set; the two exits are
TRUE (hit) and FALSE (miss).

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets.  ours side: resolved live from
# the build's PDB in build().
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # embedded remote array (exe constant)

CASE = {
    'name': 'CMessageChapterDone::UnmarshalMessage',
    'short': 'MessageChapterDone::Unmarshal',
    'exe': 0x514360,
    'ours': 'CMessageChapterDone::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageChapterDone',
    'this_size': 0xC,                       # base CMessage only
    'members': ('m_targetId',),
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
    pdata = blk_alloc(0x30)               # header at +0..2, wire at +3..
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)              # one base, carved per side
    rarray = game + 0x3800                # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xC,
                [('pData', pdata, 0x30, 'ref'), ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', 8))      # never read
    m.set_this(4, struct.pack('<I', 0xDEADBEEF))      # exe this+4 == ours+4
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')        # spec header, skipped
    m.uc.mem_write(pdata + 3, struct.pack('<i', inp['p1']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['o1']))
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
    # hit: m_targetId = localObjectID, TRUE
    'hit': dict(p1=0xAAAA, o1=0x1111, findRet=1, localId=0x777),
    # miss: FALSE, m_targetId sentinel 0xDEADBEEF kept
    'miss': dict(p1=0x7FFFFFFF, o1=-0x80000000, findRet=0, localId=0x999),
    # hit with a negative localObjectID
    'hit-negative-local': dict(p1=0xBBBB, o1=0x2222, findRet=1, localId=-2),
    # hit at wire-value extremes
    'hit-extreme-wire': dict(p1=-1, o1=-1, findRet=1, localId=0x12345678),
    # miss at wire-value extremes: FALSE, sentinel kept
    'miss-extreme-wire': dict(p1=0x12345678, o1=-0x65432110,
                              findRet=0, localId=1),
}
