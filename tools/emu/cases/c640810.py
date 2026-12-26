"""0x640810 CScreenMap::EngineDeactivated, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 17 of the 22
basic blocks of the original.
No set reaches 0x64081E, 0x640832, 0x64083A, 0x640848, 0x64085E
(CScreenWorld::TogglePauseGame).
"""
import world

CASE = world.case(0x640810, 249, 'CScreenMap', 'CScreenMap::EngineDeactivated')

SETS = {
    'draw-0': {'seed': 13},
    'draw-1': {'seed': 0, 'set': {'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-2': {'seed': 13, 'set': {
        'CUIControlBase->KillFocus#0.ret': 0,
        'chitin.cNetwork.m_nServiceProvider': 0,
        'Unload#1.ret': 2,
    }},
    'draw-3': {'seed': 13, 'set': {'Unload#0.ret': 7033}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
