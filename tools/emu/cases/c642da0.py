"""0x642DA0 CUIControlButtonMapAreaMap::OnLButtonDown, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 24 of the 28
basic blocks of the original.
No set reaches 0x642E6E, 0x642EB3, 0x642F0D, 0x642F34
(CBaldurEngine::PlayGUISound).

Without the fix (commit ab9ad646a) the sets draw-0, draw-1, draw-3, draw-4,
draw-5 differ.
"""
import world

CASE = world.case(0x642DA0, 463, 'CUIControlButtonMapAreaMap', 'CUIControlButtonMapAreaMap::OnLButtonDown')

SETS = {
    'draw-0': {'seed': 378},
    'draw-1': {'seed': 438},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 13},
    'draw-4': {'seed': 13, 'set': {'this.m_pPanel.m_pManager.m_pWarp': None}},
    'draw-5': {'seed': 13, 'set': {'this.m_nID': 2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
