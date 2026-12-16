"""emu case 0x502B40 CMessageLoadDialog::MarshalMessage.

All-EQUAL row: ours' body is fully implemented (src/CMessage.cpp marker
0x502B40, asserts 14285 / 14308 / 14362) and the exe listing
(0x502B40-0x502D5A, no SEH frame) confirms the same share-lock dance,
the same wire order, and the same size computation.

exe body (fresh listing):

  - guards pData/dwSize NULL -> UtilAssert 0x780C00 (line 0x37CD=14285).
    Undriven: both arg slots are always valid here.
  - target dance: GetShare 0x599A50(m_targetId this+4, byte ds:0x851873,
    &out, -1) retried while the byte rc equals ds:0x851870 (SHARED) or
    ds:0x851871 (DENIED); rc != ds:0x85186C (SUCCESS) -> *dwSize = 0 and
    `ret 8` (early exit, no buffer writes).  SUCCESS reads out->+0x66
    (m_remoteObjectID) and out->+0x62 (m_remotePlayerID) into locals and
    ReleaseShares 0x599E70(id, byte, -1).  The ds addresses are the exe's
    CGameObjectArray enum const table in .data; image values equal ours'
    compiled constants (c4FD930 docstring verification carries over --
    SHARED=4 / DENIED=5 / SUCCESS=0 / THREAD_ASYNCH=0 / INVALID_INDEX
    dword 0x851878 = -1), so NO plants are needed on either side,
    including the talker-fail arm where the exe reads 0x851878 and ours
    writes its INVALID_INDEX constant.
  - *dwSize dead store 0xA (0x502C0D -- ours keeps the dead store too,
    src/CMessage.cpp NOTE) then m_sDialog.GetLength() + 0x12
    (0x502C16 `mov eax,[ecx-8]` over the planted CStringData header).
    STATICBUFFERSIZE ds:0x8ABE0C (image 16384 = ours' folded constant
    0x4000) is never approached -- UtilAssert 0x37E4=14308 undriven.
  - wire: remotePlayerID(4) remoteObjectID(4) nameLen(2, sign-extended
    cx store of [ptr-8]) name bytes (GetBuffer 0x7FCFFE with
    nMinBufLength = nDataLength -- no realloc on the planted header,
    nRefs 1 -- then inline rep movsd/movsb), then the talker dance
    (m_nTalkerId this+0x10): SUCCESS pair out->+0x62/+0x66 +
    ReleaseShare, failure pair (0, ds:0x851878); cnt != *dwSize ->
    UtilAssert 0x381A=14362 -- driven and passing in every set here.

Fixture (c4FD930 clone): g_pBaldurChitin -> fake chitin -> fake game
(exe literal chain ds:0x8CF6DC/+0x1C54, ours the live m_pObjectGame
offset, also 0x1C54 per the PDB); one fake shared CGameObject carrying
m_remotePlayerID/m_remoteObjectID (exe literals +0x62/+0x66, ours live
offsets -- identical values) handed to every successful GetShare by the
stub; one VC6 CStringData block (nRefs/nDataLength/nAllocLength + chars
+ NUL) planted for m_sDialog (this+0xC, both sides).  The CGameObjectArray
sits inside CInfGame: exe computes game+0x372C inline, ours calls the
real out-of-line CInfGame::GetObjectArray over the PDB offset 0x36F8
(0x34 below -- Bart-lane accepted divergence), so ours' game pointer is
planted 0x34 higher and both getters land on the SAME arena address.
GetShare/ReleaseShare are stubbed on BOTH sides (exe literals vs map
symbols); the per-call rets/rets_writes sequences shape each set's rc
pattern (rets_writes slot 2 is the &out stack arg -- stack args exclude
`this`).  ours' dynamic CRT imports memcpy (call -> jmp [slot]) vs the
exe's inline rep movs, so ours gets an inline_ok 'copy' IAT stub.

Sets: 'all-local' (both dances succeed, 4 calls, full wire, dwSize
0x12+4), 'retry-shared' (first rc=SHARED -> wait loop re-calls, 5
calls), 'target-fail' (rc=6 -> *dwSize=0 early ret, 1 call, buffer
untouched), 'talker-fail' (rc=6 on the second dance, 3 calls, the
talker wire pair is 0 / -1), 'empty-name' (nDataLength 0, dwSize 0x12,
zero-length copy, 4 calls).
"""

import struct
from pathlib import Path

from layout import nested_offset, our_offsets

CHITIN_GLOBAL = 0x8CF6DC   # exe g_pBaldurChitin (.data)
CHITIN_GAME = 0x1C54       # exe CChitin+0x1C54 -> CInfGame
GAME_ARRAY = 0x372C        # exe CInfGame embedded CGameObjectArray
GETSHARE = 0x599A50        # exe CGameObjectArray::GetShare
RELEASESHARE = 0x599E70    # exe CGameObjectArray::ReleaseShare

OBJ_PLAYER = 2
OBJ_OBJECT = 0x1234

_NAME = b'Sala'
_EMPTY = b''

CASE = {
    'name': 'CMessageLoadDialog::MarshalMessage',
    'short': 'MP wire marshal: share-locked target/talker dances + dialog '
             'name wire; ours fully implemented -> all-EQUAL',
    'exe': 0x502B40,
    'ours': ('map', '?MarshalMessage@CMessageLoadDialog@@UAEXPAPAEPAI@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessageLoadDialog',
    'this_size': 0x14,
    'members': ('m_targetId', 'm_sDialog', 'm_nTalkerId'),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'getshare_orig': GETSHARE,
        'release_orig': RELEASESHARE,
        'gbc_orig': CHITIN_GLOBAL,
        'gbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getshare_ours': ('map',
                          '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'release_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'memcpy_ours': ('import', 'memcpy'),
    },
}

_IDS = {'targetId': 3, 'talkerId': 11}

SETS = {
    'all-local': dict(_IDS, name=_NAME, rets=[0, 0], wr=[True, True]),
    'retry-shared': dict(_IDS, name=_NAME, rets=[4, 0, 0],
                         wr=[False, True, False, True]),
    'target-fail': dict(_IDS, name=_NAME, rets=[6], wr=[False]),
    'talker-fail': dict(_IDS, name=_NAME, rets=[0, 6], wr=[True, False]),
    'empty-name': dict(_IDS, name=_EMPTY, rets=[0, 0], wr=[True, True]),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x14)
    pp = blk_alloc(4)                       # BYTE** pData: points at buf
    buf = blk_alloc(0x40)
    pdw = blk_alloc(4)                      # DWORD* dwSize: sentinel
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x3800)
    obj = blk_alloc(0x80)
    name_d = blk_alloc(12 + len(inp['name']) + 1)   # CStringData for m_sDialog
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14,
                [('pData', pp, 4, 'ref'), ('dwSize', pdw, 4, 'ref')])
    m.set_arg('pData', 0, struct.pack('<I', buf))
    m.set_arg('dwSize', 0, struct.pack('<I', 0xDEADBEEF))

    # VC6 CStringData headers: [nRefs, nDataLength, nAllocLength] then
    # chars; ours' compat CString uses the identical shape (c4FD930
    # precedent -- GetBuffer 0x7FCFFE runs REAL code on this header).
    n = len(inp['name'])
    m.uc.mem_write(name_d, struct.pack('<iii', 1, n, n) + inp['name'] + b'\0')

    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['m_sDialog'], struct.pack('<I', name_d + 12))
    m.set_this(off['m_nTalkerId'], struct.pack('<i', inp['talkerId']))

    # the chitin -> game hop: exe literal chain, ours the live
    # m_pObjectGame offset.  Each side then computes its own array member
    # address from the game pointer (exe lea +0x372C inline, ours the real
    # GetObjectArray over the PDB offset) -- ours' member sits 0x34 lower,
    # so ours' game pointer is planted GAME_ARRAY - ours_off higher and
    # both getters land on the same arena address (see docstring).
    if side == 'orig':
        a_game = CHITIN_GAME
        a_gbc = addrs['gbc_orig']
        o_player, o_object = 0x62, 0x66
        game_ptr = game
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        a_game = our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        a_gbc = addrs['gbc_ours']
        go = our_offsets(pdb, 'CGameObject')
        o_player = go['m_remotePlayerID'][0]
        o_object = go['m_remoteObjectID'][0]
        ours_array = nested_offset(pdb, 'CInfGame', ('m_cObjectArray',))
        game_ptr = game + (GAME_ARRAY - ours_array)
        # ours' dynamic CRT imports memcpy (call -> jmp [slot]); vanilla's
        # static CRT inlines the name copy as rep movs (c4fd930 rule).
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    m.uc.mem_write(a_gbc, struct.pack('<I', chitin))
    m.uc.mem_write(chitin + a_game, struct.pack('<I', game_ptr))
    m.uc.mem_write(obj + o_player, struct.pack('<I', OBJ_PLAYER))
    m.uc.mem_write(obj + o_object, struct.pack('<I', OBJ_OBJECT))

    # every successful GetShare hands back the fake CGameObject; fails
    # write nothing (the out-param stack slot keeps its stale value, but
    # the fail arms never read it).
    rets_writes = [[(2, [obj])] if ok else [] for ok in inp['wr']]
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['getshare_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, None, None],
                'rets': inp['rets'], 'rets_writes': rets_writes})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['release_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})
    return m
