"""0x6212D0 CUIControlButtonCharGenMemorizedDivineSpellSelection::Render, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 20 of the 21
basic blocks of the original.
The sets keep to an enabled button at normal size: for a disabled one the
original hands its dim flag to the size argument, which ours does not copy.
"""
import world

CASE = world.case(0x6212D0, 361, 'CUIControlButtonCharGenMemorizedDivineSpellSelection', 'CUIControlButtonCharGenMemorizedDivineSpellSelection::Render')

SETS = {
    'draw-0': {'seed': 5, 'set': {'this.m_bEnabled': 1, 'this.m_pPanel.m_pManager.m_bDoubleSize': 0}},
    'draw-1': {'seed': 2, 'set': {'this.m_bEnabled': 1, 'this.m_pPanel.m_pManager.m_bDoubleSize': 0}},
    'draw-2': {'seed': 0, 'set': {'this.m_bEnabled': 1, 'this.m_pPanel.m_pManager.m_bDoubleSize': 0}},
    'draw-3': {'seed': 4, 'set': {'this.m_bEnabled': 1, 'this.m_pPanel.m_pManager.m_bDoubleSize': 0}},
    'draw-4': {'seed': 18, 'set': {'this.m_bEnabled': 1, 'this.m_pPanel.m_pManager.m_bDoubleSize': 0}},
    'draw-5': {'seed': 13, 'set': {'this.m_bEnabled': 1, 'this.m_pPanel.m_pManager.m_bDoubleSize': 0}},
    'draw-6': {'seed': 17, 'set': {'this.m_bEnabled': 1, 'this.m_pPanel.m_pManager.m_bDoubleSize': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
