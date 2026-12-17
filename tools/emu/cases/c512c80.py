"""0x512C80 CMessage95::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    UTIL_ASSERT(pData != NULL);                        (never fires here)
    cnt = 3;                                           (.data value, own copy
                                                        per side)
    p1 = *(PLAYER_ID*)(pData + cnt);  cnt += 4;        (wire +3)
    o1 = *(LONG*)(pData + cnt);       cnt += 4;        (wire +7)
    if (Find(p1, o1, &local) == 1)                     (dance 1: hit ->
        m_link1Id = local;                              this +0xC; miss ->
    else                                                this +0xC = INVALID-
        m_link1Id = -1;                                 INDEX image default,
                                                        NO reject: an unknown
                                                        first id is kept)
    p2 = *(PLAYER_ID*)(pData + cnt);  cnt += 4;        (wire +0xB)
    o2 = *(LONG*)(pData + cnt);       cnt += 4;        (wire +0xF)
    if (Find(p2, o2, &local) == 1)                     (dance 2)
        m_link2Id = local; return TRUE;                (this +0x10)
    if (p2 == 0 && o2 == -1)                           (the sender's absent-
        m_link2Id = -1; return TRUE;                    second sentinel pair)
    return FALSE;                                      (any other unresolved
                                                        second id rejects;
                                                        m_link2Id keeps its
                                                        planted sentinel)

The c5117f0 shape minus the string machinery entirely: CMessage95
carries only the two link ids.  The Find stub carries BOTH dances via
per-call rets/rets_writes (call 1 = dance 1, call 2 = dance 2, each
writing its localObjectID through the &out stack slot).  Same one-sided
unused CAIObjectType local as rows 11/12 (vanilla constructs it with 11
immediates, never uses or destructs it; ours declares a plain LONG) ->
stub inline_ok, no dtor stub.  dwSize is never read and the original
has no trailing size guard (src/CMessage.cpp NOTE) -- no halt set; the
three exits are TRUE (dance-2 hit), TRUE (absent pair), FALSE (reject).
INVALID_INDEX: exe reads its [0x851878] image default, ours its own
(0xbf386c) -- both verified -1 directly from the mapped images, so the
miss stores land equal in the state compare without any plumbing.

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets.  ours side: resolved live from
# the build's PDB in build().
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # embedded remote array (exe constant)

CASE = {
    'name': 'CMessage95::UnmarshalMessage',
    'short': 'Message95::Unmarshal',
    'exe': 0x512C80,
    'ours': 'CMessage95::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessage95',
    'this_size': 0x14,                      # base 0xC + m_link2Id(4)
    'members': ('m_link1Id', 'm_link2Id'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'find_orig': 0x59B300,
              'find_ours': ('map',
                            '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
              'objctor_orig': 0x40AE80,
              'objctor_ours': ('map',
                               '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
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
    pdata = blk_alloc(0x30)               # header at +0..2, wire at +3..
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)              # one base, carved per side
    rarray = game + 0x3800                # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14,
                [('pData', pdata, 0x30, 'ref'), ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', 0x14))   # never read
    off = ctx['off'][side]
    m.set_this(off['m_link1Id'], struct.pack('<I', 0xDEADBEEF))
    m.set_this(off['m_link2Id'], struct.pack('<I', 0xDEADBEEF))
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')            # spec header, skipped
    m.uc.mem_write(pdata + 3, struct.pack('<i', inp['p1']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['o1']))
    m.uc.mem_write(pdata + 0xB, struct.pack('<i', inp['p2']))
    m.uc.mem_write(pdata + 0xF, struct.pack('<i', inp['o2']))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    # one-sided (vanilla-only) unused CAIObjectType local, never destructed
    m.add_stub({'name': 'CAIObjectType::CAIObjectType', 'kind': 'code',
                'addr': addrs['objctor_' + side], 'conv': 'thiscall',
                'nargs': 11, 'pop': 44, 'default': {'ret': 0},
                'inline_ok': True})
    # both Find dances share one stub: rets = per-call verdict in call
    # order, each writing its localObjectID through the &out stack slot
    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'rets': [inp['findRet1'], inp['findRet2']],
                'rets_writes': [[(2, [inp['local1']])],
                                [(2, [inp['local2']])]]})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})
    return m


SETS = {
    # both dances hit: m_link1Id = local1, m_link2Id = local2, TRUE
    'both-hit': dict(p1=0xAAAA, o1=0x1111, p2=0xBBBB, o2=0x2222,
                     findRet1=1, findRet2=1, local1=0x777, local2=0x888),
    # dance 1 misses (first id kept as INVALID_INDEX, no reject),
    # dance 2 hits: TRUE
    'first-miss-second-hit': dict(p1=0x7FFFFFFF, o1=-0x80000000,
                                  p2=0xCCCC, o2=0x3333,
                                  findRet1=0, findRet2=1,
                                  local1=0x999, local2=0x555),
    # dance 2 misses with the sender's absent-second sentinel pair
    # (0, INVALID_INDEX): m_link2Id = -1, TRUE
    'absent-second': dict(p1=0xEEEE, o1=0x4444, p2=0, o2=-1,
                          findRet1=1, findRet2=0, local1=0x123, local2=0x456),
    # dance 2 misses with some other pair: FALSE, m_link2Id sentinel kept
    'second-reject': dict(p1=0x1234, o1=0x5678, p2=0x9ABC, o2=0xDEF0,
                          findRet1=1, findRet2=0, local1=0x777, local2=0x888),
    # both dances miss with the absent pair: both ids INVALID_INDEX, TRUE
    'both-miss-absent': dict(p1=-1, o1=-2, p2=0, o2=-1,
                             findRet1=0, findRet2=0, local1=1, local2=2),
}
