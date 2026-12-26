"""0x5C3B20 CInfGame::LeaveAreaLUA, in a made-up world (tools/emu/world.py).

12 sets, found by the search in that module; they reach 141 of the 215
basic blocks of the original.
"""
import world

CASE = world.case(0x5C3B20, 4001, 'CInfGame', 'CInfGame::LeaveAreaLUA', real=('CGameObject::GetPos', 'CGameObject::GetAIType'), mute=(4349088, 4423024), self='chitin.m_pObjectGame', clean=True, range={'\\.nArea[XY]$': (0, 5, 320, 640, 1200, 5120), '\\.m_visibleArea$': (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11), '\\.m_nCharacters$': (0, 1, 2, 3, 4, 5, 6)})

SETS = {
    'draw-0': {'seed': 18, 'set': {
        'GetDeny#0.out2.m_pos.0': 4294967295,
        'GetDeny#0.out2.m_pos.4': 4294967295,
    }},
    'draw-1': {'seed': 18, 'set': {
        'LoadArea#0.ret': 0,
        'chitin.cNetwork.m_bIsHost': 1,
        'PollSpecificMessageType#0.ret': 0,
    }},
    'draw-2': {'seed': 104},
    'draw-3': {'seed': 18, 'set': {'chitin.m_pEngineMap': '&chitin.pActiveEngine:CWarp'}},
    'draw-4': {'seed': 18, 'set': {'chitin.cNetwork.m_bConnectionEstablished': 2}},
    'draw-5': {'seed': 18, 'set': {
        'GetDeny#0.out2.m_pArea': '&chitin.m_pObjectGame.m_gameAreas[6]:CGameArea',
        'LoadArea#0.ret': '&chitin.m_pObjectGame.m_gameAreas[6]:CGameArea',
    }},
    'draw-6': {'seed': 886},
    'draw-7': {'seed': 18, 'set': {'GetDeny#0.out2.m_animation.m_animation': 0}},
    'draw-8': {'seed': 18, 'set': {'GetDeny#0.ret': 4}},
    'draw-9': {'seed': 18, 'set': {
        'LoadArea#0.ret': 0,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.cNetwork.m_nServiceProvider': 1,
    }},
    'draw-10': {'seed': 18},
    'draw-11': {'seed': 18, 'set': {'sub_5872C0#0.ret': 10, 'CGameSprite->GetTerrainTable#0.ret': 6}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
