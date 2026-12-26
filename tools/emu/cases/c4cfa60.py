"""0x4CFA60 CGameTrigger::Render, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 23 of the 37
basic blocks of the original.
"""
import world

CASE = world.case(0x4CFA60, 443, 'CGameTrigger', 'CGameTrigger::Render', clean=True)

SETS = {
    'draw-0': {'seed': 22},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 9},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 17},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
