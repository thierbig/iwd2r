"""0x661F40 CScreenSinglePlayer::CheckCharacterButtons, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 36 of the 51
basic blocks of the original.
No set reaches the assertions at 0x661F86, 0x661FA8. No set reaches 0x6620AC,
0x6620B9, 0x6620CB, 0x6620CF, 0x6620D7, 0x6620DE, 0x6620E0, 0x662106, 0x662110,
0x662119.
"""
import world

CASE = world.case(0x661F40, 552, 'CScreenSinglePlayer', 'CScreenSinglePlayer::CheckCharacterButtons')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 9},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 12},
    'draw-5': {'seed': 2, 'set': {'GetCharacterControlledByPlayer#0.ret': 4294967295}},
    'draw-6': {'seed': 10},
    'draw-7': {'seed': 13},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
