"""0x541940 CRuleTables::GetRaceString, in a made-up world (tools/emu/world.py).

26 sets: the 24 search draws plus two steering sets for the (race, subrace)
string cases the draws never combined. They reach 60 of the 63 basic blocks.
The 3 left out are not reachable honestly: 541a60/541b7c/541be2 are dead
add esp,0x10 tails behind noreturn asserts (0x780C00, subrace-invalid lines
0x43e/0x470/0x476) — reaching them would mean the exe's own guard fired.
"""
import world

CASE = world.case(0x541940, 700, 'CRuleTables', 'CRuleTables::GetRaceString')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 26, 'set': {'arg1': 2}},
    'draw-2': {'seed': 0, 'set': {'arg0': 5, 'arg1': 2}},
    'draw-3': {'seed': 6, 'set': {'arg1': 1}},
    'draw-4': {'seed': 0, 'set': {'arg0': 2}},
    'draw-5': {'seed': 14},
    'draw-6': {'seed': 6, 'set': {'arg0': 3}},
    'draw-7': {'seed': 1},
    'draw-8': {'seed': 6},
    'draw-9': {'seed': 8},
    'draw-10': {'seed': 10},
    'draw-11': {'seed': 26},
    'draw-12': {'seed': 0, 'set': {'arg0': 5}},
    'draw-13': {'seed': 10, 'set': {'arg1': 2}},
    'draw-14': {'seed': 1, 'set': {'arg1': 1, 'arg0': 1}},
    'draw-15': {'seed': 3, 'set': {'arg0': 2}},
    'draw-16': {'seed': 0, 'set': {'arg0': 5, 'arg1': 0}},
    'draw-17': {'seed': 0},
    'draw-18': {'seed': 3, 'set': {'arg0': 3}},
    'draw-19': {'seed': 3, 'set': {'arg0': 6}},
    'draw-20': {'seed': 26, 'set': {'arg1': 3}},
    'draw-21': {'seed': 0, 'set': {'arg0': 5, 'arg1': 7}},
    'draw-22': {'seed': 2},
    'draw-23': {'seed': 4},
    # Jump table at 0x541bfc (arg0 = race 1-7); race 2's handler at 5419d3
    # picks the string by arg1 (subrace 0-2), and subrace 2 (je 0x5419e5)
    # returns the literal at 0x8DEE84. No draw pinned arg0=2 together with
    # arg1=2.
    'race2-sub2': {'seed': 0, 'set': {'arg0': 2, 'arg1': 2}},
    # Race 4's handler at 541a7a: subrace 1 (je 0x541a89) returns the
    # literal at 0x8DF108. Draws had arg0=4 only with arg1 undrawn (0).
    'race4-sub1': {'seed': 0, 'set': {'arg0': 4, 'arg1': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
