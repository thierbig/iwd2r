"""0x65EC90 CUIControlButtonSavePortrait::Render, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 19 of the 21
basic blocks of the original.
No set reaches the assertions at 0x65ED3F, 0x65ED54 (pSave NULL,
GetSaveGame never fails with a live panel id).
"""
import world

CASE = world.case(0x65EC90, 416, 'CUIControlButtonSavePortrait', 'CUIControlButtonSavePortrait::Render')

SETS = {
    'draw-0': {'seed': 4, 'set': {
        'this.m_bActive': 1,
        'this.m_bInactiveRender': 0,
        'this.m_nRenderCount': 1,
        'arg0': 0,
        'this.m_pPanel.m_nID': 0,
        'this.m_nID': 31,
    }, 'fix': {}},
    'draw-1': {'seed': 1, 'set': {
        'this.m_bActive': 1,
        'this.m_bInactiveRender': 1,
        'this.m_nRenderCount': 0,
        'arg0': 1,
        'this.m_pPanel.m_nID': 7,
        'this.m_nID': 31,
    }, 'fix': {}},
    'draw-2': {'seed': 0, 'set': {
        'this.m_bActive': 0,
        'this.m_bInactiveRender': 0,
        'this.m_nRenderCount': 1,
        'arg0': 1,
        'this.m_pPanel.m_nID': 0,
        'this.m_nID': 31,
    }, 'fix': {}},
    'draw-3': {'seed': 16, 'set': {
        'this.m_bActive': 1,
        'this.m_bInactiveRender': 0,
        'this.m_nRenderCount': 0,
        'arg0': 0,
        'this.m_pPanel.m_nID': 7,
        'this.m_nID': 31,
    }, 'fix': {}},
    'draw-4': {'seed': 4, 'set': {
        'this.m_bActive': 1,
        'this.m_bInactiveRender': 0,
        'this.m_nRenderCount': 1,
        'arg0': 0,
        'this.m_pPanel.m_nID': 0,
        'this.m_nID': 31,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-5': {'seed': 5, 'set': {
        'this.m_bActive': 0,
        'this.m_bInactiveRender': 1,
        'this.m_nRenderCount': 3,
        'arg0': 1,
        'this.m_pPanel.m_nID': 0,
        'this.m_nID': 31,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
