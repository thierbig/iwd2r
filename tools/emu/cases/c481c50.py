"""0x481C50 CGameContainer::CountItemExcept, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 19 of the 19
basic blocks of the original.
"""
import world

CASE = world.case(0x481C50, 211, 'CGameContainer', 'CGameContainer::CountItemExcept', real=('CGameAnimationType::GetEllipseRect',), clean=True)

SETS = {
    'draw-0': {'seed': 828},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 3, 'set': {'GetUsageCount#0.ret': 2, 'this.m_lstItems.count': 3}},
    'draw-3': {'seed': 3, 'set': {'this.m_lstItems.count': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
