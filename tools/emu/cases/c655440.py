"""0x655440 CScreenOptions::UpdatePopupPanel, in a made-up world (tools/emu/world.py).

11 sets: 10 found by the search in that module, 1 written by hand ('bad-id'). They
reach 19 of the 20 basic blocks of the original. The hand set reaches the default arm
at 0x6554EA: UtilAssert 0x62F for a panel id without a case.
No set reaches 0x655500, the dead add esp behind that assert, which does not return.
"""


import world

CASE = world.case(0x655440, 201, 'CScreenOptions', 'CScreenOptions::UpdatePopupPanel')

SETS = {
    'draw-0': {'seed': 1, 'set': {'arg0': 12}},
    'draw-1': {'seed': 3, 'set': {'arg0': 8}},
    'draw-2': {'seed': 4, 'set': {'arg0': 7}},
    'draw-3': {'seed': 12, 'set': {'arg0': 6}},
    'draw-4': {'seed': 19, 'set': {'arg0': 10}},
    'draw-5': {'seed': 25, 'set': {'arg0': 13}},
    'draw-6': {'seed': 33, 'set': {'arg0': 9}},
    'draw-7': {'seed': 0, 'set': {'arg0': 2}},
    'draw-8': {'seed': 6, 'set': {'arg0': 8}},
    'draw-9': {'seed': 8, 'set': {'arg0': 7}},
    'bad-id': {'seed': 0, 'set': {'arg0': 11}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
