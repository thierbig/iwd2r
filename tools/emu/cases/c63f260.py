"""0x63F260 CUIControlScrollBarLoadGames::OnScrollDown, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 10 of the 18
basic blocks of the original.
engine-null / pgame-null / clamp-assert steer the engine-NULL, game-NULL and out-of-range paths.
"""
import world

CASE = world.case(0x63F260, 254, 'CUIControlScrollBarLoadGames', 'CUIControlScrollBarLoadGames::OnScrollDown')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'chitin.m_pEngineLoad.m_nNumGameSlots': 20,
        'chitin.m_pEngineLoad.m_nTopGameSlot': 30,
    }},
    'draw-1': {'seed': 1, 'set': {
        'chitin.m_pEngineLoad.m_nNumGameSlots': 20,
        'chitin.m_pEngineLoad.m_nTopGameSlot': 5,
    }},
    'draw-2': {'seed': 2, 'set': {
        'chitin.m_pEngineLoad.m_nNumGameSlots': 7,
        'chitin.m_pEngineLoad.m_nTopGameSlot': 5,
    }},
    'draw-3': {'seed': 3, 'set': {
        'chitin.m_pEngineLoad.m_nNumGameSlots': 0,
        'chitin.m_pEngineLoad.m_nTopGameSlot': 1,
    }},
    'engine-null': {'seed': 0, 'set': {
        'chitin.m_pEngineLoad': 0,
    }},
    'pgame-null': {'seed': 0, 'set': {
        'chitin.m_pEngineLoad.m_nTopGameSlot': 5,
        'chitin.m_pEngineLoad.m_nNumGameSlots': 20,
        'chitin.m_pObjectGame': 0,
    }},
    'clamp-assert': {'seed': 0, 'set': {
        'chitin.m_pEngineLoad.m_nTopGameSlot': -1,
        'chitin.m_pEngineLoad.m_nNumGameSlots': 20,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
