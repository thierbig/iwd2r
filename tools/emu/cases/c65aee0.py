"""0x65AEE0 CScreenSave::UpdateMainPanel, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 54 of the 74
basic blocks of the original.
No set reaches the assertions at 0x65AF0E, 0x65AF5E, 0x65AF85, 0x65AFAD,
0x65B013, 0x65B034, 0x65B083, 0x65B0A4, 0x65B111, 0x65B152.
"""
import world

CASE = world.case(0x65AEE0, 1083, 'CScreenSave', 'CScreenSave::UpdateMainPanel')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 3, 'set': {
        'CUIControlButton->InvalidateRect#0.ret': 5,
        'CUIControlButton->InvalidateRect#5.ret': 2,
        'SetEnabled#4.ret': 6,
    }},
    'draw-3': {'seed': 3, 'set': {'UpdateLabel#1.ret': 6, 'this.m_aGameSlots.items[10].m_sFileName': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
