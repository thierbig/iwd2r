"""0x50B120 CMessageSpawnPtSpawn::Run().

    do {
        rc = GetDeny(m_targetId, THREAD_ASYNCH, &pSpawning, INFINITE);
    } while (rc == SHARED || rc == DENIED);
    if (rc == SUCCESS) {
        if (pSpawning->GetObjectType() == 0x20)      // TYPE_SPAWNING,
            CGameSpawning::Spawn(&m_ptFacingTowards, 0);  // vtable byte 4
        ReleaseDeny(m_targetId, THREAD_ASYNCH, INFINITE);
    }

Exe body: GetDeny receiver [g_pBaldurChitin(0x8CF6DC)+0x1C54]+0x372C,
threadNum byte read from .data 0x851873 (THREAD_ASYNCH), loop vs
SHARED 0x851870 / DENIED 0x851871, SUCCESS vs 0x85186C, virtual
GetObjectType via [vtbl+4] (0x50B17F), Spawn at 0x50B190 with
lea ecx,[esi+0xC] = &m_ptFacingTowards, ReleaseDeny on SUCCESS only
(0x50B195-0x50B1B6).

Chassis is c4f8ca0 (CMessageAddEffect::Run, committed EQUAL): fake
vtable blob for the denied object, GetDeny rets-scripted through the
SHARED/DENIED arms, live .data enum probes both sides (SUCCESS=0,
SHARED=4, DENIED=5, THREAD_ASYNCH=0), inline_ok chitin walk stubs on
ours.  CGameSpawning::Spawn itself is stubbed symmetric (receiver =
fake blob, pt = &this+0xC, levels = 0) -- Spawn's body is Bart-lane
code the case must not exercise.

this is 0x14 (CMessage head + CPoint at 0xC).  Returns 'void'.
"""

import struct
from pathlib import Path

GAME_ARRAY_ORIG = 0x372C   # embedded CGameObjectArray (exe constant)
TYPE_SPAWNING = 0x20
THIS_SIZE = 0x14

CASE = {
    'name': 'CMessageSpawnPtSpawn::Run',
    'short': 'CMessageSpawnPtSpawn::Run',
    'exe': 0x50B120,
    'ours': 'CMessageSpawnPtSpawn::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageSpawnPtSpawn',
    'this_size': THIS_SIZE,
    'members': ('m_targetId', 'm_ptFacingTowards'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getdeny_orig': 0x599C70,
              'getdeny_ours': ('map',
                               '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'releasedeny_orig': 0x59A010,
              'releasedeny_ours': ('map',
                                   '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
              'spawn_orig': 0x4C9CE0,
              'spawn_ours': ('map', '?Spawn@CGameSpawning@@QAEXABVCPoint@@E@Z'),
              'success_orig': 0x85186C,
              'success_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
              'shared_orig': 0x851870,
              'shared_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
              'denied_orig': 0x851871,
              'denied_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
              'asynch_orig': 0x851873,
              'asynch_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
              'getobj_ours': ('map',
                              '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
              'getarr_ours': ('map',
                              '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_array = layout.our_offsets(
            pdb, 'CInfGame')['m_cObjectArray'][0]
        game_side = GAME_ARRAY_ORIG - game_array
    else:
        chitin_game, game_array = 0x1C54, GAME_ARRAY_ORIG
        game_side = 0
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(THIS_SIZE)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3730)
    pobj = blk_alloc(0x4A0)                 # fake CGameSpawning blob
    vt = blk_alloc(0x80)                    # fake vtable
    vt_gotype = blk_alloc(0x10)             # GetObjectType slot body
    game_side += game
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE, [])
    m.set_this(off(ctx, side, 'm_targetId'),
               struct.pack('<I', inp['targetId'] & 0xFFFFFFFF))
    m.set_this(off(ctx, side, 'm_ptFacingTowards'),
               struct.pack('<II', 0x2C2C, 0x2D2D))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(game_side + GAME_ARRAY_ORIG, struct.pack('<I', 0))
    m.uc.mem_write(pobj, struct.pack('<I', vt))
    m.uc.mem_write(vt + 4, struct.pack('<I', vt_gotype))   # slot 1: vtbl+4
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['getdeny_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'default': {'writes': [(2, [pobj])], 'ret': 0},
          # masks per c42dcf0: threadNum / ppObject -- exe &stack-local vs
          # ours arg-home garbage
          'arg_masks': [None, None, 0, 0, None]}
    if inp.get('deny'):
        gd['rets'] = list(inp['deny'])     # scripted: SHARED/DENIED arms
    m.add_stub(gd)
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['releasedeny_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None] * 4})
    m.add_stub({'name': 'CGameSpawning::Spawn', 'kind': 'code',
                'addr': addrs['spawn_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': vt_gotype, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['otype']}})
    # live asserts: enum constants read from each side's own .data
    for nm, want in (('success', 0), ('shared', 4), ('denied', 5),
                     ('asynch', 0)):
        got = bytes(m.uc.mem_read(addrs[nm + '_' + side], 1))
        assert got == bytes([want]), (side, nm, got.hex())
    if side == 'ours':
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['getobj_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game_side}})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['getarr_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game_side + game_array}})
    return m


def off(ctx, side, name):
    return ctx['off'][side][name]


SETS = {
    # hit + TYPE_SPAWNING: Spawn once, ReleaseDeny once
    'set1-spawn': dict(targetId=0x1234, otype=TYPE_SPAWNING, deny=[]),
    # hit + wrong type (not TYPE_SPAWNING): no Spawn, ReleaseDeny still runs
    'set2-wrong-type': dict(targetId=0x1234, otype=0x21, deny=[]),
    # DENIED arm then hit
    'set3-retry-denied': dict(targetId=-2, otype=TYPE_SPAWNING, deny=[5, 0]),
    # SHARED then DENIED then hit
    'set4-retry-both': dict(targetId=0x55, otype=TYPE_SPAWNING,
                            deny=[4, 5, 0]),
    # miss (rc 2): no GetObjectType, no Spawn, no ReleaseDeny
    'set5-miss': dict(targetId=0, otype=TYPE_SPAWNING, deny=[2]),
}
