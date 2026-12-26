"""0x694460 CScreenWorld::SetChatEditBoxStatus, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 18 of the 19
basic blocks of the original.
No set reaches 0x6944C1.
"""
import world

CASE = world.case(0x694460, 172, 'CScreenWorld', 'CScreenWorld::SetChatEditBoxStatus')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 5},
    'draw-3': {'seed': 6},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
