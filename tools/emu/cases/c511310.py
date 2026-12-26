"""0x511310 CMessageVisualEffect::MarshalMessage(BYTE**, DWORD*).

    UTIL_ASSERT(pData != NULL && dwSize != NULL);      (never fires; 0x6ad3)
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
    *dwSize = 4 + 4 + 1 + 1;                           (=10, exe
                                                        `*param_2 = 10`)
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);          (0x6ae9; .data
                                                        0x8abe0c = 0x4000 --
                                                        the < arm is
                                                        unreachable)
    *(PLAYER_ID*)(*pData)    = remotePlayerID;         (buf +0)
    *(LONG*)(*pData + 4)     = remoteObjectID;         (buf +4)
    *(BYTE*)(*pData + 8)     = m_nEffectType;          (buf +8, ONE BYTE
                                                        from this+0xC -- exe
                                                        `mov dl,[esi+0xC]`
                                                        shape)
    *(BYTE*)(*pData + 9)     = m_nEffectProperty;      (buf +9, ONE BYTE
                                                        from this+0xD; buf
                                                        +0xA..+0xB keep the
                                                        sentinel)
    UTIL_ASSERT(cnt == *dwSize);                       (0x6b03; passes on
                                                        every reached path;
                                                        stubbed noreturn for
                                                        a clean DIFF if a set
                                                        drifts)

Shape-clone of c511040 (CMessageVisibilityMapMove::MarshalMessage, 4/4
EQUAL there): the single-dance GetShare stub, the masked flags bytes,
ours' inline_ok GetObjectGame/GetObjectArray getters onto the carved
game base, the noreturn UtilAssert.  Delta: TWO trailing message bytes
(BYTE m_nEffectType @ +0xC, BYTE m_nEffectProperty @ +0xD -- both
sides agree on the offsets), so the payload is 10 bytes and *dwSize
10, and buf +0xA..+0xB keep the 0xDEADBEEF sentinel -- the byte-width
pins are the two truncation sets.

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
O_EFFECTTYPE = 0xC         # exe CMessageVisualEffect::m_nEffectType
O_EFFECTPROP = 0xD         # exe CMessageVisualEffect::m_nEffectProperty
O_REMPLAYER = 0x62         # exe CGameObject::m_remotePlayerID
O_REMOBJ = 0x66            # exe CGameObject::m_remoteObjectID

CASE = {
    'name': 'CMessageVisualEffect::MarshalMessage',
    'short': 'VisualEffect::Marshal',
    'exe': 0x511310,
    'ours': 'CMessageVisualEffect::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageVisualEffect',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_nEffectType', 'm_nEffectProperty'),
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
    buf = blk_alloc(0x20)                   # ten bytes written
    pdw = blk_alloc(4)                      # DWORD* dwSize: sentinel
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x3800)
    obj = blk_alloc(0x80)                   # the shared target object
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('pData', pp, 4, 'ref'), ('dwSize', pdw, 4, 'ref')])
    m.set_arg('pData', 0, struct.pack('<I', buf))
    m.set_arg('dwSize', 0, struct.pack('<I', 0xDEADBEEF))

    if side == 'orig':
        o_target, o_efftype, o_effprop = O_TARGET, O_EFFECTTYPE, O_EFFECTPROP
        o_remplayer, o_remobj = O_REMPLAYER, O_REMOBJ
        a_game = CHITIN_GAME
        game_ptr = game
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        ro = our_offsets(pdb, 'CMessageVisualEffect')
        o_target = ro['m_targetId'][0]
        o_efftype = ro['m_nEffectType'][0]
        o_effprop = ro['m_nEffectProperty'][0]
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
    m.set_this(o_efftype, struct.pack('<B', inp['efftype'] & 0xFF))
    m.set_this(o_effprop, struct.pack('<B', inp['effprop'] & 0xFF))
    m.uc.mem_write(obj + o_remplayer,
                   struct.pack('<I', inp['player'] & 0xFFFFFFFF))
    m.uc.mem_write(obj + o_remobj,
                   struct.pack('<I', inp['remote'] & 0xFFFFFFFF))

    # One GetShare dance.  The &pObject slot (stack slot 2) receives the
    # object block on the success-call; the flags bytes are masked; INFINITE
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
    # the always-true [0x8abe0c] >= 10 check: unreachable with the planted
    # state, stubbed for a clean failure if a set drifts.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})
    return m


SETS = {
    # success first try: buf = pid oid typebyte propbyte, *dwSize = 10,
    # one ReleaseShare; buf +0xA..+0xB keep the sentinel (byte-width pin)
    'success': dict(
        target=0x2A5, efftype=0x1, effprop=0x7,
        rets=[0], wr=[True],
        player=0x11223344, remote=0x55667788),
    # two retries (SHARED then DENIED) before SUCCESS
    'retry': dict(
        target=11, efftype=0x2, effprop=0x3,
        rets=[4, 5, 0], wr=[False, False, True],
        player=7, remote=-9),
    # GetShare fails: *dwSize = 0, early return, buf sentinel untouched,
    # no ReleaseShare at all, no tail assert
    'fail-early': dict(
        target=0x777, efftype=0x0, effprop=0x0,
        rets=[6], wr=[False],
        player=0xAAAA, remote=0xBBBB),
    # BYTE truncation pins: 0x1FF -> 0xFF in buf +8 / +9 only
    'efftype-byte-trunc': dict(
        target=-2, efftype=0x1FF, effprop=0x7,
        rets=[0], wr=[True],
        player=-1, remote=-0x80000000),
    'effprop-byte-trunc': dict(
        target=-3, efftype=0x1, effprop=0x1FE,
        rets=[0], wr=[True],
        player=0xFFFFFFFE, remote=0x7FFFFFFF),
}
