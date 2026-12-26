"""0x511040 CMessageVisibilityMapMove::MarshalMessage(BYTE**, DWORD*).

    UTIL_ASSERT(pData != NULL && dwSize != NULL);      (never fires; 0x69f7)
    GetShare(m_targetId, THREAD_ASYNCH, &pObject, INFINITE)
        retried while rc==SHARED(4)/DENIED(5)
    if rc != SUCCESS: *dwSize = 0; return;             (early arm -- buf
                                                        untouched, sentinel
                                                        survives, no
                                                        ReleaseShare, no
                                                        tail assert)
    remotePlayerID = pObject->m_remotePlayerID;        (CGameObject+0x62 exe,
    remoteObjectID = pObject->m_remoteObjectID;         ours live from PDB)
    ReleaseShare(m_targetId, THREAD_ASYNCH, INFINITE);
    *dwSize = 4 + 4 + 1;                               (=9, exe `*param_2 = 9`)
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);          (0x6a0c; .data
                                                        0x8abe0c = 0x4000 --
                                                        the < arm is
                                                        unreachable; ours
                                                        constant-folds 0x4000,
                                                        compiles out)
    *(PLAYER_ID*)(*pData)    = remotePlayerID;         (buf +0)
    *(LONG*)(*pData + 4)     = remoteObjectID;         (buf +4)
    *(BOOLEAN*)(*pData + 8)  = m_moveOntoList;         (buf +8, ONE BYTE
                                                        from this+0xC --
                                                        exe `mov [buf+8], cl`
                                                        style; buf +9..+11
                                                        keep the sentinel)
    UTIL_ASSERT(cnt == *dwSize);                       (0x6a23; passes on
                                                        every reached path;
                                                        stubbed noreturn for
                                                        a clean DIFF if a set
                                                        drifts)

Shape-clone of c510ba0 (CMessageUpdateReaction::MarshalMessage, 4/4
EQUAL there): the single-dance GetShare stub, the masked flag byte,
ours' inline_ok GetObjectGame/GetObjectArray getters onto the carved
game base, the noreturn UtilAssert.  Delta: the third wire write is a
BYTE (BOOLEAN m_moveOntoList), so the payload is 9 bytes and *dwSize 9,
and buf +9..+11 keep the 0xDEADBEEF sentinel -- the byte-width pin is
the m_moveOntoList truncation sets.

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

O_TARGET = 0x4             # exe CMessage::m_targetId
O_MOVEONTO = 0xC           # exe CMessageVisibilityMapMove::m_moveOntoList
O_REMPLAYER = 0x62         # exe CGameObject::m_remotePlayerID
O_REMOBJ = 0x66            # exe CGameObject::m_remoteObjectID

CASE = {
    'name': 'CMessageVisibilityMapMove::MarshalMessage',
    'short': 'VisibilityMapMove::Marshal',
    'exe': 0x511040,
    'ours': 'CMessageVisibilityMapMove::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageVisibilityMapMove',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_moveOntoList'),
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
    this = blk_alloc(0x10)
    pp = blk_alloc(4)                       # BYTE** pData: points at buf
    buf = blk_alloc(0x20)                   # nine bytes written
    pdw = blk_alloc(4)                      # DWORD* dwSize: sentinel
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x3800)
    obj = blk_alloc(0x80)                   # the shared target object
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('pData', pp, 4, 'ref'), ('dwSize', pdw, 4, 'ref')])
    m.set_arg('pData', 0, struct.pack('<I', buf))
    m.set_arg('dwSize', 0, struct.pack('<I', 0xDEADBEEF))

    if side == 'orig':
        o_target, o_moveonto = O_TARGET, O_MOVEONTO
        o_remplayer, o_remobj = O_REMPLAYER, O_REMOBJ
        a_game = CHITIN_GAME
        game_ptr = game
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        ro = our_offsets(pdb, 'CMessageVisibilityMapMove')
        o_target = ro['m_targetId'][0]
        o_moveonto = ro['m_moveOntoList'][0]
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
    m.set_this(o_target, struct.pack('<i', inp['target']))
    m.set_this(o_moveonto, struct.pack('<B', inp['moveonto'] & 0xFF))
    m.uc.mem_write(obj + o_remplayer,
                   struct.pack('<I', inp['player'] & 0xFFFFFFFF))
    m.uc.mem_write(obj + o_remobj,
                   struct.pack('<I', inp['remote'] & 0xFFFFFFFF))

    # One GetShare dance.  The &pObject slot (stack slot 2) receives the
    # object block on the success-call; the flags byte is masked; INFINITE
    # is the same constant on both sides.
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['getshare_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, None, None],
                'rets': inp['rets'],
                'rets_writes': [[(2, [obj])] if ok else []
                                for ok in inp['wr']]})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['release_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})
    # The cnt==*dwSize tail assert and the exe-only wire-cap assert behind
    # the always-true [0x8abe0c] >= 9 check: unreachable with the planted
    # state, stubbed for a clean failure if a set drifts.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})
    return m


SETS = {
    # success first try: buf = pid oid movebyte, *dwSize = 9, one
    # ReleaseShare; buf +9..+11 keep the sentinel (byte-width pin)
    'success': dict(
        target=0x2A5, moveonto=0x1,
        rets=[0], wr=[True],
        player=0x11223344, remote=0x55667788),
    # two retries (SHARED then DENIED) before SUCCESS
    'retry': dict(
        target=11, moveonto=0x1,
        rets=[4, 5, 0], wr=[False, False, True],
        player=7, remote=-9),
    # GetShare fails: *dwSize = 0, early return, buf sentinel untouched,
    # no ReleaseShare at all, no tail assert
    'fail-early': dict(
        target=0x777, moveonto=0x0,
        rets=[6], wr=[False],
        player=0xAAAA, remote=0xBBBB),
    # BOOLEAN byte truncation pin: 0x1FF -> 0xFF in buf +8 only
    'moveonto-byte-trunc': dict(
        target=-2, moveonto=0x1FF,
        rets=[0], wr=[True],
        player=-1, remote=-0x80000000),
}
