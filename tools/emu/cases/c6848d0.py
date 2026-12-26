"""0x6848D0 CUIControlEditStoreRequesterAmount::KillFocus, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 12 of the 16
basic blocks of the original.
No set reaches the assertion at 0x6848E9. No set reaches 0x68498D, 0x684993.
"""
import world

CASE = world.case(0x6848D0, 222, 'CUIControlEditStoreRequesterAmount', 'CUIControlEditStoreRequesterAmount::KillFocus')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
