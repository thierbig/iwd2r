"""0x4B9EB0 CGameEffectFindFamiliar::ApplyEffect, in a made-up world (tools/emu/world.py).

The sets where the pool gives an empty name are left out: the original stops
at its assert (0x4B9FC1), ours goes on.
"""
import world

CASE = world.case(0x4B9EB0, 2073, 'CGameEffectFindFamiliar', 'CGameEffectFindFamiliar::ApplyEffect', clean=True,
                  real=('CGameAnimationType::GetEllipseRect', 'CGameObject::GetPos'))

SETS = {
    'draw-0': {'seed': 0, 'set': {'chitin.m_pObjectGame.field_4204': 0}},
    'draw-1': {'seed': 1, 'set': {'chitin.m_pObjectGame.field_4204': 0}},
    'draw-3': {'seed': 3, 'set': {'chitin.m_pObjectGame.field_4204': 0}},
    'draw-4': {'seed': 4, 'set': {'chitin.m_pObjectGame.field_4204': 0}},
    'draw-5': {'seed': 5, 'set': {'chitin.m_pObjectGame.field_4204': 0}},
    'draw-6': {'seed': 6, 'set': {'chitin.m_pObjectGame.field_4204': 0}},
    'draw-8': {'seed': 8, 'set': {'chitin.m_pObjectGame.field_4204': 0}},
    'draw-9': {'seed': 9, 'set': {'chitin.m_pObjectGame.field_4204': 0}},
    'draw-10': {'seed': 10, 'set': {'chitin.m_pObjectGame.field_4204': 0}},
    'draw-12': {'seed': 12, 'set': {'chitin.m_pObjectGame.field_4204': 0}},
    'draw-14': {'seed': 14, 'set': {'chitin.m_pObjectGame.field_4204': 0}},
    'draw-25': {'seed': 25, 'set': {'chitin.m_pObjectGame.field_4204': 0}},
    'draw-33': {'seed': 33, 'set': {'chitin.m_pObjectGame.field_4204': 0}},
    # its name from the pool: empty while ours cleared it
    'pool-name': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
