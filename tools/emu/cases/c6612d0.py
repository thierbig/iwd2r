"""0x6612D0 CScreenSinglePlayer::ResetPopupPanel, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 20 of the 25
basic blocks of the original.
No set reaches the assertion at 0x6612EA. No set reaches 0x661320
(CScreenSinglePlayer::UpdateHelp), 0x661332.
"""
import world

CASE = world.case(0x6612D0, 381, 'CScreenSinglePlayer', 'CScreenSinglePlayer::ResetPopupPanel')

SETS = {
    'draw-0': {'seed': 5, 'set': {'arg0': 10}},
    'draw-1': {'seed': 10, 'set': {'arg0': 8}},
    'draw-2': {'seed': 0, 'set': {'arg0': 5}},
    'draw-3': {'seed': 21, 'set': {'arg0': 3}},
    'draw-4': {'seed': 27, 'set': {'arg0': 11}},
    'draw-5': {'seed': 8, 'set': {'arg0': 10}},
    'draw-6': {'seed': 18, 'set': {'arg0': 10}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
