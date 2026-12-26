"""0x5FC3A0 CScreenConnection::UpdatePopupPanel, in a made-up world (tools/emu/world.py).

15 sets, found by the search in that module; they reach 53 of the 78
basic blocks of the original.
No set reaches the assertions at 0x5FC3F5, 0x5FC435, 0x5FC46B, 0x5FC4BB,
0x5FC526, 0x5FC588, 0x5FC5BF, 0x5FC5F7, 0x5FC61E, 0x5FC64E. No set reaches
0x5FC496, 0x5FC4F5, 0x5FC566, 0x5FC5AF.
"""
import world

CASE = world.case(0x5FC3A0, 754, 'CScreenConnection', 'CScreenConnection::UpdatePopupPanel')

SETS = {
    'draw-0': {'seed': 9, 'set': {'arg0': 25}},
    'draw-1': {'seed': 13, 'set': {'arg0': 11}},
    'draw-2': {'seed': 7, 'set': {'arg0': 6}},
    'draw-3': {'seed': 3, 'set': {'arg0': 8}},
    'draw-4': {'seed': 21, 'set': {'arg0': 12}},
    'draw-5': {'seed': 9, 'set': {'arg0': 7}},
    'draw-6': {'seed': 8, 'set': {'arg0': 4}},
    'draw-7': {'seed': 10, 'set': {'arg0': 3}},
    'draw-8': {'seed': 15, 'set': {'arg0': 24}},
    'draw-9': {'seed': 20, 'set': {'arg0': 5}},
    'draw-10': {'seed': 2, 'set': {'arg0': 1}},
    'draw-11': {'seed': 0, 'set': {'arg0': 23}},
    'draw-12': {'seed': 2, 'set': {'arg0': 9}},
    'draw-13': {'seed': 29, 'set': {'arg0': 11}},
    'draw-14': {'seed': 2, 'set': {'arg0': 11}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
