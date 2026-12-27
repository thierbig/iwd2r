"""0x620E10 CUIControlButtonCharGenMemorizedDivineSpellSelection::OnLButtonClick, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 58 of the 69
basic blocks of the original. unreached: 0x620e46 0x620f7c 0x620f91 0x620fa1 0x620fb6 0x620ff0 0x620ffb 0x621010 0x621281 0x62128e 0x621298
"""
import world

CASE = world.case(0x620E10, 1206, 'CUIControlButtonCharGenMemorizedDivineSpellSelection', 'CUIControlButtonCharGenMemorizedDivineSpellSelection::OnLButtonClick', skip=('m_new', 'm_delete'))

SETS = {
    'draw-0': {'seed': 41, 'set': {'this.m_nID': 3}},
    'draw-1': {'seed': 328, 'set': {'this.m_nID': 3}},
    'draw-2': {'seed': 1, 'set': {'this.m_nID': 3}},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 976, 'set': {'this.m_nID': 3}},
    'draw-5': {'seed': 2},
    'draw-6': {'seed': 12},
    'draw-7': {'seed': 1},
    'draw-8': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
