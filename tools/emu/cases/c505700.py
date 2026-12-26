"""0x505700 CMessageSetCommandPause::MarshalMessage emu case.

Drives the ten-byte wire build for the set-command-pause message (the
single-dance sibling of c506000/c505c00): the target GetShare dance
(retry while SHARED(4)/DENIED(5), anything else -> that dance's fail
arm), remotePlayerID/remoteObjectID read off the shared target object
(CGameObject+0x62/+0x66 on both sides, ours' offsets live), then
ReleaseShare, *dwSize = 4+4+2 = 10, and the wire stores

    +0  PLAYER_ID m_remotePlayerID   (obj+0x62)
    +4  LONG      m_remoteObjectID   (obj+0x66)
    +8  SHORT     m_commandPause     (this+0xC)

closed by the never-firing cnt == *dwSize assert.  The dance fail arm
is *dwSize = 0 with the buffer untouched (0x505763: mov eax,[esp+0x10];
pop esi; mov [eax],0 -- the byte pattern shared with c506000/c504070).

Two exe-only bits stay silent under the planted state: the head null-arg
assert and the wire-cap check `cmp [0x8abe0c],0xa; jb` (file value
0x4000, always passes) -- ours' STATICBUFFERSIZE folds to the same
0x4000 immediate, a kept shape divergence that never fires here.

ours reaches the array through its getters (inline mov chains in the
exe; stubbed inline_ok per the c4fe3d0 trick, landing both sides on
game+0x372c).  Returns 'void'.

Sets: 'success', 'retry-shared' (4 then 0), 'target-fail' (rc=6 ->
*dwSize=0, buffer untouched), 'all-zero', 'edges' (negative
player/remote ids, negative pause).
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

O_TARGETID = 0x4           # exe CMessageSetCommandPause::m_targetId
O_PAUSE = 0xC              # exe m_commandPause (SHORT)
OBJ_PLAYER = 0x62          # exe CGameObject::m_remotePlayerID
OBJ_REMOTE = 0x66          # exe CGameObject::m_remoteObjectID

CASE = {
    'name': 'CMessageSetCommandPause::MarshalMessage',
    'short': 'SetCommandPause::Marshal',
    'exe': 0x505700,
    'ours': 'CMessageSetCommandPause::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSetCommandPause',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_commandPause'),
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
        targetId=0x2A5, pause=0x1234,
        rets=[0], wr=[(True,)],
        player=0x11223344, remoteId=0x55667788),
    'retry-shared': dict(
        targetId=11, pause=-2,
        rets=[4, 5, 0], wr=[(False,), (False,), (True,)],
        player=7, remoteId=-9),
    'target-fail': dict(
        targetId=-1, pause=0x7FFF,
        rets=[6], wr=[(False,)],
        player=0xDEADBEEF, remoteId=0xBAADF00D),
    'all-zero': dict(
        targetId=0, pause=0,
        rets=[0], wr=[(True,)],
        player=0, remoteId=0),
    'edges': dict(
        targetId=0x7FFFFFFF, pause=-0x8000,
        rets=[4, 0], wr=[(False,), (True,)],
        player=-0x80000001 & 0xFFFFFFFF, remoteId=-1),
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
    obj = blk_alloc(0x80)                   # shared target object
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('pData', pp, 4, 'ref'), ('dwSize', pdw, 4, 'ref')])
    m.set_arg('pData', 0, struct.pack('<I', buf))
    m.set_arg('dwSize', 0, struct.pack('<I', 0xDEADBEEF))

    if side == 'orig':
        o_target, o_pause = O_TARGETID, O_PAUSE
        o_player, o_remote = OBJ_PLAYER, OBJ_REMOTE
        assert OBJ_PLAYER == 0x62 and OBJ_REMOTE == 0x66
        a_game = CHITIN_GAME
        game_ptr = game
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        ro = our_offsets(pdb, 'CMessageSetCommandPause')
        o_target = ro['m_targetId'][0]
        o_pause = ro['m_commandPause'][0]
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
    m.set_this(o_pause, struct.pack('<h', inp['pause']))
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
    # The *dwSize==10 assert (exe tail) and the exe-only wire-cap assert
    # (behind the always-true [0x8abe0c] >= 10 check): unreachable with
    # the planted state, stubbed for a clean failure if a set drifts.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})
    return m
