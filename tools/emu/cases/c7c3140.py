"""0x7C3140 CImm::sub_7C3140, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 45 of the 50
basic blocks of the original.
"""
import world

CASE = world.case(0x7C3140, 853, 'CImm', 'CImm::sub_7C3140', real=('CChitin::GetWnd',))

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 5},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
