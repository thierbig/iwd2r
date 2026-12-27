"""0x63F360 CUIControlScrollBarLoadGames::OnPageUp, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 10 of the 18
basic blocks of the original.
engine-null / pgame-null / clamp-assert steer the engine-NULL, game-NULL and out-of-range paths.
"""
import world

CASE = world.case(0x63F360, 247, 'CUIControlScrollBarLoadGames', 'CUIControlScrollBarLoadGames::OnPageUp')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'chitin.m_pEngineLoad.m_nNumGameSlots': 7,
        'arg0': 8,
        'chitin.m_pEngineLoad.m_nTopGameSlot': 1,
    }},
    'draw-1': {'seed': 3, 'set': {
        'chitin.m_pEngineLoad.m_nNumGameSlots': 1,
        'arg0': 3,
        'chitin.m_pEngineLoad.m_nTopGameSlot': 0,
    }},
    'draw-2': {'seed': 1, 'set': {
        'chitin.m_pEngineLoad.m_nNumGameSlots': 7,
        'arg0': 8,
        'chitin.m_pEngineLoad.m_nTopGameSlot': 2,
    }},
    'draw-3': {'seed': 2, 'set': {
        'chitin.m_pEngineLoad.m_nNumGameSlots': 9,
        'arg0': 8,
        'chitin.m_pEngineLoad.m_nTopGameSlot': 30,
    }},
    'engine-null': {'seed': 0, 'set': {
        'chitin.m_pEngineLoad': 0,
    }},
    'pgame-null': {'seed': 0, 'set': {
        'arg0': 8,
        'chitin.m_pEngineLoad.m_nTopGameSlot': 1,
        'chitin.m_pEngineLoad.m_nNumGameSlots': 20,
        'chitin.m_pObjectGame': 0,
    }},
    'clamp-assert': {'seed': 0, 'set': {
        'arg0': 8,
        'chitin.m_pEngineLoad.m_nTopGameSlot': -1,
        'chitin.m_pEngineLoad.m_nNumGameSlots': 20,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
