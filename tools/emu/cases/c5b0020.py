"""0x5B0020 CInfGame::StepAnimation, in a made-up world (tools/emu/world.py).

13 sets, found by the search in that module; they reach 1116 of the 1189
basic blocks of the original.
"""
import world

CASE = world.case(0x5B0020, 27395, 'CInfGame', 'CInfGame::StepAnimation', real=('CGameObject::GetPos',), clean=True, range={'\\.m_visibleArea$': (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11), '\\.m_nCharacters$': (0, 1, 2, 3, 4, 5, 6)})

SETS = {
    'draw-0': {'seed': 1, 'fix': {}},
    'draw-1': {'seed': 2, 'fix': {}},
    'draw-2': {'seed': 11, 'set': {'arg0': 54, 'GetDeny#0.ret': 4, 'this.m_currAnimation': 1}, 'fix': {}},
    'draw-3': {'seed': 11, 'set': {'arg0': 55}, 'fix': {}},
    'draw-4': {'seed': 11, 'set': {'arg0': 49, 'GetDeny#0.ret': 4, 'this.m_currArmor': 49}, 'fix': {}},
    'draw-5': {'seed': 11, 'set': {
        'arg0': 55,
        'this.m_currAnimation': 288,
        'SetAnimationType#0.ret': 0,
    }, 'fix': {}},
    'draw-6': {'seed': 11, 'set': {'arg0': 54, 'GetDeny#0.ret': 4, 'SetAnimationType#0.ret': 0}, 'fix': {}},
    'draw-7': {'seed': 11, 'set': {'arg0': 55, 'GetDeny#0.out2.m_animation.m_animation': 0}, 'fix': {}},
    'draw-8': {'seed': 11, 'set': {
        'arg0': 54,
        'GetDeny#0.ret': 4,
        'GetDeny#1.out2.m_animation.m_animation': 0,
    }, 'fix': {}},
    'draw-9': {'seed': 11, 'set': {
        'arg0': 49,
        'GetDeny#0.out2.m_animation.m_animation': 0,
        'this.m_currArmor': 49,
    }, 'fix': {}},
    'draw-10': {'seed': 11, 'set': {'arg0': 49, 'GetDeny#0.ret': 4}, 'fix': {}},
    'draw-11': {'seed': 11, 'set': {
        'arg0': 54,
        'GetDeny#0.ret': 4,
        'this.m_currAnimation': 1,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-12': {'seed': 11, 'set': {
        'GetGroupLeader#0.ret': 7,
        'arg0': 55,
        'GetDeny#0.ret': 4,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
