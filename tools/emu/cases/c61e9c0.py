"""0x61E9C0 CUIControlButtonCharGenColorChoice::OnLButtonClick, in a made-up world (tools/emu/world.py).

14 sets, found by the search in that module; they reach 62 of the 75
basic blocks of the original.
No set reaches 0x61EA21 (CGameObjectArray::GetDeny), 0x61EA65, 0x61EA6E,
0x61ED54, 0x61ED68, 0x61ED6E, 0x61ED79, 0x61ED8D, 0x61ED93, 0x61ED9E.
"""
import world

CASE = world.case(0x61E9C0, 1130, 'CUIControlButtonCharGenColorChoice', 'CUIControlButtonCharGenColorChoice::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 35,
        'chitin.m_pEngineCreateChar.m_nRange': 3,
        'GetColorRange#0.ret': 0,
        'Find#0.ret': 1,
    }},
    'draw-1': {'seed': 10, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 35,
        'chitin.m_pEngineCreateChar.m_nRange': 5,
        'GetColorRange#0.ret': 1,
        'Find#0.ret': 0,
    }},
    'draw-2': {'seed': 3, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 35,
        'chitin.m_pEngineCreateChar.m_nRange': 6,
        'GetColorRange#0.ret': 0,
        'Find#0.ret': 0,
    }},
    'draw-3': {'seed': 7, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 35,
        'chitin.m_pEngineCreateChar.m_nRange': 1,
        'GetColorRange#0.ret': 0,
        'Find#0.ret': 1,
    }},
    'draw-4': {'seed': 0, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 35,
        'chitin.m_pEngineCreateChar.m_nRange': 1,
        'GetColorRange#0.ret': 0,
        'Find#0.ret': 1,
    }},
    'draw-5': {'seed': 5, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 35,
        'chitin.m_pEngineCreateChar.m_nRange': 1,
        'GetColorRange#0.ret': 0,
        'Find#0.ret': 0,
    }},
    'draw-6': {'seed': 20, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 35,
        'chitin.m_pEngineCreateChar.m_nRange': 6,
        'GetColorRange#0.ret': 0,
        'Find#0.ret': 1,
    }},
    'draw-7': {'seed': 1, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 35,
        'chitin.m_pEngineCreateChar.m_nRange': 3,
        'GetColorRange#0.ret': 0,
        'Find#0.ret': 0,
    }},
    'draw-8': {'seed': 10, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 35,
        'chitin.m_pEngineCreateChar.m_nRange': 5,
        'GetColorRange#0.ret': 1,
        'Find#0.ret': 0,
        'GetDeny#0.out2.m_animation.m_animation': 0,
    }},
    'draw-9': {'seed': 460, 'set': {
        'this.m_nID': 35,
        'GetColorRange#0.ret': 0,
        'Find#0.ret': 0,
        'GetDeny#0.ret': 0,
        'chitin.m_pEngineCreateChar.m_nRange': 2,
    }},
    'draw-10': {'seed': 460, 'set': {
        'this.m_nID': 35,
        'GetColorRange#0.ret': 0,
        'Find#0.ret': 1,
        'GetDeny#0.ret': 0,
        'chitin.m_pEngineCreateChar.m_nRange': 2,
    }},
    'draw-11': {'seed': 1, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 35,
        'chitin.m_pEngineCreateChar.m_nRange': 3,
        'GetColorRange#0.ret': 0,
        'Find#0.ret': 1,
        'GetDeny#0.out2.m_animation.m_animation': 0,
    }},
    'draw-12': {'seed': 9, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 35,
        'chitin.m_pEngineCreateChar.m_nRange': 1,
        'GetColorRange#0.ret': 0,
        'Find#0.ret': 1,
    }},
    'draw-13': {'seed': 11, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 35,
        'chitin.m_pEngineCreateChar.m_nRange': 1,
        'GetColorRange#0.ret': 0,
        'Find#0.ret': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
