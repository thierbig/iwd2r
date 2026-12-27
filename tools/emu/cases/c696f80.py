"""0x696F80 CUIControlScrollBarWorldContainer::OnScrollDown, in a made-up world (tools/emu/world.py).

8 sets: the 5 search sets plus 3 pin sets firing the pure null/invalid
asserts: engine-world-null (chitin.m_pEngineWorld: 0 -> assert 0x2b67 at
0x696F95), object-game-null (chitin.m_pObjectGame: 0 -> assert 0x2b69 at
0x696FBD), container-invalid (chitin.m_pObjectGame.m_iContainer: 0xffffffff,
the -1 sentinel global read at 0x851878 -> assert 0x2b6c at 0x696FE3).
Unreachable by construction: both changed-value tails re-dispatch on
this->m_nID, which cannot change between dispatch and re-dispatch, so
0x69705A/0x697070/0x69707F (53-path) and 0x697110/0x697126/0x697129/0x69713C
(52-path) are dead; 0x6970BE/0x6970D3 re-test m_pObjectGame with no call
between the two loads; 0x696FAA/0x696FD2/0x696FF9/0x697021 are dead tails
behind noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x696F80, 481, 'CUIControlScrollBarWorldContainer', 'CUIControlScrollBarWorldContainer::OnScrollDown')

SETS = {
    'draw-0': {'seed': 1, 'set': {'this.m_nID': 53, 'chitin.m_pObjectGame.m_iContainer': 5}},
    'draw-1': {'seed': 10, 'set': {'this.m_nID': 52, 'chitin.m_pObjectGame.m_iContainer': 5}},
    'draw-2': {'seed': 0, 'set': {'this.m_nID': 40, 'chitin.m_pObjectGame.m_iContainer': 5}},
    'draw-3': {'seed': 3, 'set': {'this.m_nID': 53, 'chitin.m_pObjectGame.m_iContainer': 5}},
    'draw-4': {'seed': 4, 'set': {'this.m_nID': 53, 'chitin.m_pObjectGame.m_iContainer': 5}},
    'engine-world-null': {'seed': 1, 'set': {'chitin.m_pEngineWorld': 0}},
    'object-game-null': {'seed': 1, 'set': {'chitin.m_pObjectGame': 0}},
    'container-invalid': {'seed': 1, 'set': {'chitin.m_pObjectGame.m_iContainer': 0xFFFFFFFF}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
