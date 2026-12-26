"""0x663EB0 CScreenSinglePlayer::UpdateExperienceEntry, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 15 of the 15
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x663EB0, 352, 'CScreenSinglePlayer', 'CScreenSinglePlayer::UpdateExperienceEntry')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 11},
    'draw-2': {'seed': 884},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
