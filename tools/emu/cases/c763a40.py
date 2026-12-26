"""0x763A40 CGameSprite::sub_763A40(feat, BOOL) -> BOOL, "the feat can be taken
or raised" (exe end 0x763BF5, ret 8).

A feat with ranks compares its m_baseStats byte with the maximum, then asks
sub_763200(feat, 1).  The twelve weapon feats need m_fighterLevel >= 4 for the
third rank (0x763B53 cmp al,2 / 0x763B5B cmp [esi+0x62B],4 / jae, unsigned);
ours read m_attackBase (+0x5EC) there until 2026-12-25, so the rank-2 sets of
feats 38 to 49 DIFF on that build.  Every other feat must not be owned and asks only when
the second argument is set.

One set per feat and per rank edge: SETS walks all 75 feats with every rank
byte equal to 0..5, once as a fighter without attack bonus and once the other
way round.
"""

import struct

CASE = {
    'name': 'CGameSprite::sub_763A40',
    'short': 'sub_763A40',
    'exe': 0x763A40,
    'ours': 'CGameSprite::sub_763A40',
    'convention': 'thiscall',
    'this_class': 'CGameSprite',
    'this_size': 0x1000,
    'members': ('m_baseStats',),
    'field_mapped': True,
    'strings': [],
    'extra': {
        'req_orig': 0x763200,
        'req_ours': ('map', '?sub_763200@CGameSprite@@QAEHIH@Z'),
    },
    'returns': 'u32',
}

# CCreatureFileHeader, a file layout
FEATS, ATTACK, FIGHTER, RANKS, NRANKS = 0x1B8, 0x48, 0x87, 0x1D0, 0x1A


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = CASE['this_size']
    this = blk_alloc(size)
    a, b = blk_alloc(4), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('feat', a, 4, 'val'), ('ask', b, 4, 'val')])
    base = ctx['off'][side]['m_baseStats']
    m.set_arg('feat', 0, struct.pack('<I', inp['feat']))
    m.set_arg('ask', 0, struct.pack('<I', inp.get('ask', 1)))
    if inp.get('owned'):
        m.set_this(base + FEATS, b'\xff' * 12)
    m.set_this(base + ATTACK, bytes([inp.get('attack', 0)]))
    m.set_this(base + FIGHTER, bytes([inp.get('fighter', 0)]))
    m.set_this(base + RANKS, bytes([inp.get('rank', 0)]) * NRANKS)
    m.add_stub({'name': 'sub_763200', 'kind': 'code',
                'addr': addrs['req_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': inp.get('req', 1)}})
    return m


SETS = {}
for _f in range(75):
    for _r in range(6):
        SETS['feat%d-rank%d-fighter' % (_f, _r)] = dict(feat=_f, rank=_r, fighter=4)
        SETS['feat%d-rank%d-attack' % (_f, _r)] = dict(feat=_f, rank=_r, attack=4)
SETS.update({
    'specialize-fighter-3': dict(feat=38, rank=2, fighter=3, attack=20),
    'specialize-fighter-200': dict(feat=38, rank=2, fighter=200),
    'refused': dict(feat=38, rank=1, req=0),
    'plain-owned': dict(feat=1, owned=1),
    'plain-no-ask': dict(feat=1, ask=0),
    'plain-refused': dict(feat=1, req=0),
})
