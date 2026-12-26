"""0x692290 CScreenWorld::DisplayText, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 33 of the 33
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x692290, 463, 'CScreenWorld', 'CScreenWorld::DisplayText',
                  ours='?DisplayText@CScreenWorld@@QAEPAU__POSITION@@ABVCString@@0IIHE@Z')

SETS = {
    'draw-0': {'seed': 16},
    'draw-1': {'seed': 296},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 15},
    'draw-5': {'seed': 18},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
