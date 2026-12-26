"""0x6A07B0 CUIControlButtonWorldMapWorldMap::Render, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 16 of the 18
basic blocks of the original.
No set reaches the assertion at 0x6A0875.
"""
import world

CASE = world.case(0x6A07B0, 395, 'CUIControlButtonWorldMapWorldMap', 'CUIControlButtonWorldMapWorldMap::Render')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 3},
    'draw-5': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
