"""0x56F820 CProjectileArea::Fire(pArea, source, target, targetPos,
nHeight, nType) -- the area projectile's launch (evidence
docs/evidence/56F820.md).

Exe 0x56F820 (thiscall, ret 0x1c): nothing without pArea; stores
m_sourceId/m_targetId/m_pArea; GetShare(source, THREAD, &pSource, -1)
retried while SHARED/DENIED; non-SUCCESS returns. With a non-empty
m_effectList, GetDuration (vtable slot 0x8C) of the tail effect's
m_casterLevel byte (+0xC4). GetSourcePosition(m_sourceId, &ptStart, TRUE)
(0x52A640); if !m_bTravels ptStart = targetPos. Add(&m_id, this, -1):
non-SUCCESS deletes this (vtable slot 0, arg 1), ReleaseShare(source),
returns. Otherwise DetermineHeight(pSource) (0x529F40), AddToArea(pArea,
&ptStart, height, LIST_FRONT), PlaySound(m_fireSoundRef,
m_loopFireSound, FALSE); m_targetPos = targetPos, m_pos = ptStart,
m_posExactX = ptStart.x<<10, m_posExactY = (ptStart.y<<12)/3; dx =
targetPos.x-ptStart.x, dy = (targetPos.y*4)/3-(ptStart.y*4)/3;
distance = sqrt(dx^2+dy^2)+0.5 truncated; 0 -> OnArrival (vtable slot
0x70); else m_deltaX=(dx<<10)*m_speed/dist, m_deltaY=(dy<<10)*m_speed/
dist, m_nDirection = GetDirection(targetPos) (0x52A480); ReleaseShare
(source).

Ours (src/CProjectileArea.cpp:130) is the same body at the +C/+1E drift;
field_map bridges every member. Fixture: fake this vtable (slot 0
deleting dtor, 0x70 OnArrival, 0x8C GetDuration), G2 seam with exe inline
chain and ours GetObjectGame/GetObjectArray inline_ok stubs, fake source
object pointer. All calls compared: GetShare (writes pSource into &out;
optional retry script), ReleaseShare, GetSourcePosition (writes fixture
ptStart), Add, DetermineHeight, AddToArea (stack point masked), PlaySound,
GetDuration, GetDirection, OnArrival, deleting dtor; member-arg pointers
masked only for the array this and stack out-pointers. returns 'void'.
"""

import struct
from pathlib import Path

EXE_OFF = {'gchitin': 0x8CF6DC, 'game_in_chitin': 0x1C54}
OURS_OFF = {}

CASE = {
    'name': 'CProjectileArea::Fire',
    'short': 'ProjectileArea::fire',
    'exe': 0x56F820,
    'ours': ('map', '?Fire@CProjectileArea@@UAEXPAVCGameArea@@HHVCPoint@@HF@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectileArea',
    'this_size': 0x700,
    'members': ('m_sourceId', 'm_targetId', 'm_pArea', 'm_effectList',
                'm_nDuration', 'm_bTravels', 'm_id', 'm_targetPos',
                'm_pos', 'm_posExactX', 'm_posExactY', 'm_speed',
                'm_deltaX', 'm_deltaY', 'm_nDirection',
                'm_fireSoundRef', 'm_loopFireSound'),
    'field_mapped': True,
    'extra': {
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'add_orig': 0x59A0F0,
        'add_ours': ('map', '?Add@CGameObjectArray@@QAEEPAHPAVCGameObject@@I@Z'),
        'gsp_orig': 0x52A640,
        'gsp_ours': ('map', '?GetSourcePosition@CProjectile@@SAXHAAVCPoint@@E@Z'),
        'ata_orig': 0x4C7BE0,
        'ata_ours': ('map', '?AddToArea@CGameObject@@UAEXPAVCGameArea@@ABVCPoint@@HE@Z'),
        'ps_orig': 0x52A4E0,
        'ps_ours': ('map', '?PlaySoundA@CProjectile@@QAEXVCResRef@@HH@Z'),
        'dh_orig': 0x529F40,
        'dh_ours': ('map', '?DetermineHeight@CProjectile@@QAEHPAVCGameSprite@@@Z'),
        'gd_orig': 0x52A480,
        'gd_ours': ('map', '?GetDirection@CProjectile@@QAEFVCPoint@@@Z'),
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    area = blk_alloc(0x40)
    vt = blk_alloc(0x100)
    psource = blk_alloc(0x40)
    effnode = blk_alloc(0x10)
    effobj = blk_alloc(0xD0)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x10)
    aarea = blk_alloc(4)
    asrc = blk_alloc(4)
    atgt = blk_alloc(4)
    ax = blk_alloc(4)
    ay = blk_alloc(4)
    ah = blk_alloc(4)
    an = blk_alloc(4)
    p = struct.pack
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pArea', aarea, 4, 'val'), ('source', asrc, 4, 'val'),
                 ('target', atgt, 4, 'val'), ('tx', ax, 4, 'val'),
                 ('ty', ay, 4, 'val'), ('nHeight', ah, 4, 'val'),
                 ('nType', an, 4, 'val')])
    m.set_arg('pArea', 0, p('<I', area if inp['area'] else 0))
    m.set_arg('source', 0, p('<i', inp['source']))
    m.set_arg('target', 0, p('<i', inp['target']))
    m.set_arg('tx', 0, p('<i', inp['tx']))
    m.set_arg('ty', 0, p('<i', inp['ty']))
    m.set_arg('nHeight', 0, p('<i', inp['nHeight']))
    m.set_arg('nType', 0, p('<i', inp['nType']))

    if side == 'orig':
        off = dict(EXE_OFF)
    else:
        import layout
        off = dict(OURS_OFF, gchitin=addrs['gchitin_ours'],
                   game_in_chitin=layout.our_offsets(
                       Path(pe.path).with_suffix('.pdb'),
                       'CBaldurChitin')['m_pObjectGame'][0])
    o = ctx['off'][side]
    def O(n):
        return o[n]
    m.set_this(O('m_pArea'), p('<I', 0xDEADBEEF))
    m.set_this(O('m_sourceId'), p('<I', 0xDEADBEEF))
    m.set_this(O('m_targetId'), p('<I', 0xDEADBEEF))
    m.set_this(O('m_id'), p('<I', 0x11111111))
    m.set_this(O('m_speed'), p('<h', inp['speed']))
    m.set_this(O('m_bTravels'), p('<B', inp['travels']))
    m.set_this(O('m_nDuration'), p('<i', 0x42424242))
    m.set_this(O('m_fireSoundRef'), p('<8B', *([0xEE] * 8)))
    m.set_this(O('m_loopFireSound'), p('<I', inp.get('loop', 0)))
    if inp['effects']:
        base = O('m_effectList')
        m.uc.mem_write(effnode, p('<III', 0, 0, effobj))
        # exe: head chain at list+4; ours: CList head+4, tail+8, count+0xC
        m.uc.mem_write(this + base + 4, p('<I', effnode))
        m.uc.mem_write(this + base + 8, p('<I', effnode))
        m.uc.mem_write(this + base + 0xC, p('<I', 1))
        m.uc.mem_write(effobj + 0xC4, p('<B', inp.get('caster', 7)))
    for s in range(0, 0x100, 4):
        m.uc.mem_write(vt + s, p('<I', {0: STUB_PAGE + 0x400,
                                        0x70: STUB_PAGE + 0x600,
                                        0x8C: STUB_PAGE + 0x500}.get(s, 0xDEADBEEF)))
    m.set_this(0, p('<I', vt))
    m.uc.mem_write(off['gchitin'], p('<I', chitin))
    m.uc.mem_write(chitin + off['game_in_chitin'], p('<I', game))

    m.add_stub({'name': 'CProjectileArea::GetDuration', 'kind': 'code',
                'addr': STUB_PAGE + 0x500, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFF],
                'default': {'ret': inp.get('dur', 77)}})
    m.add_stub({'name': 'CProjectileArea::OnArrival', 'kind': 'code',
                'addr': STUB_PAGE + 0x600, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectileArea::~deleting', 'kind': 'code',
                'addr': STUB_PAGE + 0x400, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    # GetShare with optional retry script; writes pSource on success
    codes = list(inp.get('share', [inp.get('share_rc', 0)]))
    rw = [[(2, [psource])] if c == 0 else [] for c in codes]
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['gs_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [0, None, 0xFF, 0, None],
          'rets': codes, 'rets_writes': rw,
          'default': {'ret': 0}}
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, 0xFF, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObjectArray::Add', 'kind': 'code',
                'addr': addrs['add_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, 0, None, None],
                'default': {'ret': inp.get('addrc', 0)}})
    m.add_stub({'name': 'CProjectile::GetSourcePosition', 'kind': 'code',
                'addr': addrs['gsp_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0,
                'arg_masks': [None, 0, 0xFF],
                'default': {'writes': [(1, [inp['sx'], inp['sy']])],
                            'ret': 0}})
    m.add_stub({'name': 'CGameObject::AddToArea', 'kind': 'code',
                'addr': addrs['ata_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile::PlaySound', 'kind': 'code',
                'addr': addrs['ps_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile::DetermineHeight', 'kind': 'code',
                'addr': addrs['dh_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': inp.get('height', 33)}})
    m.add_stub({'name': 'CProjectile::GetDirection', 'kind': 'code',
                'addr': addrs['gd_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'default': {'ret': inp.get('dir', 5)}})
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
    base = dict(area=1, source=0x1234, target=0x5678, tx=400, ty=400,
                nHeight=30, nType=1, sx=100, sy=100, speed=20,
                travels=1, effects=False, caster=7, dur=77, share=[0],
                addrc=0, height=33, dir=5, loop=0)
    base.update(kw)
    return base


SETS = {
    'A-basic-3-4-5': _s(),
    'B-no-travel-arrival': _s(travels=0),
    'C-no-area': _s(area=0),
    'D-share-retry': _s(share=[4, 5, 0]),
    'E-share-miss': _s(share=[2]),
    'F-add-fail': _s(addrc=1),
    'G-effects-duration': _s(effects=True, caster=9, dur=123),
    'H-neg-target': _s(tx=-50, ty=-40, sx=0, sy=0, speed=-2, dir=-1),
    'I-zero-height-loop': _s(height=0, loop=1),
}
