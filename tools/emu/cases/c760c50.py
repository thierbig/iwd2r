"""0x760C50 CGameSprite::RunAwayFromNoLeaveArea, in a made-up world (tools/emu/world.py).

19 sets, found by the search in that module; they reach 144 of the 162
basic blocks of the original.
"""
import world

CASE = world.case(0x760C50, 2076, 'CGameSprite', 'CGameSprite::RunAwayFromNoLeaveArea', real=('CGameObject::GetPos', 'CGameObject::GetAIType'), clean=True, range={'\\.nArea[XY]$': (0, 5, 320, 640, 1200, 5120), '\\.m_nCharacters$': (0, 1, 2, 3, 4, 5, 6), 'CheckLOS#\\d+\\.ret$': (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1)})

SETS = {
    'draw-0': {'seed': 930, 'set': {
        'arg0.m_pArea': '&this.m_pArea:CGameArea',
        'this.m_pPath': 0,
        'this.m_currentSearchRequest': 0,
        'this.m_pos.0': 4294967139,
        'arg0.m_pos.0': 4294967139,
    }},
    'draw-1': {'seed': 0, 'set': {'arg0.m_pArea': '&this.m_pArea:CGameArea'}},
    'draw-2': {'seed': 1, 'set': {'arg0.m_pArea': '&this.m_pArea:CGameArea'}},
    'draw-3': {'seed': 741, 'set': {
        'arg0.m_pArea': '&this.m_pArea:CGameArea',
        'this.m_pPath': 0,
        'this.m_currentSearchRequest': 0,
        'this.m_pos.0': 4294967139,
        'arg0.m_pos.4': 5108,
    }},
    'draw-4': {'seed': 961, 'set': {'this.m_pArea': 0, 'arg0.m_pArea': 0, 'GetAbility#0.ret.0x0': 2}},
    'draw-5': {'seed': 675, 'set': {
        'arg0.m_pArea': '&this.m_pArea:CGameArea',
        'this.m_pPath': 0,
        'this.m_currentSearchRequest': 0,
        'this.m_pos.0': 5103,
        'this.m_pos.4': 1,
    }},
    'draw-6': {'seed': 45, 'set': {'this.m_pArea': 0, 'arg0.m_pArea': '&this.m_pArea:CGameArea'}},
    'draw-7': {'seed': 889, 'set': {'arg0.m_pArea': '&this.m_pArea:CGameArea'}},
    'draw-8': {'seed': 20, 'set': {
        'arg0.m_pArea': '&this.m_pArea:CGameArea',
        'this.m_pPath': 0,
        'this.m_currentSearchRequest': 0,
        'this.m_pos.0': 320,
        'this.m_pos.4': 5108,
    }},
    'draw-9': {'seed': 14, 'set': {'arg0.m_pArea': '&this.m_pArea:CGameArea'}},
    'draw-10': {'seed': 16, 'set': {'arg0.m_pArea': '&this.m_pArea:CGameArea', 'GetIdleSequence#0.ret': 7}},
    'draw-11': {'seed': 0, 'set': {
        'arg0.m_pArea': '&this.m_pArea:CGameArea',
        'this.m_attackFrame': 4294967294,
    }},
    'draw-12': {'seed': 24, 'set': {
        'arg0.m_pArea': '&this.m_pArea:CGameArea',
        'this.m_animation.m_animation': 0,
    }},
    'draw-13': {'seed': 24, 'set': {
        'arg0.m_pArea': '&this.m_pArea:CGameArea',
        'arg0.m_animation.m_animation': 0,
    }},
    'draw-14': {'seed': 675, 'set': {
        'arg0.m_pArea': '&this.m_pArea:CGameArea',
        'this.m_pPath': 0,
        'this.m_currentSearchRequest': 0,
        'this.m_pos.0': 0,
        'this.m_pos.4': 626,
        'arg0.m_pos.4': 5108,
    }},
    'draw-15': {'seed': 741, 'set': {
        'arg0.m_pArea': '&this.m_pArea:CGameArea',
        'this.m_pPath': 0,
        'this.m_currentSearchRequest': 0,
        'this.m_pos.0': 0,
        'arg0.m_pos.0': 4294967139,
    }},
    'draw-16': {'seed': 741, 'set': {
        'arg0.m_pArea': '&this.m_pArea:CGameArea',
        'this.m_pPath': 0,
        'this.m_currentSearchRequest': 0,
        'this.m_pos.0': 4294967139,
        'this.m_pos.4': 4294967282,
        'arg0.m_pos.4': 5108,
        'arg0.m_pos.0': 4294967139,
    }},
    'draw-17': {'seed': 4, 'set': {'arg0.m_pArea': '&this.m_pArea:CGameArea'}},
    'draw-18': {'seed': 15, 'set': {'arg0.m_pArea': '&this.m_pArea:CGameArea'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
