"""0x696950 CUIControlScrollBarWorldContainer::OnPageUp, in a made-up world (tools/emu/world.py).

12 sets: the 9 search sets plus 3 pin sets firing the pure null/bad-id
asserts: engine-world-null (chitin.m_pEngineWorld: 0 -> assert 0x2a9b at
0x69696A), object-game-null (chitin.m_pObjectGame: 0 -> assert 0x2a9d at
0x696992), bad-id (this.m_nID: 60 -> assert 0x2ac1 at 0x6969EB).
Unreachable by construction: the two changed-value tails re-dispatch on
this->m_nID, which cannot change between dispatch and re-dispatch, so
0x696A4D/0x696A63, 0x696A72 (53-path tail) and 0x696B14/0x696B17/0x696B2D/
0x696B30 with its loop head 0x696B43 (52-path tail) are dead; 0x696AB6/0x696ACB re-test m_pObjectGame
with no call between the two loads; 0x6969CE, 0x696A01/0x696A04 are dead
tails behind noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x696950, 539, 'CUIControlScrollBarWorldContainer', 'CUIControlScrollBarWorldContainer::OnPageUp')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_nID': 53}},
    'draw-1': {'seed': 1, 'set': {'this.m_nID': 52}},
    'draw-2': {'seed': 7, 'set': {'this.m_nID': 53}},
    'draw-3': {'seed': 9, 'set': {'this.m_nID': 52}},
    'draw-4': {'seed': 3, 'set': {'this.m_nID': 53}},
    'draw-5': {'seed': 4, 'set': {'this.m_nID': 53}},
    'draw-6': {'seed': 6, 'set': {'this.m_nID': 52}},
    'draw-7': {'seed': 2, 'set': {'this.m_nID': 52}},
    'draw-8': {'seed': 8, 'set': {'this.m_nID': 52}},
    'engine-world-null': {'seed': 0, 'set': {'chitin.m_pEngineWorld': 0}},
    'object-game-null': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0}},
    'bad-id': {'seed': 0, 'set': {'this.m_nID': 60}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
