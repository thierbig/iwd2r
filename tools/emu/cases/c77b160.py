"""0x77B160 CUIControlPortraitWorld::OnLButtonUp, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 28 of the 28
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x77B160, 431, 'CUIControlPortraitWorld', 'CUIControlPortraitWorld::OnLButtonUp')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 2, 'set': {'chitin.m_pObjectGame.m_nCharacters': 87, 'IsOver#0.ret': 1}},
    'draw-4': {'seed': 2, 'set': {
        'chitin.m_pObjectGame.m_nCharacters': 86,
        'this.m_nNormalFrame': 85,
        'IsOver#0.ret': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
