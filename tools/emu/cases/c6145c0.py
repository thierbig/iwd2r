"""0x6145C0 CUIControlButtonCharGenMenu::CUIControlButtonCharGenMenu, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 17 of the 19
basic blocks of the original.
No set reaches 0x614652.
"""
import world

CASE = world.case(0x6145C0, 285, 'CUIControlButtonCharGenMenu', 'CUIControlButtonCharGenMenu::CUIControlButtonCharGenMenu')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 12},
    'draw-5': {'seed': 20},
    'draw-6': {'seed': 23},
    'draw-7': {'seed': 6, 'set': {'this.m_nID': 4}},
    'draw-8': {'seed': 5},
    'draw-9': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
