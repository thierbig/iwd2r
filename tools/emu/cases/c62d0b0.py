"""0x62D0B0 CUIControlButtonInventorySlot::UpdateHighlight, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 22 of the 30
basic blocks of the original.
No set reaches the assertions at 0x62D0C7, 0x62D0F9. No set reaches 0x62D119,
0x62D127 (CVidCell::FrameSet), 0x62D131, 0x62D138.
"""
import world

CASE = world.case(0x62D0B0, 315, 'CUIControlButtonInventorySlot', 'CUIControlButtonInventorySlot::UpdateHighlight')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
