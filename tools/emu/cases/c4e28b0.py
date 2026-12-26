"""0x4E28B0 CUIControlTextDisplay::OnPageDown, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 21 of the 22
basic blocks of the original.
No set reaches 0x4E299A.
"""
import world

CASE = world.case(0x4E28B0, 327, 'CUIControlTextDisplay', 'CUIControlTextDisplay::OnPageDown')

SETS = {
    'draw-0': {'seed': 0, 'set': {'GetControl():type': 'CUIControlScrollBar*'}},
    'draw-1': {'seed': 9, 'set': {'GetControl():type': 'CUIControlScrollBar*'}},
    'draw-2': {'seed': 36, 'set': {'GetControl():type': 'CUIControlScrollBar*'}},
    'draw-3': {'seed': 6, 'set': {'GetControl():type': 'CUIControlScrollBar*'}},
    'draw-4': {'seed': 18, 'set': {'GetControl():type': 'CUIControlScrollBar*'}},
    'draw-5': {'seed': 26, 'set': {'GetControl():type': 'CUIControlScrollBar*'}},
    'draw-6': {'seed': 29, 'set': {'GetControl():type': 'CUIControlScrollBar*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
