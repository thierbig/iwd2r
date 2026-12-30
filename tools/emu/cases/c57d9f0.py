"""0x57D9F0 CProjectileReboundingBolt::AIUpdate (vtable 0x85101C slot 0x0C;
the exported CProjectileBAM::MoveUpdate name is stale).

exe (objdump 0x57D9F0-0x57E021):
  Time Stop gate (game +0x4B40/+0x4B44 vs m_id), 0x57DA18..0x57DA2C.
  m_nDuration (+0x2AE) == 0 -> remove (RemoveFromArea vtbl+0x48, Delete
  0x59A530, `call [vtbl]` with 1 on SUCCESS).  Else duration-- and
  m_animation (+0x192) `call [[ecx]]` (FrameAdvance).
  oldGrid; step (+0x9C/+0xA0 += +0xA4/+0xA8; x >> 10, (y*3/4) >> 10);
  off area (area +0x54C/+0x550) -> remove.
  new cell: GetLOSCost 0x547A00 (area+0x76C; &grid, +0xD0, &idx, 0) ==
  0xFF || idx == 8 -> bounce: m_nBounces (+0x2B2) > 0 -> --, <= 0 ->
  remove; |dx| >= |dy| (0x57DC4E): probe ((X-2dx)>>10)/16, y/12 --
  clear -> reverse x; blocked -> reverse y, re-probe (cost FF or idx 8)
  -> reverse x.  Else probe x/16, (((Y-2dy)*3/4)>>10)/12 -- clear ->
  reverse y; blocked -> reverse x, re-probe cost FF only (0x57DE8A) ->
  reverse y.  Then GetDirection 0x52A480 on the next step, stored to
  +0x1DC and m_targetPos (+0xC8/+0xCC).
  new cell (bounced or not) + m_bSparkle (+0xE2): operator new 0x7FC95B
  (0xCA), ctor 0x51AE40 (colour +0x9A, TYPE_SPARKLE, EXPLOSION_PUFFS),
  `call [vtbl+8]` AddToArea (pArea, &m_pos, m_posZ, LIST_FRONT).
  Every live tick: `call [[this+0x2B6]]` (tracker Service) and
  CSound::SetCoordinates 0x7AA5E0 on +0xEE.

Fixture: the c5808a0 pattern (fake this vtable, tracker vptr -> fake
Service slot, G2 seam in the aux region, area nAreaX/Y per side, LOS
terrain table compared by content) plus the c578ab0 sparkle pattern
(operator new returns a planted object whose vtable +8 is the AddToArea
stub; size arg masked: exe 0xCA, ours' sizeof differs -- the documented
c578ab0 divergence) and a fake m_animation whose slot 0 is the
FrameAdvance stub.  GetLOSCost is scripted per call (cost + the SHORT
table index written through its out-pointer).

Sets drive every arm listed above.

Second read (2026-12-30), listing 0x57D9F0-0x57E021 against
src/CProjectile.cpp:5726: same, store for store, call for call.  The CPoint
handed to GetLOSCost is a stack temp, so the calls compared only 'STACK*':
the probed cell was not compared at all.  arg_dwords now records its x and
y (and the m_pos given to AddToArea).  2 sets with negative steps were
added: the X-major probe lies ahead of the bolt (new cell 5/6, probe 7/6)
and the Y-major one too (probe 6/7, re-probe 6/5).
Not tested: the bodies of RemoveFromArea, GetLOSCost, GetDirection, the
sparkle's constructor and AddToArea, Service and SetCoordinates (stubs);
a failed new (0x57DF6E reads through NULL; ours throws).

MEASURED (oracle emu, 2026-12-17): 26/26 EQUAL (bounce sets EQUAL(state):
the write order differs -- after GetDirection ours stores m_nDirection
(+0x1DC) before m_targetPos.x (+0xC8), the exe after -- the final state is
identical).  2026-12-30: 28/28 EQUAL, 14 of 14 blocks.
"""

import struct
from pathlib import Path

EXE_GCHITIN = 0x8CF6DC
EXE_GAME_IN_CHITIN = 0x1C54
EXE_TIMESTOP = 0x4B40
EXE_TIMESTOP_CASTER = 0x4B44
EXE_AREA_X = 0x54C
EXE_AREA_Y = 0x550
EXE_MAP = 0x2B6

CASE = {
    'name': 'CProjectileReboundingBolt::AIUpdate',
    'short': 'ReboundingBolt::AIUpdate',
    'exe': 0x57D9F0,
    'ours': 'CProjectileReboundingBolt::AIUpdate',
    'convention': 'thiscall',
    'this_class': 'CProjectileReboundingBolt',
    'this_size': 0x400,
    'members': ('m_id', 'm_pos', 'm_posZ', 'm_pArea', 'm_posExactX',
                'm_posExactY', 'm_deltaX', 'm_deltaY', 'm_targetPos',
                'm_terrainTable', 'm_nDuration', 'm_nBounces', 'm_animation',
                'm_bSparkle', 'm_nSparkleColour', 'm_nDirection'),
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
        'ctor_orig': 0x51AE40,
        'ctor_ours': ('map', '??0CGameObject84D624@@QAE@GGG@Z'),
        'opnew_orig': 0x7FC95B,
        'opnew_ours': ('map', '??2@YAPAXI@Z'),
        'svc_ours': ('map', '?Service@IcewindCProjectileTargetMap@@UAEXXZ'),
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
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

    if side == 'orig':
        gchitin, gic = EXE_GCHITIN, EXE_GAME_IN_CHITIN
        ts, tsc = EXE_TIMESTOP, EXE_TIMESTOP_CASTER
        ax, ay = EXE_AREA_X, EXE_AREA_Y
        mapoff = EXE_MAP
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        gchitin = addrs['gchitin_ours']
        gic = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        g = layout.our_offsets(pdb, 'CInfGame')
        ts, tsc = g['m_nTimeStop'][0], g['m_nTimeStopCaster'][0]
        ax = layout.nested_offset(pdb, 'CGameArea', ('m_cInfinity', 'nAreaX'))
        ay = layout.nested_offset(pdb, 'CGameArea', ('m_cInfinity', 'nAreaY'))
        mapoff = layout.nested_offset(pdb, 'CProjectileReboundingBolt', ('m_targetMap',))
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
    m.set_this(o['m_nDuration'], p('<i', inp.get('dur', 30)))
    m.set_this(o['m_nBounces'], p('<i', inp.get('bounces', 3)))
    m.set_this(o['m_bSparkle'], p('<I', inp.get('sparkle', 0)))
    m.set_this(o['m_nSparkleColour'], p('<H', 3))
    m.set_this(o['m_nDirection'], p('<h', 0x77))
    ani = blk_alloc(0x10)
    anivt = blk_alloc(0x10)
    m.uc.mem_write(anivt, p('<I', STUB_PAGE + 0x600))
    m.uc.mem_write(ani, p('<I', anivt))
    m.set_this(o['m_animation'], p('<I', ani))
    sp = blk_alloc(0x100)
    spvt = blk_alloc(0x10)
    m.uc.mem_write(spvt + 8, p('<I', STUB_PAGE + 0x680))
    m.uc.mem_write(sp, p('<I', spvt))
    m.set_this(o['m_terrainTable'], b'TERRAINtable15!\0')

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
    m.add_stub({'name': 'CVidCell::FrameAdvance', 'kind': 'code',
                'addr': STUB_PAGE + 0x600, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {}})
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['opnew_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [0], 'default': {'ret': sp}})
    m.add_stub({'name': 'CGameObject84D624::CGameObject84D624', 'kind': 'code',
                'addr': addrs['ctor_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [None, 0xFFFF, 0xFFFF, 0xFFFF],
                'ret': 'ecx'})
    m.add_stub({'name': 'CGameObject84D624::AddToArea', 'kind': 'code',
                'addr': STUB_PAGE + 0x680, 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0, None, 0xFF],
                'arg_dwords': {2: [0, 4]},
                'default': {'ret': 1}})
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
                # the probed cell matters: record the CPoint's x and y
                # (a stack temp's address is only 'STACK*' otherwise)
                'arg_dwords': {1: [0, 4]},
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
    # pos (100, 75): exact x 100<<10, y 100<<10 (y*3/4 -> 75); the default
    # step stays inside the same 16x12 cell
    base = dict(px=100, py=75, ex=100 << 10, ey=100 << 10, dx=1 << 9,
                dy=1 << 9, tx=900, ty=700)
    base.update(kw)
    return base


FF, OK = 0xFF, 0x05
XN = dict(dx=20 << 10, dy=3 << 10)        # x-major, new cell (x 100 -> 120)
YN = dict(dx=3 << 10, dy=20 << 10)        # y-major, new cell (y 75 -> 90)

SETS = {
    'timestop-frozen': _s(ts=1, tsc=0x9999),
    'timestop-own-shot': _s(ts=1, tsc=0x4242),
    'duration0-delete-ok': _s(dur=0),
    'duration0-delete-fail': _s(dur=0, delrc=2),
    'same-cell': _s(),
    'same-cell-sparkle-skipped': _s(sparkle=1),
    'out-x-neg': _s(ex=10, dx=-(1 << 12)),
    'out-y-neg': _s(ey=10, dy=-(1 << 12)),
    'out-x-edge': _s(ex=1999 << 10, dx=1 << 10, areax=2000),
    'out-y-edge': _s(ey=(1500 * 4 // 3) << 10, dy=0, areay=1500),
    'new-cell-clear': _s(los=[(OK, 0)], **XN),
    'new-cell-clear-sparkle': _s(los=[(OK, 0)], sparkle=1, **XN),
    'last-bounce-removes': _s(los=[(FF, 0)], bounces=1, **XN),
    'last-bounce-delete-fail': _s(los=[(FF, 0)], bounces=1, delrc=2, **XN),
    'x-probe-clear': _s(los=[(FF, 0), (OK, 0)], **XN),
    'x-idx8-probe-clear-unbounded': _s(los=[(OK, 8), (OK, 0)], bounces=-1, **XN),
    'x-probe-blocked-reprobe-clear': _s(los=[(FF, 0), (FF, 0), (OK, 0)], **XN),
    'x-probe-idx8-reprobe-ff': _s(los=[(FF, 0), (OK, 8), (FF, 0)], **XN),
    'x-probe-blocked-reprobe-idx8': _s(los=[(FF, 0), (FF, 0), (OK, 8)],
                                       sparkle=1, **XN),
    'y-probe-clear': _s(los=[(FF, 0)] + [(OK, 0)], **YN),
    'y-probe-idx8-reprobe-clear': _s(los=[(FF, 0), (OK, 8), (OK, 0)], **YN),
    'y-probe-blocked-reprobe-ff': _s(los=[(FF, 0), (FF, 0), (FF, 0)], **YN),
    'y-probe-blocked-reprobe-idx8-only': _s(los=[(FF, 0), (FF, 0), (OK, 8)],
                                            sparkle=1, **YN),
    'tie-is-x-major': _s(los=[(FF, 0), (OK, 0)], dx=20 << 10, dy=-(20 << 10)),
    'neg-deltas-y-major': _s(los=[(FF, 0), (OK, 0)], dx=-(2 << 10),
                             dy=-(20 << 10)),
    'zero-bounces-unbounded': _s(los=[(FF, 0), (OK, 0)], bounces=0, **XN),
    # negative steps: the probe lies ahead of the bolt, not behind
    'x-probe-clear-negative': _s(los=[(FF, 0), (OK, 0)], dx=-(20 << 10),
                                 dy=-(3 << 10)),
    'y-probe-blocked-reprobe-negative': _s(los=[(FF, 0), (FF, 0), (FF, 0)],
                                           dx=-(3 << 10), dy=-(20 << 10)),
}
