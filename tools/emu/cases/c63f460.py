"""0x63F460 CUIControlScrollBarLoadGames::OnPageDown, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 14 of the 20
basic blocks of the original.
engine-null / pgame-null / clamp-assert steer the engine-NULL, game-NULL and out-of-range paths.
"""
import world

CASE = world.case(0x63F460, 269, 'CUIControlScrollBarLoadGames', 'CUIControlScrollBarLoadGames::OnPageDown')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'arg0': 1,
        'chitin.m_pEngineLoad.m_nTopGameSlot': 5,
        'chitin.m_pEngineLoad.m_nNumGameSlots': 7,
    }},
    'draw-1': {'seed': 2, 'set': {
        'arg0': 1,
        'chitin.m_pEngineLoad.m_nTopGameSlot': 2,
        'chitin.m_pEngineLoad.m_nNumGameSlots': 20,
    }},
    'draw-2': {'seed': 7, 'set': {
        'arg0': 8,
        'chitin.m_pEngineLoad.m_nTopGameSlot': 5,
        'chitin.m_pEngineLoad.m_nNumGameSlots': 0,
    }},
    'draw-3': {'seed': 1, 'set': {
        'arg0': 3,
        'chitin.m_pEngineLoad.m_nTopGameSlot': 1,
        'chitin.m_pEngineLoad.m_nNumGameSlots': 7,
    }},
    'draw-4': {'seed': 3, 'set': {
        'arg0': 1,
        'chitin.m_pEngineLoad.m_nTopGameSlot': 5,
        'chitin.m_pEngineLoad.m_nNumGameSlots': 20,
    }},
    'engine-null': {'seed': 0, 'set': {
        'chitin.m_pEngineLoad': 0,
    }},
    'pgame-null': {'seed': 0, 'set': {
        'arg0': 8,
        'chitin.m_pEngineLoad.m_nTopGameSlot': 0,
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
