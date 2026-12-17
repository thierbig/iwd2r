"""0x52BD20 CProjectileBAM::UpdateBasedOnTargetPoint(x, y).

Per-tick re-aim of a BAM projectile at the target point; same body as
CProjectileSingleTarget's 0x578ED0 (c578ed0.py) with the CProjectileBAM
field map (m_pos 6->8, m_posZ 0xe->0x10, m_speed 0x70->0x7a,
m_posExactX/Y 0x9c/0xa0->..., m_targetPos 0xc8/0xcc->..., m_driftDecay
0xe0->..., field_182 0x182->..., m_nDirection 0x1dc->...; all resolved
live from the build PDB via ctx['off']).

Exe 0x52BD20..0x52C045 (ret 8): inlines CProjectile::GetDirection's
4/3 y-scaling and calls CGameSprite::GetDirection 0x706DD0 directly.
Our CProjectileBAM::UpdateBasedOnTargetPoint calls the out-of-line
CProjectile::GetDirection (0x6CD3A0 -> CGameSprite::GetDirection); both
run REAL (the survey's "GetDirection runs real"), so the computed
direction WORD stored at m_nDirection is compared through final state.
The rest matches 0x578ED0: dist = ftol(sqrt(dx*dx + dy*dy) + 0.5)
(x87 on exe, SSE2 on ours, all sets keep dx^2+dy^2 positive), dist==0
sets deltas 1/1 and skips targetPos/drift/rand; dist>0 sets
m_deltaX/Y = ((dx<<10)*m_speed)/dist, m_targetPos=(x,y), adds
m_driftX/Y, per-axis rand jitter while max-min > 0 (iwd2r_rand stub),
tail updates m_posExactX/Y, decays drift vs WORD m_driftDecay, and
m_pos = (exactX>>10, ((3*exactY)/4)>>10).  Deny block: field_182 != -1
-> CGameObjectArray::GetDeny loop (SHARED 4 / DENIED 5 retry), SUCCESS
writes pobj->m_posZ and calls ReleaseDeny; other rc leaves without
release.  The array receiver is derived inline by the exe, through
real GetObjectGame/GetObjectArray on ours; the stub masks the array
`this` (drifted game+0x372c vs game+m_cObjectArray), the BYTE flag
(cl-OR artifact) and the &ppObj frame slot.  pobj's posZ target offset
diverges (exe +0xe vs ours +0x10) so that one auxiliary write lands at
a side-specific blk address (known EQUAL(state,layout) shape).
"""

import struct
from pathlib import Path

EXE_OFF = {'game_in_chitin': 0x1C54, 'array': 0x372C, 'gchitin': 0x8CF6DC}

CASE = {
    'name': 'CProjectileBAM::UpdateBasedOnTargetPoint',
    'short': 'ProjBAM::update-target-pt',
    'exe': 0x52BD20,
    'ours': 'CProjectileBAM::UpdateBasedOnTargetPoint',
    'convention': 'thiscall',
    'this_class': 'CProjectileBAM',
    'this_size': 0x2D0,
    'members': ('m_pos', 'm_posZ', 'm_speed', 'm_posExactX', 'm_posExactY',
                'm_deltaX', 'm_deltaY', 'm_driftX', 'm_driftY',
                'm_randomMinX', 'm_randomMinY', 'm_randomMaxX',
                'm_randomMaxY', 'm_targetPos', 'm_driftDecay',
                'field_182', 'm_nDirection'),
    'field_mapped': True,
    'extra': {'gchitin_orig': 0x8CF6DC,
              'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'gd_orig': 0x599C70,
              'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'rd_orig': 0x59A010,
              'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
              'rand_orig': 0x7E8160,
              'rand_ours': ('map', '?iwd2r_rand@@YAHXZ')},
    'returns': 'void',
}


def _base(v):
    return v[0] if isinstance(v, tuple) else v


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    if side == 'orig':
        off = EXE_OFF
        gchitin = addrs['gchitin_orig']
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = {'game_in_chitin': (layout.our_offsets(pdb, 'CBaldurChitin')
                                  ['m_pObjectGame'][0])}
        gchitin = addrs['gchitin_ours']
    xarg = blk_alloc(4)
    yarg = blk_alloc(4)
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x10)
    pobj = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('x', xarg, 4, 'val'), ('y', yarg, 4, 'val')])
    m.set_arg('x', 0, struct.pack('<I', inp.get('x', 3) & 0xFFFFFFFF))
    m.set_arg('y', 0, struct.pack('<I', inp.get('y', 3) & 0xFFFFFFFF))

    def O(name):
        return _base(ctx['off'][side][name])

    def seed(name, fmt, *vals):
        m.uc.mem_write(this + O(name), struct.pack(fmt, *vals))

    seed('m_pos', '<ii', inp.get('px', 0), inp.get('py', 0))
    seed('m_speed', '<H', inp.get('speed', 100) & 0xFFFF)
    seed('m_posExactX', '<I', inp.get('exactx', 0x11223344) & 0xFFFFFFFF)
    seed('m_posExactY', '<i', inp.get('exacty', 0x55667788))
    seed('m_deltaX', '<i', 7)
    seed('m_deltaY', '<i', -9)
    seed('m_driftX', '<i', inp.get('drx', -5))
    seed('m_driftY', '<i', inp.get('dry', 5))
    seed('m_randomMinX', '<i', inp.get('minx', 0))
    seed('m_randomMinY', '<i', inp.get('miny', 0))
    seed('m_randomMaxX', '<i', inp.get('maxx', 0))
    seed('m_randomMaxY', '<i', inp.get('maxy', 0))
    seed('m_targetPos', '<II', 0x7A7B7C7D, 0xFFFFFFFF)
    seed('m_driftDecay', '<H', inp.get('decay', 10))
    seed('field_182', '<I', inp.get('field182', 0xFFFFFFFF) & 0xFFFFFFFF)
    seed('m_posZ', '<I', inp.get('posz', 0xABCD1234) & 0xFFFFFFFF)

    m.uc.mem_write(gchitin, struct.pack('<I', chitin))
    m.uc.mem_write(chitin + off['game_in_chitin'], struct.pack('<I', game))

    rrets = inp.get('rrets')
    m.add_stub({'name': 'iwd2r_rand', 'kind': 'code',
                'addr': addrs['rand_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0,
                'default': {'ret': rrets[-1] if rrets else 0},
                **({'rets': list(rrets)} if rrets else {})})
    hit = {'writes': [(2, [pobj])], 'ret': 0}
    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['gd_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [0, None, 0xFF, 0, None],
          'default': hit if inp.get('deny') != 'miss' else {'ret': 2}}
    if inp.get('deny') == 'denied':
        gd['rets'] = [4, 5]
    elif inp.get('deny') == 'retry':
        gd['rets'] = [4, 4]
    m.add_stub(gd)
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})
    return m


SETS = {
    's01-dist0': dict(x=0, y=0),
    's02-tri5': dict(),
    's03-tri13-rand-both': dict(x=5, y=9, minx=2, miny=1, maxx=9, maxy=10,
                                rrets=[3, 7]),
    's04-tri25-neg-speed': dict(x=15, y=15, speed=-50),
    's05-negdy': dict(x=3, y=-3),
    's06-pos-contrib': dict(x=9, y=6, px=6, py=3),
    's07-pos-neg-x': dict(x=-3, y=3, px=-6, py=0),
    's08-speed0': dict(x=5, y=9, speed=0),
    's09-speed-min': dict(speed=0x8000),
    's10-rand-x': dict(minx=1, maxx=6, rrets=[-7]),
    's11-rand-neg-range': dict(minx=5, miny=5, maxx=2, maxy=2),
    's12-decay-bound': dict(drx=-10, dry=10),
    's13-decay-mid': dict(drx=-9, dry=9),
    's14-decay-cross': dict(drx=-11, dry=11),
    's15-decay0': dict(decay=0, drx=-3, dry=4),
    's16-dir-word': dict(x=-15, y=15),
    's17-deny-success': dict(field182=0x1234),
    's18-deny-miss': dict(field182=0x1234, deny='miss'),
    's19-deny-retry': dict(field182=0x1234, deny='retry'),
    's20-deny-denied': dict(field182=0x1234, deny='denied'),
    's21-deny-dist0': dict(x=0, y=0, field182=0x1234),
    's22-exact-wrap': dict(exactx=0x7FFFFFF0, exacty=-0x10),
}
