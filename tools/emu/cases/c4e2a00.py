"""0x4E2A00 CUIControlTextDisplay::OnPageUp, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 20 of the 20
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x4E2A00, 332, 'CUIControlTextDisplay', 'CUIControlTextDisplay::OnPageUp')

SETS = {
    'draw-0': {'seed': 0, 'set': {'GetControl():type': 'CUIControlScrollBar*'}},
    'draw-1': {'seed': 9, 'set': {'GetControl():type': 'CUIControlScrollBar*'}},
    'draw-2': {'seed': 36, 'set': {'GetControl():type': 'CUIControlScrollBar*'}},
    'draw-3': {'seed': 18, 'set': {'GetControl():type': 'CUIControlScrollBar*'}},
    'draw-4': {'seed': 31, 'set': {'GetControl():type': 'CUIControlScrollBar*'}},
    'draw-5': {'seed': 33, 'set': {'GetControl():type': 'CUIControlScrollBar*'}},
    'draw-6': {'seed': 4, 'set': {'GetControl():type': 'CUIControlScrollBar*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
