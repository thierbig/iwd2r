"""0x68C100 CScreenWorld::OnLButtonUp, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 9 of the 9
basic blocks of the original.
Every block is reached.

Left out: the mouse message is handed on as a pointer or as a number.
"""
import world

CASE = world.case(0x68C100, 156, 'CScreenWorld', 'CScreenWorld::OnLButtonUp')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 9},
    'draw-2': {'seed': 9, 'set': {'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
