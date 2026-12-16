"""emu case 0x502D60 CMessageLoadDialog::UnmarshalMessage(BYTE*, DWORD).

All-EQUAL row: ours' body is fully implemented (src/CMessage.cpp marker
0x502D60, asserts 14390 / 14442) and the exe listing (0x502D60-0x502E9x,
SEH frame) confirms the same two remote-array Find dances, the same
FALSE arm, and the same cnt accounting.

exe body (fresh listing):

  - SEH prologue (0x818898 scope entry); pData NULL -> UtilAssert
    0x780C00 (line 0x3836=14390, cond 0x8ABEA4).  Undriven.
  - cnt = ds:[0x85E670] -- CNetwork::SPEC_MSG_HEADER_LENGTH is read at
    RUNTIME from memory on BOTH sides (exe image dword; ours' is an
    extern `static const INT` defined in CNetwork.cpp, a different TU,
    so no folding -- ours' .data holds the same 3).  Image value 3,
    verified by reading the PE; NO plants.  (c511F40 precedent: "own
    copy per side".)
  - wire: remotePlayerID(4)@cnt, remoteObjectID(4)@cnt+4 ->
    CGameRemoteObjectArray::Find 0x59B300(this = game+0x375A, ids,
    &localObjectID stack slot): hit -> m_targetId(+4) = localId, miss ->
    m_targetId = ds:[0x851878] (image INVALID_INDEX -1; ours writes its
    own constant -1 -- same image verification as c511F40).  SHORT len
    @cnt+8 (movsx), name @cnt+10: CString::CString(char*,int) 0x7FA7F5
    on a temp local, CString::operator= 0x7FCD07 into m_sDialog(+0xC),
    CString::~CString 0x7FCC1A -- the copy lives inside the stubbed
    ctor, so only the (STACK* wire ptr, len) arg pairs pin the layout
    (m_sDialog keeps its planted sentinel both sides).
  - talker wire: remotePlayerID(4)@cnt+10+len, remoteObjectID(4)@cnt+14
    +len -> Find #2 into the reused [esp+0x24] slot: hit -> m_nTalkerId
    (+0x10) = localId; miss -> `objId != INVALID || playerId != 0` ->
    return FALSE (xor eax,eax -- m_nTalkerId keeps its sentinel, kept
    writes show the absence), else m_nTalkerId = INVALID.
  - cnt(final) = 3 + 4+4+2+len+4+4 = 0x15+len; != dwSize -> UtilAssert
    0x386A=14442 (cond 0x8A7758) -- driven and passing; return TRUE.

  Vanilla oddity kept for the record: MarshalMessage (0x502B40, c502B40
  case) computes *dwSize = GetLength()+0x12 with NO header term, while
  Unmarshal expects 0x15+len -- the pair disagrees by 9; each case
  plants the dwSize its own side asserts against.

Fixture (c511F40 clone): g_pBaldurChitin -> fake chitin -> fake game;
one remote array carved at game+0x3800 for BOTH sides -- exe reaches it
inline via [game+0x375A], ours via the real out-of-line accessor over
the live PDB offsets, each side's game pointer planted at
rarray - its_own_offset so both land on the same arena address (ours'
m_pObjectGame/m_cRemoteObjectArray come from layout.our_offsets, never
seeds).  Find is stubbed both sides with per-call rets/rets_writes
(slot 2 = &out stack arg).  ours' ctor/assign/dtor codegen symmetry vs
vanilla's temp+assign+dtor is whatever the build emitted -- one-sided
stub remains are codegen shape (inline_ok), the assignment itself is
KEPT (compared args) both sides.

Sets: 'both-hit' (m_targetId=7, m_nTalkerId=11, TRUE), 'target-miss'
(INVALID target + full-width wire ids, hit talker), 'talker-zero-pair'
(miss with wire pair (0,-1) -> the else arm, m_nTalkerId=INVALID),
'talker-false-player' (miss, pair (0x55,-1) -> FALSE on playerId!=0),
'talker-false-object' (miss, pair (0,0x33) -> FALSE on objId!=INVALID),
'empty-name' (len 0, ctor(ptr,0), dwSize 0x15).
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54    # exe CChitin+0x1C54 -> CInfGame
GAME_RARRAY_ORIG = 0x375A    # exe CInfGame embedded remote array

CASE = {
    'name': 'CMessageLoadDialog::UnmarshalMessage',
    'short': 'MP wire unmarshal: two remote-array Find dances + dialog '
             'name; ours fully implemented -> all-EQUAL',
    'exe': 0x502D60,
    'ours': ('map', '?UnmarshalMessage@CMessageLoadDialog@@UAEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessageLoadDialog',
    'this_size': 0x14,
    'members': ('m_targetId', 'm_sDialog', 'm_nTalkerId'),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'find_orig': 0x59B300,
        'find_ours': ('map', '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
        'ctorptrlen_orig': 0x7FA7F5,
        'ctorptrlen_ours': ('map', '??0CString@@QAE@PBDH@Z'),
        'cstringassign_orig': 0x7FCD07,
        'cstringassign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'cstringdtor_orig': 0x7FCC1A,
        'cstringdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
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
    pdata = blk_alloc(0x40)
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)
    rarray = game + 0x3800               # carved array, fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14,
                [('pData', pdata, 0x40, 'ref'), ('dwSize', dwsize, 4, 'val')])

    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<I', 0xDEADBEEF))
    m.set_this(off['m_nTalkerId'], struct.pack('<I', 0xFEEDF00D))
    m.uc.mem_write(this + off['m_sDialog'], struct.pack('<I', 0x99999999))

    n = len(inp['name'])
    # dwSize planted to what this body itself asserts: 0x15 + len
    m.set_arg('dwSize', 0, struct.pack('<I', 0x15 + n))
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')       # spec header, skipped
    m.uc.mem_write(pdata + 3, struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['objectId']))
    m.uc.mem_write(pdata + 11, struct.pack('<h', n))
    m.uc.mem_write(pdata + 13, inp['name'])
    m.uc.mem_write(pdata + 13 + n, struct.pack('<i', inp['talkerPlayer']))
    m.uc.mem_write(pdata + 17 + n, struct.pack('<i', inp['talkerObject']))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'rets': inp['findRets'],
                'rets_writes': [[(2, [lid])] for lid in inp['localIds']]})
    m.add_stub({'name': 'CString::CString(char*,int)', 'kind': 'code',
                'addr': addrs['ctorptrlen_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                'addr': addrs['cstringassign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    return m


SETS = {
    'both-hit': dict(playerId=0xAAAA, objectId=0x3333, talkerPlayer=0x12,
                     talkerObject=0x77, name=b'AR10',
                     findRets=[1, 1], localIds=[7, 11]),
    'target-miss': dict(playerId=0x7FFFFFFF, objectId=-0x80000000,
                        talkerPlayer=-5, talkerObject=0x99, name=b'AR6104',
                        findRets=[0, 1], localIds=[-1, 5]),
    'talker-zero-pair': dict(playerId=1, objectId=2, talkerPlayer=0,
                             talkerObject=-1, name=b'AR30',
                             findRets=[1, 0], localIds=[9, -1]),
    'talker-false-player': dict(playerId=3, objectId=4, talkerPlayer=0x55,
                                talkerObject=-1, name=b'AR1000',
                                findRets=[1, 0], localIds=[9, -1]),
    'talker-false-object': dict(playerId=5, objectId=6, talkerPlayer=0,
                                talkerObject=0x33, name=b'AR4103',
                                findRets=[1, 0], localIds=[9, -1]),
    'empty-name': dict(playerId=-1, objectId=0, talkerPlayer=0x10,
                       talkerObject=0x20, name=b'',
                       findRets=[1, 1], localIds=[0, 0]),
}
