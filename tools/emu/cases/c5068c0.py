"""0x5068C0 CMessageSetForceActionPick::MarshalMessage emu case.

c5065d0 shape (SetDrawPoly::Marshal), 9-byte wire: the target
GetShare dance (retry while SHARED(4)/DENIED(5), anything else ->
fail arm), remotePlayerID and remoteObjectID read off the shared
target object (exe dwords at +0x62/+0x66, read BEFORE ReleaseShare
on both sides), ReleaseShare, *dwSize = 4+4+1 = 9, then the wire
stores (asm 0x5068C0 block)

    +0  PLAYER_ID m_remotePlayerID   (obj+0x62, dword)
    +4  LONG      m_remoteObjectID   (obj+0x66)
    +8  BOOLEAN   m_forceActionPick  (this+0xC, one raw byte)

closed by the never-firing cnt == *dwSize assert.  The dance fail arm
is *dwSize = 0 with the buffer untouched.  m_forceActionPick is
seeded as one 1-byte write at the live offset; the class sits AFTER
the SetDrawPoly pack(2) pop (src/CMessage.h:1286) so it is default
pack(4), this_size 0x10 -- the 'edges' set drives fap=0xFF to prove
the byte is copied raw, not booleanized, on both sides.

Three exe asserts stay silent under the planted state: the head
null-arg check (0x4513), the wire-cap check `cmp [0x8abe0c],9; jb`
(0x4528; file value 0x4000, always passes) and the tail cnt==dwSize
(0x453f) -- ours' STATICBUFFERSIZE folds to the same 0x4000
immediate, a kept shape divergence that never fires here.

ours reaches the array through its getters (inline mov chains in the
exe; stubbed inline_ok per the c4fe3d0 trick).  Returns 'void'.

Sets: 'success', 'retry-shared' (4,5 then 0), 'target-fail' (rc=6 ->
*dwSize=0, buffer untouched), 'all-zero', 'edges' (negative
player/remote ids, raw 0xFF byte).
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

O_TARGETID = 0x4           # exe CMessageSetForceActionPick::m_targetId
O_FAP = 0xC                # exe BOOLEAN m_forceActionPick (default pack)
OBJ_PLAYER = 0x62          # exe CGameObject::m_remotePlayerID
OBJ_REMOTE = 0x66          # exe CGameObject::m_remoteObjectID

CASE = {
    'name': 'CMessageSetForceActionPick::MarshalMessage',
    'short': 'SetForceActionPick::Marshal',
    'exe': 0x5068C0,
    'ours': 'CMessageSetForceActionPick::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSetForceActionPick',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_forceActionPick'),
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

# One GetShare dance: rets = per-call rc in call order (4=SHARED and
# 5=DENIED retry, 0=SUCCESS gate, anything else -> fail arm); wr says
# whether the object pointer lands in the &out slot per call.
SETS = {
    'success': dict(
        targetId=0x2A5, fap=1,
        rets=[0], wr=[(True,)],
        player=0x11223344, remoteId=0x55667788),
    'retry-shared': dict(
        targetId=11, fap=0,
        rets=[4, 5, 0], wr=[(False,), (False,), (True,)],
        player=7, remoteId=-9),
    'target-fail': dict(
        targetId=-1, fap=1,
        rets=[6], wr=[(False,)],
        player=0xDEADBEEF, remoteId=0xBAADF00D),
    'all-zero': dict(
        targetId=0, fap=0,
        rets=[0], wr=[(True,)],
        player=0, remoteId=0),
    'edges': dict(
        targetId=0x7FFFFFFF, fap=0xFF,
        rets=[4, 0], wr=[(False,), (True,)],
        player=-0x80000001 & 0xFFFFFFFF, remoteId=-1),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    pp = blk_alloc(4)                       # BYTE** pData: points at buf
    buf = blk_alloc(0x20)                   # 9 bytes written
    pdw = blk_alloc(4)                      # DWORD* dwSize: sentinel
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x3800)
    obj = blk_alloc(0x80)                   # shared target object
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('pData', pp, 4, 'ref'), ('dwSize', pdw, 4, 'ref')])
    m.set_arg('pData', 0, struct.pack('<I', buf))
    m.set_arg('dwSize', 0, struct.pack('<I', 0xDEADBEEF))

    if side == 'orig':
        o_target, o_fap = O_TARGETID, O_FAP
        o_player, o_remote = OBJ_PLAYER, OBJ_REMOTE
        assert OBJ_PLAYER == 0x62 and OBJ_REMOTE == 0x66
        assert O_FAP == 0xC
        a_game = CHITIN_GAME
        game_ptr = game
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        ro = our_offsets(pdb, 'CMessageSetForceActionPick')
        o_target = ro['m_targetId'][0]
        o_fap = ro['m_forceActionPick'][0]
        cgo = our_offsets(pdb, 'CGameObject')
        o_player = cgo['m_remotePlayerID'][0]
        o_remote = cgo['m_remoteObjectID'][0]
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
    m.set_this(o_target, struct.pack('<i', inp['targetId']))
    # the BOOLEAN m_forceActionPick seeded as one 1-byte write
    m.set_this(o_fap, struct.pack('<B', inp['fap']))
    m.uc.mem_write(obj + o_player,
                   struct.pack('<I', inp['player'] & 0xFFFFFFFF))
    m.uc.mem_write(obj + o_remote,
                   struct.pack('<I', inp['remoteId'] & 0xFFFFFFFF))

    # The GetShare dance.  The &pObject slot (stack slot 2) receives the
    # block on success-calls; the flags byte is masked (0 both sides);
    # the thread arg is -1 on both sides.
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
    # The head/tail asserts and the exe-only wire-cap assert (behind the
    # always-true [0x8abe0c] >= 9 check): unreachable with the planted
    # state, stubbed for a clean failure if a set drifts.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})
    return m
