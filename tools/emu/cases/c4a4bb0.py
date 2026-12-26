"""0x4A4BB0 CGameEffect::DisplayString, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 17 of the 17
basic blocks of the original.
"""
import world

CASE = world.case(0x4A4BB0, 345, 'CGameEffect', 'CGameEffect::DisplayString', clean=True)

SETS = {
    'draw-0': {'seed': 7, 'set': {
        'arg0.m_baseStats.m_colors[2]': 7,
        'chitin.m_pObjectGame.m_bInLoadGame': 0,
    }},
    'draw-1': {'seed': 112, 'set': {
        'arg0.m_baseStats.m_colors[2]': 7,
        'chitin.m_pObjectGame.m_bInLoadGame': 0,
    }},
    'draw-2': {'seed': 0, 'set': {'arg0.m_baseStats.m_colors[2]': 7}},
    'draw-3': {'seed': 1, 'set': {'arg0.m_baseStats.m_colors[2]': 9}},
    'draw-4': {'seed': 2, 'set': {'arg0.m_baseStats.m_colors[2]': 11}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
