"""0x481D30 CGameContainer::DropInventoryEXExclude, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 26 of the 28
basic blocks of the original.
"""
import world

CASE = world.case(0x481D30, 381, 'CGameContainer', 'CGameContainer::DropInventoryEXExclude', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 15},
    'draw-3': {'seed': 29},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
