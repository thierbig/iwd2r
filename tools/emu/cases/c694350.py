"""0x694350 CScreenWorld::GetChatEditBoxStatus, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 17 of the 20
basic blocks of the original.
No set reaches 0x6943C6, 0x69442B, 0x694439.
"""
import world

CASE = world.case(0x694350, 262, 'CScreenWorld', 'CScreenWorld::GetChatEditBoxStatus')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
