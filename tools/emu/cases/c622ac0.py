"""0x622AC0 CUIControlButtonCharGenFeatsHotArea::OnHotAreaClick, in a made-up world (tools/emu/world.py).

14 sets, found by the search in that module; they reach 18 of the 19
basic blocks of the original.
The one miss, 0x622B36, is the dead `add esp,0x10` tail directly
behind the noreturn UtilAssert 0x780c00 (default case of the m_nID
switch, id 0x42ad = line 17069): unreachable in the exe too, and 55
of these sets sit in EQUAL(assert) proving the assert arm fires.
"""
import world

CASE = world.case(0x622AC0, 202, 'CUIControlButtonCharGenFeatsHotArea', 'CUIControlButtonCharGenFeatsHotArea::OnHotAreaClick')

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'this.m_nID': 103,
        'this.m_pPanel.m_nID': 96,
        'chitin.m_pEngineCreateChar.m_nTopFeat': 5,
    }},
    'draw-1': {'seed': 0, 'set': {
        'this.m_nID': 104,
        'this.m_pPanel.m_nID': 97,
        'chitin.m_pEngineCreateChar.m_nTopFeat': 1,
    }},
    'draw-2': {'seed': 2, 'set': {
        'this.m_nID': 101,
        'this.m_pPanel.m_nID': 95,
        'chitin.m_pEngineCreateChar.m_nTopFeat': 2,
    }},
    'draw-3': {'seed': 3, 'set': {
        'this.m_nID': 102,
        'this.m_pPanel.m_nID': 94,
        'chitin.m_pEngineCreateChar.m_nTopFeat': 5,
    }},
    'draw-4': {'seed': 4, 'set': {
        'this.m_nID': 94,
        'this.m_pPanel.m_nID': 99,
        'chitin.m_pEngineCreateChar.m_nTopFeat': 0,
    }},
    'draw-5': {'seed': 6, 'set': {
        'this.m_nID': 96,
        'this.m_pPanel.m_nID': 101,
        'chitin.m_pEngineCreateChar.m_nTopFeat': 1,
    }},
    'draw-6': {'seed': 9, 'set': {
        'this.m_nID': 100,
        'this.m_pPanel.m_nID': 97,
        'chitin.m_pEngineCreateChar.m_nTopFeat': 30,
    }},
    'draw-7': {'seed': 13, 'set': {
        'this.m_nID': 93,
        'this.m_pPanel.m_nID': 98,
        'chitin.m_pEngineCreateChar.m_nTopFeat': 30,
    }},
    'draw-8': {'seed': 15, 'set': {
        'this.m_nID': 99,
        'this.m_pPanel.m_nID': 95,
        'chitin.m_pEngineCreateChar.m_nTopFeat': 1,
    }},
    'draw-9': {'seed': 21, 'set': {
        'this.m_nID': 97,
        'this.m_pPanel.m_nID': 99,
        'chitin.m_pEngineCreateChar.m_nTopFeat': 1,
    }},
    'draw-10': {'seed': 26, 'set': {
        'this.m_nID': 95,
        'this.m_pPanel.m_nID': 95,
        'chitin.m_pEngineCreateChar.m_nTopFeat': 30,
    }},
    'draw-11': {'seed': 0, 'set': {
        'this.m_nID': 98,
        'this.m_pPanel.m_nID': 97,
        'chitin.m_pEngineCreateChar.m_nTopFeat': 1,
    }},
    'draw-12': {'seed': 5, 'set': {
        'this.m_nID': 101,
        'this.m_pPanel.m_nID': 94,
        'chitin.m_pEngineCreateChar.m_nTopFeat': 0,
    }},
    'draw-13': {'seed': 7, 'set': {
        'this.m_nID': 101,
        'this.m_pPanel.m_nID': 104,
        'chitin.m_pEngineCreateChar.m_nTopFeat': 5,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
