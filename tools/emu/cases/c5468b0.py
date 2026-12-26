"""0x5468B0 CRuleTables::CheckUseMagicDevice, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 32 of the 38
basic blocks of the original.
"""
import world

CASE = world.case(0x5468B0, 485, 'CRuleTables', 'CRuleTables::CheckUseMagicDevice', low=('CGameSprite::FeedBack:1',), ret='BOOLEAN')

SETS = {
    'draw-0': {'seed': 38},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 3, 'set': {'arg1.GetItemType()': 11, 'arg0.m_derivedStats.m_nSkills[14]': 7}},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
