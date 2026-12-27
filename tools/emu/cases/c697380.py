"""0x697380 CUIControlScrollBarWorldContainer::UpdateScrollBar, in a made-up world (tools/emu/world.py).

8 sets: 6 draws from the search plus 2 assert-firing sets; they reach
15 of the 21 basic blocks of the original.
Asserts fired: 0x697394 (0x2c13, engine NULL via chitin.m_pEngineWorld: 0),
0x6973BC (0x2c15, pGame NULL via chitin.m_pObjectGame: 0).
Still missed, all dead: the add-esp,0x10 tails 0x6973A9, 0x6973D1,
0x6973F5, 0x697445, 0x69746C behind the noreturn assert 0x780C00, and
0x697457 — a redundant re-check of the same [chitin+0x1c54] that passed
non-null at 0x6973B2 with nothing writing it in between, so it can never
be null there.
"""
import world

CASE = world.case(0x697380, 294, 'CUIControlScrollBarWorldContainer', 'CUIControlScrollBarWorldContainer::UpdateScrollBar')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.m_nID': 52,
        'chitin.m_pEngineWorld.m_nTopGroupRow': 0,
        'chitin.m_pEngineWorld.m_nTopContainerRow': 2,
    }},
    'draw-1': {'seed': 2, 'set': {
        'this.m_nID': 53,
        'chitin.m_pEngineWorld.m_nTopGroupRow': 0,
        'chitin.m_pEngineWorld.m_nTopContainerRow': 1,
    }},
    'draw-2': {'seed': 1, 'set': {
        'this.m_nID': 54,
        'chitin.m_pEngineWorld.m_nTopGroupRow': 1,
        'chitin.m_pEngineWorld.m_nTopContainerRow': 1,
    }},
    'draw-3': {'seed': 4, 'set': {
        'this.m_nID': 52,
        'chitin.m_pEngineWorld.m_nTopGroupRow': 2,
        'chitin.m_pEngineWorld.m_nTopContainerRow': 2,
    }},
    'draw-4': {'seed': 3, 'set': {
        'this.m_nID': 52,
        'chitin.m_pEngineWorld.m_nTopGroupRow': 1,
        'chitin.m_pEngineWorld.m_nTopContainerRow': 2,
    }},
    'draw-5': {'seed': 7, 'set': {
        'this.m_nID': 52,
        'chitin.m_pEngineWorld.m_nTopGroupRow': 5,
        'chitin.m_pEngineWorld.m_nTopContainerRow': 0,
    }},
    'engine-null': {'seed': 0, 'set': {'chitin.m_pEngineWorld': 0}},
    'pgame-null': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
