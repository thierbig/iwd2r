"""0x4CB820 CGameText::SetPositionInView, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 22 of the 23
basic blocks of the original.
"""
import world

CASE = world.case(0x4CB820, 394, 'CGameText', 'CGameText::SetPositionInView', clean=True)

SETS = {
    'draw-0': {'seed': 940, 'set': {'this.m_vidCell.pRes': 0}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 4, 'set': {'this.m_vidCell.pRes': 0}},
    'draw-4': {'seed': 1},
    'draw-5': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
