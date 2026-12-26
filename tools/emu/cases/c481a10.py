"""0x481A10 CGameContainer::FillPoly, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 23 of the 25
basic blocks of the original.
"""
import world

CASE = world.case(0x481A10, 568, 'CGameContainer', 'CGameContainer::FillPoly', skip=('CBaldurEngine::CheckEnableLeftPanel',))

SETS = {
    'draw-0': {'seed': 864, 'set': {
        'this.field_8D6.0x4': '&rects:CRect*',
        'this.field_8D6.0x8': 5,
        'FXUnlock#0.ret': 1,
    }},
    'draw-1': {'seed': 0, 'set': {'this.field_8D6.0x4': '&rects:CRect*', 'this.field_8D6.0x8': 5}},
    'draw-2': {'seed': 2, 'set': {'this.field_8D6.0x4': '&rects:CRect*', 'this.field_8D6.0x8': 5}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
