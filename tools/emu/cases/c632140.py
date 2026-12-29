"""0x632140 CUIControlButtonInventoryColor::OnLButtonClick, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 15 of the 16
basic blocks of the original: each of the four control ids (62, 63, 82, 83)
has a set, and so has the default arm (its assert).
Unreached: 0x6321D7, the 'add esp,0x10' behind the noreturn UtilAssert
0x780C00.
"""
import world

CASE = world.case(0x632140, 243, 'CUIControlButtonInventoryColor', 'CUIControlButtonInventoryColor::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 1, 'set': {'this.m_nID': 82}},
    'draw-1': {'seed': 4, 'set': {'this.m_nID': 84}},
    'draw-2': {'seed': 5, 'set': {'this.m_nID': 62}},
    'draw-3': {'seed': 13, 'set': {'this.m_nID': 83}},
    'draw-4': {'seed': 16, 'set': {'this.m_nID': 63}},
    'draw-5': {'seed': 11, 'set': {'this.m_nID': 82}},
    'draw-6': {'seed': 18, 'set': {'this.m_nID': 83}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
