"""0x620970 CUIControlButtonCharGenMemorizedArcaneSpellSelection::Render, in a made-up world (tools/emu/world.py).

8 sets.  draw-0..6 are the search's seeds; they reach 20 of the 21
basic blocks of the original.
The sets keep to an enabled button at normal size: for a disabled one the
original hands its dim flag to the size argument, which ours does not copy
(NOTE in src, exe 0x620A83).
'draw-7' (added by hand) pins m_bEnabled 0 under a double-size manager so
the je 0x620aa0 is TAKEN and the disabled-arm block 0x620AA6 counts as a
block; with the double-size manager both sides pass bDoubleSize 1.
"""
import world

CASE = world.case(0x620970, 358, 'CUIControlButtonCharGenMemorizedArcaneSpellSelection', 'CUIControlButtonCharGenMemorizedArcaneSpellSelection::Render')

SETS = {
    'draw-0': {'seed': 5, 'set': {'this.m_bEnabled': 1, 'this.m_pPanel.m_pManager.m_bDoubleSize': 0}},
    'draw-1': {'seed': 2, 'set': {'this.m_bEnabled': 1, 'this.m_pPanel.m_pManager.m_bDoubleSize': 0}},
    'draw-2': {'seed': 0, 'set': {'this.m_bEnabled': 1, 'this.m_pPanel.m_pManager.m_bDoubleSize': 0}},
    'draw-3': {'seed': 4, 'set': {'this.m_bEnabled': 1, 'this.m_pPanel.m_pManager.m_bDoubleSize': 0}},
    'draw-4': {'seed': 18, 'set': {'this.m_bEnabled': 1, 'this.m_pPanel.m_pManager.m_bDoubleSize': 0}},
    'draw-5': {'seed': 13, 'set': {'this.m_bEnabled': 1, 'this.m_pPanel.m_pManager.m_bDoubleSize': 0}},
    'draw-6': {'seed': 17, 'set': {'this.m_bEnabled': 1, 'this.m_pPanel.m_pManager.m_bDoubleSize': 0}},
    'draw-7': {'seed': 2, 'set': {'this.m_bEnabled': 0, 'this.m_pPanel.m_pManager.m_bDoubleSize': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
