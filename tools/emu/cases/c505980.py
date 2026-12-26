"""0x505980 CMessageSetCurrentActionId::MarshalMessage emu case.

Byte-for-byte the c505700 shape (SetCommandPause Marshal): single
GetShare dance (retry on 4/5, other nonzero -> *dwSize=0 fail arm),
remotePlayerID/remoteObjectID from the shared object (exe +0x62/+0x66,
ours live), ReleaseShare, *dwSize = 4+4+2 = 10, wire

    +0  PLAYER_ID   (obj+0x62)
    +4  LONG        (obj+0x66)
    +8  SHORT m_actionId (this+0xC)

cnt == *dwSize tail assert.  Exe-only bits stay silent: head null-arg
assert, wire-cap `cmp [0x8abe0c],0xa; jb` (file value 0x4000, always
passes; ours folds STATICBUFFERSIZE=0x4000 as an immediate -- kept
shape divergence, unreachable here).  Ours' GetObjectGame/
GetObjectArray stubbed inline_ok so both sides land on the same array.

Returns 'void'.  Sets: success, retry-shared (4,5 then 0),
target-fail (rc=6 -> *dwSize=0, buffer untouched), all-zero, edges.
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

O_TARGETID = 0x4           # exe CMessageSetCurrentActionId::m_targetId
O_ACTION = 0xC             # exe m_actionId (SHORT)
OBJ_PLAYER = 0x62          # exe CGameObject::m_remotePlayerID
OBJ_REMOTE = 0x66          # exe CGameObject::m_remoteObjectID

CASE = {
    'name': 'CMessageSetCurrentActionId::MarshalMessage',
    'short': 'SetCurrentActionId::Marshal',
    'exe': 0x505980,
    'ours': 'CMessageSetCurrentActionId::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSetCurrentActionId',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_actionId'),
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

SETS = {
    'success': dict(
        targetId=0x2A5, action=0x1234,
        rets=[0], wr=[(True,)],
        player=0x11223344, remoteId=0x55667788),
    'retry-shared': dict(
        targetId=11, action=-2,
        rets=[4, 5, 0], wr=[(False,), (False,), (True,)],
        player=7, remoteId=-9),
    'target-fail': dict(
        targetId=-1, action=0x7FFF,
        rets=[6], wr=[(False,)],
        player=0xDEADBEEF, remoteId=0xBAADF00D),
    'all-zero': dict(
        targetId=0, action=0,
        rets=[0], wr=[(True,)],
        player=0, remoteId=0),
    'edges': dict(
        targetId=0x7FFFFFFF, action=-0x8000,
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
        o_target, o_action = O_TARGETID, O_ACTION
        o_player, o_remote = OBJ_PLAYER, OBJ_REMOTE
        assert OBJ_PLAYER == 0x62 and OBJ_REMOTE == 0x66
        a_game = CHITIN_GAME
        game_ptr = game
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        ro = our_offsets(pdb, 'CMessageSetCurrentActionId')
        o_target = ro['m_targetId'][0]
        o_action = ro['m_actionId'][0]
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
    m.set_this(o_action, struct.pack('<h', inp['action']))
    m.uc.mem_write(obj + o_player,
                   struct.pack('<I', inp['player'] & 0xFFFFFFFF))
    m.uc.mem_write(obj + o_remote,
                   struct.pack('<I', inp['remoteId'] & 0xFFFFFFFF))

    # The GetShare dance (same scripting as c505700: rets in call order,
    # rets_writes lockstep; flags byte masked, thread arg -1).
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
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})
    return m
