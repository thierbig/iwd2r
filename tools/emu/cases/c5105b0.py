"""0x5105B0 CMessageTriggerStatus::MarshalMessage emu case.

CMessageTriggerStatus wire codec (docs/evidence/5105B0.md): the target
GetShare dance (retry while SHARED/DENIED), then on SUCCESS the shared
object's remotePlayerID/remoteObjectID are copied to the wire followed
by m_dwFlags/m_trapActivated/m_trapDetected, *dwSize = 0x10; any other
rc writes *dwSize = 0 and touches nothing.  Closes on UTIL_ASSERT(cnt
== *dwSize).

Seams: the exe inlines the g_pBaldurChitin -> GetObjectGame ->
GetObjectArray chain and reads its status constants as literals, so
ours walks the same chain through inline_ok getter stubs whose return
lands on the exe's inlined game+0x372C receiver (c4f7ae0 pad trick)
and the status bytes are seeded identically on both sides.  The exe
reloads CNetwork::STATICBUFFERSIZE from the dword global 0x8ABE0C
(ours: compile-time constant, planted orig-side only, c4f9fd0 rule).
UtilAssert is the noreturn tripwire (contents masked; c50ff30 rule).

Returns 'void'.  Sets: 'ok'/'ok-zero' (success, wire bytes +
*dwSize=0x10), 'retry-shared'/'retry-denied' (dance retries then
SUCCESS), 'fail' (rc=6 -> *dwSize=0, buffer untouched via the 0xBEEF
preseed), 'fail-index' (rc=BAD_INDEX=3, same arm).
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
STATICBUFFER = 0x8ABE0C    # exe CNetwork::STATICBUFFERSIZE dword global
EXE_SUC = 0x85186C         # CGameObjectArray::SUCCESS
EXE_SHR = 0x851870         # CGameObjectArray::SHARED
EXE_DEN = 0x851871         # CGameObjectArray::DENIED
EXE_TA = 0x851873          # CGameObjectArray::THREAD_ASYNCH

CASE = {
    'name': 'CMessageTriggerStatus::MarshalMessage',
    'short': 'TriggerStatus::Marshal',
    'exe': 0x5105B0,
    'ours': 'CMessageTriggerStatus::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageTriggerStatus',
    'this_size': 0x14,
    'members': ('m_targetId', 'm_dwFlags', 'm_trapDetected',
                'm_trapActivated'),
    'field_mapped': True,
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
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'suc_orig': EXE_SUC,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_orig': EXE_SHR,
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_orig': EXE_DEN,
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_orig': EXE_TA,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        # ours-only inline_ok seams (exe inlines the pointer chain)
        'og_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'oa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
    },
}

# GetShare rets = per-call rc; wr = whether the object pointer is written
# through the &pObject slot on that call.
SETS = {
    'ok': dict(
        targetId=0x2A5, rets=[0], wr=[True],
        player=0x11223344, remoteId=0x55667788,
        flags=0xBEEF0042, activated=7, detected=0x1024),
    'ok-zero': dict(
        targetId=0, rets=[0], wr=[True],
        player=0, remoteId=0,
        flags=0, activated=0, detected=0),
    'retry-shared': dict(
        targetId=11, rets=[4, 0], wr=[False, True],
        player=7, remoteId=-9,
        flags=0x80000001, activated=0x33, detected=0x7F),
    'retry-denied': dict(
        targetId=0x99, rets=[5, 5, 0], wr=[False, False, True],
        player=-0x80000000, remoteId=0x7FFFFFFF,
        flags=0x00FF00FF, activated=2, detected=1),
    'fail': dict(
        targetId=-1, rets=[6], wr=[False],
        player=0xDEAD0001, remoteId=0xDEAD0002,
        flags=0x13572468, activated=9, detected=8),
    'fail-index': dict(
        targetId=0x1234, rets=[3], wr=[False],
        player=0xDEAD0003, remoteId=0xDEAD0004,
        flags=0xCAFEBABE, activated=5, detected=6),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    pp = blk_alloc(4)                       # BYTE** pData: points at buf
    buf = blk_alloc(0x10)                   # wire buffer, 0xBEEF preseed
    pdw = blk_alloc(4)                      # DWORD* dwSize: sentinel
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x200)
    obj = blk_alloc(0x100)                  # shared target object
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pData', pp, 4, 'ref'), ('dwSize', pdw, 4, 'ref')])
    m.set_arg('pData', 0, pack('<I', buf))
    m.set_arg('dwSize', 0, pack('<I', 0xDEADBEEF))
    m.uc.mem_write(buf, b'\xEF\xBE' * 8)

    off = ctx['off'][side]
    m.set_this(off['m_targetId'], pack('<i', inp['targetId']))
    m.set_this(off['m_dwFlags'], pack('<I', inp['flags']))
    m.set_this(off['m_trapDetected'], pack('<H', inp['detected']))
    m.set_this(off['m_trapActivated'], pack('<H', inp['activated']))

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
        # ours' game pointer carries the pad so the stubbed GetObjectArray
        # return lands on the exe's inlined game+0x372C receiver
        game_ptr = game + (GAME_ARRAY - ours_array)
        # ours reaches the array through its getters (inline mov chains in
        # the exe); stubbed so the chain lands on the same rarray address.
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['og_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game_ptr}})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['oa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game + GAME_ARRAY}})
    m.uc.mem_write(addrs['gbc_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + a_game, pack('<I', game_ptr))
    m.uc.mem_write(obj + o_player, pack('<I', inp['player'] & 0xFFFFFFFF))
    m.uc.mem_write(obj + o_object, pack('<I', inp['remoteId'] & 0xFFFFFFFF))

    # status byte constants: the exe compares them as inlined literals,
    # ours reloads the statics -- seed both sides identically
    for nm, val in (('suc', 0), ('shr', 4), ('den', 5), ('ta', 0)):
        m.uc.mem_write(addrs[nm + '_' + side], bytes([val]))
    if side == 'orig':
        # exe reloads STATICBUFFERSIZE from its dword global (ours:
        # compile-time constant in CMessage.cpp, c4f9fd0 rule)
        m.uc.mem_write(STATICBUFFER, pack('<I', 0x4000))

    # GetShare(id, ta, &out, -1) on game+0x372C: the ta byte is masked
    # (BYTE param width), the &out slot differs per side and receives the
    # object via rets_writes (identical shape to c4f7ae0's dance)
    gsd = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
           'addr': addrs['getshare_' + side], 'conv': 'thiscall',
           'nargs': 4, 'pop': 16,
           'arg_masks': [None, None, 0xFF, 0, None],
           'default': {'writes': [(2, [obj])], 'ret': 0}}
    if inp['rets'] != [0] or not inp['wr'][0]:
        gsd['rets'] = list(inp['rets'])
        gsd['rets_writes'] = [[(2, [obj])] if ok else []
                              for ok in inp['wr']]
    m.add_stub(gsd)

    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['release_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})

    # UtilAssert(line, file, expr, extra): contents differ between the
    # sides' strings/lines; the row's semantics are the termination.
    # cdecl: callee pops nothing, the callers clean their own pushes
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0],
                'noreturn': True, 'default': {'ret': 0}})
    return m
