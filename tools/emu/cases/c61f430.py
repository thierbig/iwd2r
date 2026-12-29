"""0x61F430 CUIControlButtonCharGenSkillsHotArea::OnHotAreaClick, in a made-up world (tools/emu/world.py).

14 sets, found by the search in that module; they reach 19 of the 20
basic blocks of the original.  The miss 0x61f4a6 is the add esp,0x10
that follows the noreturn CUtil::UtilAssert (0x780c00, id 0x3a91) of
the m_nID default arm -- dead in the exe too, never runs on either
side.  The assert arm itself is driven (a hot-area id outside 93..103)
and compares EQUAL(assert).
"""
import world

CASE = world.case(0x61F430, 230, 'CUIControlButtonCharGenSkillsHotArea', 'CUIControlButtonCharGenSkillsHotArea::OnHotAreaClick')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'chitin.m_pEngineCreateChar.m_nTopSkill': 0,
        'this.m_nID': 98,
        'this.m_pPanel.m_nID': 102,
    }},
    'draw-1': {'seed': 2, 'set': {
        'chitin.m_pEngineCreateChar.m_nTopSkill': 1,
        'this.m_nID': 96,
        'this.m_pPanel.m_nID': 100,
    }},
    'draw-2': {'seed': 3, 'set': {
        'chitin.m_pEngineCreateChar.m_nTopSkill': 1,
        'this.m_nID': 93,
        'this.m_pPanel.m_nID': 94,
    }},
    'draw-3': {'seed': 4, 'set': {
        'chitin.m_pEngineCreateChar.m_nTopSkill': 2,
        'this.m_nID': 104,
        'this.m_pPanel.m_nID': 94,
    }},
    'draw-4': {'seed': 5, 'set': {
        'chitin.m_pEngineCreateChar.m_nTopSkill': 0,
        'this.m_nID': 103,
        'this.m_pPanel.m_nID': 101,
    }},
    'draw-5': {'seed': 7, 'set': {
        'chitin.m_pEngineCreateChar.m_nTopSkill': 1,
        'this.m_nID': 102,
        'this.m_pPanel.m_nID': 95,
    }},
    'draw-6': {'seed': 8, 'set': {
        'chitin.m_pEngineCreateChar.m_nTopSkill': 5,
        'this.m_nID': 95,
        'this.m_pPanel.m_nID': 103,
    }},
    'draw-7': {'seed': 13, 'set': {
        'chitin.m_pEngineCreateChar.m_nTopSkill': 1,
        'this.m_nID': 94,
        'this.m_pPanel.m_nID': 93,
    }},
    'draw-8': {'seed': 19, 'set': {
        'chitin.m_pEngineCreateChar.m_nTopSkill': 2,
        'this.m_nID': 100,
        'this.m_pPanel.m_nID': 94,
    }},
    'draw-9': {'seed': 21, 'set': {
        'chitin.m_pEngineCreateChar.m_nTopSkill': 1,
        'this.m_nID': 99,
        'this.m_pPanel.m_nID': 103,
    }},
    'draw-10': {'seed': 23, 'set': {
        'chitin.m_pEngineCreateChar.m_nTopSkill': 30,
        'this.m_nID': 97,
        'this.m_pPanel.m_nID': 96,
    }},
    'draw-11': {'seed': 4, 'set': {
        'chitin.m_pEngineCreateChar.m_nTopSkill': 2,
        'this.m_nID': 101,
        'this.m_pPanel.m_nID': 94,
    }},
    'draw-12': {'seed': 1, 'set': {
        'chitin.m_pEngineCreateChar.m_nTopSkill': 5,
        'this.m_nID': 98,
        'this.m_pPanel.m_nID': 94,
    }},
    'draw-13': {'seed': 6, 'set': {
        'chitin.m_pEngineCreateChar.m_nTopSkill': 1,
        'this.m_nID': 96,
        'this.m_pPanel.m_nID': 103,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
