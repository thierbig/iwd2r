"""0x75B280 CGameSprite::EscapeArea, in a made-up world (tools/emu/world.py).

20 sets, found by the search in that module; they reach 126 of the 149
basic blocks of the original.
"""
import world

CASE = world.case(0x75B280, 2535, 'CGameSprite', 'CGameSprite::EscapeArea', real=('CGameObject::GetPos', 'CGameObject::GetAIType'), clean=True, range={'AdjustTarget#\\d+\\.ret$': (0, 1), '\\.nArea[XY]$': (0, 5, 320, 640, 1200, 5120), '\\.m_visibleArea$': (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11), '\\.m_nCharacters$': (0, 1, 2, 3, 4, 5, 6)})

SETS = {
    'draw-0': {'seed': 506, 'set': {
        'this.m_pPath': 0,
        'GetNearestTravelTrigger#0.ret': 4294967295,
        'this.m_currentSearchRequest': 0,
        'MoveToPoint#0.ret': 1,
        'this.m_curAction.m_specificID2': 0,
    }},
    'draw-1': {'seed': 506, 'set': {
        'this.m_pPath': 0,
        'GetNearestTravelTrigger#0.ret': 4294967295,
        'this.m_currentSearchRequest': 0,
        'this.m_actionCount': 32771,
    }},
    'draw-2': {'seed': 506, 'set': {'this.m_pPath': 0, 'this.m_curAction.m_dest.0': 10}},
    'draw-3': {'seed': 506, 'set': {
        'this.m_pPath': 0,
        'GetNearestTravelTrigger#0.ret': 4294967295,
        'this.m_currentSearchRequest': 0,
        'MoveToPoint#0.ret': 1,
        'this.m_curAction.m_specificID2': 0,
        'this.m_pos.4': 8,
    }},
    'draw-4': {'seed': 506, 'set': {'this.m_curAction.m_actionID': 176, 'this.m_actionCount': 15}},
    'draw-5': {'seed': 1},
    'draw-6': {'seed': 506, 'set': {'this.m_pPath': 0, 'MoveToObject#0.ret': 1}},
    'draw-7': {'seed': 506, 'set': {
        'this.m_pPath': 0,
        'GetNearestTravelTrigger#0.ret': 4294967295,
        'this.m_currentSearchRequest': 0,
        'MoveToPoint#0.ret': 1,
        'this.m_curAction.m_specificID2': 0,
        'this.m_pos.0': 5,
    }},
    'draw-8': {'seed': 0},
    'draw-9': {'seed': 4},
    'draw-10': {'seed': 506, 'set': {'this.m_animation.m_animation': 0}},
    'draw-11': {'seed': 506, 'set': {'this.m_pPath': 0, 'GetNearestTravelTrigger#0.ret': 4294967295}},
    'draw-12': {'seed': 506, 'set': {
        'this.m_pPath': 0,
        'GetNearestTravelTrigger#0.ret': 4294967295,
        'this.m_currentSearchRequest': 0,
        'AdjustTarget#1.out1.0': 0,
    }},
    'draw-13': {'seed': 506, 'set': {
        'this.m_pPath': 0,
        'GetNearestTravelTrigger#0.ret': 4294967295,
        'this.m_currentSearchRequest': 0,
        'MoveToPoint#0.ret': 1,
        'this.m_curAction.m_specificID2': 0,
        'CGameAnimationType->CalculateFxRect#0.out0.8': 4096,
    }},
    'draw-14': {'seed': 506, 'set': {
        'this.m_pPath': 0,
        'GetNearestTravelTrigger#0.ret': 4294967295,
        'this.m_currentSearchRequest': 0,
        'MoveToPoint#0.ret': 1,
        'GetString1#3.ret': b'',
    }},
    'draw-15': {'seed': 506, 'set': {
        'this.m_pPath': 0,
        'GetNearestTravelTrigger#0.ret': 4294967295,
        'this.m_currentSearchRequest': 0,
        'MoveToPoint#0.ret': 1,
        'this.m_curAction.m_specificID2': 0,
        'CGameAnimationType->CalculateFxRect#0.out0.12': 18815,
    }},
    'draw-16': {'seed': 506, 'set': {
        'this.m_pPath': 0,
        'GetNearestTravelTrigger#0.ret': 4294967295,
        'this.m_currentSearchRequest': 0,
        'MoveToPoint#0.ret': 1,
        'GetString1#2.ret': b'',
    }},
    'draw-17': {'seed': 506, 'set': {
        'this.m_pPath': 0,
        'GetNearestTravelTrigger#0.ret': 4294967295,
        'this.m_currentSearchRequest': 0,
        'MoveToPoint#0.ret': 1,
        'this.m_curAction.m_specificID2': 0,
        'CGameAnimationType->CalculateFxRect#0.out0.0': 65535,
    }},
    'draw-18': {'seed': 506, 'set': {'this.m_pPath': 0}},
    'draw-19': {'seed': 506, 'set': {
        'this.m_pPath': 0,
        'this.m_curAction.m_actionID': 0,
        'GetViewPosition#0.ret': 121,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
