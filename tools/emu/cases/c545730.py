"""0x545730 CRuleTables::IsItemExclusive, in a made-up world (tools/emu/world.py).

3 draw sets found by the search in that module, plus one pinning
arg0 = NULL: the je 5457a2 arm of the pItem == NULL test (non-NULL
runs enter the shared exit at 5457a0, which hides the je target block).
All 7 basic blocks.
"""
import world

CASE = world.case(0x545730, 132, 'CRuleTables', 'CRuleTables::IsItemExclusive')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'null-item': {'arg0': 0},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
