"""0x623BF0 CScreenCreateChar::GetRaceFeatColumn, in a made-up world (tools/emu/world.py).

18 sets, found by the search in that module; they reach 32 of the 44
basic blocks of the original.
"""
import world

CASE = world.case(0x623BF0, 464, 'CScreenCreateChar', 'CScreenCreateChar::GetRaceFeatColumn')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 2, 'set': {'arg0': 2}},
    'draw-3': {'seed': 2, 'set': {'arg0': 4}},
    'draw-4': {'seed': 2, 'set': {'arg0': 6}},
    'draw-5': {'seed': 0},
    'draw-6': {'seed': 1},
    'draw-7': {'seed': 2},
    'draw-8': {'seed': 6},
    'draw-9': {'seed': 8},
    'draw-10': {'seed': 1, 'set': {'arg0': 3}},
    'draw-11': {'seed': 3, 'set': {'arg1': 2, 'arg0': 2}},
    'draw-12': {'seed': 6, 'set': {'arg0': 1, 'arg1': 1}},
    'draw-13': {'seed': 1, 'set': {'arg0': 2, 'arg1': 1}},
    'draw-14': {'seed': 2, 'set': {'arg0': 6, 'arg1': 1}},
    'draw-15': {'seed': 6, 'set': {'arg0': 5}},
    'draw-16': {'seed': 10},
    'draw-17': {'seed': 13},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
