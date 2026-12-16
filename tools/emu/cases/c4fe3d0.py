"""emu case 0x4FE3D0 CMessageEnterDialogMode::MarshalMessage(BYTE**, DWORD*).

All-EQUAL shape builder for the Marshal-with-share-dance codec family.

exe body (listing 0x4FE3D0-0x4FE4FA): pData/dwSize NULL -> UtilAssert
0x780C00 (line 0x285F) -- undriven.  Target share dance: GetShare
0x599A50(m_targetId this+4, byte ds:0x851873, &pObject stack, -1) retried
while rc == ds:0x851870 (SHARED) or ds:0x851871 (DENIED); rc !=
ds:0x85186C (SUCCESS) -> *dwSize = 0, `ret 8` (buffer untouched).
SUCCESS reads pObject->+0x62 (m_remotePlayerID) and +0x66
(m_remoteObjectID), ReleaseShare 0x599E70(id, byte, -1), *dwSize = 0xC,
STATICBUFFERSIZE ds:0x8ABE0C (image 16384 = ours' folded 0x4000) >= 0xC
assert (line 0x2874, undriven), then three direct dword stores
*pData[0..0xC]: player, remoteId, m_nPartyGold (this+0xC).  Final
cnt==*dwSize assert (line 0x2889) driven and passing in every set.

Fixture (c502B40 clone): g_pBaldurChitin -> fake chitin -> fake game; one
fake shared CGameObject carrying m_remotePlayerID/m_remoteObjectID (exe
literals +0x62/+0x66, ours live PDB offsets) handed to every successful
GetShare.  exe computes chitin->game and game+0x372C inline; ours calls
the real out-of-line GetObjectGame/GetObjectArray over the live PDB
offsets, so ours' game pointer is planted (0x372C - ours_array) higher
and both getters land on the SAME arena address.  The enum constants
(SHARED/DENIED/SUCCESS/THREAD_ASYNCH) need no plants -- c502B40's image
verification carries over.  ours writes the three wire dwords via
imported memcpy (call -> jmp [slot], inline_ok) where the exe stores
directly; the final buffer bytes compare in final_state either way.

Returns 'void'.  Sets: 'success' (one call, full buffer), 'retry-shared'
(rc=SHARED then SUCCESS, 2 calls), 'retry-denied' (two DENIED then
SUCCESS, 3 calls), 'target-fail' (rc=6 -> *dwSize=0 early ret, buffer
untouched), 'edge-ids' (full-width target id and object fields).
"""

import struct
from pathlib import Path

from layout import nested_offset, our_offsets

CHITIN_GLOBAL = 0x8CF6DC   # exe g_pBaldurChitin (.data)
CHITIN_GAME = 0x1C54       # exe CChitin+0x1C54 -> CInfGame
GAME_ARRAY = 0x372C        # exe CInfGame embedded CGameObjectArray
GETSHARE = 0x599A50        # exe CGameObjectArray::GetShare
RELEASESHARE = 0x599E70    # exe CGameObjectArray::ReleaseShare

CASE = {
    'name': 'CMessageEnterDialogMode::MarshalMessage',
    'short': 'EnterDialogMode::Marshal',
    'exe': 0x4FE3D0,
    'ours': 'CMessageEnterDialogMode::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageEnterDialogMode',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_nPartyGold'),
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


SETS = {
    'success': dict(targetId=3, rets=[0], wr=[True],
                    player=0x11223344, remoteId=0x55667788, gold=0x1234),
    'retry-shared': dict(targetId=11, rets=[4, 0], wr=[False, True],
                         player=7, remoteId=-9, gold=-1),
    'retry-denied': dict(targetId=0, rets=[5, 5, 0], wr=[False, False, True],
                         player=-0x80000000, remoteId=0x7FFFFFFF,
                         gold=0x80000000),
    'target-fail': dict(targetId=-1, rets=[6], wr=[False],
                        player=0, remoteId=0, gold=0xDEADBEEF),
    'edge-ids': dict(targetId=-0x80000000, rets=[0], wr=[True],
                     player=0xFFFFFFFF, remoteId=-2, gold=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    pp = blk_alloc(4)                       # BYTE** pData: points at buf
    buf = blk_alloc(0x20)
    pdw = blk_alloc(4)                      # DWORD* dwSize: sentinel
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x3800)
    obj = blk_alloc(0x80)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('pData', pp, 4, 'ref'), ('dwSize', pdw, 4, 'ref')])
    m.set_arg('pData', 0, struct.pack('<I', buf))
    m.set_arg('dwSize', 0, struct.pack('<I', 0xDEADBEEF))

    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['m_nPartyGold'], struct.pack('<I', inp['gold'] & 0xFFFFFFFF))

    if side == 'orig':
        a_game = CHITIN_GAME
        o_player, o_object = 0x62, 0x66
        game_ptr = game
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        a_game = our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        go = our_offsets(pdb, 'CGameObject')
        o_player = go['m_remotePlayerID'][0]
        o_object = go['m_remoteObjectID'][0]
        ours_array = nested_offset(pdb, 'CInfGame', ('m_cObjectArray',))
        game_ptr = game + (GAME_ARRAY - ours_array)
        # ours writes the wire through imported memcpy; the exe stores
        # directly (c502B40 rule).
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    m.uc.mem_write(a_gbc := addrs['gbc_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + a_game, struct.pack('<I', game_ptr))
    m.uc.mem_write(obj + o_player, struct.pack('<I', inp['player'] & 0xFFFFFFFF))
    m.uc.mem_write(obj + o_object, struct.pack('<I', inp['remoteId'] & 0xFFFFFFFF))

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
