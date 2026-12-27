"""0x65EF40 CUIControlScrollBarSaveGames::OnScrollDown, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 12 of the 18
basic blocks of the original.
engine-null / pgame-null / clamp-assert steer the engine-NULL, game-NULL and out-of-range paths.
"""
import world

CASE = world.case(0x65EF40, 254, 'CUIControlScrollBarSaveGames', 'CUIControlScrollBarSaveGames::OnScrollDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 268},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    'engine-null': {'seed': 0, 'set': {
        'chitin.m_pEngineSave': 0,
    }},
    'pgame-null': {'seed': 0, 'set': {
        'chitin.m_pEngineSave.m_nTopGameSlot': 1,
        'chitin.m_pEngineSave.m_nNumGameSlots': 20,
        'chitin.m_pObjectGame': 0,
    }},
    'clamp-assert': {'seed': 0, 'set': {
        'chitin.m_pEngineSave.m_nTopGameSlot': -1,
        'chitin.m_pEngineSave.m_nNumGameSlots': 20,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
