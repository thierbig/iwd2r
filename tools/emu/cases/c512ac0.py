"""0x512AC0 CMessage95::MarshalMessage(BYTE** pData, DWORD* dwSize).

    UTIL_ASSERT(pData != NULL && dwSize != NULL);      (never fires)
    dance 1: GetShare(m_link1Id, THREAD_ASYNCH, &pObject, INFINITE)
             retried while rc==SHARED(4)/DENIED(5)
    if rc != SUCCESS: *dwSize = 0; return;             (early arm -- buf
                                                        untouched, sentinel
                                                        survives, one
                                                        ReleaseShare-less
                                                        dance, no tail assert)
    remotePlayerID1 = pObject->m_remotePlayerID;       (CGameObject+0x62 exe,
    remoteObjectID1 = pObject->m_remoteObjectID;        ours live from PDB)
    ReleaseShare(m_link1Id, THREAD_ASYNCH, INFINITE);
    *dwSize = 4 + 4 + 4 + 4;                           (=16)
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);          (.data 0x8abe0c = 0x4000
                                                        on the exe -- the <
                                                        arm is unreachable;
                                                        ours constant-folds
                                                        0x4000, compiles out)
    *(PLAYER_ID*)(*pData)      = remotePlayerID1;      (buf +0)
    *(LONG*)(*pData + 4)       = remoteObjectID1;      (buf +4)
    dance 2: GetShare(m_link2Id, ...) same retry loop
    if rc == SUCCESS:
        ReleaseShare(m_link2Id, ...);
        *(PLAYER_ID*)(*pData + 8)  = remotePlayerID2;  (buf +8)
        *(LONG*)(*pData + 12)      = remoteObjectID2;  (buf +12)
    else:
        *(PLAYER_ID*)(*pData + 8)  = 0;                (no ReleaseShare on
        *(LONG*)(*pData + 12)      = INVALID_INDEX;     the fail arm; -1 on
                                                        both sides: exe reads
                                                        its [0x851878] image
                                                        default, ours its own
                                                        -- both verified -1)
    UTIL_ASSERT(*dwSize == 16);                        (passes on every
                                                        reached path; stubbed
                                                        noreturn for a clean
                                                        DIFF if a set drifts)

The c506000 two-dance shape: one GetShare stub per side carries both
dances via per-call rets/rets_writes (rc in call order; the &pObject
slot receives the dance's object block only on success-calls), and the
THREAD_ASYNCH flag byte is masked (both sides push it as a byte from a
register whose upper bits differ).  Ours reaches the array through real
GetObjectGame/GetObjectArray calls (exe inlines the mov chains), stubbed
inline_ok with the same carved game base both sides.

Returns 'void' -- `void MarshalMessage(BYTE**, DWORD*)`; EAX ignored.
"""

import struct
from pathlib import Path

from layout import nested_offset, our_offsets

CHITIN_GLOBAL = 0x8CF6DC   # exe g_pBaldurChitin (.data)
CHITIN_GAME = 0x1C54       # exe CChitin+0x1C54 -> CInfGame
GAME_ARRAY = 0x372C        # exe CInfGame embedded CGameObjectArray
GETSHARE = 0x599A50        # exe CGameObjectArray::GetShare
RELEASESHARE = 0x599E70    # exe CGameObjectArray::ReleaseShare
UTILASSERT = 0x780C00      # exe CUtil::UtilAssert

O_LINK1 = 0xC              # exe CMessage95::m_link1Id
O_LINK2 = 0x10             # exe CMessage95::m_link2Id
O_REMPLAYER = 0x62         # exe CGameObject::m_remotePlayerID
O_REMOBJ = 0x66            # exe CGameObject::m_remoteObjectID

CASE = {
    'name': 'CMessage95::MarshalMessage',
    'short': 'Message95::Marshal',
    'exe': 0x512AC0,
    'ours': 'CMessage95::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessage95',
    'this_size': 0x14,
    'members': ('m_link1Id', 'm_link2Id'),
    'field_mapped': False,   # offsets read live from the PDB
    'returns': 'void',
    'extra': {
        'getshare_orig': GETSHARE,
        'release_orig': RELEASESHARE,
        'assert_orig': UTILASSERT,
        'gbc_orig': CHITIN_GLOBAL,
        'gbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getshare_ours': ('map',
                          '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'release_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'getgame_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'getoarray_ours': ('map',
                           '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x14)
    pp = blk_alloc(4)                       # BYTE** pData: points at buf
    buf = blk_alloc(0x20)                   # sixteen bytes written
    pdw = blk_alloc(4)                      # DWORD* dwSize: sentinel
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x3800)
    obj = blk_alloc(0x80)                   # shared link1 object
    obj2 = blk_alloc(0x80)                  # shared link2 object
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14,
                [('pData', pp, 4, 'ref'), ('dwSize', pdw, 4, 'ref')])
    m.set_arg('pData', 0, struct.pack('<I', buf))
    m.set_arg('dwSize', 0, struct.pack('<I', 0xDEADBEEF))

    if side == 'orig':
        o_link1, o_link2 = O_LINK1, O_LINK2
        o_remplayer, o_remobj = O_REMPLAYER, O_REMOBJ
        a_game = CHITIN_GAME
        game_ptr = game
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        ro = our_offsets(pdb, 'CMessage95')
        o_link1 = ro['m_link1Id'][0]
        o_link2 = ro['m_link2Id'][0]
        go = our_offsets(pdb, 'CGameObject')
        o_remplayer = go['m_remotePlayerID'][0]
        o_remobj = go['m_remoteObjectID'][0]
        a_game = our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        ours_array = nested_offset(pdb, 'CInfGame', ('m_cObjectArray',))
        game_ptr = game + (GAME_ARRAY - ours_array)
        # ours reaches the array through its getters (inline mov chains in
        # the exe); stubbed so the chain lands on the same array address.
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['getgame_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game_ptr}})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['getoarray_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game + GAME_ARRAY}})
    m.uc.mem_write(addrs['gbc_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + a_game, struct.pack('<I', game_ptr))
    m.set_this(o_link1, struct.pack('<i', inp['link1']))
    m.set_this(o_link2, struct.pack('<i', inp['link2']))
    m.uc.mem_write(obj + o_remplayer, struct.pack('<I', inp['player1'] & 0xFFFFFFFF))
    m.uc.mem_write(obj + o_remobj, struct.pack('<I', inp['remote1'] & 0xFFFFFFFF))
    m.uc.mem_write(obj2 + o_remplayer, struct.pack('<I', inp['player2'] & 0xFFFFFFFF))
    m.uc.mem_write(obj2 + o_remobj, struct.pack('<I', inp['remote2'] & 0xFFFFFFFF))

    # Both GetShare dances.  The &pObject slot (stack slot 2) receives the
    # dance's block on success-calls; the flags byte is masked; INFINITE
    # is the same constant on both sides.
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['getshare_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, None, None],
                'rets': inp['rets'],
                'rets_writes': [[(2, [obj2 if is2 else obj])] if ok else []
                                for ok, is2 in inp['wr']]})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['release_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})
    # The *dwSize==16 tail assert and the exe-only wire-cap assert behind
    # the always-true [0x8abe0c] >= 16 check: unreachable with the planted
    # state, stubbed for a clean failure if a set drifts.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})
    return m


SETS = {
    # both dances succeed: buf = p1 r1 p2 r2, *dwSize = 16, two ReleaseShare
    'both-success': dict(
        link1=0x2A5, link2=0x3B7,
        rets=[0, 0], wr=[(True, 0), (True, 1)],
        player1=0x11223344, remote1=0x55667788,
        player2=0x1A2B3C4D, remote2=0x7F00EEDD),
    # each dance retries once (SHARED then DENIED) before SUCCESS
    'retry-both': dict(
        link1=11, link2=22,
        rets=[4, 0, 5, 0], wr=[(False, 0), (True, 0), (False, 1), (True, 1)],
        player1=7, remote1=-9,
        player2=0x33445566, remote2=0x11),
    # dance 1 success, dance 2 fails: buf +8/+12 = 0 / INVALID_INDEX (-1),
    # only one ReleaseShare, *dwSize still 16
    'link2-fail': dict(
        link1=0x99, link2=-1,
        rets=[0, 6], wr=[(True, 0), (False, 1)],
        player1=-0x80000000, remote1=0x7FFFFFFF,
        player2=0xDEAD, remote2=0xBEEF),
    # dance 1 fails: *dwSize = 0, early return, buf sentinel untouched,
    # no ReleaseShare at all, no tail assert
    'link1-fail-early': dict(
        link1=0x777, link2=0x888,
        rets=[6], wr=[(False, 0)],
        player1=0xAAAA, remote1=0xBBBB,
        player2=0xCCCC, remote2=0xDDDD),
    # all-ones/-1 fields through the success path (sign/width pin)
    'negative-fields': dict(
        link1=-2, link2=-3,
        rets=[0, 0], wr=[(True, 0), (True, 1)],
        player1=-1, remote1=-0x80000000,
        player2=0x7FFFFFFF, remote2=-2),
}
