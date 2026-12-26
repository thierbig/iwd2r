"""0x6723B0 CScreenStore::OnMouseMove, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 24 of the 26
basic blocks of the original.
No set reaches 0x672480 (CUIPanel::GetControl), 0x672489.
"""
import world

CASE = world.case(0x6723B0, 275, 'CScreenStore', 'CScreenStore::OnMouseMove')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 7},
    'draw-4': {'seed': 8},
    'draw-5': {'seed': 9},
    'draw-6': {'seed': 10},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
