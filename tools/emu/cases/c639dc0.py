"""0x639DC0 CScreenKeymaps::StartKeymaps, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 8 of the 12
basic blocks of the original.
No set reaches the assertions at 0x639DF8, 0x639E35.
"""
import world

CASE = world.case(0x639DC0, 170, 'CScreenKeymaps', 'CScreenKeymaps::StartKeymaps')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
