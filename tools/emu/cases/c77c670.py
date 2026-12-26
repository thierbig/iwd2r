"""0x77C670 CUIControlEncumbrance::Render, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 81 of the 91
basic blocks of the original.
No set reaches the assertions at 0x77C758, 0x77CB02, 0x77CCD7.
"""
import world

CASE = world.case(0x77C670, 1728, 'CUIControlEncumbrance', 'CUIControlEncumbrance::Render')

SETS = {
    'draw-0': {'seed': 20},
    'draw-1': {'seed': 8},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 1},
    'draw-5': {'seed': 2, 'set': {'this.m_cVidCell.pRes': 0}},
    'draw-6': {'seed': 3},
    'draw-7': {'seed': 22},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
