"""0x5134C0 CMessageFloatText::MarshalMessage(BYTE**, DWORD*).

    UTIL_ASSERT(pData != NULL && dwSize != NULL);      (never fires; 0x7226)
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
    *dwSize = 4 + 4 + 4 + 1;                           (=13, exe
                                                        `*param_2 = 0xd`)
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);          (0x723c; .data
                                                        0x8abe0c = 0x4000 --
                                                        the < arm is
                                                        unreachable)
    *(PLAYER_ID*)(*pData)    = remotePlayerID;         (buf +0)
    *(LONG*)(*pData + 4)     = remoteObjectID;         (buf +4)
    *(STRREF*)(*pData + 8)   = m_strRef;               (buf +8, FULL DWORD
                                                        from this+0xC)
    *(BOOLEAN*)(*pData + 12) = m_bSpell;               (buf +12, ONE BYTE --
                                                        exe `mov [..],al`
                                                        1-byte store; BOOLEAN
                                                        == BYTE here)
    UTIL_ASSERT(cnt == *dwSize);                       (0x7252; passes on
                                                        every reached path;
                                                        stubbed noreturn for
                                                        a clean DIFF if a set
                                                        drifts)

Shape-clone of c513270 (CMessage90::MarshalMessage, EQUAL there): the
single-dance GetShare stub, ours' inline_ok GetObjectGame/GetObjectArray
getters onto the carved game base, the noreturn UtilAssert.  Delta: the
wire payload is 13 bytes -- m_strRef (dword @ this+0xC) then m_bSpell
(BYTE @ this+0x10, exe decompile `*(undefined1 *)(*piVar3 + 0xc) =
*(undefined1 *)(in_ECX + 0x10)`), so *dwSize is 0xd and the byte width of
the m_bSpell store is pinned by the kept-write size in --verbose.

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
O_STRREF = 0xC             # exe CMessageFloatText::m_strRef
O_BSPELL = 0x10            # exe CMessageFloatText::m_bSpell
O_REMPLAYER = 0x62         # exe CGameObject::m_remotePlayerID
O_REMOBJ = 0x66            # exe CGameObject::m_remoteObjectID

CASE = {
    'name': 'CMessageFloatText::MarshalMessage',
    'short': 'MessageFloatText::Marshal',
    'exe': 0x5134C0,
    'ours': 'CMessageFloatText::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageFloatText',
    'this_size': 0x14,
    'members': ('m_targetId', 'm_strRef', 'm_bSpell'),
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
    buf = blk_alloc(0x20)                   # thirteen bytes written
    pdw = blk_alloc(4)                      # DWORD* dwSize: sentinel
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x3800)
    obj = blk_alloc(0x80)                   # the shared target object
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14,
                [('pData', pp, 4, 'ref'), ('dwSize', pdw, 4, 'ref')])
    m.set_arg('pData', 0, struct.pack('<I', buf))
    m.set_arg('dwSize', 0, struct.pack('<I', 0xDEADBEEF))

    if side == 'orig':
        o_target, o_strref, o_bspell = O_TARGET, O_STRREF, O_BSPELL
        o_remplayer, o_remobj = O_REMPLAYER, O_REMOBJ
        a_game = CHITIN_GAME
        game_ptr = game
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        ro = our_offsets(pdb, 'CMessageFloatText')
        o_target = ro['m_targetId'][0]
        o_strref = ro['m_strRef'][0]
        o_bspell = ro['m_bSpell'][0]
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
    m.set_this(o_strref, struct.pack('<i', inp['strref']))
    m.set_this(o_bspell, struct.pack('<B', inp['bspell']))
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
    # the always-true [0x8abe0c] >= 13 check: unreachable with the planted
    # state, stubbed for a clean failure if a set drifts.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})
    return m


SETS = {
    # success first try: buf = pid oid strRef bSpell, *dwSize = 13, one
    # ReleaseShare; the byte store at buf +12 leaves the rest of buf alone
    'success': dict(
        target=0x2A5, strref=-3600, bspell=1,
        rets=[0], wr=[True],
        player=0x11223344, remote=0x55667788),
    # two retries (SHARED then DENIED) before SUCCESS
    'retry': dict(
        target=11, strref=90, bspell=0,
        rets=[4, 5, 0], wr=[False, False, True],
        player=7, remote=-9),
    # GetShare fails: *dwSize = 0, early return, buf sentinel untouched,
    # no ReleaseShare at all, no tail assert
    'fail-early': dict(
        target=0x777, strref=0x7FFFFFFF, bspell=1,
        rets=[6], wr=[False],
        player=0xAAAA, remote=0xBBBB),
    # negative m_strRef pin: -2147483648 marshals as one full dword
    'strref-negative-dword': dict(
        target=-2, strref=-0x80000000, bspell=0xA5,
        rets=[0], wr=[True],
        player=-1, remote=-2),
}
