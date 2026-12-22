"""0x506490 CMessageSetDirection::UnmarshalMessage(BYTE*, DWORD).

c505ab0 shape (SetCurrentActionId Unmarshal), 0x13-byte wire
(header 3, player 4, remote 4, face pair 4+4):

    assert(pData && dwSize == hdr + 0x10)      <- exe 0x50649c..0x5064c2
    m_face.x = *(LONG*)(pData+0xB)             (this+0xC, BEFORE Find)
    m_face.y = *(LONG*)(pData+0xF)             (this+0x10)
    Find(*(pData+3), *(pData+7), &local) != 1 -> return FALSE
    (m_targetId UNTOUCHED on miss; face stays stored)
    hit: m_targetId = local (this+4); return TRUE.  No trailing guard.

FINDING fixed before this case: ours asserted pData != NULL only --
the exe checks the size at the TOP (mov eax,[0x85e670]; add eax,0x10;
cmp [esp+0x10],eax; je 0x5064c5 else UtilAssert 0x4400).  'wrong-size'
feeds dwSize = 0x14 and drives UtilAssert noreturn on BOTH sides
(flip proof under --verbose: set6 calls it, set1-5 never do).

Same chitin -> CInfGame -> remote-array plant as c505ab0/c505830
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
    'name': 'CMessageSetDirection::UnmarshalMessage',
    'short': 'SetDirection::Unmarshal',
    'exe': 0x506490,
    'ours': 'CMessageSetDirection::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSetDirection',
    'this_size': 0x14,
    'members': ('m_targetId', 'm_face'),
    'field_mapped': False,   # offsets asserted/read per side below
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
    wire_len = inp.get('wireLen', 0x13)    # header 3 + 4 + 4 + 4 + 4
    this = blk_alloc(0x14)
    pdata = blk_alloc(0x40)                # header at +0..2, wire at +3..
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)               # one base, carved per side
    rarray = game + 0x3800                 # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14,
                [('pData', pdata, 0x40, 'ref'), ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', wire_len))
    if side == 'orig':
        o_target, o_face = 0x4, 0xC
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        ro = layout.our_offsets(pdb, 'CMessageSetDirection')
        o_target = ro['m_targetId'][0]
        o_face = ro['m_face'][0]
    m.set_this(o_target, struct.pack('<I', 0xDEADBEEF))
    # face seeded as one 8-byte poison; the wire pair must overwrite it
    m.set_this(o_face, struct.pack('<ii', 0x5A5A5A5A, 0x41414141))
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')            # spec header, skipped
    m.uc.mem_write(pdata + 3,
                   struct.pack('<I', inp['playerId'] & 0xFFFFFFFF))
    m.uc.mem_write(pdata + 7,
                   struct.pack('<I', inp['objectId'] & 0xFFFFFFFF))
    m.uc.mem_write(pdata + 0xB, struct.pack('<ii', *inp['face']))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': {'writes': [(2, [inp['localId']])],
                            'ret': inp['findRet']}})
    # wrong-size set halts here on both sides; string args masked so the
    # per-image __FILE__ pointers never compare
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0]})
    return m


SETS = {
    # Find hit: m_targetId = localId, face pair decoded from the wire, TRUE
    'set1-hit': dict(playerId=0xAAAA, objectId=0x3333, localId=0x777,
                     findRet=1, face=(0x1234, -5)),
    # Find miss: early FALSE, m_targetId keeps its 0xDEADBEEF seed,
    # face pair still stored (both sides store before Find)
    'set2-miss': dict(playerId=0x7FFFFFFF, objectId=-0x80000000,
                      localId=0x777, findRet=0, face=(-1, 2)),
    # all-zero ids, zero face pair
    'set3-zero-ids': dict(playerId=0, objectId=0, localId=-1,
                          findRet=1, face=(0, 0)),
    # negative player id, LONG-floor/ceiling face pair
    'set4-negative': dict(playerId=-5, objectId=0x7F001, localId=-2,
                          findRet=1, face=(-0x80000000, 0x7FFFFFFF)),
    # full-width ids, negative face pair, hit
    'set5-fullwidth': dict(playerId=-1, objectId=-2, localId=0,
                           findRet=1, face=(-3, 0x1234)),
    # the finding: dwSize off by one -> UtilAssert (noreturn) BOTH sides,
    # nothing stored.  Pre-fix ours sailed through and read garbage.
    'set6-wrong-size': dict(playerId=1, objectId=2, localId=3,
                            findRet=1, face=(4, 5), wireLen=0x14),
}
