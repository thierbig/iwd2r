"""0x625E10 CScreenInventory::TimerAsynchronousUpdate, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 34 of the 39
basic blocks of the original.
No set reaches the assertions at 0x625E85, 0x625F41. No set reaches 0x625F39.
"""
import world

CASE = world.case(0x625E10, 574, 'CScreenInventory', 'CScreenInventory::TimerAsynchronousUpdate')

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 12},
    'draw-4': {'seed': 833},
    'draw-5': {'seed': 12, 'set': {'this.field_520': 10}},
    'draw-6': {'seed': 15},
    'draw-7': {'seed': 22},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
