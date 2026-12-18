"""0x57F8D0 CProjectileWhirlwind::AIUpdate (vtable 0x851444 slot 0x0C).

exe (objdump 0x57F8D0-0x57FF71):
  Time Stop gate (game +0x4B40/+0x4B44 vs m_id).
  m_bFinishing (+0x354) == 1: CSound::IsSoundPlaying 0x7A9AE0 on
  m_loopSound (+0x2F0) -> return while playing; else remove
  (RemoveFromArea vtbl+0x48, Delete 0x59A530, `call [vtbl]` with 1).
  leg (+0x2B2) <= 0: PickWanderPoint 0x5800E0 (sret, FALSE) ->
  m_targetPos, rand 0x7E8160 % 50 + 50 -> leg; else leg--.
  m_nLifetime (+0x2AE) <= 0 or tracker m_bDone (+0x2EA) == 1: the
  inlined CResHelper::SetResRef(CResRef("AFT_P23"), TRUE, TRUE) on
  m_loopSound (bLoading +0x2F4, pRes +0x2F8, cResRef +0x2FC; CResRef
  helpers run native, CRes::CancelRequest 0x77E370, CDimm::GetResObject
  0x786DF0 on g_pChitin(0x8CF6D8)+0x542, CRes::Request 0x77E610),
  SetFireForget(1) 0x7A8F60, SetChannel(15, m_pArea) 0x7AA4B0,
  Play(x, y, 0, 0) 0x7A9DB0, m_bFinishing = 1, field_1DE = 0; return.
  lifetime--; step; off area -> remove.
  LOS probe of the current cell every tick (cost FF or idx 8) -> X-major
  (|dx| >= |dy|): probe backing off x -- clear -> reverse x; else reverse
  y and re-probe on the cost alone -> reverse x.  Y-major: probe backing
  off y -- clear -> reverse y; else reverse x and re-probe (cost or idx
  8) -> reverse y.  Then next = 3 steps ahead: GetDirection 0x52A480 ->
  +0x1DC, m_targetPos = next, leg = rand % 50 + 50.
  Tracker Service (`call [[this+0x2BA]]`), m_sound SetCoordinates
  0x7AA5E0, within 32 x 24 of m_targetPos -> PickWanderPoint + new leg;
  base AIUpdate 0x578AB0.

Fixture: the c57d9f0 / c5808a0 pattern plus the sound / resource seams
above (every CSound `this` masked: m_sound / m_loopSound sit at drifted
offsets; the resource helper state is compared through the member map:
ours' nested offsets read live from the PDB).  rand is scripted per call.

Sets drive every arm listed above.

MEASURED (oracle emu, 2026-12-17): 39/39 EQUAL.
"""

import struct
from pathlib import Path

EXE_GCHITIN = 0x8CF6DC
EXE_GAME_IN_CHITIN = 0x1C54
EXE_TIMESTOP = 0x4B40
EXE_TIMESTOP_CASTER = 0x4B44
EXE_AREA_X = 0x54C
EXE_AREA_Y = 0x550
EXE_MAP = 0x2BA
EXE_GCHITIN0 = 0x8CF6D8
EXE_DIMM = 0x542
EXE_LOOP = 0x2F0

CASE = {
    'name': 'CProjectileWhirlwind::AIUpdate',
    'short': 'Whirlwind::AIUpdate',
    'exe': 0x57F8D0,
    'ours': 'CProjectileWhirlwind::AIUpdate',
    'convention': 'thiscall',
    'this_class': 'CProjectileWhirlwind',
    'this_size': 0x400,
    'members': ('m_id', 'm_pos', 'm_posZ', 'm_pArea', 'm_posExactX',
                'm_posExactY', 'm_deltaX', 'm_deltaY', 'm_targetPos',
                'm_terrainTable', 'm_nLifetime', 'm_nLegBudget', 'm_bFinishing',
                'm_nDirection', 'field_1DE', 'm_loopSound'),
    'field_mapped': True,
    'extra': {
        'del_orig': 0x59A530,
        'del_ours': ('map', '?Delete@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'los_orig': 0x547A00,
        'los_ours': ('map', '?GetLOSCost@CSearchBitmap@@QAEEABVCPoint@@PBEAAFE@Z'),
        'snd_orig': 0x7AA5E0,
        'snd_ours': ('map', '?SetCoordinates@CSound@@QAEXHHH@Z'),
        'dir_orig': 0x52A480,
        'dir_ours': ('map', '?GetDirection@CProjectile@@QAEFVCPoint@@@Z'),
        'pick_orig': 0x5800E0,
        'pick_ours': ('map', '?PickWanderPoint@CProjectileWhirlwind@@QAE?AVCPoint@@E@Z'),
        'rand_orig': 0x7E8160,
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'base_orig': 0x578AB0,
        'base_ours': ('map', '?AIUpdate@CProjectileSingleTarget@@UAEXXZ'),
        'playing_orig': 0x7A9AE0,
        'playing_ours': ('map', '?IsSoundPlaying@CSound@@QAEHXZ'),
        'ff_orig': 0x7A8F60,
        'ff_ours': ('map', '?SetFireForget@CSound@@QAEHH@Z'),
        'chan_orig': 0x7AA4B0,
        'chan_ours': ('map', '?SetChannel@CSound@@QAEHHI@Z'),
        'play_orig': 0x7A9DB0,
        'play_ours': ('map', '?Play@CSound@@QAEHHHHH@Z'),
        'getres_orig': 0x786DF0,
        'getres_ours': ('map', '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'cancel_orig': 0x77E370,
        'cancel_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'req_orig': 0x77E610,
        'req_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'svc_ours': ('map', '?Service@IcewindCProjectileTargetMap@@UAEXXZ'),
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gchitin0_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    p = struct.pack
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    vt = blk_alloc(0x100)
    mapvt = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    import g2
    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)     # g2 seam region ('other')
    g2.AUX_PTR[0] = g2.AUX_LO
    chitin = g2.aux_alloc(0x2000)
    game = g2.aux_alloc(0x10000)
    area = g2.aux_alloc(0x2000)
    chitin0 = g2.aux_alloc(0x2000)

    if side == 'orig':
        gchitin, gic = EXE_GCHITIN, EXE_GAME_IN_CHITIN
        ts, tsc = EXE_TIMESTOP, EXE_TIMESTOP_CASTER
        ax, ay = EXE_AREA_X, EXE_AREA_Y
        mapoff = EXE_MAP
        gchitin0, dimm = EXE_GCHITIN0, EXE_DIMM
        loop = EXE_LOOP
        hl, hp, hr = loop + 4, loop + 8, loop + 0xC
        done = EXE_MAP + 0x30
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        gchitin = addrs['gchitin_ours']
        gic = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        g = layout.our_offsets(pdb, 'CInfGame')
        ts, tsc = g['m_nTimeStop'][0], g['m_nTimeStopCaster'][0]
        ax = layout.nested_offset(pdb, 'CGameArea', ('m_cInfinity', 'nAreaX'))
        ay = layout.nested_offset(pdb, 'CGameArea', ('m_cInfinity', 'nAreaY'))
        mapoff = layout.nested_offset(pdb, 'CProjectileWhirlwind', ('m_targetMap',))
        done = layout.nested_offset(pdb, 'CProjectileWhirlwind', ('m_targetMap', 'm_bDone'))
        gchitin0 = addrs['gchitin0_ours']
        dimm = layout.our_offsets(pdb, 'CChitin')['cDimm'][0]
        hl = layout.nested_offset(pdb, 'CProjectileWhirlwind', ('m_loopSound', 'bLoading'))
        hp = layout.nested_offset(pdb, 'CProjectileWhirlwind', ('m_loopSound', 'pRes'))
        hr = layout.nested_offset(pdb, 'CProjectileWhirlwind', ('m_loopSound', 'cResRef'))
    assert ts + 8 <= 0x10000 and ax + 4 <= 0x2000 and ay + 4 <= 0x2000
    m.uc.mem_write(gchitin, p('<I', chitin))
    m.uc.mem_write(chitin + gic, p('<I', game))
    m.uc.mem_write(game + ts, p('<i', inp.get('ts', 0)))
    m.uc.mem_write(game + tsc, p('<i', inp.get('tsc', 0)))
    m.uc.mem_write(area + ax, p('<i', inp.get('areax', 2000)))
    m.uc.mem_write(area + ay, p('<i', inp.get('areay', 1500)))

    o = ctx['off'][side]
    m.set_this(o['m_id'], p('<I', 0x4242))
    m.set_this(o['m_pArea'], p('<I', area))
    m.set_this(o['m_pos'], p('<ii', inp['px'], inp['py']))
    m.set_this(o['m_posZ'], p('<i', inp.get('pz', 7)))
    m.set_this(o['m_posExactX'], p('<i', inp['ex']))
    m.set_this(o['m_posExactY'], p('<i', inp['ey']))
    m.set_this(o['m_deltaX'], p('<i', inp['dx']))
    m.set_this(o['m_deltaY'], p('<i', inp['dy']))
    m.set_this(o['m_targetPos'], p('<ii', inp['tx'], inp['ty']))
    m.uc.mem_write(gchitin0, p('<I', chitin0))
    assert dimm < 0x2000
    m.set_this(o['m_nLifetime'], p('<i', inp.get('life', 300)))
    m.set_this(o['m_nLegBudget'], p('<i', inp.get('leg', 20)))
    m.set_this(o['m_bFinishing'], p('<B', inp.get('fin', 0)))
    m.set_this(o['m_nDirection'], p('<h', 0x77))
    m.set_this(o['field_1DE'], p('<I', 1))
    m.set_this(done, p('<B', inp.get('done', 0)))
    m.set_this(hl, p('<I', inp.get('hl', 0)))
    m.set_this(hp, p('<I', inp.get('hp', 0)))
    m.set_this(hr, inp.get('hr', b'ARE_P23\0'))
    res = blk_alloc(0x60)

    for s in range(0, 0x100, 4):
        m.uc.mem_write(vt + s, p('<I', {0: STUB_PAGE + 0x400,
                                        0x48: STUB_PAGE + 0x480}.get(s, 0xDEADBEEF)))
    m.set_this(0, p('<I', vt))
    m.uc.mem_write(mapvt, p('<II', STUB_PAGE + 0x580, 0xDEADBEEF))
    m.set_this(mapoff, p('<I', mapvt))

    m.add_stub({'name': 'deleting dtor', 'kind': 'code',
                'addr': STUB_PAGE + 0x400, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'RemoveFromArea', 'kind': 'code',
                'addr': STUB_PAGE + 0x480, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectileWhirlwind::PickWanderPoint', 'kind': 'code',
                'addr': addrs['pick_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, None, 0xFF],
                'ret': 'arg0',
                'default': {'writes': [(0, [inp.get('wx', 444), inp.get('wy', 333)])]}})
    m.add_stub({'name': 'rand', 'kind': 'code',
                'addr': addrs['rand_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'rets': inp.get('rolls', [123, 4567])})
    m.add_stub({'name': 'CProjectileSingleTarget::AIUpdate', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CSound::IsSoundPlaying', 'kind': 'code',
                'addr': addrs['playing_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': inp.get('playing', 0)}})
    m.add_stub({'name': 'CSound::SetFireForget', 'kind': 'code',
                'addr': addrs['ff_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CSound::SetChannel', 'kind': 'code',
                'addr': addrs['chan_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CSound::Play', 'kind': 'code',
                'addr': addrs['play_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, None, None, None, None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CDimm::GetResObject', 'kind': 'code',
                'addr': addrs['getres_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [0, None, 0xFFFF, None],
                'arg_cstr': [False, True, False, False],
                'default': {'ret': res if inp.get('resok', True) else 0}})
    m.add_stub({'name': 'CRes::CancelRequest', 'kind': 'code',
                'addr': addrs['cancel_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CRes::Request', 'kind': 'code',
                'addr': addrs['req_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile::GetDirection', 'kind': 'code',
                'addr': addrs['dir_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 9}})
    svc = STUB_PAGE + 0x580 if side == 'orig' else addrs['svc_ours']
    m.add_stub({'name': 'IcewindCProjectileTargetMap::Service', 'kind': 'code',
                'addr': svc, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}})
    if side == 'ours':
        # an indirect call through the tracker's vptr lands here too
        m.add_stub({'name': 'IcewindCProjectileTargetMap::Service', 'kind': 'code',
                    'addr': STUB_PAGE + 0x580, 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObjectArray::Delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, 0xFF, None, None],
                'default': {'ret': inp.get('delrc', 0)}})
    m.add_stub({'name': 'CSearchBitmap::GetLOSCost', 'kind': 'code',
                'addr': addrs['los_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, None, None, 0xFF],
                # the terrain table pointer drifts with the layout: compare
                # the planted table CONTENT instead (m_terrainTable)
                'arg_cstr': [False, False, True, False, False],
                'rets': [c for c, _ in inp.get('los', [])],
                'rets_writes': [[(2, [(ix, 2)])] for _, ix in inp.get('los', [])]})
    m.add_stub({'name': 'CSound::SetCoordinates', 'kind': 'code',
                'addr': addrs['snd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game}})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['goa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game}})
    return m


def _s(**kw):
    # pos (100, 75): exact x 100<<10, y 100<<10 (y*3/4 -> 75); target far
    base = dict(px=100, py=75, ex=100 << 10, ey=100 << 10, dx=1 << 9,
                dy=1 << 9, tx=900, ty=700, los=[(OK, 0)])
    base.update(kw)
    return base


FF, OK = 0xFF, 0x05
XN = dict(dx=20 << 10, dy=3 << 10)        # x-major
YN = dict(dx=3 << 10, dy=20 << 10)        # y-major

SETS = {
    'timestop-frozen': _s(ts=1, tsc=0x9999),
    'timestop-own': _s(ts=1, tsc=0x4242),
    'finishing-playing': _s(fin=1, playing=1),
    'finishing-done-delete-ok': _s(fin=1),
    'finishing-done-delete-fail': _s(fin=1, delrc=2),
    'leg-spent-picks': _s(leg=0, rolls=[149, 7]),
    'leg-negative-picks': _s(leg=-5, rolls=[0x7FFF]),
    'lifetime0-aftermath': _s(life=0),
    'lifetime-neg-aftermath-res-missing': _s(life=-1, resok=False),
    'done-aftermath-cancel-loading': _s(done=1, hl=1, hp=0x12345678),
    'done-aftermath-same-ref': _s(done=1, hr=b'AFT_P23\0'),
    'done-aftermath-empty-ref': _s(done=1, hr=b'\0' * 8, hp=0x12345678, hl=1),
    'done-2-not-done': _s(done=2),
    'step-clear-base': _s(),
    'out-x-neg': _s(ex=10, dx=-(1 << 12)),
    'out-y-neg': _s(ey=10, dy=-(1 << 12)),
    'out-x-edge': _s(ex=1999 << 10, dx=1 << 10, areax=2000),
    'out-y-edge': _s(ey=(1500 * 4 // 3) << 10, dy=0, areay=1500),
    'x-probe-clear': _s(los=[(FF, 0), (OK, 0)], **XN),
    'x-idx8-probe-clear': _s(los=[(OK, 8), (OK, 0)], **XN),
    'x-probe-blocked-reprobe-clear': _s(los=[(FF, 0), (OK, 8), (OK, 0)], **XN),
    'x-probe-blocked-reprobe-ff': _s(los=[(FF, 0), (FF, 0), (FF, 0)], **XN),
    'x-probe-blocked-reprobe-idx8-only': _s(los=[(FF, 0), (FF, 0), (OK, 8)], **XN),
    'y-probe-clear': _s(los=[(FF, 0), (OK, 0)], **YN),
    'y-probe-blocked-reprobe-clear': _s(los=[(FF, 0), (FF, 0), (OK, 0)], **YN),
    'y-probe-blocked-reprobe-idx8': _s(los=[(FF, 0), (OK, 8), (OK, 8)], **YN),
    'y-probe-blocked-reprobe-ff': _s(los=[(FF, 0), (FF, 0), (FF, 0)], **YN),
    'tie-is-x-major': _s(los=[(FF, 0), (OK, 0)], dx=20 << 10, dy=-(20 << 10)),
    'neg-deltas': _s(los=[(FF, 0), (OK, 0)], dx=-(2 << 10), dy=-(20 << 10)),
    'arrive-center': _s(tx=100, ty=75, dx=0, dy=0, rolls=[77]),
    'arrive-x+31': _s(tx=131, ty=75, dx=0, dy=0),
    'miss-x+32': _s(tx=132, ty=75, dx=0, dy=0),
    'arrive-x-31': _s(tx=69, ty=75, dx=0, dy=0),
    'miss-x-32': _s(tx=68, ty=75, dx=0, dy=0),
    'arrive-y+23': _s(tx=100, ty=98, dx=0, dy=0),
    'miss-y+24': _s(tx=100, ty=99, dx=0, dy=0),
    'arrive-y-23': _s(tx=100, ty=52, dx=0, dy=0),
    'miss-y-24': _s(tx=100, ty=51, dx=0, dy=0),
    'bounce-then-arrive': _s(los=[(FF, 0), (OK, 0)], dx=1 << 9, dy=0,
                             tx=100, ty=75, rolls=[5, 6]),
}
