"""0x6432F0 CUIControlButtonMapAreaMap::OnRButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 45 of the 51
basic blocks of the original.
No set reaches the assertion at 0x643363. No set reaches 0x6433E0, 0x643514,
0x64352C, 0x643533.
"""
import world

CASE = world.case(0x6432F0, 953, 'CUIControlButtonMapAreaMap', 'CUIControlButtonMapAreaMap::OnRButtonClick')

SETS = {
    'draw-0': {'seed': 3, 'set': {'this.field_71E': 1}},
    'draw-1': {'seed': 337},
    'draw-2': {'seed': 33},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
