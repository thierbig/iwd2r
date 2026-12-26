"""0x645610 CUIControlButtonMapAreaMap::AddNote, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 17 of the 23
basic blocks of the original.
No set reaches the assertions at 0x645638, 0x645666. No set reaches 0x6456EA,
0x64574E.
"""
import world

CASE = world.case(0x645610, 325, 'CUIControlButtonMapAreaMap', 'CUIControlButtonMapAreaMap::AddNote')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 16},
    'draw-3': {'seed': 17},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
