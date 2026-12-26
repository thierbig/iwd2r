"""0x601CB0 CScreenConnection::AutoSelectServiceProvider, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 34 of the 68
basic blocks of the original.
No set reaches the assertion at 0x602029. No set reaches 0x601D7F, 0x601D99,
0x601DA6, 0x601DD3, 0x601DF0, 0x601E0D, 0x601E24, 0x601E38, 0x601E46, 0x601E55,
0x601E5C, 0x601E65 (CNetwork::UnselectModemAddress), 0x601E6C
(CNetwork::FindModemAddress), 0x601E78 (CNetwork::SelectModemAddress) and 18
further blocks.
"""
import world

CASE = world.case(0x601CB0, 918, 'CScreenConnection', 'CScreenConnection::AutoSelectServiceProvider')

SETS = {
    'draw-0': {'seed': 27},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 944},
    'draw-3': {'seed': 31},
    'draw-4': {'seed': 37},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
