"""0x67E380 CScreenStore::FocusChatEditBox, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 10 of the 14
basic blocks of the original.
No set reaches the assertions at 0x67E3C6, 0x67E3EC. No set reaches 0x67E401.
"""
import world

CASE = world.case(0x67E380, 153, 'CScreenStore', 'CScreenStore::FocusChatEditBox')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 10},
    'draw-3': {'seed': 19},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
