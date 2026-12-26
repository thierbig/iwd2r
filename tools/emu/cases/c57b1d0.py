"""0x57B1D0 IcewindCProjectileScorcher::Fire(pArea, source, target,
targetPos, nHeight, nType) -- the Scorcher wave's thin launcher (vtable
0x850E84 slot 0x6C; evidence docs/evidence/57B1D0.md; ours
src/CProjectile.cpp:4826).

Exe 0x57B1D0 (thiscall, `ret $0x1c` -- 7 callee-popped stack dwords:
pArea, source, target, targetPos.x, targetPos.y, nHeight, nType):
re-marshals the frame and calls the base CProjectileSingleTarget::Fire
0x5791D0 (0x57B1F9), stores the third argument into m_strikeTarget
(`mov %edi,0x2d2(%esi)` at 0x57B202 -- exe DWORD +0x2D2, ours live
offset via ctx['off'], field_mapped), then the virtual DeliverEffects
tail `call *0x78(%eax)` (slot 0x0078 of the planted vtable, both sides
-- src/CProjectileSingleTarget.h:80 pins ours to the same slot).

Fixture: the base Fire is stubbed both sides (its real body is the
c580b30 row, not this one) with 'nargs': 7, 'pop': 28 -- the stub's
observed argument lane IS the comparison surface for the marshalling
(all seven forwarded dwords must match).  DeliverEffects is stubbed at
the planted vtable slot both sides (exe holds the ICF-folded empty
0x799CA0 there; ours the equally empty override).  m_strikeTarget is
seeded per set so the store is observable, and the seven forwarded
values vary per set.  Nothing here branches on a stub ret (void leaf
tail), so no ret-flip set.  returns 'void'.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'IcewindCProjectileScorcher::Fire',
    'short': 'Scorcher::Fire',
    'exe': 0x57B1D0,
    'ours': ('map', '?Fire@IcewindCProjectileScorcher@@'
                    'UAEXPAVCGameArea@@HHVCPoint@@HF@Z'),
    'convention': 'thiscall',
    'this_class': 'IcewindCProjectileScorcher',
    'this_size': 0x2D6,
    'members': ('m_strikeTarget',),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {
        'base_orig': 0x5791D0,
        'base_ours': ('map', '?Fire@CProjectileSingleTarget@@'
                             'UAEXPAVCGameArea@@HHVCPoint@@HF@Z'),
    },
    'returns': 'void',
}

V_DELIV = 0x180


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    area = blk_alloc(0x20)
    cells = [blk_alloc(4) for _ in range(6)]
    pareacell = blk_alloc(4)
    p = struct.pack

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [
        ('pArea', pareacell, 4, 'val'),
        ('source', cells[0], 4, 'val'),
        ('target', cells[1], 4, 'val'),
        ('tpx', cells[2], 4, 'val'),
        ('tpy', cells[3], 4, 'val'),
        ('nHeight', cells[4], 4, 'val'),
        ('nType', cells[5], 4, 'val'),
    ])
    off = ctx['off'][side]

    vt = blk_alloc(0x100)
    m.uc.mem_write(vt + 0x78, p('<I', STUB_PAGE + V_DELIV))
    m.uc.mem_write(this, p('<I', vt))
    m.uc.mem_write(this + off['m_strikeTarget'],
                   p('<i', inp['strike0']))
    m.uc.mem_write(pareacell, p('<I', area))
    for name, v in (('source', inp['source']), ('target', inp['target']),
                    ('tpx', inp['tpx']), ('tpy', inp['tpy']),
                    ('nHeight', inp['nHeight']), ('nType', inp['nType'])):
        m.uc.mem_write(dict(source=cells[0], target=cells[1], tpx=cells[2],
                            tpy=cells[3], nHeight=cells[4],
                            nType=cells[5])[name], p('<i', v))

    m.add_stub({'name': 'CProjectileSingleTarget::Fire',
                'kind': 'code', 'addr': addrs['base_' + side],
                'conv': 'thiscall', 'nargs': 7, 'pop': 28,
                'ret': 0})
    m.add_stub({'name': 'IcewindCProjectileScorcher::DeliverEffects',
                'kind': 'code', 'addr': STUB_PAGE + V_DELIV,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'ret': 0})
    return m


SETS = {
    'set1-fresh': dict(source=0x1001, target=0x2002, tpx=400, tpy=500,
                       nHeight=10, nType=2, strike0=0),
    'set2-other-target': dict(source=0x555, target=0x4444, tpx=-3, tpy=-7,
                              nHeight=0x7FFF, nType=-1, strike0=0x3333),
    'set3-same-value': dict(source=1, target=0x2002, tpx=1, tpy=1,
                            nHeight=1, nType=1, strike0=0x2002),
}
