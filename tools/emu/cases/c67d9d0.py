"""0x67D9D0 CScreenStore::GetPanelButtonSequence, in a made-up world (tools/emu/world.py).

11 sets, found by the search in that module; they reach 19 of the 21
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x67D9D0, 188, 'CScreenStore', 'CScreenStore::GetPanelButtonSequence')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 2},
    'draw-5': {'seed': 10},
    'draw-6': {'seed': 12},
    'draw-7': {'seed': 13},
    'draw-8': {'seed': 10, 'set': {'this.m_adwButtonPanelId[1]': 5}},
    'draw-9': {'seed': 8},
    'draw-10': {'seed': 17},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
