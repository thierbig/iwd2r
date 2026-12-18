"""0x57D700 CProjectileReboundingBolt::Fire (vtable 0x85101C slot 0x6C).

exe (objdump 0x57D700-0x57D9E9, ret 0x1C):
  [+0x72] m_sourceId = target (arg 3), [+0x76] m_targetId = INVALID
  (ds:0x851878), [+0xEA] m_pArea = pArea.
  GetShare(source) 0x599A50 -- miss: return.  GetSourcePosition 0x52A640
  (source, &launch, 1); ReleaseShare(source) 0x599E70.
  Add(&m_id, this) 0x59A0F0 -- fail: `call [vtbl+0]` with 1 (delete
  this), return.
  GetShare(m_sourceId) -- miss: return.  owner = obj->GetPos() (vtable
  +0x1C), owner.y = owner.y*4/3; ReleaseShare(m_sourceId).
  [+0x17C] = 1; AddToArea 0x4C7BE0 (pArea, &launch, nHeight, LIST byte);
  PlaySound 0x52A4E0 (m_fireSoundRef, m_loopFireSound, 0).
  [+0x9C] = launch.x << s; [+0xA0] = ((launch.y << s) << 2) / 3 (s = the
  WORD at 0x85EB66); [+0x1DC] = GetDirection 0x52A480 (targetPos).
  dx = tx - m_pos.x, dy = ty*4/3 - m_pos.y*4/3, |d| = ftol(sqrt + 0.5)
  (CRT 0x7E8034 / 0x7E812C, native here); 0 -> retry against the owner
  point; 0 again -> [+0x2AE] m_nDuration = 0, return.
  [+0xA4] = (dx << s) * (SHORT)[+0x70] / |d|; [+0xA8] likewise for dy.

Fixture (the c57f050 Sunray::Fire pattern): fake this vtable (slot 0 =
the deleting dtor stub), a fake shared object whose vtable +0x1C is the
GetPos stub, the G2 chitin -> game seam (exe literals; ours'
m_pObjectGame offset read live from the PDB, the GetObjectGame /
GetObjectArray accessors stubbed inline_ok on ours).  Stubbed + compared
both sides: GetShare (per-call rc script), ReleaseShare, Add,
GetSourcePosition (writes the launch point), GetPos, AddToArea,
PlaySound, GetDirection, the deleting dtor.  The array `this` and stack
out-pointers are masked.  field_mapped: ours' projectile members sit
at drifted offsets, reconciled through the member map.

Sets: a normal launch (+/- directions, speeds), the launch point on the
target (owner fallback), both distances zero (duration cleared), each
GetShare miss, the Add failure, and edge values.

MEASURED (oracle emu, 2026-12-17): 10/10 EQUAL(layout).
"""

import struct
from pathlib import Path

EXE_GCHITIN = 0x8CF6DC
EXE_GAME_IN_CHITIN = 0x1C54

CASE = {
    'name': 'CProjectileReboundingBolt::Fire',
    'short': 'ReboundingBolt::Fire',
    'exe': 0x57D700,
    'ours': 'CProjectileReboundingBolt::Fire',
    'convention': 'thiscall',
    'this_class': 'CProjectileReboundingBolt',
    'this_size': 0x400,
    'members': ('m_sourceId', 'm_targetId', 'm_pArea', 'm_id', 'm_pos',
                'm_speed', 'm_fireSoundRef', 'm_loopFireSound', 'field_17C',
                'm_posExactX', 'm_posExactY', 'm_deltaX', 'm_deltaY',
                'm_nDirection', 'm_nDuration'),
    'field_mapped': True,
    'extra': {
        'add_orig': 0x59A0F0,
        'add_ours': ('map', '?Add@CGameObjectArray@@QAEEPAHPAVCGameObject@@I@Z'),
        'ata_orig': 0x4C7BE0,
        'ata_ours': ('map', '?AddToArea@CGameObject@@UAEXPAVCGameArea@@ABVCPoint@@HE@Z'),
        'ps_orig': 0x52A4E0,
        'ps_ours': ('map', '?PlaySoundA@CProjectile@@QAEXVCResRef@@HH@Z'),
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'src_orig': 0x52A640,
        'src_ours': ('map', '?GetSourcePosition@CProjectile@@SAXHAAVCPoint@@E@Z'),
        'dir_orig': 0x52A480,
        'dir_ours': ('map', '?GetDirection@CProjectile@@QAEFVCPoint@@@Z'),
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
    area = blk_alloc(0x40)
    vt = blk_alloc(0x100)
    obj = blk_alloc(0x80)
    objvt = blk_alloc(0x40)
    cpt = blk_alloc(8)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x10)
    names = ('pArea', 'source', 'target', 'tx', 'ty', 'nHeight', 'nType')
    blks = [(n, blk_alloc(4), 4, 'val') for n in names]
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, blks)
    vals = dict(pArea=area, source=inp['source'], target=inp['target'],
                tx=inp['tx'], ty=inp['ty'], nHeight=inp['nHeight'],
                nType=inp['nType'])
    for n in names:
        m.set_arg(n, 0, p('<I', vals[n] & 0xFFFFFFFF))

    if side == 'orig':
        gchitin, gic = EXE_GCHITIN, EXE_GAME_IN_CHITIN
    else:
        import layout
        gchitin = addrs['gchitin_ours']
        gic = layout.our_offsets(Path(pe.path).with_suffix('.pdb'),
                                 'CBaldurChitin')['m_pObjectGame'][0]
    m.uc.mem_write(gchitin, p('<I', chitin))
    m.uc.mem_write(chitin + gic, p('<I', game))

    o = ctx['off'][side]
    m.set_this(o['m_id'], p('<I', 0x11111111))
    m.set_this(o['m_pos'], p('<ii', inp['mx'], inp['my']))
    m.set_this(o['m_speed'], p('<h', inp['speed']))
    m.set_this(o['m_fireSoundRef'], p('<8s', inp.get('snd', b'TRA_09B\0')))
    m.set_this(o['m_loopFireSound'], p('<I', inp.get('loop', 0)))
    m.set_this(o['m_nDuration'], p('<i', 60))
    for name in ('m_sourceId', 'm_targetId', 'm_pArea', 'm_posExactX',
                 'm_posExactY', 'm_deltaX', 'm_deltaY'):
        m.set_this(o[name], p('<I', 0xDEADBEEF))

    for s in range(0, 0x100, 4):
        m.uc.mem_write(vt + s, p('<I', STUB_PAGE + 0x400 if s == 0 else 0xDEADBEEF))
    m.set_this(0, p('<I', vt))
    m.uc.mem_write(objvt + 0x1C, p('<I', STUB_PAGE + 0x100))
    m.uc.mem_write(obj, p('<I', objvt))
    m.uc.mem_write(cpt, p('<ii', inp['ox'], inp['oy']))

    m.add_stub({'name': 'CProjectileReboundingBolt::~deleting', 'kind': 'code',
                'addr': STUB_PAGE + 0x400, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': STUB_PAGE + 0x100, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': cpt}})
    shares = inp.get('shares', [0, 0])
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['gs_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, 0xFF, 0, None],
                'rets': shares,
                'rets_writes': [[(2, [obj])] if c == 0 else [] for c in shares]})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, 0xFF, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObjectArray::Add', 'kind': 'code',
                'addr': addrs['add_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None],
                'default': {'ret': inp.get('addrc', 0)}})
    m.add_stub({'name': 'CProjectile::GetSourcePosition', 'kind': 'code',
                'addr': addrs['src_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0,
                'arg_masks': [None, None, 0xFF],
                'default': {'writes': [(1, [inp['lx'] & 0xFFFFFFFF,
                                            inp['ly'] & 0xFFFFFFFF])]}})
    m.add_stub({'name': 'CGameObject::AddToArea', 'kind': 'code',
                'addr': addrs['ata_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, None, None, 0xFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile::PlaySound', 'kind': 'code',
                'addr': addrs['ps_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile::GetDirection', 'kind': 'code',
                'addr': addrs['dir_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': inp.get('heading', 5)}})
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
    base = dict(source=0x1234, target=0x5678, tx=900, ty=600, nHeight=30,
                nType=207, lx=300, ly=240, mx=300, my=240, ox=310, oy=250,
                speed=20, heading=5, addrc=0, shares=[0, 0], loop=0)
    base.update(kw)
    return base


SETS = {
    'A-launch': _s(),
    'B-launch-neg': _s(tx=-100, ty=-50, mx=500, my=700, speed=40, heading=12,
                       loop=1),
    'C-launch-on-target-owner-fallback': _s(tx=300, ty=240, mx=300, my=240,
                                            ox=100, oy=90),
    # owner (300, 240) scales to y 320 == ty*4/3: both |d| are 0
    'D-both-zero-duration': _s(tx=300, ty=240, mx=300, my=240, ox=300,
                               oy=240),
    'E-first-share-miss': _s(shares=[2]),
    'F-second-share-miss': _s(shares=[0, 2]),
    'G-add-fail': _s(addrc=1),
    'H-edges': _s(source=0, target=-1, nHeight=0, nType=-1, speed=-3,
                  tx=0, ty=0, mx=1, my=1, lx=0, ly=0, snd=b'ABCDEFGH'),
    'I-big': _s(tx=30000, ty=20000, mx=10, my=10, lx=-7, ly=-9, speed=127),
    'J-rounding': _s(tx=301, ty=241, mx=300, my=240, speed=1),
}
