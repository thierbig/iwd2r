"""0x6212D0 CUIControlButtonCharGenMemorizedDivineSpellSelection::Render, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 21 of the 21
basic blocks of the original.
The exe passes (m_bEnabled == 0) as RenderIcon's bDoubleSize argument
(0x6213E3), so a disabled button renders double size; ours passes the real
manager flag and does not copy that (NOTE in src/CScreenCreateChar.cpp).
draw-7 drives the disabled arm by pinning m_bEnabled 0 under a double-size
manager: both sides then pass bDoubleSize 1 and stay EQUAL - the quirk
itself only shows on the search's random sets, which DIFF.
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
    'draw-7': {'seed': 2, 'set': {'this.m_bEnabled': 0, 'this.m_pPanel.m_pManager.m_bDoubleSize': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
