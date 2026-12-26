"""0x47BFA0 CGameContainer::CGameContainer, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 81 of the 117
basic blocks of the original.
"""
import world

CASE = world.case(0x47BFA0, 2190, 'CGameContainer', 'CGameContainer::CGameContainer', ours=('map', '??0CGameContainer@@QAE@PAVCGameArea@@PAVCAreaFileContainer@@PAVCAreaPoint@@GPAVCCreatureFileItem@@I@Z'))

SETS = {
    'draw-0': {'seed': 2, 'set': {
        'arg1.m_pickPointCount': 9,
        'arg1.m_itemCount': 1,
        'arg1.m_containerType': 0,
    }},
    'draw-1': {'seed': 0, 'set': {
        'arg1.m_pickPointCount': 1,
        'arg1.m_itemCount': 3,
        'arg1.m_containerType': 5,
    }},
    'draw-2': {'seed': 3, 'set': {
        'arg1.m_pickPointCount': 1,
        'arg1.m_itemCount': 1,
        'arg1.m_containerType': 4,
    }},
    'draw-3': {'seed': 2, 'set': {
        'arg1.m_pickPointCount': 9,
        'arg1.m_itemCount': 1,
        'arg1.m_containerType': 0,
        'arg1.m_breakDifficulty': 1,
        'CGameAIBase#0.ret': 1,
        'arg1.m_pickPointStart': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
