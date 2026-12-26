"""0x763150 CGameSprite::sub_763150(feat) -> BOOL, "the feat is usable"
(exe end 0x7631F0, ret 4).

The feat's bit in m_baseStats.m_feats, then sub_763200(feat, 0); Cleave (8) has
its own arm: strength 13 (m_derivedStats.m_nSTR), Power Attack (0x2F, the
function calls itself), and the rank from GetFeatValue: rank 1 answers TRUE at
once (0x7631D3-0x7631D6), rank 2 needs m_attackBase >= 4, signed (0x7631DD).
Ours asked for the attack bonus at rank 1 too until 2026-12-25 ('cleave-1-*'
DIFF on that build).  The recursion runs for real; the two callees are stubbed
with their arguments compared.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameSprite::sub_763150',
    'short': 'sub_763150',
    'exe': 0x763150,
    'ours': 'CGameSprite::sub_763150',
    'convention': 'thiscall',
    'this_class': 'CGameSprite',
    'this_size': 0x1000,
    'members': ('m_baseStats', 'm_derivedStats'),
    'field_mapped': True,
    'strings': [],
    'extra': {
        'value_orig': 0x762E20,
        'value_ours': ('map', '?GetFeatValue@CGameSprite@@QAEHI@Z'),
        'req_orig': 0x763200,
        'req_ours': ('map', '?sub_763200@CGameSprite@@QAEHIH@Z'),
    },
    'returns': 'u32',
}

FEATS, ATTACK = 0x1B8, 0x48     # CCreatureFileHeader, a file layout
CLEAVE, POWER_ATTACK = 8, 0x2F


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = CASE['this_size']
    this = blk_alloc(size)
    a = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('feat', a, 4, 'val')])
    off = ctx['off'][side]
    strength = 0x54
    if side == 'ours':
        import layout
        strength = layout.our_offsets(Path(pe.path).with_suffix('.pdb'),
                                      'CDerivedStats')['m_nSTR'][0]
    m.set_arg('feat', 0, struct.pack('<I', inp['feat']))
    bits = [0, 0, 0]
    for f in inp.get('has', ()):
        bits[f >> 5] |= 1 << (f & 31)
    m.set_this(off['m_baseStats'] + FEATS, struct.pack('<III', *bits))
    m.set_this(off['m_baseStats'] + ATTACK,
               struct.pack('<b', inp.get('attack', 0)))
    m.set_this(off['m_derivedStats'] + strength,
               struct.pack('<h', inp.get('str', 10)))
    m.add_stub({'name': 'GetFeatValue', 'kind': 'code',
                'addr': addrs['value_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': inp.get('rank', 0)}})
    m.add_stub({'name': 'sub_763200', 'kind': 'code',
                'addr': addrs['req_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': inp.get('req', 1)}})
    return m


C = dict(feat=CLEAVE, has=[CLEAVE, POWER_ATTACK], str=13)
SETS = {
    'no-bit': dict(feat=3, has=[4]),
    'plain-yes': dict(feat=3, has=[3]),
    'plain-no': dict(feat=74, has=[74], req=0),
    'word-1': dict(feat=40, has=[40]),
    'cleave-no-bit': dict(C, has=[POWER_ATTACK], rank=1),
    'cleave-1-attack-0': dict(C, rank=1, attack=0),
    'cleave-1-attack-3': dict(C, rank=1, attack=3),
    'cleave-1-attack-4': dict(C, rank=1, attack=4),
    'cleave-2-attack-3': dict(C, rank=2, attack=3),
    'cleave-2-attack-4': dict(C, rank=2, attack=4),
    'cleave-2-attack-negative': dict(C, rank=2, attack=-1),
    'cleave-0': dict(C, rank=0, attack=9),
    'cleave-3': dict(C, rank=3, attack=9),
    'cleave-weak': dict(C, str=12, rank=1, attack=9),
    'cleave-no-power-attack': dict(C, has=[CLEAVE], rank=1, attack=9),
    'cleave-power-attack-unusable': dict(C, rank=1, attack=9, req=0),
}
