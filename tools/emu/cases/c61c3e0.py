"""0x61C3E0 CUIControlButtonCharGenRaceSelection::OnLButtonClick, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 35 of the 42
basic blocks of the original.
No set reaches the assertions at 0x61C534, 0x61C598. No set reaches 0x61C4A6,
0x61C50A.
"""
import world

CASE = world.case(0x61C3E0, 536, 'CUIControlButtonCharGenRaceSelection', 'CUIControlButtonCharGenRaceSelection::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 12, 'set': {'GetDeny#0.ret': 5}},
    'draw-2': {'seed': 14},
    'draw-3': {'seed': 20},
    'draw-4': {'seed': 23},
    'draw-5': {'seed': 582},
    'draw-6': {'seed': 0},
    'draw-7': {'seed': 13},
    'draw-8': {'seed': 25},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
