"""0x680EC0 CUIControlScrollBarStoreSpell::OnPageUp, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module plus three hand-steered sets; they reach 14 of the 19
basic blocks of the original.
engine-null / pgame-null / clamp-assert steer the engine-NULL, game-NULL and out-of-range paths.
"""
import world

CASE = world.case(0x680EC0, 248, 'CUIControlScrollBarStoreSpell', 'CUIControlScrollBarStoreSpell::OnPageUp')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 15},
    'engine-null': {'seed': 0, 'set': {
        'chitin.m_pEngineStore': 0,
    }},
    'pgame-null': {'seed': 0, 'set': {
        'arg0': 8,
        'chitin.m_pEngineStore.m_nTopSpellItem': 2,
        'chitin.m_pEngineStore.m_lSpellItems.count': 20,
        'chitin.m_pObjectGame': 0,
    }},
    'clamp-assert': {'seed': 0, 'set': {
        'arg0': 8,
        'chitin.m_pEngineStore.m_nTopSpellItem': -1,
        'chitin.m_pEngineStore.m_lSpellItems.count': 20,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
