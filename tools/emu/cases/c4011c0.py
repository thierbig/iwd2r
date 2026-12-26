"""0x4011C0 CResWED::GetTileData, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 8 of the 8
basic blocks of the original.
"""
import world

CASE = world.case(0x4011C0, 95, 'CResWED', 'CResWED::GetTileData', ours='?GetTileData@CResWED@@QAEPAUWED_TileData_st@@IHH@Z')

SETS = {
    'draw-0': {'seed': 25},
    'draw-1': {'seed': 462},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
