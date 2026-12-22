"""0x50F720 CMessageStaticStart::UnmarshalMessage emu case.

Wire decode (docs/evidence/50F720.md): remotePlayerID = dword @pData+3,
remoteObjectID = dword @pData+7, m_bStart = byte @pData+0xB (exe applies
the SPEC_MSG_HEADER_LENGTH live static [0x85E670] via movsx; ours reads
the CNetwork::SPEC_MSG_HEADER_LENGTH static — seeded 3 on both sides).
m_targetId comes from CGameRemoteObjectArray::Find (0x59B300, stubbed
both sides: it writes the &localObjectID out-param — stack slot 2 — and
returns the BOOL).  The GetObjectGame/GetRemoteObjectArray chain runs
natively on both sides over one planted game base carved so the remote
array lands at the same absolute address (c511f40 pad trick).

The Find branch is the row's substance: exe `cmp eax,1` at 0x50F779 with
the failure path at 0x50F79D returning FALSE WITHOUT storing m_targetId
or reading m_bStart.  'fail' set (findRet=0) drives exactly that path:
a pre-fix ours stores INVALID_INDEX and returns TRUE there.

Sets: 'ok'/'ok-alt' (Find=TRUE, two id/localId/bStart shapes),
'fail' (Find=FALSE).  m_targetId is planted 0xDEADBEEF and m_bStart 0x77
so a missed store / a wrong-path read is visible in the final state.
"""

import struct
from pathlib import Path

from layout import our_offsets

UTILASSERT = 0x780C00      # exe CUtil::UtilAssert
CHITIN_GAME_ORIG = 0x1C54  # CBaldurChitin -> CInfGame (exe constant)
GAME_RARRAY_ORIG = 0x375A  # embedded CGameRemoteObjectArray (exe constant)
SPEC_STATIC_ORIG = 0x85E670  # CNetwork::SPEC_MSG_HEADER_LENGTH (exe .data)

CASE = {
    'name': 'CMessageStaticStart::UnmarshalMessage',
    'short': 'StaticStart::Unmarshal',
    'exe': 0x50F720,
    'ours': 'CMessageStaticStart::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageStaticStart',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_bStart'),
    'field_mapped': True,
    'returns': 'u32',   # BOOL: TRUE on Find success, FALSE on Find failure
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
    'ok': dict(playerId=0x11, objectId=0x22, localId=0x1234,
               bStart=0x01, findRet=1),
    'ok-alt': dict(playerId=0x55AA, objectId=-2, localId=0x4567,
                   bStart=0x00, findRet=1),
    'fail': dict(playerId=0x33, objectId=0x44, localId=0xBAD0,
                 bStart=0x77, findRet=0),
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
    data = blk_alloc(0x20)                 # header @0..2, ids @3..0xA, flag @B
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)               # one base, carved per side
    rarray = game + 0x3800                 # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pData', data, 0x20, 'ref'), ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, pack('<I', 0xC))   # never read

    off = ctx['off'][side]
    m.set_this(off['m_targetId'], pack('<I', 0xDEADBEEF))  # store witness
    m.uc.mem_write(this + off['m_bStart'], pack('<B', 0x77))

    m.uc.mem_write(data + 0, b'\xC7\xC6\xC5')   # spec header, skipped
    m.uc.mem_write(data + 3, pack('<i', inp['playerId']))
    m.uc.mem_write(data + 7, pack('<i', inp['objectId']))
    m.uc.mem_write(data + 0xB, pack('<B', inp['bStart']))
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
