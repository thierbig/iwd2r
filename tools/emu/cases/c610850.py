"""0x610850 CScreenCreateChar::RecallMemoryAbilities, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 15 of the 15
basic blocks of the original.
"""
import world

CASE = world.case(0x610850, 115, 'CScreenCreateChar', 'CScreenCreateChar::RecallMemoryAbilities', ret='BOOLEAN')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 13},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 21},
    'draw-5': {'seed': 1},
    'draw-6': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
