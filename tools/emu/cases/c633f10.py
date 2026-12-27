"""0x633F10 CUIControlButtonInventoryHistoryIcon::Render, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 39 of the 43
basic blocks of the original.
No set reaches the assertion at 0x634096. No set reaches 0x633FD2, 0x63406A
(CVidCell::SequenceSet).

Without the fix (0x6341ED and 0x63420E, the icon is drawn at the button's
place) the sets draw-0, draw-2, draw-3, draw-4, draw-5 differ.
"""
import world

CASE = world.case(0x633F10, 872, 'CUIControlButtonInventoryHistoryIcon', 'CUIControlButtonInventoryHistoryIcon::Render')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 20},
    'draw-3': {'seed': 5},
    'draw-4': {'seed': 3},
    'draw-5': {'seed': 7},
    'draw-6': {'seed': 1, 'set': {'chitin.pActiveEngine': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
