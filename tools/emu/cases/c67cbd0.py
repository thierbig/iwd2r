"""0x67CBD0 CScreenStore::OnDoneButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 16 of the 55
basic blocks of the original.
No set reaches 0x67CC81, 0x67CC93, 0x67CC97, 0x67CC9F, 0x67CCAB, 0x67CCB5,
0x67CCC5, 0x67CCCD, 0x67CCD9, 0x67CCE3, 0x67CCE5, 0x67CCF1, 0x67CD05, 0x67CD0D
and 24 further blocks.
"""
import world

CASE = world.case(0x67CBD0, 623, 'CScreenStore', 'CScreenStore::OnDoneButtonClick')

SETS = {
    'draw-0': {'seed': 739},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 9},
    'draw-4': {'seed': 18},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
