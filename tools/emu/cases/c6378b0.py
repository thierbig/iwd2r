"""0x6378B0 CScreenJournal::OnRestButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 12 of the 13
basic blocks of the original.
'null-game' pins chitin.m_pObjectGame to 0 to drive the pGame != NULL
assert arm at 0x6378DB (id 0x68d, __LINE__ 1677).  Last block 0x6378F0
is the dead add esp,0x10 behind the noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x6378B0, 259, 'CScreenJournal', 'CScreenJournal::OnRestButtonClick')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    'null-game': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
