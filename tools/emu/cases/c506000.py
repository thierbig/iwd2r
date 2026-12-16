"""0x506000 CMessageSetDialogWait::MarshalMessage emu case.

Drives the twenty-byte wire build for the set-dialog-wait message: the
target GetShare dance (retry while SHARED/DENIED, gate bytes at
0x851870/71/6c -- the raw .rdata table, verified byte-for-byte like the
sibling cases), remotePlayerID/remoteObjectID copied from the shared
target object (CGameObject+0x62/+0x66), ReleaseShare, *dwSize = 0x14,
then a second identical dance on m_waitTarget whose object supplies
buffer +0xC/+0x10 -- closed by the never-firing *dwSize==0x14 assert.
Buffer layout: +0/+4 target player/remote, +8 m_wait (this+0xC),
+0xC/+0x10 wait-target player/remote.

The dance-2 fail arm falls back to (0, [0x851878]) -- the file constant
is 0xFFFFFFFF, verified raw, matching ours' hardcoded fallback -- and
skips the second ReleaseShare, exactly like ours.  The dance-1 fail arm
(0x506082) is byte-identical to the sibling 0x504070's (0x5040F2):
mov eax,[esp+0x10]; pop esi; mov dword ptr [eax],0 -> *dwSize = 0,
dwSize's pointed-to block, raw bytes 8b442410 5e c700000000 verified in
both functions (an earlier [esp+0xc] reading was a misdisassembly).

Two exe-only bits stay silent under the planted state: the head null-arg
asserts and the wire-cap check `cmp [0x8abe0c],0x14; jae` (file value
0x4000, always passes) -- ours has no cap check, a kept divergence that
never fires here.  &out aliases the caller's pData stack copy on both
sides (both 'STACK*' tokens after normalization).  ours reaches the
game/array through its getters (inline mov chains in the exe; stubbed
inline_ok per the c4fe3d0 trick, landing both sides on game+0x372c).

Returns 'void'.  Sets: 'success', 'retry-shared' (dance-1 retries then
SUCCESS), 'wait2-fail' (dance-2 rc=6 -> fallback 0/0xFFFFFFFF),
'target-fail' (dance-1 rc=6 -> *pData=NULL, dwSize and buffer
untouched), 'all-zero'.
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

O_TARGETID = 0x4           # exe CMessageSetDialogWait::m_targetId
O_WAIT = 0xC               # exe m_wait (LONG)
O_WAITTARGET = 0x10        # exe m_waitTarget (LONG)

CASE = {
    'name': 'CMessageSetDialogWait::MarshalMessage',
    'short': 'SetDialogWait::Marshal',
    'exe': 0x506000,
    'ours': 'CMessageSetDialogWait::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSetDialogWait',
    'this_size': 0x14,
    'members': ('m_targetId', 'm_wait', 'm_waitTarget'),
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

# Two GetShare dances share one stub: rets = per-call rc in call order
# (dance-1 attempts, then dance-2 attempts; 4=SHARED and 5=DENIED retry,
# 0=SUCCESS gate, anything else -> that dance's fail arm).  wr = per-call
# (ok, is_wait2) choosing whether the object pointer lands in the &out
# slot and which object it is.
SETS = {
    'success': dict(
        targetId=0x2A5, wait=0x12345678, waitTarget=0x3B7,
        rets=[0, 0], wr=[(True, 0), (True, 1)],
        player=0x11223344, remoteId=0x55667788,
        wplayer=0x1A2B3C4D, wremote=0x7F00EEDD),
    'retry-shared': dict(
        targetId=11, wait=-2, waitTarget=0x55,
        rets=[4, 0, 0], wr=[(False, 0), (True, 0), (True, 1)],
        player=7, remoteId=-9,
        wplayer=0x11, wremote=0x22),
    'wait2-fail': dict(
        targetId=0x99, wait=0x7F7F7F7F, waitTarget=-1,
        rets=[0, 6], wr=[(True, 0), (False, 1)],
        player=-0x80000000, remoteId=0x7FFFFFFF,
        wplayer=0xDEAD, wremote=0xBEEF),
    'target-fail': dict(
        targetId=-1, wait=0x40404040, waitTarget=0x66,
        rets=[6], wr=[(False, 0)],
        player=0xDEADBEEF, remoteId=0xBAADF00D,
        wplayer=1, wremote=2),
    'all-zero': dict(
        targetId=0, wait=0, waitTarget=0,
        rets=[0, 0], wr=[(True, 0), (True, 1)],
        player=0, remoteId=0, wplayer=0, wremote=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x14)
    pp = blk_alloc(4)                       # BYTE** pData: points at buf
    buf = blk_alloc(0x20)                   # twenty bytes written
    pdw = blk_alloc(4)                      # DWORD* dwSize: sentinel
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x3800)
    obj = blk_alloc(0x80)                   # shared target object
    obj2 = blk_alloc(0x80)                  # shared wait-target object
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14,
                [('pData', pp, 4, 'ref'), ('dwSize', pdw, 4, 'ref')])
    m.set_arg('pData', 0, struct.pack('<I', buf))
    m.set_arg('dwSize', 0, struct.pack('<I', 0xDEADBEEF))

    if side == 'orig':
        o_target, o_wait, o_wait2 = O_TARGETID, O_WAIT, O_WAITTARGET
        a_game = CHITIN_GAME
        game_ptr = game
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        ro = our_offsets(pdb, 'CMessageSetDialogWait')
        o_target = ro['m_targetId'][0]
        o_wait = ro['m_wait'][0]
        o_wait2 = ro['m_waitTarget'][0]
        a_game = our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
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
    m.set_this(o_wait, struct.pack('<i', inp['wait']))
    m.set_this(o_wait2, struct.pack('<i', inp['waitTarget']))
    m.uc.mem_write(obj + 0x62, struct.pack('<I', inp['player'] & 0xFFFFFFFF))
    m.uc.mem_write(obj + 0x66, struct.pack('<I', inp['remoteId'] & 0xFFFFFFFF))
    m.uc.mem_write(obj2 + 0x62, struct.pack('<I', inp['wplayer'] & 0xFFFFFFFF))
    m.uc.mem_write(obj2 + 0x66, struct.pack('<I', inp['wremote'] & 0xFFFFFFFF))

    # Both GetShare dances.  The &pObject slot (stack slot 2) receives the
    # block on success-calls; the flags byte is masked (matches at 0 on
    # both sides); the thread arg is -1 on both sides.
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
    # The *dwSize==0x14 assert (exe tail) and the exe-only wire-cap assert
    # (behind the always-true [0x8abe0c] >= 0x14 check): unreachable with
    # the planted state, stubbed for a clean failure if a set drifts.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})
    return m
