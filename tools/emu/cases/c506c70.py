"""0x506C70 CMessageSetHappiness::UnmarshalMessage(BYTE*, DWORD).

c5069f0 shape (SetForceActionPick Unmarshal), 0x0D-byte wire
(header 3, player 4, remote 4, m_happiness SHORT 2):

    assert(pData != NULL)                      <- exe 0x460a, NULL-only
    Find(*(pData+3), *(pData+7), &local) != 1 -> return FALSE
    hit: m_targetId = local (this+4);
         m_happiness = *(SHORT*)(pData+0xB)  (this+0xC, AFTER Find
          -- nothing is stored on a miss)
         assert(cnt == dwSize)                 <- exe 0x4624 TRAILING
          (cnt = 3+4+4+2 = 0x0D); return TRUE.

Same sibling shape on both sides: NULL-only top assert plus a
trailing cnt/dwSize guard inside the Find==1 branch (ours
src/CMessage.cpp:17810/17832).  'set6-wrong-size' feeds
dwSize = 0x0E and drives UtilAssert noreturn on BOTH sides via that
trailing guard (flip proof under --verbose: set6 calls it, set1-5
never do; the miss set must NOT reach it either).

Same chitin -> CInfGame -> remote-array plant as c505ab0/c506490
(rarray pinned at game+0x3800 both sides; game_side = rarray -
per-side rarray offset).  cnt = CNetwork::SPEC_MSG_HEADER_LENGTH reads
an image dword 3 on the exe side and ours' own copy -- both 3, reads
only, not compared.  Only stubs: Find + UtilAssert.  this_size 0x10
(default pack after the pack(2) pop, src/CMessage.h:1286); the
m_happiness SHORT is copied as one 2-byte store both sides -- set5
drives 0x7F01 (raw, no booleanization), set4 the SHORT floor.

Returns 'u32' -- TRUE(1) hit, FALSE(0) miss.
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # embedded remote array (exe constant)

CASE = {
    'name': 'CMessageSetHappiness::UnmarshalMessage',
    'short': 'SetHappiness::Unmarshal',
    'exe': 0x506C70,
    'ours': 'CMessageSetHappiness::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSetHappiness',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_happiness'),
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
    wire_len = inp.get('wireLen', 0x0D)    # header 3 + 4 + 4 + 2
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
    if side == 'orig':
        o_target, o_happy = 0x4, 0xC
        assert o_happy == 0xC
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        ro = layout.our_offsets(pdb, 'CMessageSetHappiness')
        o_target = ro['m_targetId'][0]
        o_happy = ro['m_happiness'][0]
    m.set_this(o_target, struct.pack('<I', 0xDEADBEEF))
    # m_happiness seeded as one 2-byte poison; the wire SHORT must
    # overwrite it
    m.set_this(o_happy, b'\xA5\x5A')
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')            # spec header, skipped
    m.uc.mem_write(pdata + 3,
                   struct.pack('<I', inp['playerId'] & 0xFFFFFFFF))
    m.uc.mem_write(pdata + 7,
                   struct.pack('<I', inp['objectId'] & 0xFFFFFFFF))
    m.uc.mem_write(pdata + 0xB, struct.pack('<h', inp['happy']))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': {'writes': [(2, [inp['localId']])],
                            'ret': inp['findRet']}})
    # wrong-size set halts here on both sides (trailing guard); string
    # args masked so the per-image __FILE__ pointers never compare
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0]})
    return m


SETS = {
    # Find hit: m_targetId = localId, happiness decoded from the wire, TRUE
    'set1-hit': dict(playerId=0xAAAA, objectId=0x3333, localId=0x777,
                     findRet=1, happy=0x1234),
    # Find miss: early FALSE, m_targetId keeps its 0xDEADBEEF seed AND
    # m_happiness keeps its poison (both sides store only inside the
    # hit arm)
    'set2-miss': dict(playerId=0x7FFFFFFF, objectId=-0x80000000,
                      localId=0x777, findRet=0, happy=0),
    # all-zero ids, zero happiness
    'set3-zero-ids': dict(playerId=0, objectId=0, localId=-1,
                          findRet=1, happy=0),
    # negative player id, SHORT floor
    'set4-negative': dict(playerId=-5, objectId=0x7F001, localId=-2,
                          findRet=1, happy=-0x8000),
    # full-width ids, 0x7F01 halfword (raw 2-byte copy, no
    # booleanization), hit
    'set5-fullwidth': dict(playerId=-1, objectId=-2, localId=0,
                           findRet=1, happy=0x7F01),
    # the trailing guard: dwSize off by one -> UtilAssert (noreturn)
    # BOTH sides, nothing stored after the stores
    'set6-wrong-size': dict(playerId=1, objectId=2, localId=3,
                            findRet=1, happy=1, wireLen=0x0E),
}
