"""0x693110 CScreenWorld::StartSaveGameMultiplayerHost, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 5 of the 5
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x693110, 195, 'CScreenWorld', 'CScreenWorld::StartSaveGameMultiplayerHost')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
