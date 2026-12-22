"""0x5106F0 CMessageTriggerStatus::UnmarshalMessage emu case.

Wire decode (docs/evidence/5106F0.md): remotePlayerID = dword @pData+3,
remoteObjectID = dword @pData+7, then m_dwFlags (dword @pData+0xB ->
this+0xC), m_trapActivated (word @pData+0xF -> this+0x12) and
m_trapDetected (word @pData+0x11 -> this+0x10 -- note the reversed
store order vs the wire order).  m_targetId (+4) comes from
CGameRemoteObjectArray::Find (0x59B300, stubbed both sides: it writes
the &localObjectID out-param -- stack slot 2 -- and returns the BOOL);
on Find failure both sides store 0xFFFFFFFF (exe literal, ours
CGameObjectArray::INVALID_INDEX -- same value).

Like 0x50F980 the exe folds SPEC_MSG_HEADER_LENGTH inline (no
0x85E670 load in the decompile); ours still reads the
CNetwork::SPEC_MSG_HEADER_LENGTH static, seeded 3 on both sides.  The
GetObjectGame/GetRemoteObjectArray chain runs natively on both sides
over one planted game base carved so the remote array lands at the
same absolute address (c511f40 pad trick, as in c50f720/c50f980).
Per the source's NOTE the exe also drops the trailing dwSize guard --
both sides omit it.

Sets: 'ok'/'ok-alt' (Find=TRUE), 'fail' (Find=FALSE, witness survives),
'words-alt' (distinct trap words pinning the swapped store order).
m_targetId / m_dwFlags / m_trapDetected / m_trapActivated are planted
with poison so a missed or misplaced store is visible in the final
state.
"""

import struct
from pathlib import Path

from layout import our_offsets

UTILASSERT = 0x780C00      # exe CUtil::UtilAssert
CHITIN_GAME_ORIG = 0x1C54  # CBaldurChitin -> CInfGame (exe constant)
GAME_RARRAY_ORIG = 0x375A  # embedded CGameRemoteObjectArray (exe constant)
SPEC_STATIC_ORIG = 0x85E670  # CNetwork::SPEC_MSG_HEADER_LENGTH (exe .data)

CASE = {
    'name': 'CMessageTriggerStatus::UnmarshalMessage',
    'short': 'TriggerStatus::Unmarshal',
    'exe': 0x5106F0,
    'ours': 'CMessageTriggerStatus::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageTriggerStatus',
    'this_size': 0x14,
    'members': ('m_targetId', 'm_dwFlags', 'm_trapDetected',
                'm_trapActivated'),
    'field_mapped': True,
    'returns': 'u32',   # BOOL: always TRUE, Find picks the target store
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'find_orig': 0x59B300,
        'find_ours': ('map', '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
        'spec_orig': SPEC_STATIC_ORIG,
        'spec_ours': ('map', '?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB'),
        'assert_orig': UTILASSERT,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}

SETS = {
    'ok': dict(playerId=0x11, objectId=0x22, localId=0x1234, findRet=1,
               flags=0x11111111, act=0xAAAA, det=0xBBBB),
    'ok-alt': dict(playerId=0x55AA, objectId=-2, localId=0x4567,
                   findRet=1, flags=0x7F223344, act=0x0F0F, det=0xF0F0),
    'fail': dict(playerId=0x33, objectId=0x44, localId=0xBAD0, findRet=0,
                 flags=0x55555555, act=0x1212, det=0x3434),
    'words-alt': dict(playerId=0x77, objectId=0x88, localId=0x999,
                      findRet=1, flags=0xDEADBEEF, act=0x5A5A, det=0xA5A5),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_rarray = layout.our_offsets(
            pdb, 'CInfGame')['m_cRemoteObjectArray'][0]
    else:
        chitin_game, game_rarray = CHITIN_GAME_ORIG, GAME_RARRAY_ORIG

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    data = blk_alloc(0x20)                 # header @0..2, payload @3..0x12
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)               # one base, carved per side
    rarray = game + 0x3800                 # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pData', data, 0x20, 'ref'), ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, pack('<I', 0x13))  # never read (no trailing guard)

    off = ctx['off'][side]
    m.set_this(off['m_targetId'], pack('<I', 0xDEADBEEF))
    m.set_this(off['m_dwFlags'], pack('<I', 0xFEEDFACE))
    m.set_this(off['m_trapDetected'], pack('<H', 0xBEEF))
    m.set_this(off['m_trapActivated'], pack('<H', 0xF00D))

    m.uc.mem_write(data + 0, b'\xC7\xC6\xC5')   # spec header, skipped
    m.uc.mem_write(data + 3, pack('<i', inp['playerId']))
    m.uc.mem_write(data + 7, pack('<i', inp['objectId']))
    m.uc.mem_write(data + 0xB, pack('<I', inp['flags']))
    m.uc.mem_write(data + 0xF, pack('<H', inp['act']))
    m.uc.mem_write(data + 0x11, pack('<H', inp['det']))
    m.uc.mem_write(chitin + chitin_game, pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['spec_' + side], pack('<i', 3))

    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': {'writes': [(2, [inp['localId']])],
                            'ret': inp['findRet']}})
    # UtilAssert(line, file, expr, extra): contents differ between the
    # sides' strings/lines; the row's semantics are the termination
    # (unreached here: pData is never NULL).
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0],
                'noreturn': True, 'default': {'ret': 0}})
    return m
