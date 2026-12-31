"""0x5808A0 CProjectileLightningBolt::AIUpdate (vtable 0x8513BC slot 0x0C).

exe (objdump 0x5808A0-0x580B2D):
  game = [[0x8CF6DC]+0x1C54]; [game+0x4B40] != 0 && [game+0x4B44] !=
  m_id (+0x5C) -> return (Time Stop).
  BYTE [this+0x2E2] (strike tracker m_bDone, map +0x2B2 / +0x30) == 1 ->
  remove: call [vtbl+0x48] (RemoveFromArea); Delete 0x59A530 (m_id,
  THREAD_ASYNCH, 0, -1) == SUCCESS -> call [vtbl+0] with 1; return.
  oldGrid = m_pos / (16, 12) (bytes 0x84D6A0/0x84D6A1);
  m_posExactX/Y (+0x9C/+0xA0) += m_deltaX/Y (+0xA4/+0xA8);
  m_pos.x = X >> 10 (WORD 0x85EB66); m_pos.y = (Y*3/4) >> 10 (signed).
  x<0 | y<0 | x >= area+0x54C | y >= area+0x550 -> remove.
  grid != oldGrid: GetLOSCost 0x547A00 on area+0x76C (&grid,
  this+0xD0, &idx, 0) == 0xFF (0x84D6A3) -> remove (idx unused).
  call [[this+0x2B2]] (tracker Service), CSound::SetCoordinates 0x7AA5E0
  on +0xEE (x, y, m_posZ).
  tx < x+32 && tx > x-32 && ty < y+24 && ty > y-24 (+0xC8/+0xCC) ->
  call [vtbl+0x70] (OnArrival); else call 0x578AB0 (base AIUpdate).

Fixture: fake this vtable (slots 0 / 0x48 / 0x70 to stubs, the same
slot indices on both sides), the tracker's own vptr pointed at a fake
vtable whose slot 0 is the Service stub (exe calls through it; ours
calls ?Service@IcewindCProjectileTargetMap direct, stubbed under the
same name), the G2 chitin -> game seam (exe literals; ours' CBaldurChitin
/ CInfGame offsets live from the PDB, accessors inline_ok), the area's
nAreaX/Y written at the exe literal offsets and at ours' live
CGameArea.m_cInfinity / CInfinity.nAreaX/Y.  The tracker's m_bDone is
the exe +0x2E2 and ours' live nested offset.  Masked: every callee
`this` that is an area/member sub-object pointer (its offset drifts by
design) and the stack out-pointers, except one: GetLOSCost's CPoint is a
stack temp on each side, so its address is 'STACK*' and its x/y dwords
are compared (arg_dwords). GetLOSCost's terrain-table pointer is compared
by content (arg_cstr over a planted 15-byte m_terrainTable pattern).
field_mapped for the this lane.

Sets drive every arm: Time Stop frozen / caster's own shot, tracker
done (Delete success / failure), each of the four bounds, a new cell
impassable / passable, the same cell, each of the four arrival edges
in and out, and negative deltas.

Second read (2026-12-29): the listing 0x5808A0-0x580B2D against the
source, start to end: same. The cell handed to GetLOSCost was masked
together with the other stack pointers (both sides wrote it, nothing
compared it): it is compared now, and the sets add the cell edge in x
(96 is cell 6, 95 is cell 5), a step down in x, a step in y only,
Delete's answer read as a byte (0x0100 is SUCCESS: cmp al @0x580903)
and GetLOSCost's as a byte (0x01FF is not impassable: cmp al @0x580A1D).
NOT TESTED: the out-index SHORT of GetLOSCost (masked; the exe never
reads it, 0x580A1D jumps over it), the bodies of the tracker's Service,
RemoveFromArea, OnArrival and the base tick (stubs), the x*3 overflow
of the exact y (lea @0x58097E wraps in both).

MEASURED (oracle emu, 2026-12-29): 31/31 EQUAL, 39/39 blocks.
"""

import struct
from pathlib import Path

EXE_GCHITIN = 0x8CF6DC
EXE_GAME_IN_CHITIN = 0x1C54
EXE_TIMESTOP = 0x4B40
EXE_TIMESTOP_CASTER = 0x4B44
EXE_AREA_X = 0x54C
EXE_AREA_Y = 0x550
EXE_DONE = 0x2E2
EXE_MAP = 0x2B2

CASE = {
    'name': 'CProjectileLightningBolt::AIUpdate',
    'short': 'LightningBolt::AIUpdate',
    'exe': 0x5808A0,
    'ours': 'CProjectileLightningBolt::AIUpdate',
    'convention': 'thiscall',
    'this_class': 'CProjectileLightningBolt',
    'this_size': 0x400,
    'members': ('m_id', 'm_pos', 'm_posZ', 'm_pArea', 'm_posExactX',
                'm_posExactY', 'm_deltaX', 'm_deltaY', 'm_targetPos',
                'm_terrainTable'),
    'field_mapped': True,
    'extra': {
        'del_orig': 0x59A530,
        'del_ours': ('map', '?Delete@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'los_orig': 0x547A00,
        'los_ours': ('map', '?GetLOSCost@CSearchBitmap@@QAEEABVCPoint@@PBEAAFE@Z'),
        'snd_orig': 0x7AA5E0,
        'snd_ours': ('map', '?SetCoordinates@CSound@@QAEXHHH@Z'),
        'base_orig': 0x578AB0,
        'base_ours': ('map', '?AIUpdate@CProjectileSingleTarget@@UAEXXZ'),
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
        done, mapoff = EXE_DONE, EXE_MAP
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        gchitin = addrs['gchitin_ours']
        gic = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        g = layout.our_offsets(pdb, 'CInfGame')
        ts, tsc = g['m_nTimeStop'][0], g['m_nTimeStopCaster'][0]
        ax = layout.nested_offset(pdb, 'CGameArea', ('m_cInfinity', 'nAreaX'))
        ay = layout.nested_offset(pdb, 'CGameArea', ('m_cInfinity', 'nAreaY'))
        mapoff = layout.nested_offset(pdb, 'CProjectileLightningBolt', ('m_targetMap',))
        done = layout.nested_offset(pdb, 'CProjectileLightningBolt', ('m_targetMap', 'm_bDone'))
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
    m.set_this(done, p('<B', inp.get('done', 0)))
    m.set_this(o['m_terrainTable'], b'TERRAINtable15!\0')

    for s in range(0, 0x100, 4):
        m.uc.mem_write(vt + s, p('<I', {0: STUB_PAGE + 0x400,
                                        0x48: STUB_PAGE + 0x480,
                                        0x70: STUB_PAGE + 0x500}.get(s, 0xDEADBEEF)))
    m.set_this(0, p('<I', vt))
    m.uc.mem_write(mapvt, p('<II', STUB_PAGE + 0x580, 0xDEADBEEF))
    m.set_this(mapoff, p('<I', mapvt))

    m.add_stub({'name': 'deleting dtor', 'kind': 'code',
                'addr': STUB_PAGE + 0x400, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'RemoveFromArea', 'kind': 'code',
                'addr': STUB_PAGE + 0x480, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'OnArrival', 'kind': 'code',
                'addr': STUB_PAGE + 0x500, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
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
                # the ptGrid temp lives on each side's own stack: its address
                # is 'STACK*', its x/y dwords are the claim (second read)
                'arg_dwords': {1: [0, 4]},
                'default': {'ret': inp.get('los', 0)}})
    m.add_stub({'name': 'CSound::SetCoordinates', 'kind': 'code',
                'addr': addrs['snd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectileSingleTarget::AIUpdate', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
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
    # pos (100, 75) exact: x 100<<10, y 100<<10 (y*3/4 -> 75); step stays
    # inside the same 16x12 cell by default
    base = dict(px=100, py=75, ex=100 << 10, ey=100 << 10, dx=1 << 9,
                dy=1 << 9, tx=900, ty=700)
    base.update(kw)
    return base


SETS = {
    'timestop-frozen': _s(ts=1, tsc=0x9999),
    'timestop-own-shot': _s(ts=1, tsc=0x4242),
    'done-delete-ok': _s(done=1),
    'done-delete-fail': _s(done=1, delrc=2),
    'done-2-not-done': _s(done=2),
    'same-cell-base-tick': _s(),
    'new-cell-impassable': _s(dx=20 << 10, los=0xFF),
    'new-cell-impassable-delfail': _s(dx=20 << 10, los=0xFF, delrc=2),
    'new-cell-passable': _s(dx=20 << 10, dy=-(20 << 10), los=0x05),
    'out-x-neg': _s(ex=10, dx=-(1 << 12)),
    'out-y-neg': _s(ey=10, dy=-(1 << 12)),
    'out-x-edge': _s(ex=1999 << 10, dx=1 << 10, areax=2000),
    'out-y-edge': _s(ey=(1500 * 4 // 3) << 10, dy=0, areay=1500),
    'in-x-edge-1': _s(ex=1998 << 10, dx=1 << 10, areax=2000),
    'arrive-center': _s(tx=100, ty=75, dx=0, dy=0),
    'arrive-x+31': _s(tx=131, ty=75, dx=0, dy=0),
    'miss-x+32': _s(tx=132, ty=75, dx=0, dy=0),
    'arrive-x-31': _s(tx=69, ty=75, dx=0, dy=0),
    'miss-x-32': _s(tx=68, ty=75, dx=0, dy=0),
    'arrive-y+23': _s(tx=100, ty=98, dx=0, dy=0),
    'miss-y+24': _s(tx=100, ty=99, dx=0, dy=0),
    'arrive-y-23': _s(tx=100, ty=52, dx=0, dy=0),
    'miss-y-24': _s(tx=100, ty=51, dx=0, dy=0),
    'neg-delta-rounding': _s(ex=(50 << 10) + 3, ey=-5, dx=-7, dy=-3,
                             px=50, py=0),
    # second read (2026-12-29): which cell is handed to GetLOSCost, and the
    # byte width of the two `al` compares
    'new-cell-x-down-impassable': _s(dx=-(20 << 10), los=0xFF),
    'new-cell-y-only-passable': _s(dy=20 << 10, los=0x05),
    'cell-edge-exact-96': _s(px=80, ex=80 << 10, dx=16 << 10, los=0x05),
    'cell-edge-inside-95': _s(px=80, ex=80 << 10, dx=(15 << 10) - 1,
                             los=0x05),
    'new-cell-los-high-garbage': _s(dx=20 << 10, los=0x1FF),
    'done-delete-ok-highbits': _s(done=1, delrc=0x100),
    'in-y-edge-minus-1': _s(ey=1999 << 10, dy=0, areay=1500),
}
