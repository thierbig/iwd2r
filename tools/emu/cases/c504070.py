"""0x504070 CMessageRemoveItem::MarshalMessage emu case.

Drives the ten-byte wire build for the remove-item message: the target
GetShare dance (retry while SHARED/DENIED, gate bytes at 0x851870/71/6c
-- the raw-file .rdata table 00 01 02 03 04 05 06 00, verified identical
to ours' byte-for-byte), remotePlayerID/remoteObjectID copied from the
shared object (CGameObject+0x62/+0x66), ReleaseShare, then the buffer
fill -- the two ids plus WORD m_slot -- closed by
UTIL_ASSERT(*dwSize == 10).

Two exe-only bits are silent under the planted state: the head
null-arg asserts and the wire-cap check `cmp [0x8abe0c],0xa; jae` (file
value 0x4000, always passes) -- ours has no cap check, a kept
divergence that never fires here.  &out aliases the caller's pData
stack copy on the exe and the dwSize stack copy on ours (both 'STACK*'
tokens after normalization); the true pData/dwSize values survive in
ebp/ebx on the exe and in the preloaded ebx / [ebp+8] on ours.  ours
reaches the game/array through its getters (inline mov chains in the
exe; stubbed inline_ok per the c4fe3d0 trick, landing both sides on
game+0x372c).

Returns 'void'.  Sets: 'success', 'retry-shared', 'retry-denied'
(dance retries then SUCCESS), 'target-fail' (rc=6 -> *dwSize=0,
buffer untouched), 'all-zero'.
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

O_TARGETID = 0x4           # exe CMessageRemoveItem::m_targetId
O_SLOT = 0xC               # exe CMessageRemoveItem::m_slot (WORD)

CASE = {
    'name': 'CMessageRemoveItem::MarshalMessage',
    'short': 'RemoveItem::Marshal',
    'exe': 0x504070,
    'ours': 'CMessageRemoveItem::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageRemoveItem',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_slot'),
    'field_mapped': False,   # offsets already identical exe<->ours; read live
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

# One GetShare call per attempt: rets = per-call rc (4=SHARED and 5=DENIED
# retry, 0=SUCCESS gate, anything else -> fail arm); wr = whether the
# object pointer is written through the &pObject slot.
SETS = {
    'success': dict(
        targetId=0x2A5, slot=0x22, rets=[0], wr=[True],
        player=0x11223344, remoteId=0x55667788),
    'retry-shared': dict(
        targetId=11, slot=0xFFFE, rets=[4, 0], wr=[False, True],
        player=7, remoteId=-9),
    'retry-denied': dict(
        targetId=0x99, slot=0x7FFF, rets=[5, 5, 0], wr=[False, False, True],
        player=-0x80000000, remoteId=0x7FFFFFFF),
    'target-fail': dict(
        targetId=-1, slot=0x1234, rets=[6], wr=[False],
        player=0xDEADBEEF, remoteId=0xBAADF00D),
    'all-zero': dict(
        targetId=0, slot=0, rets=[0], wr=[True],
        player=0, remoteId=0),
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
        o_target, o_slot = O_TARGETID, O_SLOT
        a_game, o_player, o_object = CHITIN_GAME, 0x62, 0x66
        game_ptr = game
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        ro = our_offsets(pdb, 'CMessageRemoveItem')
        o_target = ro['m_targetId'][0]
        o_slot = ro['m_slot'][0]
        a_game = our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        go = our_offsets(pdb, 'CGameObject')
        o_player = go['m_remotePlayerID'][0]
        o_object = go['m_remoteObjectID'][0]
        ours_array = nested_offset(pdb, 'CInfGame', ('m_cObjectArray',))
        game_ptr = game + (GAME_ARRAY - ours_array)
        # ours reaches the array through its getters (inline mov chains in
        # the exe); stubbed so the chain lands on the same rarray address.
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
    m.set_this(o_slot, struct.pack('<H', inp['slot'] & 0xFFFF))
    m.uc.mem_write(obj + o_player, struct.pack('<I', inp['player'] & 0xFFFFFFFF))
    m.uc.mem_write(obj + o_object, struct.pack('<I', inp['remoteId'] & 0xFFFFFFFF))

    # Target GetShare dance.  The &pObject slot (stack slot 2) receives the
    # block on success-calls; the flags byte is masked (matches at 0 on
    # both sides); the thread arg is -1 on both sides.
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
    # The *dwSize==10 assert (exe 0x3beb) and the exe-only wire-cap assert
    # (0x3bd4, behind the always-true [0x8abe0c] >= 10 check): unreachable
    # with the planted state, stubbed for a clean failure if a set drifts.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})
    return m
