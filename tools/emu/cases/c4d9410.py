"""0x4D9410 CUIControlEditMultiLine::CUIControlEditMultiLine, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 24 of the 26
basic blocks of the original.
No set reaches the assertion at 0x4D94BF.

Without the fix (commit 6d103ec55) the sets draw-0, draw-2, draw-3 differ.
"""
import world

CASE = world.case(0x4D9410, 683, 'CUIControlEditMultiLine', 'CUIControlEditMultiLine::CUIControlEditMultiLine')

SETS = {
    'draw-0': {'seed': 3, 'set': {'GetResObject#0.ret:type': 'CResCell*'}},
    'draw-1': {'seed': 0, 'set': {'GetResObject#0.ret:type': 'CResCell*'}},
    'draw-2': {'seed': 27, 'set': {'GetResObject#0.ret:type': 'CResCell*'}},
    'draw-3': {'seed': 28, 'set': {'GetResObject#0.ret:type': 'CResCell*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
