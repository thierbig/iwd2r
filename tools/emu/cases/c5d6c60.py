"""0x5D6C60 CScreenCharacter::EngineGameInit, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 103 of the 135
basic blocks of the original.
"""
import world

CASE = world.case(0x5D6C60, 1629, 'CScreenCharacter', 'CScreenCharacter::EngineGameInit')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
