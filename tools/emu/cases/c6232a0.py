"""0x6232A0 CUIControlButtonCharGenFeatsPlusMinus::AdjustValue, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 41 of the 55
basic blocks of the original.
"""
import world

CASE = world.case(0x6232A0, 641, 'CUIControlButtonCharGenFeatsPlusMinus', 'CUIControlButtonCharGenFeatsPlusMinus::AdjustValue')

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'GetFeatValue#0.ret': 2,
        'chitin.m_pObjectGame.m_ruleTables.m_tFeats.m_nSizeY': 3,
    }},
    'draw-1': {'seed': 13},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 13, 'set': {'GetDeny#0.ret': 4}},
    'draw-4': {'seed': 1, 'set': {
        'GetFeatValue#0.ret': 2,
        'chitin.m_pObjectGame.m_ruleTables.m_tFeats.m_nSizeY': 3,
        'chitin.m_pEngineCreateChar.m_nExtraFeats': 3,
        'UpdatePopupPanel#0.ret': 22,
        'chitin.m_pEngineCreateChar.m_nTopFeat': 14,
        'sub_763200#2.ret': 0,
    }},
    'draw-5': {'seed': 1, 'set': {
        'GetFeatValue#0.ret': 2,
        'chitin.m_pObjectGame.m_ruleTables.m_tFeats.m_nSizeY': 3,
        'chitin.m_pEngineCreateChar.m_nExtraFeats': 3,
        'UpdatePopupPanel#0.ret': 22,
        'chitin.m_pEngineCreateChar.m_nTopFeat': 14,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
