"""0x673FE0 CScreenStore::UpdateMainPanel, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 15 of the 25
basic blocks of the original.
"""
import world

CASE = world.case(0x673FE0, 239, 'CScreenStore', 'CScreenStore::UpdateMainPanel')

SETS = {
    'draw-0': {'seed': 10},
    'draw-1': {'seed': 350},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 10, 'set': {'this.m_pStore': 0}},
    'draw-4': {'seed': 0, 'set': {'this.m_pMainPanel': 0}},
    'draw-5': {'seed': 10, 'set': {'SetEnabled#0.ret': 1}},
    'draw-6': {'seed': 10, 'set': {'SetEnabled#0.ret': 5}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
