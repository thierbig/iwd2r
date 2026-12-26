"""0x613A30 CScreenCreateChar::DeleteCharacter, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 12 of the 15
basic blocks of the original.
"""
import world

CASE = world.case(0x613A30, 230, 'CScreenCreateChar', 'CScreenCreateChar::DeleteCharacter', ret='BOOLEAN')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
