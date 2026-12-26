"""0x670140 CScreenStart::ResetVersionMismatchPanel, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 22 of the 24
basic blocks of the original.
No set reaches the assertion at 0x67016B.
"""
import world

CASE = world.case(0x670140, 369, 'CScreenStart', 'CScreenStart::ResetVersionMismatchPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 84},
    'draw-3': {'seed': 84, 'set': {'chitin.m_cBaldurMessage.m_nVersionControlShutdownReason': 3}},
    'draw-4': {'seed': 1},
    'draw-5': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
