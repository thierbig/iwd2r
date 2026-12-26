"""0x61F8E0 CUIControlScrollBarCharGenHatedRace::OnPageUp, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 16 of the 24
basic blocks of the original.
"""
import world

CASE = world.case(0x61F8E0, 251, 'CUIControlScrollBarCharGenHatedRace', 'CUIControlScrollBarCharGenHatedRace::OnPageUp')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 18},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
