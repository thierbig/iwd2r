"""0x607820 CScreenCreateChar::GetRangerHatedRaceStrref, in a made-up world (tools/emu/world.py).

18 sets, found by the search in that module; they reach 18 of the 20
basic blocks of the original.
No set reaches the assertion at 0x6078C4. No set reaches 0x6078DA.
"""
import world

CASE = world.case(0x607820, 195, 'CScreenCreateChar', 'CScreenCreateChar::GetRangerHatedRaceStrref')

SETS = {
    'draw-0': {'seed': 0, 'set': {'arg0': 161}},
    'draw-1': {'seed': 1, 'set': {'arg0': 182}},
    'draw-2': {'seed': 2, 'set': {'arg0': 113}},
    'draw-3': {'seed': 3, 'set': {'arg0': 165}},
    'draw-4': {'seed': 4, 'set': {'arg0': 160}},
    'draw-5': {'seed': 5, 'set': {'arg0': 167}},
    'draw-6': {'seed': 6, 'set': {'arg0': 174}},
    'draw-7': {'seed': 8, 'set': {'arg0': 191}},
    'draw-8': {'seed': 11, 'set': {'arg0': 166}},
    'draw-9': {'seed': 13, 'set': {'arg0': 181}},
    'draw-10': {'seed': 15, 'set': {'arg0': 180}},
    'draw-11': {'seed': 19, 'set': {'arg0': 153}},
    'draw-12': {'seed': 27, 'set': {'arg0': 118}},
    'draw-13': {'seed': 29, 'set': {'arg0': 168}},
    'draw-14': {'seed': 0, 'set': {'arg0': 157}},
    'draw-15': {'seed': 1, 'set': {'arg0': 155}},
    'draw-16': {'seed': 7, 'set': {'arg0': 160}},
    'draw-17': {'seed': 9, 'set': {'arg0': 182}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
