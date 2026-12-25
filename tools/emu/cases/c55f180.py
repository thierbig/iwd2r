"""0x55F180 IcewindCGameEffectSlowPoison::ApplyEffect(this, CGameSprite*).

Walks the timed effects and rewrites each poison (25) by the POISON effect's
own type: 2 becomes 4, 4 becomes 5, 3 keeps its type with 7 times the amount;
the time left is stretched eight times.  This effect's own flags play no part.

Both blocks (effect, sprite) have the exe's layout in ours, so every byte the
handler stores is compared (effect_fixture.py).
"""
import struct

import effect_fixture as fx

CASE = fx.case(0x55F180, 'IcewindCGameEffectSlowPoison', ('assert', 'chitin'))
TIMED_LIST = 0x5526


def build(side, inp, pe, addrs, ctx):
    m = fx.build(CASE, side, inp, pe, addrs)
    m.uc.mem_write(m.game + fx.game_offset(pe, side, 0x1B78, 'm_worldTime', 'm_gameTime'),
                   struct.pack('<I', 1000))
    nodes = []
    for k, flags in enumerate(inp['poison']):
        eff = m._bump(fx.THIS_SIZE)
        for field, v in (('m_effectID', 26 if inp.get('other') == k else 25),
                         ('m_dwFlags', flags), ('m_effectAmount', 3 + k),
                         ('m_duration', 1500 + 10 * k)):
            m.uc.mem_write(eff + fx.EFF[field], struct.pack('<I', v))
        nodes.append((m._bump(0xC), eff))
    fx.plant_list(m, 'pSprite', TIMED_LIST, nodes)
    return m


SETS = {
    'set1-each-type': dict(poison=[2, 3, 4], eff=dict(m_dwFlags=0)),
    'set2-own-flags-2': dict(poison=[4, 0], eff=dict(m_dwFlags=2)),
    'set3-own-flags-4': dict(poison=[2, 1, 5], eff=dict(m_dwFlags=4)),
    'set4-other-effect': dict(poison=[2, 4], other=1, eff=dict(m_dwFlags=2)),
    'set5-empty': dict(poison=[], eff=dict(m_dwFlags=2)),
}
