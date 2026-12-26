"""0x644190 CUIControlButtonMapAreaMap::RenderCharactersOnly, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 18 of the 20
basic blocks of the original.
No set reaches 0x6441AB, 0x6441CF.
"""
import world

CASE = world.case(0x644190, 344, 'CUIControlButtonMapAreaMap', 'CUIControlButtonMapAreaMap::RenderCharactersOnly')

SETS = {
    'draw-0': {'seed': 12},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 11},
    'draw-4': {'seed': 15},
    'draw-5': {'seed': 0, 'set': {'this.m_bActive': 1, 'RenderCharacters#0.ret': 6}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
