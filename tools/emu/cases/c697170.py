"""0x697170 CUIControlScrollBarWorldContainer::OnScroll, in a made-up world (tools/emu/world.py).

7 sets: the 5 search sets plus 2 pin sets firing the pure null asserts:
engine-world-null (chitin.m_pEngineWorld: 0 -> assert 0x2ba9 at 0x697185),
object-game-null (chitin.m_pObjectGame: 0 -> assert 0x2bab at 0x6971AD).
(The container assert 0x2bae at 0x6971D3 and the bad-id assert 0x2bc3 at
0x6971FB are already reached by the search sets.)
Unreachable by construction: both store tails re-dispatch on this->m_nID,
which cannot change between dispatch and re-dispatch, so 0x697259/0x69726F/
0x69727E (53-path) and 0x697320/0x697323/0x697339/0x69733C (52-path) are
dead; 0x6972BD/0x6972D2 re-test m_pObjectGame with no call between the two
loads; 0x69719A/0x6971C2/0x6971E9/0x697211 are dead tails behind noreturn
UtilAssert 0x780C00. 0x69734F is entered only by fall-through from 0x697348
(never via a jump), so the block hook never marks it; its loop body 0x697353
is covered.
"""
import world

CASE = world.case(0x697170, 516, 'CUIControlScrollBarWorldContainer', 'CUIControlScrollBarWorldContainer::OnScroll')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_nID': 53}},
    'draw-1': {'seed': 3, 'set': {'this.m_nID': 52}},
    'draw-2': {'seed': 4, 'set': {'this.m_nID': 52}},
    'draw-3': {'seed': 6, 'set': {'this.m_nID': 52}},
    'draw-4': {'seed': 9, 'set': {'this.m_nID': 52}},
    'engine-world-null': {'seed': 0, 'set': {'chitin.m_pEngineWorld': 0}},
    'object-game-null': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
