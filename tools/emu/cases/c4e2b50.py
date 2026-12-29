"""0x4E2B50 CUIControlTextDisplay::RemoveAll, in a made-up world (tools/emu/world.py).

4 sets: three found by the search in that module plus null-1 below; they
reach 15 of the 15 basic blocks of the original.
null-1 drives the loop-continue block 0x4E2BCB: it is only counted when
the je at 0x4E2BA8 jumps there (a list node whose CDisplayString* data
is NULL, the delete is skipped), because the deleting path falls into it
mid-block. One node with data pinned 0 does exactly that.
"""
import world

CASE = world.case(0x4E2B50, 266, 'CUIControlTextDisplay', 'CUIControlTextDisplay::RemoveAll')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 10},
    'null-1': {'seed': 0, 'set': {
        'this.m_plstStrings.count': 1,
        'this.m_plstStrings.n0.data': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
